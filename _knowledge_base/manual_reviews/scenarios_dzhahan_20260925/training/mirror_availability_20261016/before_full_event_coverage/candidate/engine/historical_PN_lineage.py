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
F = HERE.parents[2]/'level_chop_context_20261014'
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
    """Replay currently justified PN states at observed knowledge closes.

    Research semantics: a later exact-wick role withdraws a now unsupported
    parent only from that knowledge close onward. Earlier decisions remain in
    the ledger. Released or alternatively confirmed nodes are admitted no earlier
    than the close of reconsideration. No final graph is published on failure.
    This changes the old fail-closed prototype, not the author's trading rules.
    """
    nodes={_id(c):dict(id=_id(c),origin=deepcopy(c),status='pending',
        reason='no_eligible_later_ordinary_confirmation',accepted_known_index=None,
        accepted_known_at_ms=None,attempts=[],active_parent=False,
        admission_history=[]) for c in local['PN_candidates']}
    external_pairs,ignored=_external_roles(closed,external_origin_events)
    by_node={ident:[] for ident in nodes}
    for option in options:
        by_node[option['node_id']].append(deepcopy(option))
    for choices in by_node.values():
        choices.sort(key=lambda o:(o['known_index'],o['confirmation']['index'],o['confirmation']['kind']))
    # Include every close: a possible LP2 can resolve at the following close,
    # and a role can release another old confirmation at that same close.
    ledger=[];historical_relations=[];current_relations={};current_parent_events={}
    active={};deferred=0;attempt_count=0;revocations=[]

    def matches(index,kind,current):
        found=[]
        parents=[*external_pairs,*[(active[ident],event) for ident,events in current_parent_events.items()
                                  if ident in active for event in events]]
        for parent,event in parents:
            if event['known_index']>current:continue
            external='external_origin_status' in parent
            if not external and not (parent['known_index']<index
                    and parent['known_index']<event['index']<=event['known_index']):continue
            for wick in event['suppressed_contacts']:
                if wick['index']==index and wick['kind']==kind:
                    found.append((parent,event,wick))
        return found

    def edge(node,match,role,current):
        parent,event,wick=match;external='external_origin_status' in parent
        return dict(parent_id=parent['lineage_node_id'],child_id=node['id'],relation=role,
            parent_known_index=parent['known_index'],parent_known_at_ms=parent['known_at_ms'],
            event_index=event['index'],pierced_wick_index=wick['index'],pierced_wick_kind=wick['kind'],
            LP_known_index=event['known_index'],LP_known_at_ms=event['known_at_ms'],
            child_decision_index=current,child_decision_at_ms=closed[current].open_time+DAY,
            parent_price=parent['price'],pierced_price=wick['price'],LP_role=event['role'],
            parent_scope='external_market_producer' if external else 'retained_PN_subset',
            parent_origin_status=parent.get('external_origin_status','retained'),
            parent_preknown_at_pierced_wick=parent['known_index']<wick['index'],
            evidence_use='external_role_known_by_admission_not_new_historical_parent' if external else 'strict_preknown_PN_parent',
            decision_scope='current_observed_close_reconsideration_not_retroactive_origin_creation',
            piercing=deepcopy(wick['piercing']),exact_wick_only=True,
            no_opposite_wick_or_nonpiercing_return_ban=True)

    def record_edges(node,hits,role,current):
        rows=[edge(node,hit,role,current) for hit in hits]
        historical_relations.extend(deepcopy(rows))
        return rows

    def unresolved_LP2(contact,current):
        if contact['index']!=current:return []
        bar=closed[current];out=[]
        for parent in active.values():
            if parent['known_index']>=current:continue
            side='H' if bar.open<parent['price'] else 'L' if bar.open>parent['price'] else None
            if side!=contact['kind']:continue
            sign=1 if side=='H' else -1
            pierced,_,_=scanner._pierced(bar,parent['price'],side)
            if (pierced and sign*(bar.close-parent['price'])>0
                    and separated_prebar(closed,current,parent['price'])):
                out.append(parent['lineage_node_id'])
        return out

    def revoke(node,current,role,hits):
        previous=deepcopy(active.pop(node['id']))
        current_parent_events.pop(node['id'],None)
        proof=record_edges(node,hits,'withdrawn_'+role+'_wick',current)
        node['admission_history'][-1]['valid_until_index']=current
        node['admission_history'][-1]['valid_until_at_ms']=closed[current].open_time+DAY
        node['admission_history'][-1]['withdrawal_cause']=proof
        node.update(status='pending',reason='later_role_withdrew_'+role,
            accepted_known_index=None,accepted_known_at_ms=None,active_parent=False)
        node.pop('accepted_confirmation',None)
        event=dict(action='withdraw_parent',node_id=node['id'],known_index=current,
            known_at_ms=closed[current].open_time+DAY,withdrawn_role=role,
            prior_admission_known_index=previous['known_index'],causes=proof,
            does_not_rewrite_earlier_prefix=True)
        ledger.append(event);revocations.append(event)
        node['attempts'].append(dict(known_index=current,status='withdrawn_'+role))

    for current in range(len(closed)):
        # Immutable external evidence takes precedence over derived active PN
        # facts. Withdraw those directly affected before following PN edges.
        for external_only in (True,False):
            for ident in sorted(list(active),key=lambda key:(active[key]['known_index'],key)):
                if ident not in active:continue
                node=nodes[ident];parent=active[ident]
                endpoints=[(parent['index'],parent['kind'],'origin'),
                    (node['accepted_confirmation']['index'],node['accepted_confirmation']['kind'],'confirmation')]
                for index,kind,role in endpoints:
                    hits=[h for h in matches(index,kind,current)
                          if ('external_origin_status' in h[0])==external_only]
                    if hits:
                        revoke(node,current,role,hits);break
        # Every reconsidered node sees surviving earlier parents. New parents
        # known at this close cannot veto a wick from this or any earlier close.
        for ident in sorted(nodes):
            node=nodes[ident]
            if ident in active or node['origin']['index']>current:continue
            source=node['origin'];origin_hits=matches(source['index'],source['kind'],current)
            old_signature=(node['status'],node['reason'])
            available=[o for o in by_node[ident] if o['known_index']<=current]
            current_relations[ident]=[]
            if origin_hits:
                pending_only=all(p.get('external_origin_status')=='pending' for p,e,w in origin_hits)
                node.update(status='pending' if pending_only else 'suppressed',
                    reason='PN_wick_has_pending_external_LP_role' if pending_only else 'PN_wick_is_LP_of_preknown_anchor',
                    suppression_known_index=current,suppression_known_at_ms=closed[current].open_time+DAY)
                current_relations[ident]=[edge(node,h,'suppressed_origin_wick',current) for h in origin_hits]
                if old_signature!=(node['status'],node['reason']):
                    proof=record_edges(node,origin_hits,'suppressed_origin_wick',current)
                    node['attempts'].append(dict(known_index=current,status='suppressed_origin',relations=proof))
                    ledger.append(dict(action='origin_reclassified',node_id=ident,known_index=current,
                                       status=node['status'],causes=proof))
                continue
            if not available:
                node.update(status='pending',reason='no_eligible_later_ordinary_confirmation')
                continue
            chosen=None;blocked=[];delayed=[]
            for option in available:
                attempt_count+=1;contact=option['confirmation']
                hits=matches(contact['index'],contact['kind'],current)
                if hits:
                    blocked.extend(edge(node,h,'suppressed_confirmation_wick',current) for h in hits)
                    continue
                awaiting=unresolved_LP2(contact,current)
                if awaiting:
                    delayed.append((option,awaiting));continue
                chosen=option;break
            if chosen is None:
                node.update(status='pending',reason='pending_possible_two_bar_LP_at_confirmation' if delayed
                    else 'all_tested_later_confirmations_are_LP_pending_another')
                current_relations[ident]=blocked
                signature=(node['status'],node['reason'])
                if signature!=old_signature:
                    status='pending_LP2_resolution' if delayed else 'suppressed_confirmation'
                    node['attempts'].append(dict(known_index=current,status=status,
                        contact_indices=sorted({o['confirmation']['index'] for o in available})))
                    historical_relations.extend(deepcopy(blocked))
                    ledger.append(dict(action='await_confirmation',node_id=ident,known_index=current,reason=node['reason']))
                    if delayed:deferred+=1
                continue
            contact=chosen['confirmation'];accepted=deepcopy(source)
            accepted.update(known_index=current,known_at_ms=closed[current].open_time+DAY,
                lineage_node_id=ident,lineage_status='retained_within_PN_subset',
                provisional_for_global_origin_protection=True,
                evidence=dict(basis='causal_PN_edge_plus_non_LP_ordinary_confirmation',
                    confirmation=deepcopy(contact),prefix_checks=deepcopy(chosen['prefix_checks']),
                    context_completion_known_index=current,
                    contact_LP2_resolution_deferred=any(a['status']=='pending_LP2_resolution' for a in node['attempts']),
                    original_option_known_index=chosen['known_index'],
                    reconsideration_retimed=current>chosen['known_index'],
                    scope='earlier_currently_retained_PN_subset_only',no_selection_or_strength_vote=True))
            node.update(status='retained',reason='no_disqualifying_LP_in_current_retained_PN_subset',
                accepted_known_index=current,accepted_known_at_ms=accepted['known_at_ms'],active_parent=True,
                accepted_confirmation=deepcopy(contact))
            node.pop('suppression_known_index',None);node.pop('suppression_known_at_ms',None)
            node['attempts'].append(dict(known_index=current,status='retained',contact_index=contact['index'],contact_kind=contact['kind']))
            node['admission_history'].append(dict(known_index=current,known_at_ms=accepted['known_at_ms'],
                confirmation=deepcopy(contact),original_option_known_index=chosen['known_index'],
                valid_until_index=None,valid_until_at_ms=None))
            ledger.append(dict(action='admit_parent',node_id=ident,known_index=current,
                original_option_known_index=chosen['known_index'],contact_index=contact['index'],
                causal_retiming=current>chosen['known_index']))
            active[ident]=accepted
            _,events=scanner.historical_false_breakouts(closed,[accepted],as_of_ms=closed[-1].open_time+DAY)
            current_parent_events[ident]=events;current_relations[ident]=[]

    retained=sorted(active.values(),key=lambda p:(p['known_index'],p['index'],p['kind'],p['price']))
    relations=[edge for ident,edges in current_relations.items() for edge in edges]
    active_ids=set(active)
    assert all(n['active_parent']==(n['id'] in active_ids) for n in nodes.values())
    assert all(e['parent_scope']=='external_market_producer' or e['parent_id'] in active_ids for e in relations)
    constraints,events=scanner.historical_false_breakouts(closed,retained,as_of_ms=closed[-1].open_time+DAY) if closed else ((),[])
    for event in events:event.update(context_source='research_causally_retained_PN_subset',
        origin_status='locally_verified_PN_subset_not_global_level_proof',scope_complete_for_all_foundation_types=False)
    # The old audit-only nodes are never used as an accepted graph. Every active
    # node has an open interval whose current endpoints pass the observed roles.
    for parent in retained:
        node=nodes[parent['lineage_node_id']]
        for index,kind in [(parent['index'],parent['kind']),
                           (node['accepted_confirmation']['index'],node['accepted_confirmation']['kind'])]:
            assert not matches(index,kind,len(closed)-1),'unresolved_current_parent_conflict'
    contact_audit=[]
    for ident,profile in profiles.items():
        for contact in _ordinary_contacts(profile):
            hits=matches(contact['index'],contact['kind'],len(closed)-1)
            contact_audit.append(dict(node_id=ident,origin_index=nodes[ident]['origin']['index'],
                price=nodes[ident]['origin']['price'],contact_index=contact['index'],contact_kind=contact['kind'],
                contact_price=contact['price'],local_contact_known_index=contact['known_index'],
                role_audited_at_index=len(closed)-1,status='suppressed_LP_wick' if hits else 'ordinary_not_disqualified_within_PN_subset',
                parent_ids=sorted({p['lineage_node_id'] for p,e,w in hits}),
                historical_price_existence_not_claimed=True,not_a_selection_rejection_or_new_author_label=True))
    return dict(retained_origins=retained,constraints=constraints,events=events,
        blocked_external_late_reclassification=False,external_late_conflicts=[],
        resolved_late_role_withdrawals=revocations,causal_state_ledger=ledger,
        historical_relations=historical_relations,
        external_observed_role_count=len(external_pairs),external_ignored_events=ignored,
        proposed_retained_origins_if_combined_blocked=[],nodes=list(nodes.values()),relations=relations,
        contact_role_audit=contact_audit,deferred_LP2_options=deferred,
        replay_known_close_count=len(closed),replay_contact_attempts=attempt_count,
        current_graph_reconciled_by_observed_role_ledger=True,
        legacy_fail_closed_guard_replaced_by_explicit_temporal_replay=True,
        semantics='Research withdrawal from knowledge close; historical admissions retained, re-admissions never backdated.')


