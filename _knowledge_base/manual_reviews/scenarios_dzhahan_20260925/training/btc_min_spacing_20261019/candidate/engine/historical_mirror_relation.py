"""Observation-only historical mirror associations for already proved origins.

This does not classify an old bar as an ordinary contact at a future quote.
It never discovers foundations, changes a price, supplies strength, or alters
entry/PN roles. All tolerances are caller-supplied existing research parameters.
The output is intentionally distinct from the engine's confirming_contact.
"""
from math import isclose


def same_price(a, b):
    return isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)


def historical_relation(bars, old_index, later_index, later_kind, *,
                        foundation, atrs, params, foreign_events,
                        prior_foundations, classify_piercing,
                        min_separation_bars, prehistory=()):
    """Return a typed observation or an explicit refusal, with no side effects.

    ``foundation`` is independently established by the unchanged upstream engine
    and validated ordinary departure. Its proof must not consume this relation.
    Inputs are a closed prefix. Historical-origin coverage must be stated by the
    caller; absence in a partial registry is not a proof that no old level existed.
    """
    geometry = None
    def no(reason, **details):
        return {'accepted_relation': False, 'reason': reason,
                'geometric_candidate': geometry is not None, **details}

    if later_kind not in ('H', 'L') or not 0 <= old_index < later_index < len(bars):
        return no('invalid_endpoint_order_or_kind')
    if later_index-old_index <= min_separation_bars:
        return no('historical_separation_not_met')
    old_kind = 'L' if later_kind == 'H' else 'H'
    old, later = bars[old_index], bars[later_index]
    old_price = old.low if old_kind == 'L' else old.high
    price = later.high if later_kind == 'H' else later.low
    known = foundation.get('known_index')
    available = foundation.get('available_in_supplied_snapshot_index')
    if (foundation.get('origin_index') != later_index
            or foundation.get('kind') != later_kind
            or not same_price(foundation.get('price', -1), price)
            or foundation.get('status') != 'confirmed'
            or foundation.get('independent_of_this_relation') is not True
            or foundation.get('ordinary_departure_validated') is not True
            or type(known) is not int or not later_index <= known < len(bars)
            or type(available) is not int or not known <= available < len(bars)):
        return no('later_own_foundation_not_independently_proved_in_prefix')
    if len(atrs) < len(bars) or not atrs[old_index] or not atrs[later_index]:
        return no('prior_closed_scale_unavailable')
    gap = abs(price-old_price)
    pair_limit = params.mirror_pair_precision_atr * min(atrs[old_index], atrs[later_index])
    if gap > pair_limit:
        return no('existing_mirror_precision_not_met', gap=gap, limit=pair_limit)
    low, high = sorted((old_price, price))
    # Bodies must approach the shared band from opposite sides. A body crossing
    # the band is not substituted for a supporting/resisting historical wick.
    if later_kind == 'H':
        bodies_valid = min(old.open, old.close) >= high and max(later.open, later.close) <= low
        overlap = max(0.0, price-old_price)
        crossed = [j for j in range(old_index+1, later_index) if bars[j].close < low]
    else:
        bodies_valid = max(old.open, old.close) <= low and min(later.open, later.close) >= high
        overlap = max(0.0, old_price-price)
        crossed = [j for j in range(old_index+1, later_index) if bars[j].close > high]
    if not bodies_valid:
        return no('bodies_not_on_opposite_sides_of_wick_band')
    overlap_limit = params.mirror_overlap_range_fraction * min(old.high-old.low, later.high-later.low)
    if overlap > overlap_limit:
        return no('existing_mirror_overlap_range_cap_not_met', overlap=overlap, limit=overlap_limit)
    if not crossed:
        return no('no_intervening_closed_transition_to_other_side')
    geometry = classify_piercing(price, old_price, 'short' if old_kind == 'L' else 'long')
    # An observed earlier exact quote is a conservative unresolved case. A raw
    # historical wick alone is not asserted to have been a valid old foundation.
    prior_exact = [j for j in range(old_index)
                   if same_price(bars[j].high, price) or same_price(bars[j].low, price)]
    if any(b.open_time >= bars[0].open_time for b in prehistory):
        return no('prehistory_overlaps_working_prefix')
    prehistory_exact = [b.open_time for b in prehistory
                       if same_price(b.high, price) or same_price(b.low, price)]
    if prehistory_exact:
        return no('prewindow_exact_quote_requires_causal_role_resolution',
                  earlier_exact_quote_open_times=prehistory_exact, geometric_piercing=geometry)
    if prior_exact:
        return no('earlier_exact_quote_requires_causal_role_resolution',
                  earlier_exact_quote_indices=prior_exact, geometric_piercing=geometry)
    own_zone = min(params.touch_atr*atrs[old_index], params.touch_price_fraction*abs(price))
    near_foundations = [x for x in prior_foundations
                        if type(x.get('known_index')) is int and x['known_index'] < old_index
                        and abs(x['price']-price) <= own_zone]
    # Even a nearby, slightly shifted old line can make this an LP/chop context.
    # A partial registry remains partial; report its coverage separately.
    if near_foundations:
        return no('preexisting_nearby_foundation_requires_causal_role_resolution',
                  prior_foundations=near_foundations, geometric_piercing=geometry)
    # Manual exclusions and unresolved automatic roles cannot disappear merely
    # because this observation is a separate type from an ordinary contact.
    def relevant_constraint(constraint, index, kind):
        timestamp, side, reviewed_price = constraint
        return (timestamp == bars[index].open_time and side == kind
                and abs(price-reviewed_price) <= params.merge_atr*atrs[index])

    if any(relevant_constraint(c, i, k)
           for c in params.excluded_contacts
           for i, k in ((old_index, old_kind), (later_index, later_kind))):
        return no('explicit_contact_exclusion_not_overridden')
    related = [event for event in foreign_events
               if any(c['index']==old_index and c['kind']==old_kind
                      for c in event.get('suppressed_contacts',()))]
    for event in related:
        if (type(event.get('known_index')) is not int
                or not old_index <= event['known_index'] <= available
                or type(event.get('origin_index')) is not int
                or type(event.get('origin_known_index')) is not int
                or not event['origin_index'] <= event['origin_known_index'] < old_index
                or event.get('confirms_level') is not False):
            return no('unresolved_or_future_historical_endpoint_role', source=event)
    justified = {(c['timestamp'], c['kind'], c['price'])
                 for event in related for c in event.get('suppressed_contacts', ())}
    if any(relevant_constraint(c, old_index, old_kind) and tuple(c) not in justified
           for c in params.automatic_origin_exclusions):
        return no('orphan_automatic_historical_endpoint_exclusion')
    later_confirmed_LP1_wicks = []
    for event in related:
        role = event.get('role')
        if role in ('false_breakout', 'false_breakout_two_bar'):
            source = event.get('full_PN_role_identity', {})
            foreign_price = source.get('origin_price')
            contacts = source.get('suppressed_contacts', ())
            # Primary lessons permit a former LP wick only after a NEW later
            # confirming contact. This narrower engineering route retains the
            # actual LP1 and grants only a typed historical association. The
            # later native origin and ordinary departure were independently
            # proved above; no origin, contact, PN node, or strength is created.
            full_LP1 = (role == 'false_breakout'
                and 'full_PN_role_ledger' in event.get('observation_role_provenance', ())
                and event.get('observation_parent_in_full_retained_PN_subset') is True
                and source.get('role') == 'false_breakout'
                and source.get('index') == old_index and source.get('kind') == old_kind
                and source.get('indices') == [old_index]
                and source.get('participating_indices') == [old_index]
                and source.get('event_indices') == [old_index]
                and all(source.get(key) == event.get(key)
                        for key in ('origin_index', 'origin_price', 'origin_known_index', 'known_index'))
                and source.get('known_index') == old_index < later_index
                and source.get('known_at_ms') == old.open_time+86_400_000
                and source.get('entry_context_only') is True
                and source.get('confirms_level') is False
                and source.get('positive_strength_contribution') is False
                and len(contacts) == 1 and contacts[0].get('index') == old_index
                and contacts[0].get('kind') == old_kind
                and contacts[0].get('timestamp') == old.open_time
                and same_price(contacts[0].get('price', -1), old_price)
                and type(foreign_price) in (int, float)
                and abs(foreign_price-price) > own_zone)
            if full_LP1:
                direction = 'short' if old_kind == 'L' else 'long'
                foreign_piercing = classify_piercing(foreign_price, old_price, direction)
                returned_inside = (min(old.open, old.close) > foreign_price if old_kind == 'L'
                                   else max(old.open, old.close) < foreign_price)
                full_LP1 = foreign_piercing['breakout_confirmed'] and returned_inside
            if not full_LP1:
                return no('historical_endpoint_is_observed_foreign_false_breakout', source=event,
                          geometric_piercing=geometry)
            later_confirmed_LP1_wicks.append(dict(
                role='former_foreign_LP1_wick_with_later_independent_confirmation',
                LP_event=event, later_origin_index=later_index,
                later_constituent_confirmation_index=known,
                relation_available_index=available,
                old_LP_role_preserved=True, ordinary_contact_granted=False,
                LP_positive_strength_granted=False,
                rule_authority='primary_later_confirmation_permission_with_narrow_engineering_LP1_scope'))
            continue
        if role != 'chop':
            return no('unresolved_historical_endpoint_role', source=event)
        if abs(event['origin_price']-price) <= own_zone:
            return no('historical_endpoint_chops_preexisting_same_zone', source=event,
                      geometric_piercing=geometry)
        sign = -1 if old_kind == 'L' else 1
        if sign*(old.close-event['origin_price']) <= 0:
            return no('foreign_chop_returns_inside_foreign_line', source=event,
                      geometric_piercing=geometry)
    return {
        'accepted_relation': True,
        'role': 'historical_mirror_price_association',
        'old_index': old_index, 'old_kind': old_kind, 'old_price': old_price,
        'origin_index': later_index, 'origin_kind': later_kind, 'quoted_price': price,
        'known_index': available, 'known_at_ms': bars[available].open_time+86_400_000,
        'constituent_foundation_known_index': known,
        'constituent_foundation_known_at_ms': bars[known].open_time+86_400_000,
        'availability_policy': 'current_closed_asof_no_earliest_claim',
        'first_actual_full_engine_availability_known': False,
        'first_intervening_close_index': crossed[0],
        'gap': gap, 'gap_prior_ATR': gap/min(atrs[old_index],atrs[later_index]),
        'pair_limit': pair_limit, 'overlap': overlap, 'overlap_limit': overlap_limit,
        'tolerance_authority': 'unchanged_existing_engineering_mirror_parameters_not_new_author_numbers',
        'old_geometric_piercing_at_later_quote': geometry,
        'historical_role_sources_retained': related,
        'former_LP1_wick_later_confirmations': later_confirmed_LP1_wicks,
        'does_not_prove_absence_of_all_preexisting_levels': True,
        'ordinary_contact_at_quoted_price_granted': False,
        'positive_LP_strength_granted': False, 'strength_bonus': 0.0,
        'foundation_or_PN_admission_changed': False,
        'entry_or_selection_changed': False,
    }
