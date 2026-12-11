"""Isolated causal ancestry within the frozen PN+ordinary-contact subset.

This is not complete level discovery, working selection or a global proof.
Ordinary/limit/mirror origins outside this PN subset remain unknown. Exact
wick/time/side suppression follows historical_protection's existing contract;
the opposite extreme and a nonpiercing return wick are not blanket-banned.
"""
from chop_context import separated_prebar, continues_crossing, qualifying_two_bar_return
from copy import deepcopy
import heapq
import importlib.util
from math import isfinite
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
F = HERE
_NAME = '_chop_lineage_PN_origin_producer'
if _NAME not in sys.modules:
    _spec = importlib.util.spec_from_file_location(_NAME, F/'automatic_PN_origins.py')
    producer = importlib.util.module_from_spec(_spec)
    sys.modules[_NAME] = producer
    _spec.loader.exec_module(producer)
else:
    producer = sys.modules[_NAME]
    if Path(producer.__file__).resolve() != (F/'automatic_PN_origins.py').resolve():
        raise RuntimeError('frozen_producer_module_collision')

DAY = producer.DAY
scanner = producer.historical_protection


def _id(origin):
    return f"PN:{origin['index']}:{origin['kind']}:{float(origin['price']).hex()}"


def _ordinary_contacts(profile):
    banned = {i for e in profile['events'] if e.get('entry_context_only') or e.get('role')=='chop'
              for i in e.get('indices', [e['index']])}
    return [e for e in profile['events'] if e.get('confirms_level') is True
            and not e.get('entry_context_only') and e['role'] in ('touch','near_touch')
            and e['index'] not in banned]


def _external_roles(closed, events):
    """Validate observed market-produced exact-wick roles, never future facts.

    Pending legacy origins remain pending evidence, not independently confirmed
    PN parents. Nonpiercing return bars in legacy two-bar records are removed.
    The caller remains responsible for the external detector's provenance.
    A legacy role established after its pierced bar may veto a LATER admission;
    this is explicitly not a preknown historical parent at the pierced time.
    """
    pairs, ignored = [], []
    for position, source in enumerate(events):
        if not isinstance(source, dict):
            raise ValueError('external_event_not_mapping')
        known = source.get('known_index')
        if type(known) is not int or known < 0:
            raise ValueError('external_invalid_known_index')
        if known >= len(closed):
            ignored.append(dict(position=position, reason='not_yet_observed'))
            continue
        origin, parent_known, start = (source.get(k) for k in
                                       ('origin_index','origin_known_index','index'))
        if any(type(i) is not int for i in (origin,parent_known,start)) or not (
                0 <= origin <= parent_known < len(closed) and 0 <= start <= known):
            raise ValueError('external_invalid_indices')
        if parent_known > known:
            raise ValueError('external_role_known_before_its_origin_evidence')
        price, kind = source.get('origin_price'), source.get('kind')
        if type(price) not in (int,float) or not isfinite(price) or price <= 0 or kind not in ('H','L'):
            raise ValueError('external_invalid_price_or_kind')
        if source.get('role') not in ('false_breakout','false_breakout_two_bar','chop'):
            raise ValueError('external_unsupported_role')
        origin_kind = source.get('origin_kind', kind)
        if origin_kind not in ('H','L') or price != getattr(closed[origin], 'high' if origin_kind=='H' else 'low'):
            raise ValueError('external_origin_not_actual_wick')
        status = source.get('origin_status')
        if status not in ('confirmed','pending'):
            raise ValueError('external_unsupported_origin_status')
        contacts = []
        for raw in source.get('suppressed_contacts', []):
            index = raw.get('index')
            if type(index) is not int or not start <= index <= known or raw.get('kind') != kind:
                raise ValueError('external_invalid_contact')
            bar = closed[index]
            if raw.get('price') != getattr(bar, 'high' if kind=='H' else 'low'):
                raise ValueError('external_contact_not_actual_wick')
            if 'timestamp' in raw and raw['timestamp'] != bar.open_time:
                raise ValueError('external_contact_timestamp_mismatch')
            pierced, wick, evidence = scanner._pierced(bar, price, kind)
            if pierced:
                contacts.append(dict(index=index, kind=kind, price=wick, timestamp=bar.open_time,
                                     piercing=evidence))
        parent = dict(index=origin, kind=origin_kind, price=price, known_index=parent_known,
            known_at_ms=closed[parent_known].open_time+DAY,
            lineage_node_id=f'EXTERNAL:{origin}:{origin_kind}:{float(price).hex()}:{parent_known}',
            external_origin_status=status, external_scope='caller_market_produced_origin',
            retrospectively_classified_role=parent_known >= start)
        event = dict(index=start, known_index=known, known_at_ms=closed[known].open_time+DAY,
                     role=source['role'], suppressed_contacts=contacts,
                     external_source_position=position)
        if contacts:
            pairs.append((parent,event))
    return pairs, ignored


