"""Retrospective ordinary-mirror reaction partition after cross/reclaim/recross.

This bounded engineering hypothesis reuses native boundary qualification, own
priority and positive-step partition policy. It changes no contacts, formation,
own comparative score, price spacing, numeric coefficients or entry permission.
The current group's evaluation time is distinct from the historical transition
time. Geometric completion is not earliest historical discovery admission.
"""
from copy import deepcopy
from math import isfinite

DAY = 86400000
ROUTE = 'historical_mirror_contact_second_crossing_priority'


def _contact_key(contact):
    return contact.get('index'), contact.get('kind'), contact.get('price')


def _rebase(value, offset, key=''):
    if isinstance(value, dict):
        return {k: _rebase(v, offset, k) for k, v in value.items()}
    if isinstance(value, list):
        return [_rebase(v, offset, 'index' if key == 'indices' or key.endswith('_indices') else key)
                for v in value]
    if type(value) is int and (key == 'index' or key.endswith('_index')):
        return value + offset
    return value


def crossing_sequence(rows, contact, end, kind, boundary_price):
    """First directional close-cross, first strict reclaim, first recross."""
    direction = 1 if kind == 'L' else -1
    first = next((i for i in range(contact + 1, end + 1)
        if direction * (rows[i-1]['close']-boundary_price) <= 0
        and direction * (rows[i]['close']-boundary_price) > 0), None)
    if first is None:
        return None
    reclaim = next((i for i in range(first + 1, end + 1)
        if direction * (rows[i]['close']-boundary_price) < 0), None)
    if reclaim is None:
        return None
    second = next((i for i in range(reclaim + 1, end + 1)
        if direction * (rows[i-1]['close']-boundary_price) <= 0
        and direction * (rows[i]['close']-boundary_price) > 0), None)
    return dict(first_cross=first, reclaim=reclaim, second_cross=second) if second is not None else None


def _priority_valid(rows, physical, boundary, comparison, cutoff):
    """A native qualification/score proof on the exact preceding closed frame."""
    if not isinstance(boundary, dict) or not isinstance(comparison, dict):
        return False
    origin, kind, price = (boundary.get(k) for k in ('origin_index', 'origin_kind', 'price'))
    known = boundary.get('known_index')
    indices = boundary.get('proof_indices')
    if (type(origin) is not int or type(known) is not int or kind not in ('H', 'L')
            or not 0 <= origin <= known < cutoff <= len(rows)
            or price != rows[origin]['high' if kind == 'H' else 'low']
            or boundary.get('known_at_ms') != rows[known]['open_time_ms']+DAY
            or boundary.get('source_closed_count') != cutoff
            or boundary.get('verification_known_index') != cutoff-1
            or not isinstance(indices, list) or origin not in indices
            or any(type(i) is not int or not 0 <= i <= known for i in indices)
            or physical['origin_index'] in indices
            or boundary.get('native_boundary_qualification', {}).get('qualified') is not True):
        return False
    if (comparison.get('supported') is not True or comparison.get('status') != 'supported'
            or comparison.get('cutoff') != cutoff
            or comparison.get('as_of_ms') != rows[cutoff-1]['open_time_ms']+DAY):
        return False
    left, right = comparison.get('subject', {}), comparison.get('boundary', {})
    expected = [(left, physical), (right, dict(origin_index=origin, kind=kind, price=price))]
    for view, identity in expected:
        supplied = view.get('identity', {})
        if (view.get('status') != 'available' or view.get('cutoff') != cutoff
                or view.get('as_of_ms') != comparison['as_of_ms']
                or any(supplied.get(k) != identity[k] for k in ('origin_index', 'kind', 'price'))
                or supplied.get('origin_time_ms') != rows[identity['origin_index']]['open_time_ms']
                or type(view.get('score')) not in (int, float) or not isfinite(view['score'])):
            return False
    proof = comparison.get('proof_clock', {})
    return (right['score'] > left['score']
        and all(proof.get(k) == boundary[k] for k in
                ('known_index', 'known_at_ms', 'source_closed_count', 'verification_known_index', 'proof_indices')))


