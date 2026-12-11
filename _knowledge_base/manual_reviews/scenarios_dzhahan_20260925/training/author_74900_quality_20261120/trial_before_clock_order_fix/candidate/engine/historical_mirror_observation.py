"""Read-only consumer of independently discovered native foundations.

The native preselection records are frozen before any own-role selection
updates. This module runs after selection and never writes to a Level, a PN
node, a contact, or an author label. Historical association is its own type.
"""
from copy import deepcopy
from dataclasses import replace
from .historical_mirror_relation import historical_relation, same_price
from .level_history import rebase_bar_indices
from .level_structure import confirming_contact, ordinary_held_departure, time_of
from knowledge_bot.scenario_author_piercing import classify_level_piercing

DAY = 86_400_000


def capture_native_foundations(levels):
    """Save only detector inputs before the selector can add later own roles."""
    return [{'bsu_index': level.bsu_index, 'price': level.price,
             'inflection_check': deepcopy(level.inflection_check)} for level in levels]


def closed_params(params, end):
    """Keep unproven exclusions; only provenance-backed future roles expire."""
    events = tuple(e for e in params.automatic_origin_events
                   if type(e.get('known_index')) is int and 0 <= e['known_index'] < end)
    backed = {(c['timestamp'], c['kind'], c['price'])
              for e in params.automatic_origin_events
              if type(e.get('known_index')) is int and e['known_index'] >= 0
              for c in e['suppressed_contacts']}
    orphans = {tuple(c) for c in params.automatic_origin_exclusions if tuple(c) not in backed}
    constraints = tuple(sorted(orphans | {(c['timestamp'], c['kind'], c['price'])
                              for e in events for c in e['suppressed_contacts']}))
    pn = tuple(a for a in params.independent_confirmed_PN_origins if a['known_index'] < end)
    return replace(params, automatic_origin_events=events,
                   automatic_origin_exclusions=constraints, independent_confirmed_PN_origins=pn)


