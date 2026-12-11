"""Standalone observer: delayed group admission and a verified internal transition.

This does not alter native admission, own strength, contacts, LPs, or selection.
The caller supplies separately reconstructed historical and current mirror
certificates plus a before-crossing comparison of the exact physical wick.
"""
from math import isfinite

DAY=86400000


def _identity(contact):
    return contact.get('index'),contact.get('kind'),contact.get('price')


def observe_reclaimed_boundary(rows, event, current_group, historical_mirror,
                               boundary, comparison, *, through_index):
    result=dict(schema='delayed_mirror_internal_transition_observer_v1',supported=False,
        native_consumer_connected=False,own_strength_changed=False,formation_existence_changed=False,
        author_universal_rule=False,causal_exclusivity_proved=False)
    def refuse(reason):return dict(result,reason=reason)
    if not all(isinstance(x,dict) for x in (event,current_group,historical_mirror,boundary,comparison)):
        return refuse('missing_independent_proofs')
    contact,kind=event.get('index'),event.get('kind')
    if (type(contact) is not int or kind not in ('H','L') or not 0<=contact<len(rows)
        or type(through_index) is not int or not contact<=through_index<len(rows)
        or event.get('role') not in ('touch','near_touch') or event.get('confirms_level') is not True
        or event.get('entry_context_only') or event.get('contact_rule')!='close_wick'
        or event.get('consumer_scope')!='independent_mirror_pair_only_after_complete_formation'):
        return refuse('not_a_verified_delayed_mirror_contact')
    physical_price=rows[contact]['high' if kind=='H' else 'low']
    if (event.get('price')!=physical_price or event.get('own_geometry_known_index')!=contact
        or type(event.get('known_index')) is not int or event['known_index']<=contact):
        return refuse('physical_contact_or_delayed_clock_missing')
    group=current_group.get('formation_group',{});endpoint=current_group.get('technical_price_endpoint',{})
    current_known=group.get('known_index')
    if (current_group.get('schema')!='independent_ordinary_mirror_formation_v1'
        or current_group.get('existence_admission') is not True
        or type(current_known) is not int or not contact<current_known<len(rows)
        or type(endpoint.get('index')) is not int or endpoint['index']<=contact or event['known_index']!=current_known
        or group.get('known_at_ms')!=rows[current_known]['open_time_ms']+DAY):
        return refuse('current_group_delayed_admission_not_bound')
    if (historical_mirror.get('schema')!='research_own_ordinary_mirror_witness_v1'
        or historical_mirror.get('origin_index')!=contact
        or historical_mirror.get('origin_kind')!=kind or historical_mirror.get('price')!=physical_price
        or historical_mirror.get('fresh_prefix_validated') is not True
        or type(historical_mirror.get('known_index')) is not int
        or historical_mirror['known_index']<contact
        or historical_mirror['known_index']>=len(rows)
        or historical_mirror.get('known_at_ms')!=rows[historical_mirror['known_index']]['open_time_ms']+DAY):
        return refuse('historical_physical_wick_mirror_not_proved')
    shared=[a for a in historical_mirror.get('contacts',[]) for b in group.get('contacts',[])
            if _identity(a)==_identity(b) and a['index']<contact and a['kind']!=kind]
    if not shared:return refuse('no_exact_shared_prior_mirror_endpoint')
    q=boundary.get('price');known=boundary.get('known_index');origin=boundary.get('origin_index')
    proof_indices=boundary.get('proof_indices',[])
    cutoff=comparison.get('cutoff')
    if (type(q) not in (int,float) or not isfinite(q) or q<=0
        or type(cutoff) is not int or not contact<cutoff<len(rows)
        or type(origin) is not int or type(known) is not int or not 0<=origin<=known<cutoff
        or boundary.get('source_closed_count')!=cutoff or boundary.get('verification_known_index')!=cutoff-1
        or boundary.get('known_at_ms')!=rows[known]['open_time_ms']+DAY
        or not proof_indices or any(type(i) is not int or not 0<=i<=known for i in proof_indices)
        or historical_mirror['known_index']>=cutoff):
        return refuse('boundary_or_historical_clock_not_before_transition')
    left=comparison.get('subject',{});right=comparison.get('boundary',{})
    identity=left.get('identity',{});bidentity=right.get('identity',{})
    if (comparison.get('supported') is not True or comparison.get('status')!='supported'
        or comparison.get('as_of_ms')!=rows[cutoff]['open_time_ms']
        or identity.get('origin_index')!=contact or identity.get('kind')!=kind or identity.get('price')!=physical_price
        or bidentity.get('origin_index')!=origin or bidentity.get('price')!=q
        or left.get('cutoff')!=cutoff or right.get('cutoff')!=cutoff
        or left.get('status')!='available' or right.get('status')!='available'
        or type(left.get('score')) not in (int,float) or type(right.get('score')) not in (int,float)
        or not isfinite(left['score']) or not isfinite(right['score']) or right['score']<=left['score']):
        return refuse('no_stronger_boundary_against_exact_historical_identity')
    direction=1 if kind=='L' else -1
    if direction*(q-physical_price)<=0:return refuse('boundary_not_in_departure_direction')
    first_cross=next((i for i in range(contact+1,min(through_index+1,len(rows)))
        if direction*(rows[i-1]['close']-q)<=0 and direction*(rows[i]['close']-q)>0),None)
    if first_cross!=cutoff:return refuse('comparison_not_bound_to_first_internal_crossing')
    reclaim=next((i for i in range(first_cross+1,through_index+1)
        if direction*(rows[i]['close']-q)<0),None)
    if reclaim is None:return refuse('no_closed_reclaim_yet')
    available=max(reclaim,current_known,event['known_index'])
    if available>through_index:
        return dict(result,reason='transition_known_but_current_group_not_available_yet',
            physical_crossing_index=first_cross,physical_reclaim_index=reclaim,available_index=available)
    return dict(result,supported=True,reason='verified_historical_cross_reclaim_linked_to_later_mirror_group',
        physical_contact_index=contact,physical_contact_price=physical_price,
        eventual_group_price=current_group['price'],physical_crossing_index=first_cross,
        physical_reclaim_index=reclaim,available_index=available,
        available_at_ms=rows[available]['open_time_ms']+DAY,
        historical_comparison_known_index=cutoff-1,
        shared_prior_contacts=[{k:a[k] for k in ('index','kind','price')} for a in shared],
        native_action_proposal='stop_continuing_this_old_episode_from_available_index_keep_existing_closed_best',
        provenance_bridge_only=True,consumer_change_authorized=False)
