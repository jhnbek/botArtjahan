"""Experimental selection on a saved closed BTC D1 frame, after native selection.

Inputs are the observed catalog, bars and final automatic audit. Author labels
are read only by the separate evaluation. Output is a research comparison.
"""
from collections import Counter
from datetime import datetime
from math import isclose
from candidate.engine.independent_strength import IndependentStrengthComparator
from candidate.engine.level_discovery import Level
from candidate.engine.level_selection import unresolved_chopping
from candidate.engine.level_structure import atr_series
from candidate.author_scale import last_closed_daily_atr


DAY = 86_400_000
SUPPORTED = 'independent_ordinary_held_limit_under_foreign_PN_chop_v1'


def within_atr(left, right, atr):
    gap = abs(left - right)
    return 0 < gap < atr and not isclose(gap, atr, rel_tol=1e-12, abs_tol=0.0)


def contact_days(profile, count):
    return {event['index'] for event in profile['events']
            if event.get('confirms_level') and event['known_index'] < count}


def inside_fraction(a, b, threshold):
    gap = abs(a-b) / min(a, b)
    return gap < threshold and not isclose(gap, threshold, rel_tol=1e-12, abs_tol=1e-15)


def compare_catalog(bars, snapshot, audit, params):
    count = snapshot['closed_D1_count']
    catalog = snapshot['formation_catalog']
    if count != len(bars) or not bars:
        raise ValueError('Supply the exact closed daily frame')
    asof = snapshot['as_of_ms']
    cutoff = bars[-1].open_time + DAY
    if (not cutoff <= asof < cutoff + DAY or catalog['observed_closed_cutoff_ms'] != cutoff
            or any(b.open_time - a.open_time != DAY for a, b in zip(bars, bars[1:]))):
        raise ValueError('Mismatched closed history')
    offset = catalog['local_window_offset']
    if catalog['index_coordinates'] != 'original_supplied_bar_sequence' or not 0 <= offset < count:
        raise ValueError('Expected saved catalog with full-history endpoints')
    window = bars[offset:]
    atrs = atr_series(window, params.atr_period)
    atr = last_closed_daily_atr(window)
    kept = [row for row in audit if row['decision'] == 'kept']
    native = {row['price']: row for row in kept}
    if len(native) != len(kept) or not atr or atr <= 0:
        raise ValueError('Missing ATR or ambiguous working identities')
    for row in kept:
        origin = row['bsu_index']
        if not 0 <= origin < count or bars[origin].open_time != round(datetime.fromisoformat(row['bsu_time']).timestamp()*1000):
            raise ValueError('Mismatched working origin')
        bound = row.get('neighbor_ATR_postfilter')
        if bound and not isclose(atr, bound['author_ATR'], rel_tol=1e-12):
            raise ValueError('Selection audit comes from a different ATR frame')
    comparator = IndependentStrengthComparator()
    groups, proposed = [], []
    for record in catalog['proved_formation_records']:
        cert = record['certificate']
        if cert['schema'] != SUPPORTED:
            continue
        price = record['price']
        endpoint = cert['technical_price_endpoint']
        idx = endpoint['index']
        known = cert['known_index']
        if (endpoint['kind'] not in {'H','L'} or not offset <= idx <= known < count
                or cert['known_at_ms'] != bars[known].open_time + DAY
                or datetime.fromisoformat(endpoint['time']).timestamp()*1000 != bars[idx].open_time
                or price != cert['price'] or price != endpoint['price']
                or price != getattr(bars[idx], {'L': 'low', 'H': 'high'}[endpoint['kind']])):
            raise ValueError('Catalog proof and bars disagree')
        row = dict(price=price, known_at_ms=cert['known_at_ms'], comparisons=[])
        groups.append(row)
        if price in params.excluded_level_prices:
            row['result'] = 'explicitly_excluded'
            continue
        if price in native:
            row['result'] = 'already_working'
            continue
        level = Level(price, idx-offset, endpoint['time'], 'support' if endpoint['kind']=='L' else 'resistance')
        own = comparator.calculate(window, level, params, as_of_ms=asof, atrs=atrs)
        profile = own['profile']
        mirror = profile.get('mirror_pair') or []
        contacts = [e for e in profile['events'] if e.get('confirms_level')]
        old_roles = {e['index']: e['kind'] for e in contacts if e['known_index'] < idx-offset}
        earlier_mirror = len(mirror) == 2 and {old_roles.get(i) for i in mirror} == {'H', 'L'}
        held = own['independent_held_limit_basis'] or {}
        proved_indices = cert['formation_group']['indices']
        ready = (held.get('indices') == [i-offset for i in proved_indices] and
                 profile['strong'] and own['origin_strength_evidence']['valid'] and
                 not unresolved_chopping(profile, len(window)-params.chop_window, window))
        dates = contact_days(profile, len(window))
        row.update(earlier_mirror=earlier_mirror, earlier_contacts=sorted(i+offset for i in old_roles),
                   held_group_ready=bool(ready), own_contact_count=len(dates), own_score=own['score'])
        for other, existing in native.items():
            if not within_atr(price, other, atr):
                continue
            strength = existing.get('independent_strength') or {}
            other_profile = strength.get('profile')
            other_days = len(contact_days(other_profile, count)) if other_profile is not None else None
            ordinary = set(existing.get('type_confluence', {}).get('types', []))
            eligible_rival = (ordinary and ordinary <= {'limit_level','mirror_level'} and
                              not existing.get('confirmed_inflection') and
                              not existing.get('independent_held_limit_basis') and
                              not strength.get('independent_held_limit_basis'))
            preferred = bool(ready and earlier_mirror and eligible_rival and
                             other_days is not None and len(dates) > other_days)
            row['comparisons'].append(dict(other=other, gap_ATR=abs(price-other)/atr,
                    other_confirmed_turn=bool(existing.get('confirmed_inflection')),
                    other_types=sorted(ordinary), other_contact_count=other_days,
                    prefer_group_in_pair=preferred))
        wins = [r['other'] for r in row['comparisons'] if r['prefer_group_in_pair']]
        if len(wins) == 1 and len(row['comparisons']) == 1:
            rival = wins[0]
            overlap = any(inside_fraction(price, v, params.min_level_distance_fraction)
                          for v in native if v != rival)
            if not overlap:
                proposed.append((price, rival, row))
                row['result'] = 'single_replacement_proposed'
                continue
        row['result'] = 'other_neighbor_unresolved' if wins else 'no_replacement'
    claims = Counter(rival for _, rival, _ in proposed)
    working = list(native)
    for price, rival, row in proposed:
        if (claims[rival] > 1 or any(p != price and (within_atr(price, p, atr) or
                inside_fraction(price,p,params.min_level_distance_fraction)) for p, _, _ in proposed)):
            row['result'] = 'competing_proposals'
            continue
        working[working.index(rival)] = price
        row['result'] = 'replaced_in_experiment'
    return dict(as_of_ms=asof, atr=atr, closed_bars=count, native_working=list(native),
                experimental_working=working, groups=groups)