def transition_contract(rows, event, context, current_group, historical_mirror,
                        first_boundary, first_priority, second_boundary, second_priority,
                        *, evaluation_closed_count, reaction_last_index, close_near_atr):
    """Bind dated identities, two prior comparisons and one closed path pattern."""
    result = dict(schema='historical_second_crossing_contract_v1', accepted=False,
        route=ROUTE, engineering_causal_hypothesis=True, exclusive_cause_required=False,
        exclusive_cause_proved=False, entry_permission=False,
        historical_candidate_admission_established=False, own_strength_changed=False,
        contact_roles_changed=False, formation_existence_changed=False)
    def refuse(reason):
        return dict(result, reason=reason)
    if not all(isinstance(v, dict) for v in (event, context, current_group, historical_mirror)):
        return refuse('missing_typed_mirror_contact_proof')
    contact, kind = event.get('index'), event.get('kind')
    if (type(evaluation_closed_count) is not int or not 0 < evaluation_closed_count <= len(rows)
            or type(contact) is not int or kind not in ('H', 'L')
            or type(reaction_last_index) is not int
            or not 0 <= contact < reaction_last_index < evaluation_closed_count
            or event.get('role') not in ('touch', 'near_touch')
            or event.get('confirms_level') is not True or event.get('entry_context_only')
            or event.get('contact_rule') != 'close_wick'
            or event.get('own_geometry_known_index') != contact
            or event.get('consumer_scope') != 'independent_mirror_pair_only_after_complete_formation'
            or context.get('basis') != 'rejection_tail'
            or context.get('formation_chop') or context.get('continuation_context')
            or type(event.get('atr')) not in (int, float) or not isfinite(event['atr']) or event['atr'] <= 0):
        return refuse('ineligible_historical_ordinary_contact')
    physical_price = rows[contact]['high' if kind == 'H' else 'low']
    if event.get('price') != physical_price:
        return refuse('historical_contact_is_not_actual_wick')
    group = current_group.get('formation_group', {})
    endpoint = current_group.get('technical_price_endpoint', {})
    geometric_known = group.get('known_index')
    current_origin = endpoint.get('index')
    if (current_group.get('schema') != 'independent_ordinary_mirror_formation_v1'
            or current_group.get('existence_admission') is not True
            or type(current_origin) is not int or not contact < current_origin < evaluation_closed_count
            or endpoint.get('kind') != kind
            or endpoint.get('price') != rows[current_origin]['high' if kind == 'H' else 'low']
            or current_group.get('price') != endpoint['price']
            or type(geometric_known) is not int or not current_origin <= geometric_known < evaluation_closed_count
            or event.get('known_index') != geometric_known or context.get('known_index') != geometric_known
            or group.get('known_at_ms') != rows[geometric_known]['open_time_ms']+DAY):
        return refuse('current_group_identity_or_geometry_clock_mismatch')
    if (historical_mirror.get('schema') != 'research_own_ordinary_mirror_witness_v1'
            or historical_mirror.get('origin_index') != contact
            or historical_mirror.get('origin_kind') != kind
            or historical_mirror.get('price') != physical_price
            or historical_mirror.get('fresh_prefix_validated') is not True
            or type(historical_mirror.get('known_index')) is not int
            or not contact <= historical_mirror['known_index'] < evaluation_closed_count
            or historical_mirror.get('known_at_ms') != rows[historical_mirror['known_index']]['open_time_ms']+DAY):
        return refuse('historical_wick_mirror_not_verified')
    shared = [a for a in historical_mirror.get('contacts', []) for b in group.get('contacts', [])
        if _contact_key(a) == _contact_key(b) and type(a.get('index')) is int and a['index'] < contact
        and a.get('kind') != kind and a.get('known_index') == a['index'] and b.get('known_index') == b['index']
        and a.get('role') in ('touch', 'near_touch') and b.get('role') in ('touch', 'near_touch')
        and a.get('contact_rule') == b.get('contact_rule') == 'close_wick'
        and a['price'] == rows[a['index']]['high' if a['kind'] == 'H' else 'low']]
    if not shared:
        return refuse('no_exact_earlier_ordinary_anchor_shared_with_current_group')
    if not isinstance(first_boundary, dict) or not isinstance(second_boundary, dict):
        return refuse('missing_two_boundary_certificates')
    if any(first_boundary.get(k) != second_boundary.get(k) for k in ('origin_index', 'origin_kind', 'price')):
        return refuse('different_boundaries_at_two_crossings')
    q = second_boundary.get('price')
    if type(q) not in (int, float) or not isfinite(q) or q <= 0:
        return refuse('invalid_boundary_price')
    direction = 1 if kind == 'L' else -1
    if direction*(q-physical_price) <= 0 or direction*(q-current_group['price']) <= 0:
        return refuse('boundary_not_in_both_departure_directions')
    sequence = crossing_sequence(rows, contact, reaction_last_index, kind, q)
    if sequence is None:
        return refuse('no_closed_cross_reclaim_second_cross')
    first, second = sequence['first_cross'], sequence['second_cross']
    physical = dict(origin_index=contact, kind=kind, price=physical_price)
    if historical_mirror['known_index'] >= first:
        return refuse('historical_mirror_not_known_before_first_cross')
    if not _priority_valid(rows, physical, first_boundary, first_priority, first):
        return refuse('first_crossing_has_no_exact_prior_priority')
    if not _priority_valid(rows, physical, second_boundary, second_priority, second):
        return refuse('second_crossing_has_no_exact_prior_priority')
    from .breakout_path import observe_next_close_cross
    first_observations = observe_next_close_cross(rows[:first+1], first-1, kind,
        physical_price, event['atr'], [first_boundary], close_near_atr)
    first_eligible = [o for o in first_observations if o['eligible_for_attribution_review']]
    if not first_eligible:
        return refuse('first_crossing_fails_existing_next_close_proximity_contract')
    observations = observe_next_close_cross(rows[:second+1], second-1, kind,
        current_group['price'], event['atr'], [second_boundary], close_near_atr)
    eligible = [o for o in observations if o['eligible_for_attribution_review']]
    if not eligible:
        return refuse('second_crossing_fails_existing_next_close_proximity_contract')
    return dict(result, accepted=True, reason='dated_mirror_bridge_and_stronger_boundary_before_both_crossings',
        physical_identity=physical, current_identity=dict(origin_index=current_origin, kind=kind, price=current_group['price']),
        current_group_geometry_known_index=geometric_known,
        evaluation_closed_count=evaluation_closed_count,
        evaluation_known_index=evaluation_closed_count-1,
        evaluation_known_at_ms=rows[evaluation_closed_count-1]['open_time_ms']+DAY,
        reaction_last_index=reaction_last_index,
        historical_transition_known_index=second,
        historical_transition_known_at_ms=rows[second]['open_time_ms']+DAY,
        earliest_current_group_admission_index=None,
        shared_prior_contacts=deepcopy(shared), sequence=sequence,
        first_boundary=deepcopy(first_boundary), first_priority=deepcopy(first_priority),
        second_boundary=deepcopy(second_boundary), second_priority=deepcopy(second_priority),
        first_close_observation=first_eligible[0], second_close_observation=eligible[0],
        historical_mirror=deepcopy(historical_mirror), current_group=deepcopy(current_group),
        event=deepcopy(event), context=deepcopy(context), existing_close_near_atr=close_near_atr)