def _resolve(closed, local, options, profiles, external_origin_events=()):
    """Finite time-ordered resolution; fixtures may test this core separately.

Public discovery constructs every argument from the frozen market-only
producer. A node is admitted once, rejected once, or left pending. No suppressed
or same-timestamp node may become a parent. Later accepted anchors cannot
reinterpret an earlier event before the anchor was known.
"""
    nodes = {}
    for candidate in local['PN_candidates']:
        ident = _id(candidate)
        nodes[ident] = dict(id=ident, origin=deepcopy(candidate), status='pending',
            reason='no_eligible_later_ordinary_confirmation', accepted_known_index=None,
            accepted_known_at_ms=None, attempts=[], active_parent=False)
    external_pairs, external_ignored = _external_roles(closed, external_origin_events)
    relations, retained, parent_events = [], [], list(external_pairs)

    def hits(index, kind, decision_index, parents):
        answer = []
        for parent, event in parents:
            if event['known_index'] > decision_index:
                continue
            external = 'external_origin_status' in parent
            if not external and not parent['known_index'] < event['index'] <= event['known_index']:
                raise AssertionError('noncausal_parent_event')
            if not external and parent['known_index'] >= index:
                continue
            for wick in event['suppressed_contacts']:
                if wick['index']==index and wick['kind']==kind:
                    answer.append((parent, event, wick))
        return answer

    def edges(node, matches, role, decision_index):
        out = []
        for parent, event, wick in matches:
            external = 'external_origin_status' in parent
            if not external:
                assert nodes[parent['lineage_node_id']]['status']=='retained'
            assert wick['index'] <= event['known_index'] <= decision_index
            assert parent['known_index'] <= event['known_index'] if external else parent['known_index'] < wick['index']
            edge = dict(parent_id=parent['lineage_node_id'], child_id=node['id'], relation=role,
                parent_known_index=parent['known_index'], parent_known_at_ms=parent['known_at_ms'],
                event_index=event['index'], pierced_wick_index=wick['index'], pierced_wick_kind=wick['kind'],
                LP_known_index=event['known_index'], LP_known_at_ms=event['known_at_ms'],
                child_decision_index=decision_index,
                child_decision_at_ms=closed[decision_index].open_time+DAY,
                parent_price=parent['price'], pierced_price=wick['price'], LP_role=event['role'],
                parent_scope='external_market_producer' if external else 'retained_PN_subset',
                parent_origin_status=parent.get('external_origin_status','retained'),
                parent_preknown_at_pierced_wick=parent['known_index'] < wick['index'],
                evidence_use='external_role_known_by_admission_not_new_historical_parent' if external else 'strict_preknown_PN_parent',
                piercing=deepcopy(wick['piercing']),
                exact_wick_only=True, no_opposite_wick_or_nonpiercing_return_ban=True)
            relations.append(edge)
            out.append(len(relations)-1)
        return out

    ordered = sorted(options, key=lambda o: (o['known_index'], o['node_id'],
                                             o['confirmation']['index'], o['confirmation']['kind']))
    schedule = [(o['known_index'], n, o) for n,o in enumerate(ordered)]
    heapq.heapify(schedule)
    sequence = len(schedule)
    deferred = 0
    while schedule:
        _, _, option = heapq.heappop(schedule)
        node = nodes[option['node_id']]
        if node['status'] != 'pending':
            continue
        current, source = option['known_index'], node['origin']
        # Only previously admitted parents can be used at this decision. The
        # strict index tests also exclude peers admitted at the same close.
        basis_hits = hits(source['index'], source['kind'], current, parent_events)
        if basis_hits:
            only_pending = all(p.get('external_origin_status')=='pending' for p,e,w in basis_hits)
            node.update(status='pending' if only_pending else 'suppressed',
                reason='PN_wick_has_pending_external_LP_role' if only_pending else 'PN_wick_is_LP_of_preknown_anchor',
                suppression_known_index=current, suppression_known_at_ms=closed[current].open_time+DAY)
            node['attempts'].append(dict(known_index=current, status='suppressed_origin',
                relation_indices=edges(node, basis_hits, 'suppressed_origin_wick', current)))
            continue
        contact = option['confirmation']
        contact_hits = hits(contact['index'], contact['kind'], current, parent_events)
        if contact_hits:
            node['attempts'].append(dict(known_index=current, status='suppressed_confirmation',
                contact_index=contact['index'], contact_kind=contact['kind'],
                relation_indices=edges(node, contact_hits, 'suppressed_confirmation_wick', current)))
            node['reason'] = 'all_tested_later_confirmations_are_LP_pending_another'
            continue
        # At a fresh outward body close, LP2 is not known until the next close.
        # Do not make this ambiguous contact an ancestor in the meantime. This
        # is a causal research admission guard, not a trading entry condition.
        unresolved = []
        if contact['index'] == current:
            bar = closed[current]
            for parent in retained:
                if parent['known_index'] >= current:
                    continue
                side = 'H' if bar.open < parent['price'] else 'L' if bar.open > parent['price'] else None
                if side != contact['kind']:
                    continue
                sign = 1 if side=='H' else -1
                pierced, _, _ = scanner._pierced(bar, parent['price'], side)
                if (pierced and sign*(bar.close-parent['price']) > 0
                        and separated_prebar(closed, current, parent['price'])):
                    unresolved.append(parent['lineage_node_id'])
        if unresolved:
            node['reason'] = 'pending_possible_two_bar_LP_at_confirmation'
            node['attempts'].append(dict(known_index=current, status='pending_LP2_resolution',
                contact_index=contact['index'], parent_ids=sorted(unresolved)))
            if current+1 < len(closed):
                delayed = {**option, 'known_index':current+1,
                           'context_resolution_from_index':current}
                heapq.heappush(schedule, (current+1, sequence, delayed))
                sequence += 1
                deferred += 1
            continue
        accepted = deepcopy(source)
        accepted.update(known_index=current, known_at_ms=closed[current].open_time+DAY,
            lineage_node_id=node['id'], lineage_status='retained_within_PN_subset',
            provisional_for_global_origin_protection=True,
            evidence=dict(basis='causal_PN_edge_plus_non_LP_ordinary_confirmation',
                          confirmation=deepcopy(contact), prefix_checks=deepcopy(option['prefix_checks']),
                          context_completion_known_index=current,
                          contact_LP2_resolution_deferred=option.get('context_resolution_from_index') is not None,
                          scope='earlier_retained_PN_subset_only', no_selection_or_strength_vote=True))
        node.update(status='retained', reason='no_disqualifying_LP_in_preknown_retained_PN_subset',
            accepted_known_index=current, accepted_known_at_ms=accepted['known_at_ms'], active_parent=True,
            accepted_confirmation=deepcopy(contact))
        node['attempts'].append(dict(known_index=current, status='retained',
                                    contact_index=contact['index'], contact_kind=contact['kind']))
        retained.append(accepted)
        _, events = scanner.historical_false_breakouts(closed, [accepted],
                                                       as_of_ms=closed[-1].open_time+DAY)
        parent_events.extend((accepted, e) for e in events)

    # Diagnose ALL ordinary contacts at each PN price, including historical
    # contacts preceding that PN candle. This is retrospective role attribution,
    # not a claim that a later PN price existed when the earlier contact formed.
    contact_audit = []
    for ident, profile in profiles.items():
        node = nodes[ident]
        for contact in _ordinary_contacts(profile):
            decision = len(closed)-1
            matches = hits(contact['index'], contact['kind'], decision, parent_events)
            contact_audit.append(dict(node_id=ident, origin_index=node['origin']['index'],
                price=node['origin']['price'], contact_index=contact['index'], contact_kind=contact['kind'],
                contact_price=contact['price'], local_contact_known_index=contact['known_index'],
                role_audited_at_index=decision,
                relative_role='before_PN' if contact['index']<node['origin']['index'] else
                              'PN_bar_itself' if contact['index']==node['origin']['index'] else 'after_PN',
                status='suppressed_LP_wick' if matches else 'ordinary_not_disqualified_within_PN_subset',
                parent_ids=sorted({p['lineage_node_id'] for p,e,w in matches}),
                evidence=[dict(parent_id=p['lineage_node_id'], parent_price=p['price'],
                    parent_known_index=p['known_index'], parent_known_at_ms=p['known_at_ms'],
                    LP_role=e['role'], LP_known_index=e['known_index'], LP_known_at_ms=e['known_at_ms'],
                    pierced_index=w['index'], pierced_kind=w['kind'], piercing=deepcopy(w['piercing']))
                    for p,e,w in matches],
                historical_price_existence_not_claimed=True,
                not_a_selection_rejection_or_new_author_label=True))

    # Report PN wicks of still-unconfirmed candidates too, without allowing
    # them to become parents or turning unknown confirmation into a negative.
    for node in nodes.values():
        if node['status'] != 'pending':
            continue
        source = node['origin']
        matches = hits(source['index'], source['kind'], len(closed)-1, parent_events)
        if matches:
            decision = max(e['known_index'] for p,e,w in matches)
            only_pending = all(p.get('external_origin_status')=='pending' for p,e,w in matches)
            node.update(status='pending' if only_pending else 'suppressed',
                        reason='PN_wick_has_pending_external_LP_role' if only_pending else 'PN_wick_is_LP_of_preknown_anchor',
                        suppression_known_index=decision,
                        suppression_known_at_ms=closed[decision].open_time+DAY)
            node['attempts'].append(dict(known_index=decision, status='suppressed_origin_without_confirmation',
                relation_indices=edges(node, matches, 'suppressed_origin_wick', decision)))

    retained_ids = {r['lineage_node_id'] for r in retained}
    assert all((e['parent_scope']=='external_market_producer' or
                (e['parent_id'] in retained_ids and nodes[e['parent_id']]['status']=='retained'))
               and (e['parent_known_at_ms']<=e['child_decision_at_ms'] if e['parent_scope']=='external_market_producer'
                    else e['parent_known_at_ms']<e['child_decision_at_ms']) for e in relations)
    assert all(not n['active_parent'] for n in nodes.values() if n['status']!='retained')
    constraints, events = scanner.historical_false_breakouts(closed, retained,
                                                            as_of_ms=closed[-1].open_time+DAY) if closed else ((), [])
    for event in events:
        event['context_source'] = 'research_causally_retained_PN_subset'
        event['origin_status'] = 'locally_verified_PN_subset_not_global_level_proof'
        event['scope_complete_for_all_foundation_types'] = False
    # External facts becoming known AFTER admission require a revocation graph
    # outside this bounded prototype. Do not silently emit a conflicting combined
    # result or retroactively use them at an earlier admission. Fail closed for
    # this combined experiment, while retaining its proposed graph for audit.
    late = []
    for parent in retained:
        node = nodes[parent['lineage_node_id']]
        endpoints = [(parent['index'],parent['kind'],'origin'),
                     (node['accepted_confirmation']['index'],node['accepted_confirmation']['kind'],'confirmation')]
        for index, kind, role in endpoints:
            for external,event,wick in hits(index,kind,len(closed)-1,external_pairs):
                if event['known_index'] > parent['known_index']:
                    late.append(dict(node_id=node['id'], role=role, admission_known_index=parent['known_index'],
                                     external_LP_known_index=event['known_index'], external_parent_id=external['lineage_node_id']))
    return dict(retained_origins=[] if late else retained, constraints=() if late else constraints,
                events=[] if late else events,
                blocked_external_late_reclassification=bool(late), external_late_conflicts=late,
                external_observed_role_count=len(external_pairs), external_ignored_events=external_ignored,
                proposed_retained_origins_if_combined_blocked=retained if late else [],
                nodes=list(nodes.values()), relations=relations, contact_role_audit=contact_audit,
                deferred_LP2_options=deferred)


