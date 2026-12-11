"""Identify when the native turn-over-mirror rule cannot form its required three-contact price group."""
from functools import lru_cache
from inspect import getsourcefile, signature
from pathlib import Path
from datetime import date

from recent_turns import HERE, TRAINING, DAY, Bar, read, digest, save
from candidate.engine import independent_strength, confirmed_turn_neighbor
from candidate.engine.level_evidence_strength import separated_stopping_group
from candidate.engine.level_discovery import author_atr_series
from candidate.engine.level_selection import interaction_chopping, stopping_contexts
from exact_turn_windows import OWN, PARAMS, geometry

PRECISION = signature(separated_stopping_group).parameters['precision_atr'].default


@lru_cache(maxsize=32)
def source_bars(path, checksum):
    path = TRAINING.parent/path
    assert digest(path) == checksum
    return tuple(Bar(row['open_time_ms'], row['open'], row['high'], row['low'], row['close'], 0.0)
                 for row in read(path)['bars'])


def group_possible(bars, atrs, index, price, kind):
    """A native ordinary group needs an earlier and a later wick in one price interval.

    A later wick must in fact occur after confirmation. Allowing every later wick,
    including the whole interval after the origin, makes this a necessary test only.
    """
    high = kind == 'H'
    assert (bars[index].high if high else bars[index].low) == price
    if not atrs[index]:
        return False
    sides = ([], [])
    for j, (bar, atr) in enumerate(zip(bars, atrs)):
        if j == index or not atr:
            continue
        wick = bar.high if high else bar.low
        tolerance = PRECISION * min(atr, atrs[index])
        if abs(wick - price) > tolerance:
            continue
        if (high and max(bar.open, bar.close) > price) or (not high and min(bar.open, bar.close) < price):
            continue
        sides[j > index].append((wick, tolerance))
    def fits(left_side, right_side):
        return any(max(price, left, right) - min(price, left, right) <= min(tol1, tol2)
                   for left, tol1 in left_side for right, tol2 in right_side)

    if not fits(*sides):
        return False
    events = geometry.level_events(bars, price, OWN, atrs)
    runs = interaction_chopping(bars, price, events, atrs, PARAMS)['runs']
    forbidden = {j for run in runs for j in run['indices']}
    forbidden.update(j for e in events if e.get('entry_context_only') or e['role']=='chop'
                     for j in e.get('indices', [e['index']]))
    contexts = stopping_contexts(bars, price, events, PARAMS, runs, origin_index=index)
    # Fresh-retest recovery can restore a basis only on a formation-chop context,
    # which the turn comparison separately rejects. Only the origin itself can
    # additionally receive a basis from its confirmed inflection after recovery.
    contacts = {}
    for event in events:
        j = event['index']
        ctx = contexts.get((j, kind))
        if (event['kind'] == kind and event['confirms_level'] and j not in forbidden
                and ctx and not ctx.get('formation_chop') and not ctx.get('continuation_context')
                and (ctx.get('basis') or j == index)):
            contacts[j] = event
    if index not in contacts:
        return False
    possible = ([], [])
    for j, event in contacts.items():
        if j != index:
            possible[j > index].append((event['price'], PRECISION * min(atrs[index], event['atr'])))
    return fits(*possible)



def subjects_possible(source, job):
    history = source_bars(source['source'], source['source_sha256'])
    bars = [b for b in history if job['at']-365*DAY <= b.open_time < job['at']]
    assert bars[-1].open_time+DAY == job['at']
    indices = {b.open_time: i for i,b in enumerate(bars)}
    epoch = date(1970,1,1)
    atrs = author_atr_series(bars)
    return [s for s in job['subjects']
            if group_possible(bars, atrs, indices[(date.fromisoformat(s['origin'])-epoch).days*DAY], s['price'], s['kind'])]


def check_plans():
    from recent_turns import STUDY
    positive = read(STUDY/'transfer_witnesses/BTCUSDT_2025-10-27.json')
    reference = positive['job']
    targets = [p['challenger'] for p in positive['directed_native_checks'] if p['outcome']]
    assert targets and all(s['price'] == 107432.6 for s in targets)
    checked = dict(at=reference['at'], subjects=[dict(origin=s['origin'],price=s['price'],kind='L') for s in targets])
    assert subjects_possible(reference,checked) == checked['subjects']
    report = {}
    for section in ('early_turns','earlier_universe','history_join'):
        files = sorted((HERE/section).glob('*_plan.json'))
        group = {}
        for file in files:
            plan = read(file)
            rejected, eligible = [], []
            for job in plan['jobs']:
                passed = subjects_possible(plan['source'], job)
                (eligible if passed else rejected).append(job['key'])
            if rejected or eligible:
                group[plan['market']] = dict(plan_sha256=digest(file), impossible_by_same_group=rejected, not_decided_by_geometry=eligible)
        report[section]=group
    dependencies = (separated_stopping_group, geometry.level_events, stopping_contexts,
                    independent_strength.IndependentStrengthComparator.calculate,
                    confirmed_turn_neighbor.prefer_confirmed_turn_group)
    save(HERE/'turn_group_geometry.json', dict(precision_from_existing_selector=PRECISION,
         control=dict(key=reference.get('key','BTCUSDT_2025-10-27'), at=reference['at'], actual_positive=checked['subjects']),
         code_sha256=digest(Path(__file__)), implementation_sha256={Path(getsourcefile(f)).name:digest(Path(getsourcefile(f))) for f in dependencies},
         markets=report,
         scope='Necessary condition of the already existing separated stopping group used solely for comparison of a turn against a mirror neighbor. Never a new minimum distance or trading rule.'))
    for section, group in report.items():
        print(section, {k: sum(len(m[k]) for m in group.values()) for k in ('impossible_by_same_group','not_decided_by_geometry')},flush=True)


if __name__=='__main__':
    check_plans()