def partition_after_second_crossing(rows, contract, last_index, atr, already_excluded=None):
    """Reuse existing positive-step partition; retain the entire earlier path."""
    if not isinstance(contract, dict) or contract.get('accepted') is not True:
        return None
    # Revalidate the ticket, including both physical identities and proof clocks.
    fresh = transition_contract(rows, contract['event'], contract['context'], contract['current_group'],
        contract['historical_mirror'], contract['first_boundary'], contract['first_priority'],
        contract['second_boundary'], contract['second_priority'],
        evaluation_closed_count=contract['evaluation_closed_count'],
        reaction_last_index=contract['reaction_last_index'], close_near_atr=contract['existing_close_near_atr'])
    if not fresh.get('accepted') or fresh != contract:
        return None
    contact = contract['physical_identity']['origin_index']
    second = contract['sequence']['second_cross']
    if (type(last_index) is not int or not second <= last_index <= contract['reaction_last_index']
            or atr != contract['event']['atr']):
        return None
    kind = contract['physical_identity']['kind']
    price = contract['current_identity']['price']
    boundary = contract['second_boundary']['price']
    direction = 1 if kind == 'L' else -1
    reclaim = next((i for i in range(second+1, last_index+1)
        if direction*(rows[i]['close']-boundary) < 0), None)
    metadata = dict(route=ROUTE, engineering_causal_hypothesis=True,
        historical_transition_known_index=second,
        current_evaluation_known_index=contract['evaluation_known_index'],
        actual_historical_candidate_availability_established=False,
        earliest_historical_entry_authorized=False,
        physical_identity=deepcopy(contract['physical_identity']), current_identity=deepcopy(contract['current_identity']))
    if reclaim is not None:
        return dict(metadata, terminate_old_episode=True, reclaim_index=reclaim,
            known_index=reclaim, known_at_ms=rows[reclaim]['open_time_ms']+DAY)
    from .breakout_path import breakout_path_partition
    supplied = already_excluded or {}
    base = breakout_path_partition(rows, contact, last_index, kind, price, atr, None, supplied)
    suffix = breakout_path_partition(rows, second-1, last_index, kind, price, atr,
        contract['second_close_observation'], {i:v for i,v in supplied.items() if i >= second})
    if not suffix['applied']:
        return None
    gains = {step['index']:step['breakout_excluded_positive_gain'] for step in suffix['steps'] if step['index'] >= second}
    for step in base['steps']:
        step['breakout_excluded_positive_gain'] = gains.get(step['index'], 0.)
    gain = sum(gains.values())
    displacement = max(0., base['base_displacement']-gain)
    path = max(0., base['base_path']-gain)
    base.update(metadata, applied=True, refusals=[], breakout_excluded_positive_gain=gain,
        adjusted_displacement=displacement, adjusted_path=path, adjusted_distance_atr=displacement/atr,
        adjusted_efficiency=displacement/path if path else 0.,
        applied_breakout_gain_is_engineering_experiment=True,
        native_contact_and_strength_decisions_unchanged=False,
        native_contacts_unchanged=True, native_reaction_strength_partitioned=True,
        preserved_path_through_index=second-1, positive_partition_starts_index=second,
        contact_roles_changed=False, own_strength_changed=False, formation_existence_changed=False)
    return base