def discover_PN_lineage(bars, *, as_of_ms, external_origin_events=()):
    """Resolve this isolated PN subset, using local indices in supplied history.

    Optional external events must come from a separately verified market-only
    detector. Their observed roles are admission vetoes, not new PN ancestors.
    Pending external roles cannot admit parents. Late reclassification blocks
    combined outputs explicitly; it is not retroactively applied to decisions.
    """
    local = producer.discover_confirmed_PN_origins(bars, as_of_ms=as_of_ms)
    supplied = scanner._closed_prefix(bars, as_of_ms, DAY)
    get = scanner._get
    closed = [producer.Bar(get(b,'open_time'), *(get(b,k) for k in ('open','high','low','close')), 0.)
              for b in supplied]
    params = producer.geometry.StructureParams()
    atrs = [producer.pn.paranormal_observation(closed, i, interval_ms=DAY)['scale']['value']
            for i in range(len(closed))]
    local_ids = {_id(o) for o in local['origins']}
    options, profiles, rejected = [], {}, []
    for candidate in local['PN_candidates']:
        ident, i = _id(candidate), candidate['index']
        profile = producer.geometry.level_profile(closed, candidate['price'], i,
                                                  candidate['kind'], params, atrs)
        profiles[ident] = profile
        if ident not in local_ids:
            continue
        for proposal in producer._ordinary_events(profile, i, len(closed)):
            witness, reason, checks = producer._verify_proposal(closed, atrs, i,
                candidate['kind'], candidate['price'], proposal, params)
            if witness is None:
                rejected.append(dict(node_id=ident, contact_index=proposal['index'], reason=reason))
                continue
            options.append(dict(node_id=ident, known_index=max(i,witness['known_index']),
                                confirmation=witness, prefix_checks=checks))
    resolved = _resolve(closed, local, options, profiles, external_origin_events)
    counts = {state:sum(n['status']==state for n in resolved['nodes'])
              for state in ('retained','suppressed','pending')}
    return dict(schema='research_causal_PN_lineage_v1', as_of_ms=as_of_ms, closed_count=len(closed),
        history_window='all_supplied_closed_D1_local_indices', **resolved,
        diagnostics=dict(source_local_origin_count=len(local['origins']),
            source_PN_edge_count=len(local['PN_candidates']), source_pending_count=len(local['pending_candidates']),
            counts=counts, verified_contact_options=len(options), rejected_prefix_proposals=rejected,
            processing='strictly_increasing_known_time_no_suppressed_or_same_time_parents',
            finite_bound=dict(nodes=len(local['PN_candidates']), contact_attempts_at_most=2*len(options),
                              admitted_parents_at_most=len(local['PN_candidates'])),
            DAG_verified=True, no_author_prices_or_labels=True,
            pre_PN_contact_audit_is_retrospective_not_an_earlier_origin_claim=True,
            earliest_availability_not_claimed=True),
        production_promoted=False, global_foundation_scope_complete=False,
        excluded_from_scope=['independent_non_PN_stops','limit_origins','mirror_origins',
                             'working_neighbor_selection','global_origin_retirement'])
