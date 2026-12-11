"""Consumer-only research route for an independently proved own limit.

A crossing classified as chop at an old line remains chop at that line. Its
actual wick may have a separate PN origin, ordinary departure and later held
same-side contact. This conjunctive subset uses existing parameters; it is not
a new author threshold, a global chop exemption, or a PN graph admission rule.
"""
from dataclasses import replace

from .level_structure import (confirming_contact, exact_price,
                              level_profile, ordinary_held_departure,
                              paranormal_bar, time_of)

DAY = 86_400_000


def constraint_key(contact):
    return (contact['timestamp'], contact['kind'], contact['price'])


def source_key(event):
    # Stable across the discovery window's local-to-global index rebasing.
    return (event['time'], event['kind'], event['role'], event['origin_time'],
            event['origin_price'], event.get('known_at_ms', event.get('known_time')))


def closed_params(params, count):
    """Retain manual and orphan constraints, filter only documented future facts."""
    ready = tuple(e for e in params.automatic_origin_events if e['known_index'] < count)
    documented = {constraint_key(c) for e in params.automatic_origin_events
                  for c in e['suppressed_contacts']}
    known = {constraint_key(c) for e in ready for c in e['suppressed_contacts']}
    return replace(params, automatic_origin_events=ready,
        automatic_origin_exclusions=tuple(c for c in params.automatic_origin_exclusions
                                         if tuple(c) not in documented or tuple(c) in known),
        independent_confirmed_PN_origins=tuple(a for a in params.independent_confirmed_PN_origins
                                             if a['known_index'] < count))


def foreign_crossing_sources(bars, index, price, kind, params, atrs):
    """All matching constraints need singleton, non-returning foreign chop proof.

    None means veto; an empty list means an ordinary unblocked contact. An
    explicit review, orphan constraint or even one LP source keeps its veto.
    """
    bar, atr = bars[index], atrs[index]
    if not atr:
        return None
    matches = lambda c: (bar.open_time == c[0] and kind == c[1]
                          and abs(price-c[2]) <= params.merge_atr*atr)
    if any(matches(c) for c in params.excluded_contacts):
        return None
    constraints = [tuple(c) for c in params.automatic_origin_exclusions if matches(c)]
    sources = []
    sign = 1 if kind == 'H' else -1
    for constraint in constraints:
        owners = [e for e in params.automatic_origin_events
                  if any(constraint_key(c) == constraint for c in e['suppressed_contacts'])]
        if not owners:
            return None
        for source in owners:
            if (source.get('role') != 'chop' or source.get('index') != index
                    or source.get('kind') != kind or source.get('indices') != [index]
                    or source.get('participating_indices', [index]) != [index]
                    or any(c['index'] != index or c['kind'] != kind
                           or c['timestamp'] != bar.open_time
                           for c in source['suppressed_contacts'])
                    or source.get('known_index') != index
                    or source.get('origin_known_index', index) >= index
                    or source.get('origin_known_at_ms', bar.open_time+1) > bar.open_time
                    or exact_price(source['origin_price'], price)
                    or sign*(bar.close-source['origin_price']) <= 0
                    or sign*(bar.open-price) > 0 or sign*(bar.close-price) > 0):
                return None
            if source not in sources:
                sources.append(source)
    return sources


def scoped_params(params, sources):
    """Drop associations only in this exact-price consumer; callers retain audit."""
    keys = {source_key(e) for e in sources}
    retained = tuple(e for e in params.automatic_origin_events if source_key(e) not in keys)
    removed_constraints = {constraint_key(c) for e in sources for c in e['suppressed_contacts']}
    retained_constraints = {constraint_key(c) for e in retained for c in e['suppressed_contacts']}
    return replace(params, automatic_origin_events=retained,
        automatic_origin_exclusions=tuple(c for c in params.automatic_origin_exclusions
            if tuple(c) not in removed_constraints or tuple(c) in retained_constraints))


def params_for_profile(params, profile, bars):
    proof = profile.get('independent_limit_foundation')
    if (not proof or not exact_price(profile['price'], proof['price'])
            or profile['bsu_index'] != proof['index']
            or proof['known_index'] >= len(bars)
            or proof['known_at_ms'] > bars[-1].open_time+DAY):
        return params
    keys = {tuple(k) for k in proof['scoped_source_keys']}
    sources = [e for e in params.automatic_origin_events if source_key(e) in keys]
    return scoped_params(params, sources)


