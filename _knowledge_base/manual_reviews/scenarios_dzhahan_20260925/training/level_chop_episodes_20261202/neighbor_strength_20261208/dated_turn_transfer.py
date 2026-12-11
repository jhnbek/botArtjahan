"""Check the previously reviewed supplemental swing distinction on the December daily selector."""
import argparse
from contextlib import contextmanager
from dataclasses import replace
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

from candidate_validation import HERE, digest, jobs, market_input, read
from combined_daily_validation import algorithm
from december_selection import publish_record
from final_peer_replay import raw_identity
from snapshot_runtime_check import cached_geometry

DAY = 86_400_000
EARLIER = HERE.parent / 'dated_level_validation_20261204'
FOLDER = HERE / 'dated_turn_transfer'


def engine(fn, unit):
    return import_module(fn.__module__.partition('.')[0] + '.engine.' + unit)


def prior_close_check(series, witness, discovery, wing):
    i, side = witness['index'], witness['kind']
    parent = witness['context']['parent_index']
    swings = [j for j, kind in discovery.swing_pivots(series[:parent+1], wing) if kind == side]
    if not swings:
        return None
    j = swings[-1]
    assert j + wing <= parent < i and witness['context']['parent_confirmation_index'] < i
    close, earlier_close = series[i].close, series[j].close
    passed = close < earlier_close if side == 'L' else close > earlier_close
    return dict(origin=series[i].open_time, price=witness['price'], side=side,
                earlier=series[j].open_time, parent=series[parent].open_time,
                close=close, reference_close=earlier_close, passes=passed)


@contextmanager
def rule(fn, log):
    discovery = engine(fn, 'level_discovery')
    channel = engine(fn, 'channel_origin_role')
    ranking = engine(fn, 'level_selection')
    select, original_role = ranking.select_working_levels, channel.channel_origin_role

    def guarded(series, levels, params, *args, **kwargs):
        dropped = set()
        retained = []
        for witness in params.own_current_leg_evidence:
            check = prior_close_check(series, witness, discovery, params.pivot_wing)
            if check and not check['passes']:
                dropped.add((witness['index'], witness['kind'], witness['price']))
                log.append(check)
            else:
                retained.append(witness)
        if not dropped:
            return select(series, levels, params, *args, **kwargs)

        def channel_role(series, level, profile, *inputs, **options):
            if (level.bsu_index, profile.get('kind'), level.price) in dropped:
                return None
            return original_role(series, level, profile, *inputs, **options)

        with patch.object(channel, 'channel_origin_role', channel_role):
            return select(series, levels, replace(params, own_current_leg_evidence=tuple(retained)), *args, **kwargs)

    with patch.object(ranking, 'select_working_levels', guarded):
        yield


def sources():
    return {f.name: digest(f) for f in (Path(__file__), EARLIER/'ranking_trial.py', EARLIER/'rank_archive.json')}


def screen():
    fn, version, _ = algorithm('confirmed_returns')
    discovery = engine(fn, 'level_discovery')
    params = discovery.DiscoveryParams(working_selection=True)
    file = HERE/'dated_turn_transfer_plan.json'
    scanned = {}
    for key in sorted(jobs()):
        raw, at, _, refs = market_input(key)
        supplied = [discovery.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.) for b in raw[-365:]]
        series, _ = discovery.daily_level_history(supplied, interval='1d', as_of_ms=at)
        assert series[-1].open_time + DAY == at
        proposals = discovery.inflection_anchors(series, params)
        candidates = []
        for (i, side), w in proposals.items():
            if 'current_leg_reaction' not in w or w.get('status') != 'confirmed':
                continue
            check = prior_close_check(series, dict(index=i, kind=side, **w), discovery, params.pivot_wing)
            if check and not check['passes']:
                candidates.append(check)
        scanned[key] = dict(clock=at, days=len(series), sources=refs, candidates=candidates)
    publish_record(file, dict(algorithm=version, source=sources(), dates=scanned,
        scope='Original panel, up to 365 closed D1 bars. A proposal must pass further native admission before it can affect ranking.'))
    print('D1 dates', len(scanned), 'possible', sum(bool(x['candidates']) for x in scanned.values()), flush=True)


def check(key):
    fn, version, _ = algorithm('confirmed_returns')
    supplied, at, _, refs = market_input(key)
    bars = supplied[-365:]
    btc = HERE/'BTC_pair_origins'/(key+'.json')
    base = btc if btc.is_file() else HERE/'confirmed_returns_panel'/(key+'.json')
    ref = read(base)
    cfg = ref['configuration']
    assert cfg['algorithm'] == version and cfg['sources'] == refs
    assert cfg.get('at', cfg.get('clock')) == at and cfg['days'] == len(bars)
    FOLDER.mkdir(exist_ok=True)
    out = FOLDER/(key+'.json')
    config = dict(key=key, at=at, days=len(bars), algorithm=version, sources=refs, methods=sources(), baseline=digest(base))
    if out.exists() and read(out)['configuration'] == config:
        return read(out)
    changes = []
    with cached_geometry(fn), rule(fn, changes):
        result = fn(bars, at)
    assert result['as_of_ms'] == at and result['closed_D1_count'] == len(bars) and result['no_teacher_inputs']
    audit = result['selection_audit']
    assert raw_identity(audit) == ref['raw_sha256']
    working = sorted(r['price'] for r in audit if r['decision'] == 'kept')
    public = sorted(r['price'] for r in result['levels'])
    assert set(public) <= set(working)
    deltas = {}
    for name, quotes in [('working', working), ('public', public)]:
        deltas[name+'_added'] = sorted(set(quotes) - set(ref[name]))
        deltas[name+'_removed'] = sorted(set(ref[name]) - set(quotes))
    if not changes:
        assert not any(deltas.values())
    lines = read(HERE/'december_panel'/'trial'/(key+'.json'))['chart_lines']
    chart_changes = []
    for line in lines:
        if line['timeframe'] != '1D':
            continue
        lo, hi = line['pixel_band']
        for field, values in [('working', working), ('public', public)]:
            before, after = any(lo<=q<=hi for q in ref[field]), any(lo<=q<=hi for q in values)
            if before != after:
                chart_changes.append(dict(scenario=line['scenario'], band=[lo,hi], split=line['case_split'],
                                          field=field, before=before, after=after))
    origins = {c['price'] for c in changes}
    roles = [dict(price=r['price'], origin=r['bsu_time'], turn=r['confirmed_inflection'],
                  reasons=r['reasons'], decision=r['decision'])
             for r in audit if r['price'] in origins]
    outcome = dict(configuration=config, changes=deltas, blocked_roles=changes, roles=roles,
                   working=working, public=public, chart_changes=chart_changes, raw_sha256=ref['raw_sha256'])
    publish_record(out, outcome)
    return outcome


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--screen', action='store_true')
    parser.add_argument('keys', nargs='*')
    args = parser.parse_args()
    if args.screen:
        screen()
    for key in args.keys:
        r = check(key)
        print(key, len(r['blocked_roles']), r['changes'], flush=True)