def discover_PN_lineage(bars, *, as_of_ms, external_origin_events=()):
    """Resolve this isolated PN subset, using local indices in supplied history.

    Optional external events must come from a separately verified market-only
    detector. Their observed roles are admission vetoes, not new PN ancestors.
    Pending external roles cannot admit parents. Later role evidence withdraws
    current unsupported parents from its observed close; the decision ledger
    preserves historical admissions. This is an isolated research semantics.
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
    return dict(schema='research_historical_PN_lineage_temporal_replay_v2', as_of_ms=as_of_ms, closed_count=len(closed),
        history_window='all_supplied_closed_D1_local_indices', **resolved,
        diagnostics=dict(source_local_origin_count=len(local['origins']),
            source_PN_edge_count=len(local['PN_candidates']), source_pending_count=len(local['pending_candidates']),
            counts=counts, verified_contact_options=len(options), rejected_prefix_proposals=rejected,
            processing='closed_time_ledger_with_causal_reconsideration_no_same_time_parent_veto',
            finite_bound=dict(nodes=len(local['PN_candidates']), contact_attempts_at_most=len(closed)*len(options),
                              admitted_parent_intervals_at_most=len(closed)*len(local['PN_candidates']),
                              withdrawals_at_most=len(closed)*len(local['PN_candidates'])),
            DAG_verified=True, no_author_prices_or_labels=True,
            pre_PN_contact_audit_is_retrospective_not_an_earlier_origin_claim=True,
            earliest_availability_not_claimed=True),
        production_promoted=False, global_foundation_scope_complete=False,
        excluded_from_scope=['independent_non_PN_stops','limit_origins','mirror_origins',
                             'working_neighbor_selection','global_origin_retirement'])
