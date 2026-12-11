"""Closed close-wick returns can reinforce an already established own level.

This bounded route reuses the existing contact distance bands. It does not
classify all protorgovka, create an origin, turn chop into ordinary/LP contacts,
award numeric points or end an entry wait. Absence is not negative evidence.
"""
from itertools import combinations
from . import level_structure as g

DAY_MS = 86_400_000


def _prior_group(bars, price, seed, kind, params, atrs):
    """Prove the existing ordinary-group route on a strictly earlier prefix.

    This is a consumer guard, not a claim that all levels require this basis.
    Recomputing the prefix prevents future contacts/role changes qualifying it.
    """
    if seed >= len(bars):
        return None
    profile = g.level_profile(bars, price, seed, kind, params, atrs)
    if not profile['strong']:
        return None
    contacts = [e for e in profile['events'] if e['role'] in ('touch', 'near_touch')
                and e['confirms_level'] and e['known_index'] < len(bars)]
    pairs = [(max(a['known_index'], b['known_index']), [a['index'], b['index']], 'limit')
             for a, b in combinations(contacts, 2)
             if a['kind'] == b['kind'] and a['index'] != b['index']]
    mirror = profile.get('mirror_pair')
    if mirror:
        members = [e for e in contacts if e['index'] in mirror]
        if len(members) == 2:
            pairs.append((max(e['known_index'] for e in members), mirror, 'mirror'))
    reactions = [(max(e['known_index'], e['reaction_confirmed_index']), e)
                 for e in contacts if type(e.get('reaction_confirmed_index')) is int
                 and e['reaction_confirmed_index'] < len(bars)]
    if not pairs or not reactions:
        return None
    pair_known, indices, route = min(pairs)
    reaction_known, reaction = min(reactions, key=lambda row: (row[0], row[1]['index']))
    known = max(seed, pair_known, reaction_known)
    return dict(route='previously_proved_ordinary_' + route + '_group',
                indices=indices, origin_index=seed, reaction_index=reaction['index'],
                reaction_confirmation_index=reaction['reaction_confirmed_index'],
                known_index=known, known_at_ms=bars[known].open_time + DAY_MS,
                prefix_closed_at_ms=bars[-1].open_time + DAY_MS,
                native_admission_clock=False,
                scope='route_guard_not_universal_level_formation_requirement')


def chop_reinforcement_evidence(bars, profile, params, atrs):
    """Consume own geometry only, preserving the producer's role/known clock."""
    if params.automatic_origin_events or params.automatic_origin_exclusions:
        raise ValueError('Own geometry required; foreign context is not reinforcement')
    price, seed = profile['price'], profile['bsu_index']
    facts, seen = [], set()
    # One earliest causal basis is enough for subsequent closed returns. It is
    # never invalidated retroactively by later chop or a later contact's role.
    basis = None
    for event in sorted(profile['events'], key=lambda e: (e['index'], e['kind'])):
        i, known, kind = event['index'], event['known_index'], event['kind']
        if (event['role'] != 'chop' or kind not in ('H', 'L')
                or type(i) is not int or type(known) is not int
                or not seed < i <= known < len(bars) or (i, kind) in seen):
            continue
        bar, atr = bars[i], atrs[i]
        sign = 1 if kind == 'H' else -1
        wick = bar.high if kind == 'H' else bar.low
        gap = abs(wick - price)
        if (atr <= 0 or sign * (bar.open - price) >= 0
                or sign * (bar.close - price) >= 0
                or gap > params.touch_atr * atr
                or gap > abs(price) * params.touch_price_fraction
                or not g.wick_is_piercing(bars, i, price, kind, atr, params, atrs)):
            continue
        if basis is None:
            basis = _prior_group(bars[:i], price, seed, profile['kind'], params, atrs[:i])
        if basis is None:
            continue
        seen.add((i, kind))
        facts.append(dict(index=i, indices=[i], time=g.time_of(bar), kind=kind,
            price=price, wick_price=wick, gap_atr=gap / atr, gap_fraction=gap / abs(price),
            role='chop', evidence_role='close_wick_return_during_own_chop',
            known_index=known, known_at_ms=bars[known].open_time + DAY_MS,
            source_basis=basis, reinforces_existing_level=True,
            ordinary_contact=False, LP_pattern=False, reaction_credit=False,
            entry_authorized=False, ends_chop=False))
    return dict(schema='own_close_wick_chop_reinforcement_v1', facts=facts,
        has_closed_close_wick_reinforcement=bool(facts),
        scope='existing_ordinary_group_and_existing_near_distance_bands',
        source_geometry_roles_unchanged=True, new_level_formation_authorized=False,
        entry_authorized=False, numeric_ranking_weight=None,
        absence_means='route_not_proved_not_author_rejection',
        limitation='Broad body-crossing consolidation and other formation routes are not classified here.')