def prepare_transition(late, event, context, profile, *, reaction_bars):
    """Generic producer over the bounded reaction window; no saved labels/quotes."""
    from . import level_discovery as d, level_structure as g
    from .witness_dependency import filter_dependent_qualification
    from .detector_prototype import BREAKOUT_CLOSE_NEAR_LEVEL_ATR
    from own_mirror_foundation import find_own_mirror
    rows, bars, offset = late.owner.rows, late.owner.full, late.owner.offset
    event, context = _rebase(event, offset), _rebase(context, offset)
    current_group = _rebase(profile.get('independent_mirror_formation', {}), offset)
    contact, kind = event.get('index'), event.get('kind')
    endpoint = current_group.get('technical_price_endpoint', {})
    if (type(contact) is not int or kind not in ('H', 'L') or not 0 <= contact < len(bars)
            or type(endpoint.get('index')) is not int or contact >= endpoint['index']
            or type(reaction_bars) is not int or reaction_bars <= 0
            or event.get('consumer_scope') != 'independent_mirror_pair_only_after_complete_formation'
            or not isinstance(context, dict) or context.get('basis') != 'rejection_tail'):
        return dict(accepted=False, reason='not_a_preorigin_delayed_ordinary_mirror_contact')
    physical_price = rows[contact]['high' if kind == 'H' else 'low']
    physical = dict(origin_index=contact, kind=kind, price=physical_price)
    end = min(len(bars)-1, contact+reaction_bars)
    anchors = [c for c in current_group.get('formation_group', {}).get('contacts', [])
        if type(c.get('index')) is int and c['index'] < contact and c.get('kind') != kind]
    if not anchors:
        return dict(accepted=False, reason='current_group_has_no_earlier_shared_anchor_candidate')
    refusals=[]; choices=[]; proposals=[]
    # Screen only second-cross geometries. Full PN runs are requested only for
    # two dated frames of an actual cross/reclaim/recross candidate.
    for last in range(contact+3, end+1):
        for seed in late.screen(last-1, kind, physical_price, event['atr']):
            seq=crossing_sequence(rows, contact, last, kind, seed[2])
            if seq is not None and seq['second_cross']==last and seed[0] < seq['first_cross']:
                proposals.append((last, seed, seq))
    for last, seed, seq in proposals:
        first=seq['first_cross']
        first_frame=late.guarded_prefix(first)
        second_frame=late.guarded_prefix(last)
        if first_frame is None or second_frame is None:
            refusals.append(dict(sequence=seq,reason='missing_fresh_PN_frame'));continue
        native=g.level_profile(bars[:first],physical_price,contact,kind,*first_frame)
        historical=None
        for anchor in anchors:
            proposal=deepcopy(native)
            proposal['events']=[e for e in proposal['events'] if not e.get('confirms_level') or e['index'] in (anchor['index'],contact)]
            witness=find_own_mirror(bars[:first],dict(price=physical_price,bsu_index=contact,bsu_time=g.time_of(bars[contact])),proposal,*first_frame)
            if witness and any(_contact_key(c)==_contact_key(anchor) for c in witness['contacts']):
                historical=witness;break
        if historical is None:
            refusals.append(dict(sequence=seq,reason='physical_wick_shared_anchor_not_ordinary_on_prior_prefix'));continue
        boundaries=[]; priorities=[]; dependencies=[]
        for cutoff in (first,last):
            candidates=late.certificates(cutoff,[seed])
            if not candidates:break
            boundary,review=filter_dependent_qualification(late,physical,candidates[0])
            if boundary is None:break
            priority=late.priority.compare(physical,boundary,cutoff=cutoff,
                guarded_params=late.guarded_discovery_params[cutoff])
            if not priority['supported']:break
            boundaries.append(boundary);priorities.append(priority);dependencies.append(review)
        if len(boundaries)!=2:
            refusals.append(dict(sequence=seq,seed=seed,reason='no_independent_stronger_boundary_at_both_crossings'));continue
        contract=transition_contract(rows,event,context,current_group,historical,
            boundaries[0],priorities[0],boundaries[1],priorities[1],
            evaluation_closed_count=len(bars),reaction_last_index=end,
            close_near_atr=BREAKOUT_CLOSE_NEAR_LEVEL_ATR)
        if contract['accepted']:
            choices.append(dict(contract=contract,qualification_dependency_reviews=dependencies))
        else:refusals.append(dict(sequence=seq,reason=contract['reason']))
    if not choices:
        return dict(accepted=False,reason='no_eligible_historical_second_crossing',refusals=refusals)
    selected=min(choices,key=lambda x:(x['contract']['sequence']['second_cross'],
        x['contract']['second_close_observation']['distance_close_to_boundary_atr'],
        x['contract']['second_boundary']['price'],x['contract']['second_boundary']['origin_index']))
    return dict(accepted=True,**selected,refusals=refusals)


