"""Observed trading through a previously established level, assembled by visit."""
from chop_context import qualifying_two_bar_return, spans_level

from . import level_structure
from .chop_reinforcement import DAY_MS, _prior_group


def _prior_pn(proofs, origin, price, side, bars):
    # Caller supplies the comparator's producer-validated own PN certificates.
    eligible = [p for p in proofs if p['index'] == origin and p['price'] == price
                and p['kind'] == side and p.get('lineage_status') == 'retained_within_PN_subset'
                and p.get('evidence', {}).get('basis') == 'causal_PN_edge_plus_non_LP_ordinary_confirmation'
                and p.get('PN', {}).get('confirmed') is True
                and p.get('known_at_ms') == bars[p['known_index']].open_time + DAY_MS]
    if not eligible:
        return None
    proof = min(eligible, key=lambda p:p['known_index'])
    return dict(route='previously_proved_own_PN_level', origin_index=origin,
                known_index=proof['known_index'], known_at_ms=proof['known_at_ms'])


def established_level_episodes(bars, profile, params, atrs, pn_proofs, wick_evidence):
    """Describe own chop on closed bars. Members are geometry, not separate votes."""
    if params.automatic_origin_events or params.automatic_origin_exclusions:
        raise ValueError('Only the independent profile of the level is eligible')
    price, seed, side = profile['price'], profile['bsu_index'], profile['kind']
    own_chop = {}
    pattern_known = {}
    for e in profile['events']:
        if e['role'] == 'false_breakout_two_bar' and e.get('entry_context_only'):
            for member in e['indices']:
                pattern_known[member] = min(e['known_index'], pattern_known.get(member, e['known_index']))
        elif e['role'] == 'chop' and not e.get('entry_context_only') and not e.get('confirms_level'):
            own_chop.setdefault(e['index'], []).append(e)
    near_wicks = {f['index'] for f in wick_evidence['facts']}
    pn = _prior_pn(pn_proofs, seed, price, side, bars)
    ordinary = None
    episodes = []
    active = None
    for i in range(seed + 1, len(bars)):
        bar = bars[i]
        if bar.low > price or bar.high < price:
            if active is not None:
                active.update(end_index=i, ended_at_ms=bar.open_time + DAY_MS)
                active = None
            continue
        if i not in own_chop or not spans_level(bar, price):
            continue
        crossing_side = 'H' if bar.open < price else 'L' if bar.open > price else None
        candidates = [e for e in own_chop[i] if e['kind'] == crossing_side and i <= e['known_index'] < len(bars)]
        if not candidates or bar.close == price:
            continue
        known = min(e['known_index'] for e in candidates)
        if i in pattern_known and pattern_known[i] <= known:
            continue
        # If today's geometry could belong to an earlier classification, use
        # the producer on this close. Geometry alone cannot create a missing LP.
        if any(qualifying_two_bar_return(bars, i-1, price, upper, end=i+1) for upper in (True, False)):
            closed_roles = level_structure.level_events(bars[:i+1], price, params, atrs[:i+1])
            if any(e['role']=='false_breakout_two_bar' and e['indices']==[i-1,i]
                   and e.get('entry_context_only') for e in closed_roles):
                continue
        if pn is not None and pn['known_index'] < i:
            basis = pn
        else:
            if ordinary is None:
                ordinary = _prior_group(bars[:i], price, seed, side, params, atrs[:i])
            basis = ordinary
        if basis is None or basis['known_at_ms'] > bar.open_time:
            continue
        if active is None:
            active = dict(first_member_index=i, known_index=known, known_at_ms=bars[known].open_time+DAY_MS,
                          end_index=None, ended_at_ms=None, first_basis=basis, members=[])
            episodes.append(active)
        crosses_body = (bar.open-price)*(bar.close-price) < 0
        wick = bar.high if crossing_side == 'H' else bar.low
        gap = abs(wick-price)
        in_band = gap <= params.touch_atr*atrs[i] and gap <= price*params.touch_price_fraction
        kind = 'body_cross' if crosses_body else ('near_wick' if in_band else 'wider_wick')
        active['members'].append(dict(index=i, known_index=known, known_at_ms=bars[known].open_time+DAY_MS,
                                      geometry=kind, in_previous_wick_ledger=i in near_wicks))
    return episodes
