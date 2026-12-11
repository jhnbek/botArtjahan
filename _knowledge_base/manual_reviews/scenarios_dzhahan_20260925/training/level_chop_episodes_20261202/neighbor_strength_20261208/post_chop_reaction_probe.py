"""Measure whether a new ordinary contact after a fully clear closed day supplies its own reaction basis."""
from argparse import ArgumentParser
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from candidate_validation import HERE, digest, market_input, read
from combined_daily_validation import algorithm
from dated_turn_transfer import engine
from december_selection import publish_record
from final_peer_replay import raw_identity
from snapshot_runtime_check import cached_geometry


@contextmanager
def observe_separate_contact(ranking, changes):
    native = ranking.stopping_contexts
    def measured(series, price, events, params, runs=(), **origin):
        original = native(series,price,events,params,runs,**origin)
        pending = []
        for identity, context in original.items():
            i, side = identity
            history = context.get('formation_chop', [])
            if not history or context['basis'] or i == 0:
                continue
            if any(run['indices'][-1] >= i for run in history):
                continue
            preceding = series[i-1]
            clean_side = preceding.low > price if side == 'L' else preceding.high < price
            if clean_side:
                pending.append(identity)
        if not pending:
            return original
        # The second evaluation keeps the established incoming/tail, prior wick, and continuation tests.
        detached = native(series,price,events,params,(),**origin)
        for identity in pending:
            i, side = identity
            basis = detached[identity]['basis']
            if basis not in ('rejection_tail','incoming_stop'):
                continue
            prior = original[identity]
            resolved = ranking.chop_end_index(dict(price=price,events=[e for e in events if e.get('known_index',e['index']) < i],
                chopping_runs=prior['formation_chop']),max(0,i-params.working_formation_chop_bars),series[:i])
            if resolved is None:
                continue
            assert resolved < i and (series[resolved].low > price or series[resolved].high < price)
            restored = dict(prior,basis=basis,known_index=detached[identity]['known_index'])
            if restored['known_index'] > i:
                continue
            original[identity] = restored
            changes.add((price,series[i].open_time,side,basis,series[resolved].open_time))
        return original
    with patch.object(ranking,'stopping_contexts',measured):
        yield


def replay(key):
    folder = HERE / 'post_chop_new_contact'
    folder.mkdir(exist_ok=True)
    file = folder / (key+'.json')
    fn, version, _ = algorithm('confirmed_returns')
    baseline_file = HERE/'confirmed_returns_panel'/(key+'.json')
    if not baseline_file.is_file():
        baseline_file = HERE/'BTC_pair_origins'/(key+'.json')
    baseline = read(baseline_file)
    raw, at, _, refs = market_input(key)
    bars = raw[-365:]
    assert baseline['configuration']['algorithm']==version and baseline['configuration']['sources']==refs
    assert baseline['configuration'].get('at',baseline['configuration'].get('clock'))==at
    cfg=dict(key=key,clock=at,days=len(bars),version=version,sources=refs,study=digest(Path(__file__)),baseline=digest(baseline_file))
    if file.exists() and read(file)['configuration']==cfg:
        return read(file)
    ranking = engine(fn,'level_selection')
    changes = set()
    with cached_geometry(fn),observe_separate_contact(ranking,changes):
        snapshot = fn(bars,at)
    audit = snapshot['selection_audit']
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count']==len(bars) and snapshot['as_of_ms']==at
    assert raw_identity(audit)==baseline['raw_sha256']
    working = sorted(r['price'] for r in audit if r['decision']=='kept')
    shown = sorted(r['price'] for r in snapshot['levels'])
    assert set(shown)<=set(working)
    deltas={}
    for field,new in [('working',working),('public',shown)]:
        old=set(baseline[field]);deltas[field+'_added']=sorted(set(new)-old);deltas[field+'_removed']=sorted(old-set(new))
    quotes={q for q,_,_,_,_ in changes}
    origins=[dict(price=r['price'],origin=r['bsu_time'],decision=r['decision'],reasons=r['reasons'],
                  peer=r.get('representative_price') or r.get('stronger_price')) for r in audit if r['price'] in quotes]
    def day(t):
        return datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
    facts=[dict(price=q,origin=day(when),side=side,basis=basis,first_whole_prior_D1=day(end))
           for q,when,side,basis,end in sorted(changes)]
    chart=[]
    for line in read(HERE/'december_panel'/'trial'/(key+'.json'))['chart_lines']:
        if line['timeframe']!='1D':
            continue
        lo,hi=line['pixel_band']
        for field,new in [('working',working),('public',shown)]:
            before=[q for q in baseline[field] if lo<=q<=hi]
            after=[q for q in new if lo<=q<=hi]
            if before!=after:
                chart.append(dict(scenario=line['scenario'],field=field,band=[lo,hi],before=before,after=after))
    result=dict(configuration=cfg,daily_context_changes=facts,affected_origins=origins,changes=deltas,
                chart_changes=chart,raw_sha256=raw_identity(audit),working=working,public=shown)
    publish_record(file,result)
    print(key,len(facts),deltas,chart,flush=True)
    return result


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('keys',nargs='+')
    for key in parser.parse_args().keys:
        replay(key)