def cached_inputs_match(contract, event, context, profile, base_subject):
    """Bind a cached proof to this consumer's current semantic inputs.

    Compare explicit dictionaries instead of an opaque fingerprint. Channel
    views add index/kind to context dictionaries; those two annotations are
    already bound by the event. Every other context field remains significant.
    This guard never replaces an existing adjacent/origin/late result.
    """
    if not all(isinstance(v, dict) for v in (contract, event, context, profile)):
        return False
    offset = base_subject.owner.offset
    current = contract.get('current_identity', {})
    if (len(base_subject.owner.full) != contract.get('evaluation_closed_count')
            or base_subject.origin_index + offset != current.get('origin_index')
            or base_subject.price != current.get('price')
            or base_subject.origin_kind != current.get('kind')
            or profile.get('bsu_index') != base_subject.origin_index
            or profile.get('price') != base_subject.price
            or profile.get('kind') != base_subject.origin_kind
            or _rebase(profile.get('independent_mirror_formation'), offset) != contract.get('current_group')
            or _rebase(event, offset) != contract.get('event')):
        return False
    normalize = lambda value: {k:v for k,v in value.items() if k not in ('index','kind')}
    if _rebase(normalize(context), offset) != normalize(contract.get('context', {})):
        return False
    # A caller cannot keep an old ordinary event while the current profile has
    # changed that contact or marked the same bar as an entry-pattern bar.
    matching = [e for e in profile.get('events', [])
        if e.get('index') == event.get('index') and e.get('kind') == event.get('kind')]
    if event not in matching:
        return False
    forbidden = {i for e in profile.get('events', []) if e.get('entry_context_only')
        for i in e.get('indices', [e.get('index')])}
    return (event['index'] not in forbidden
        and not any(e.get('role') == 'chop' for e in matching))