def discover_independent_limits(bars, params, atrs, *, existing_prices, strong_move):
    """Append proved own profiles after baseline discovery, without graph growth."""
    candidates = sorted({(c['index'], c['kind'])
                         for e in params.automatic_origin_events if e['role'] == 'chop'
                         for c in e['suppressed_contacts']})
    recovered = []
    reserved = set(existing_prices)
    for index, kind in candidates:
        if index >= len(bars) or not atrs[index]:
            continue
        price = bars[index].high if kind == 'H' else bars[index].low
        if any(exact_price(price, prior) for prior in reserved):
            continue  # never replace an already admitted origin at this price
        if not paranormal_bar(bars, index, atrs[index]) or not strong_move(index, kind, atrs[index]):
            continue
        origin_sources = foreign_crossing_sources(bars, index, price, kind, params, atrs)
        if not origin_sources:
            continue
        origin_params = scoped_params(params, origin_sources)
        origin_contact = confirming_contact(bars, index, price, kind, origin_params, atrs)
        if origin_contact is None or origin_contact['contact_rule'] != 'close_wick':
            continue
        departure = ordinary_held_departure(bars, index, price, kind, origin_params, atrs)
        if departure is None:
            continue
        ready = departure['known_index']
        # Establish ordinary support before a retest can become evidence. Future
        # returns cannot repair a missing departure at its original known time.
        prefix = bars[:ready+1]
        prefix_params = scoped_params(closed_params(params, ready+1), origin_sources)
        if (confirming_contact(prefix, index, price, kind, prefix_params, atrs[:ready+1]) is None
                or ordinary_held_departure(prefix, index, price, kind, prefix_params, atrs[:ready+1]) is None):
            continue
        sign = 1 if kind == 'H' else -1
        retest = None
        for j in range(ready+1, len(bars)):
            if any(sign*(value-price) > 0
                   for b in bars[index+1:j+1] for value in (b.open, b.close)):
                break  # no independent held support across a broken own side
            sources = foreign_crossing_sources(bars, j, price, kind, params, atrs)
            if sources is None:
                continue
            chosen_sources = origin_sources + [e for e in sources if e not in origin_sources]
            local = scoped_params(closed_params(params, j+1), chosen_sources)
            contact = confirming_contact(bars[:j+1], j, price, kind, local, atrs[:j+1])
            if (contact is None or contact['contact_rule'] != 'close_wick'
                    or contact['known_index'] != j):
                continue
            # All earlier proof must still hold under the retest's known context.
            closed_origin = confirming_contact(bars[:j+1], index, price, kind, local, atrs[:j+1])
            closed_departure = ordinary_held_departure(bars[:j+1], index, price, kind, local, atrs[:j+1])
            if (closed_origin is None or closed_departure is None
                    or closed_departure['known_index'] >= j):
                continue
            retest = (j, contact, chosen_sources, closed_departure)
            break
        if retest is None:
            continue
        confirmation, contact, sources, departure = retest
        local = scoped_params(params, sources)
        profile = level_profile(bars, price, index, kind, local, atrs)
        if (not profile['strong'] or 'limit_level' not in profile['basis_tags']
                or not any(e['index'] == index and e['kind'] == kind and e['confirms_level']
                           and exact_price(e['price'], price) for e in profile['events'])):
            continue
        proof = {
            'schema': 'independent_own_limit_foreign_chop_scope_v1',
            'index': index, 'kind': kind, 'price': price,
            'origin_time': time_of(bars[index]),
            'known_index': confirmation, 'known_at_ms': bars[confirmation].open_time+DAY,
            'known_time': time_of(bars[confirmation]),
            'departure': {**departure, 'known_at_ms': bars[departure['known_index']].open_time+DAY},
            'confirmation_index': confirmation, 'confirmation': contact,
            'PN_origin': True, 'strong_move_into': True,
            'held_side_through_confirmation': True,
            'scoped_source_keys': [list(source_key(e)) for e in sources],
            'foreign_events_retained': sources,
            'scope': 'exact_own_limit_consumer_only_after_all_witnesses',
            'native_PN_graph_unchanged': True,
            'numerical_thresholds_changed': False,
            'proves_inflection': False,
        }
        profile['independent_limit_foundation'] = proof
        # Historical candles keep their indices. Their recovered contact role is
        # available only at the complete proof, never at the origin's own close.
        scoped_indices = {e['index'] for e in sources}
        for event in profile['events']:
            if event['index'] in scoped_indices and event['kind'] == kind and event['confirms_level']:
                event['own_geometry_known_index'] = event['known_index']
                event['known_index'] = max(event['known_index'], confirmation)
                event['known_time'] = time_of(bars[event['known_index']])
                event['consumer_scope'] = proof['scope']
        profile['qualified_index'] = max(profile['qualified_index'], confirmation)
        profile['qualified_time'] = time_of(bars[profile['qualified_index']])
        from .independent_limit_clock import prepare_recovered_limit_profile
        profile = prepare_recovered_limit_profile(profile, bars, params, atrs)
        recovered.append(profile)
        reserved.add(price)
    return recovered