def observe_historical_mirrors(bars, raw_rows, returned_levels, params, atrs, *,
                               min_separation_bars, working_selection,
                               historical_PN_context, observation_context,
                               selected_identities=None):
    """Return current-prefix observations with explicit nonexhaustive coverage.

``observation_context`` must cover every supplied bar preceding the working
window. PN coverage uses the full resolver's retained subset, never the local
projection. Missing coverage yields an unavailable observation, not a negative
market label. Date and price identities are outputs, never supervised inputs.
    """
    result = dict(schema='historical_mirror_observation_v2', relations=[], relation_refusals=[],
        status='unavailable_incomplete_history_context',
        availability_policy='current_closed_asof_no_earliest_claim',
        first_actual_full_engine_availability_known=False,
        working_selection_evaluated=working_selection,
        observed_closed_cutoff_ms=bars[-1].open_time+DAY if bars else None,
        requested_as_of_ms=(observation_context or {}).get('requested_as_of_ms'),
        observation_only=True, native_geometry_contacts_scores_and_selection_changed=False,
        author_labels_modified=False,
        scope='native_own_inflection_with_ordinary_departure_only')
    context = observation_context or {}
    lineage = historical_PN_context or {}
    resolution = lineage.get('full_history_resolution')
    prehistory = context.get('prehistory')
    offset = context.get('working_offset')
    if (not bars or prehistory is None or type(offset) is not int
            or offset != len(prehistory) or not context.get('is_daily')
            or not isinstance(resolution, dict) or 'retained_origins' not in resolution
            or 'events' not in resolution):
        return result
    full = [*prehistory, *bars]
    cutoff = bars[-1].open_time+DAY
    requested = context.get('requested_as_of_ms')
    diagnostics = lineage.get('diagnostics', {})
    if (any(b.open_time+DAY > cutoff for b in full)
            or any(b.open_time >= c.open_time for b, c in zip(full, full[1:]))
            or (requested is not None and cutoff > requested)
            or diagnostics.get('full_closed_count') != len(full)
            or diagnostics.get('closed_cutoff_ms') != cutoff
            or resolution.get('blocked_external_late_reclassification')):
        result['status'] = 'unavailable_invalid_closed_history_context'
        return result
    retained = resolution['retained_origins']
    prior_pn = []
    for item in retained:
        i, known, kind = item.get('index'), item.get('known_index'), item.get('kind')
        if (type(i) is not int or type(known) is not int or kind not in ('H', 'L')
                or not 0 <= i <= known < len(full)
                or item.get('known_at_ms') != full[known].open_time+DAY
                or not same_price(item.get('price', -1),
                                  full[i].high if kind == 'H' else full[i].low)):
            result['status'] = 'unavailable_invalid_full_retained_PN_identity'
            return result
        prior_pn.append(dict(price=item['price'], kind=kind, origin_index=i-offset,
            known_index=known-offset, source='full_history_retained_PN_subset'))
    # Full history has endpoint roles whose parent was dropped by the local
    # display window. Preserve these roles only in this observation consumer;
    # the native graph, native contact exclusions and selection stay unchanged.
    for event in resolution['events']:
        known = event.get('known_index')
        parent = event.get('origin_index')
        parent_known = event.get('origin_known_index')
        parent_kind = event.get('origin_kind')
        if (type(known) is not int or not 0 <= known < len(full)
                or type(parent) is not int or type(parent_known) is not int
                or not 0 <= parent <= parent_known <= known
                or ('known_at_ms' in event and event['known_at_ms'] != full[known].open_time+DAY)
                or ('origin_known_at_ms' in event and event['origin_known_at_ms'] != full[parent_known].open_time+DAY)):
            result['status'] = 'unavailable_invalid_full_PN_role_time'
            return result
        if (parent_kind not in ('H', 'L') or not same_price(event.get('origin_price', -1),
                full[parent].high if parent_kind == 'H' else full[parent].low)):
            result['status'] = 'unavailable_invalid_full_PN_role_parent'
            return result
        for contact in event.get('suppressed_contacts', ()):
            i, kind = contact.get('index'), contact.get('kind')
            if (type(i) is not int or kind not in ('H', 'L') or not parent_known < i <= known
                    or contact.get('timestamp') != full[i].open_time
                    or not same_price(contact.get('price', -1),
                                      full[i].high if kind == 'H' else full[i].low)):
                result['status'] = 'unavailable_invalid_full_PN_role_contact'
                return result
    role_union = {}
    retained_parent_keys = {(x['index']-offset, x['kind'], x['price'], x['known_index']-offset)
                            for x in retained}
    for label, events in (
            ('effective_working_context', params.automatic_origin_events),
            ('full_PN_role_ledger', rebase_bar_indices(resolution['events'], -offset))):
        for source_event in events:
            contacts = tuple(sorted((c['timestamp'], c['kind'], c['price'])
                                    for c in source_event.get('suppressed_contacts', ())))
            key = (source_event.get('role'), source_event.get('origin_index'),
                   source_event.get('origin_price'), source_event.get('origin_known_index'),
                   source_event.get('known_index'), contacts)
            if key not in role_union:
                role_union[key] = {**deepcopy(source_event), 'observation_role_provenance': [label]}
            elif label not in role_union[key]['observation_role_provenance']:
                role_union[key]['observation_role_provenance'].append(label)
            if label == 'full_PN_role_ledger':
                event = role_union[key]
                # Supply actual full-producer fields even if the local semantic
                # duplicate omitted a timing or participation field.
                event['full_PN_role_identity'] = deepcopy(source_event)
                event['observation_parent_in_full_retained_PN_subset'] = (
                    source_event['origin_index'], source_event['origin_kind'],
                    source_event['origin_price'], source_event['origin_known_index']) in retained_parent_keys
    endpoint_roles = tuple(role_union.values())
    proofs, eligibility = [], []
    returned = {(level.bsu_index, level.price) for level in returned_levels}
    for row in raw_rows:
        i, price = row['bsu_index'], row['price']
        kind = ('H' if same_price(bars[i].high, price) else
                'L' if same_price(bars[i].low, price) else None)
        proof = row.get('inflection_check') or {}
        known = proof.get('confirmation_index')
        eligible = bool(kind and proof.get('status') == 'confirmed'
            and type(known) is int and i <= known < len(bars)
            and same_price(proof.get('price', -1), price)
            and proof.get('index', i) == i and proof.get('kind', kind) == kind
            and proof.get('origin') != 'human_confirmed'
            and not proof.get('reinforcing_bsu')
            and not (proof.get('coincident_inflection_evidence') and 'index' not in proof))
        departure = None
        if eligible:
            cp = closed_params(params, known+1)
            prefix = bars[:known+1]
            contact = confirming_contact(prefix, i, price, kind, cp, atrs[:known+1])
            departure = ordinary_held_departure(prefix, i, price, kind, cp, atrs[:known+1])
            eligible = bool(contact and contact['known_index'] <= known and departure
                            and departure['known_index'] <= known)
        eligibility.append(dict(index=i, kind=kind, price=price,
            eligible_later_foundation=eligible,
            returned_in_snapshot=(i, price) in returned,
            selected_in_working_snapshot=((i, price) in selected_identities
                if working_selection and selected_identities is not None else None)))
        if eligible:
            proofs.append(dict(origin_index=i, kind=kind, price=price, status='confirmed',
                known_index=known, available_in_supplied_snapshot_index=len(bars)-1,
                independent_of_this_relation=True, ordinary_departure_validated=True,
                ordinary_departure=departure,
                source='unchanged_preselection_native_own_inflection_proof', native_proof=proof))
    prior_foundations = [dict(price=x['price'], kind=x['kind'], origin_index=x['origin_index'],
                             known_index=x['known_index'], source=x['source']) for x in proofs] + prior_pn
    refusals = {}
    for proof in proofs:
        i, kind, price = proof['origin_index'], proof['kind'], proof['price']
        for old in range(i):
            relation = historical_relation(bars, old, i, kind, foundation=proof, atrs=atrs,
                params=params, foreign_events=endpoint_roles,
                prior_foundations=prior_foundations, classify_piercing=classify_level_piercing,
                min_separation_bars=min_separation_bars, prehistory=prehistory)
            if not relation['accepted_relation']:
                reason = relation['reason']
                refusals[reason] = refusals.get(reason, 0)+1
                if relation.get('geometric_candidate'):
                    result['relation_refusals'].append({**relation,
                        'old_index': old, 'old_kind': 'L' if kind == 'H' else 'H',
                        'old_open_time_ms': bars[old].open_time, 'old_date_UTC': time_of(bars[old]),
                        'origin_index': i, 'origin_kind': kind, 'quoted_price': price,
                        'origin_open_time_ms': bars[i].open_time, 'origin_date_UTC': time_of(bars[i]),
                        'evaluated_known_index': len(bars)-1, 'evaluated_at_ms': cutoff,
                        'raw_candidate_present': True,
                        'returned_in_snapshot': (i, price) in returned,
                        'selected_in_working_snapshot': ((i, price) in selected_identities
                            if working_selection and selected_identities is not None else None),
                        'scope': 'conservative_automatic_relation_guard_not_author_negative_label'})
                continue
            relation.update(old_date_UTC=time_of(bars[old]), origin_date_UTC=time_of(bars[i]),
                old_open_time_ms=bars[old].open_time, origin_open_time_ms=bars[i].open_time,
                raw_candidate_present=True, returned_in_snapshot=(i, price) in returned,
                selected_in_working_snapshot=((i, price) in selected_identities
                    if working_selection and selected_identities is not None else None),
                author_status='unassessed_observation_not_new_author_label')
            result['relations'].append(relation)
    result.update(status='observed', eligibility=eligibility, foundation_proofs=proofs,
        coverage=dict(raw_candidates_evaluated=len(raw_rows), eligible_later_native_origins=len(proofs),
            relations_emitted=len(result['relations']), full_supplied_closed_bars=len(full),
            prehistory_bars_checked_for_exact_quote=len(prehistory), working_window_bars=len(bars),
            full_retained_PN_origins_considered=len(retained),
            full_PN_role_events_considered=len(resolution['events']),
            working_context_role_events=len(params.automatic_origin_events),
            deduplicated_endpoint_role_events=len(endpoint_roles),
            full_PN_endpoint_role_coverage_used=True,
            projected_retained_PN_origins=len(lineage.get('retained_origins', ())),
            full_retained_PN_coverage_used=True, all_preexisting_level_types_covered=False,
            historical_registry_scope='local_native_proofs_plus_full_retained_PN_subset',
            prehistory_scope='all_supplied_prewindow_OHLC_not_unseen_exchange_history'),
        refusal_counts=refusals,
        selection_membership_scope='exact_native_selection_before_nearest_display_window',
        ordinary_foundation_validation_scope='unchanged_native_working_context',
        historical_endpoint_role_scope='full_PN_role_ledger_union_effective_working_context',
        tolerance_authority='unchanged_existing_engineering_parameters_not_new_author_numbers')
    return result