class HistoricalSecondCrossingSubject:
    """Optional adapter around existing origin/late/adjacent routes."""
    def __init__(self, base_subject, profile, reaction_bars):
        self.base=base_subject;self.late=base_subject.late;self.owner=base_subject.owner
        self.profile=profile;self.reaction_bars=reaction_bars;self.prepared={};self.applied={}
        self.cache_scope_refusals={}
        self.offset=self.owner.offset
        self.lookup=base_subject.lookup;self.refused=base_subject.refused

    def prepare(self,event,context,price):
        self.base.prepare(event,context,price)
        identity=(event['index'],event['kind'],price)
        if identity in self.prepared:return
        endpoint=self.profile.get('independent_mirror_formation',{}).get('technical_price_endpoint',{})
        if (price!=self.profile.get('price') or price!=self.base.price
                or self.profile.get('bsu_index')!=self.base.origin_index
                or endpoint.get('index')!=self.base.origin_index
                or endpoint.get('kind')!=self.base.origin_kind):
            self.prepared[identity]=dict(accepted=False,reason='subject_profile_identity_mismatch');return
        self.prepared[identity]=prepare_transition(self.late,event,context,self.profile,reaction_bars=self.reaction_bars)

    def adjust(self,event,context,price,last,atr,excluded):
        original=self.base.adjust(event,context,price,last,atr,excluded)
        if original is not None:return original
        self.prepare(event,context,price)
        identity=(event['index'],event['kind'],price);proof=self.prepared[identity]
        if not proof.get('accepted'):return None
        if not cached_inputs_match(proof['contract'],event,context,self.profile,self.base):
            self.cache_scope_refusals[identity+(last,)]=dict(
                reason='cached_historical_proof_does_not_match_current_consumer_inputs',
                contact_index=event['index']+self.offset,kind=event['kind'],price=price,
                evaluated_through_index=last+self.offset,entry_permission=False)
            return None
        result=partition_after_second_crossing(self.owner.rows,proof['contract'],last+self.offset,atr,
            {i+self.offset:v for i,v in excluded.items()})
        if result is not None:self.applied[identity+(last,)]=deepcopy(result)
        return result
