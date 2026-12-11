"""Additional research evidence for an origin supported by ordinary history.

The author identified a large stopping bar plus historical confirmations. The
relative arriving-body maximum below is an engineering interpretation, not an
author threshold or a ban on other origins (including the other end of a PN).
The condition is evaluated at the current closed cutoff. Its maximum can change
with later observations; it must never be backdated to an old supporting bar.
"""
from math import isfinite


def historical_arrival_foundation(bars, level, profile, contexts, episodes):
    forbidden = {i for e in profile['events'] if e.get('entry_context_only') or e.get('role') == 'chop'
                 for i in e.get('indices', [e['index']])}
    stops = {}
    for event in profile['events']:
        i, kind = event['index'], event['kind']
        if not event.get('confirms_level') or i in forbidden or kind not in ('H', 'L'):
            continue
        context = contexts.get((i, kind), {})
        atr = event.get('atr', 0)
        if not context.get('basis') or not isfinite(atr) or atr <= 0:
            continue
        known = max(i, event.get('known_index', i), context.get('known_index', i))
        if not 0 <= i <= known < len(bars):
            continue
        direction = 1 if kind == 'H' else -1
        body = max(0., direction * (bars[i].close - bars[i].open)) / atr
        stops[i, kind] = dict(index=i, kind=kind, price=event['price'], known_index=known,
                             basis=context['basis'], arriving_body_atr=body)
    own = stops.get((level.bsu_index, profile['kind']))
    if own is None or float(own['price']) != float(level.price) or own['arriving_body_atr'] <= 0:
        return None
    others = [v for k, v in stops.items() if k[0] != level.bsu_index]
    if not others or own['arriving_body_atr'] < max(v['arriving_body_atr'] for v in others):
        return None
    witnesses = []
    for episode in episodes:
        reaction = episode['best']
        key = reaction['index'], reaction['kind']
        if (key in stops and key[0] != level.bsu_index
                and key[0] <= reaction['known_index'] < len(bars)):
            witnesses.append(dict(index=key[0], kind=key[1], known_index=reaction['known_index']))
    if not witnesses:
        return None
    return dict(basis='historically_supported_arriving_body_origin',
                index=level.bsu_index, kind=profile['kind'],
                arriving_body_atr=own['arriving_body_atr'],
                historical_stops=sorted(others, key=lambda v: (v['index'], v['kind'])),
                independent_ordinary_reaction_witnesses=witnesses,
                known_index=len(bars)-1,
                availability='current_closed_cutoff_only_rebuild_for_any_earlier_decision',
                engineering_interpretation=True, own_reaction_fabricated=False)
