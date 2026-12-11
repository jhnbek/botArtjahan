"""Proposed narrow recovery of an ordinary retest after historical chop.

The original foundation is proved with the unmodified stopping contexts. No
recovered retest may create its own prerequisite. Historical chop, contact/LP
roles, ordinary departure calculation and its thresholds remain unchanged.
"""
from copy import deepcopy
from math import isclose


def prior_original_foundations(bars, level, profile, contexts, p, chop_runs=()):
    """Original non-mirror witnesses from ordinary inputs, not a final score."""
    from .level_evidence_strength import dense_stopping_group, separated_stopping_group
    from .level_selection import ordinary_departures
    contacts = [e for e in profile['events'] if e.get('confirms_level')]
    forbidden = {j for e in profile['events'] if e.get('entry_context_only')
                 for j in e.get('indices', [e['index']])}
    own = [e for e in contacts if e['index'] == level.bsu_index
           and e['index'] not in forbidden and e.get('price') is not None
           and isclose(e['price'], level.price, rel_tol=1e-12, abs_tol=1e-9)]
    if not own:
        return []
    dense = dense_stopping_group(contacts, contexts, level.price,
        chop_runs=chop_runs, bars=bars, events=profile['events'])
    separated = separated_stopping_group(contacts, contexts, level.price,
        chop_runs=chop_runs, bars=bars, events=profile['events'])
    clean = profile.get('clean_limit_group')
    if clean and any(min(clean['indices']) < r['indices'][-1]
                     and r['indices'][0] < max(clean['indices']) for r in chop_runs):
        clean = None
    proofs = []
    for name, obj in (('separated_stopping_group', separated), ('dense_group', dense), ('clean_limit_group', clean),
                      ('reinforced_round_origin', profile.get('reinforced_round_origin'))):
        if obj and level.bsu_index in obj.get('indices', []):
            known = obj.get('known_index')
            if type(known) is int and level.bsu_index <= known < len(bars):
                proofs.append({'kind':name, 'known_index':known, 'indices':obj['indices']})
    own_events = own + [e for e in profile['events'] if e.get('entry_context_only')]
    for episode in ordinary_departures(bars, level.price, own_events, p, contexts=contexts,
                                      role_events=profile['events'],subject_origin_index=level.bsu_index,
                                      subject_origin_kind=profile['kind']):
        best = episode['best']
        if best['index'] == level.bsu_index and best['known_index'] < len(bars):
            proofs.append({'kind':'own_ordinary_departure', 'known_index':best['known_index'],
                           'indices':[level.bsu_index]})
    inflection = level.inflection_check
    known = inflection.get('confirmation_index')
    if (inflection.get('status') == 'confirmed' and type(known) is int
            and level.bsu_index <= known < len(bars)):
        proofs.append({'kind':'own_confirmed_inflection', 'known_index':known,
                       'indices':[level.bsu_index]})
    return proofs


def recover_fresh_retests(bars, level, profile, contexts, p, chop_runs=()):
    """Return new contexts and diagnostics; never mutate source inputs."""
    proofs = prior_original_foundations(bars, level, profile, contexts, p, chop_runs)
    if not proofs:
        return contexts, []
    price = level.price
    events = profile['events']
    forbidden = {j for e in events if e.get('entry_context_only')
                 for j in e.get('indices', [e['index']])}
    result = deepcopy(contexts)
    changed = []
    for (i, kind), context in result.items():
        if context.get('basis') is not None or not context.get('formation_chop'):
            continue
        if context['tail_atr'] < p.working_rejection_tail_atr or i in forbidden:
            continue
        prior = [proof for proof in proofs if proof['known_index'] < i]
        if not prior:
            continue
        event = next((e for e in events if e['index'] == i and e['kind'] == kind
                      and e.get('confirms_level') and not e.get('entry_context_only')), None)
        known = event.get('known_index', i) if event else None
        if event is None or type(known) is not int or not i <= known < len(bars):
            continue
        last = max(r['indices'][-1] for r in context['formation_chop'])
        direction = 1 if kind == 'L' else -1
        separated = [j for j in range(last+1, i)
                     if direction*((bars[j].low if kind == 'L' else bars[j].high)-price) > 0]
        if not separated:
            continue
        first = separated[0]
        if any(j in forbidden or direction*(bars[j].open-price) < 0
               or direction*(bars[j].close-price) < 0 for j in range(first, i+1)):
            continue
        context['basis'] = 'rejection_tail'
        context['fresh_retest_after_chop'] = {
            'prior_own_foundations':prior, 'last_chop_index':last,
            'full_separation_indices':separated, 'held_since_index':first,
            'historical_chop_retained':True, 'new_contact_admitted':False,
            'strength_requires_existing_ordinary_departure':True}
        changed.append({'price':price, 'origin_index':level.bsu_index,
                        'contact_index':i, 'kind':kind, 'context':deepcopy(context)})
    return result, changed
