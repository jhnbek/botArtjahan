"""Subtractive quality review of an already admitted current mirror group.

Engineering hypothesis, not historical admission or trading authorization.
Historical own-line geometry is observed while every foreign role remains in
its source record. Only an existing current native ordinary event can consume
this negative adjustment. It never creates a contact, formation, or own score.
"""
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from math import isfinite

from .historical_second_crossing import _rebase, _priority_valid, crossing_sequence

DAY=86400000
ROUTE='current_mirror_reaction_retrospective_second_cross_quality'


def fingerprint(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def current_scope(rows,event,context,profile,evaluation_closed_count):
    """Bind current consumption; this does not assert historical discovery."""
    if not all(isinstance(v,dict) for v in (event,context,profile)):
        return None
    i,k=event.get('index'),event.get('kind')
    cert=profile.get('independent_mirror_formation',{})
    endpoint=cert.get('technical_price_endpoint',{})
    group=cert.get('formation_group',{})
    origin,kind,price=profile.get('bsu_index'),profile.get('kind'),profile.get('price')
    known=group.get('known_index')
    if (type(evaluation_closed_count) is not int or not 0<evaluation_closed_count<=len(rows)
        or type(i) is not int or type(origin) is not int or type(known) is not int
        or k not in ('H','L') or kind not in ('H','L')
        or not 0<=origin<=known<=i<evaluation_closed_count-1
        or price!=rows[origin]['high' if kind=='H' else 'low']
        or endpoint.get('index')!=origin or endpoint.get('kind')!=kind or endpoint.get('price')!=price
        or cert.get('price')!=price or cert.get('existence_admission') is not True
        or cert.get('schema')!='independent_ordinary_mirror_formation_v1'
        or group.get('known_at_ms')!=rows[known]['open_time_ms']+DAY
        or profile.get('mirror_pair_current_ordinary_scope',{}).get('all_endpoints_ordinary') is not True
        or event not in profile.get('events',[])
        or event.get('role') not in ('touch','near_touch') or event.get('confirms_level') is not True
        or event.get('entry_context_only') or event.get('contact_rule')!='close_wick'
        or event.get('price')!=rows[i]['high' if k=='H' else 'low']
        or event.get('known_index')!=i or event.get('own_geometry_known_index')!=i
        or event.get('consumer_scope')!='independent_mirror_pair_only_after_complete_formation'
        or context.get('basis')!='rejection_tail' or context.get('known_index')!=i
        or context.get('formation_chop') or context.get('continuation_context')
        or type(event.get('atr')) not in (int,float) or not isfinite(event['atr']) or event['atr']<=0):
        return None
    events=profile.get('events',[])
    if any((e.get('entry_context_only') or (e.get('role')=='chop' and e.get('kind')==k))
        and i in e.get('indices',[e.get('index')]) for e in events):
        return None
    contacts=group.get('contacts',[])
    if len(contacts)<2 or not any(c.get('index')==origin and c.get('kind')==kind and c.get('price')==price for c in contacts):
        return None
    for c in contacts:
        ci,ck=c.get('index'),c.get('kind')
        if (type(ci) is not int or ck not in ('H','L') or not 0<=ci<=known
            or c.get('price')!=rows[ci]['high' if ck=='H' else 'low']
            or c.get('known_index')!=ci or c.get('role') not in ('touch','near_touch')):
            return None
    return dict(identity=dict(origin_index=origin,kind=kind,price=price),
        current_group=deepcopy(cert),event=deepcopy(event),
        context={a:deepcopy(b) for a,b in context.items() if a not in ('index','kind')},
        current_pair_scope=deepcopy(profile['mirror_pair_current_ordinary_scope']),
        endpoint_and_contact_coincide=origin==i,
        later_contact_certificates=[deepcopy(p) for p in profile.get('later_ordinary_contact_certificates',[])
            if p.get('contact',{}).get('index')==i and p.get('contact',{}).get('kind')==k],
        evaluation_closed_count=evaluation_closed_count,evaluation_known_index=evaluation_closed_count-1,
        geometry_known_index=known,earliest_historical_group_admission_index=None)


def own_contact_evidence(late,event,profile):
    """Fresh own geometry with manual constraints; foreign facts stay separate.

    This is necessary geometric evidence only. It cannot authorize an ordinary
    contact in the guarded historical profile or supply positive strength.
    """
    from . import level_discovery as d,level_structure as g
    from .independent_mirror_certificate import own_geometry_params
    contact=event['index'];count=contact+1
    frame=late.guarded_prefix(count)
    if frame is None:return None
    params,atrs=frame;bars=late.owner.full[:count]
    origin,kind,price=profile['bsu_index'],profile['kind'],profile['price']
    own=g.level_profile(bars,price,origin,kind,own_geometry_params(params),atrs)
    forbidden={(j,e.get('kind')) for e in own['events']
        if e.get('entry_context_only') or e.get('role')=='chop' for j in e.get('indices',[e['index']])}
    match=next((e for e in own['events'] if e['index']==contact and e['kind']==event['kind']
        and e['price']==event['price'] and e.get('role') in ('touch','near_touch')
        and e.get('confirms_level') is True and not e.get('entry_context_only')
        and e.get('known_index')==contact and e.get('contact_rule')=='close_wick'
        and (contact,event['kind']) not in forbidden),None)
    if match is None:return None
    guarded=g.level_profile(bars,price,origin,kind,params,atrs)
    native_events=[deepcopy(e) for e in guarded['events'] if e['index']==contact]
    return dict(schema='closed_own_contact_geometry_for_negative_quality_only_v1',
        verified=True,source_closed_count=count,known_index=contact,
        known_at_ms=bars[contact].open_time+DAY,
        subject_identity=dict(origin_index=origin,kind=kind,price=price),
        event=deepcopy(match),native_guarded_contact_events=native_events,
        historical_native_ordinary=any(e.get('confirms_level') is True and not e.get('entry_context_only') for e in native_events),
        native_foreign_roles_modified=False,historical_ordinary_admission_authorized=False,
        positive_strength_authorized=False,manual_constraints_retained=True,
        own_geometry_scope='independent_quote_geometry_only',
        guarded_parameter_sha256=fingerprint(asdict(late.guarded_discovery_params[count])),
        prefix_ohlc_sha256=fingerprint([[b.open_time,b.open,b.high,b.low,b.close] for b in bars]))


def contract(rows,scope,own,first_boundary,first_priority,first_dependencies,
             second_boundary,second_priority,second_dependencies,*,last,close_near_atr):
    result=dict(schema='current_late_mirror_retrospective_quality_contract_v1',accepted=False,
        route=ROUTE,engineering_hypothesis=True,negative_quality_only=True,
        positive_strength_authorized=False,historical_ordinary_admission_authorized=False,
        historical_group_admission_established=False,entry_permission=False,
        own_strength_changed=False,contact_roles_changed=False,formation_existence_changed=False)
    def refuse(reason):return dict(result,reason=reason)
    if not isinstance(scope,dict) or not isinstance(own,dict):return refuse('missing_current_scope_or_own_geometry')
    event=scope.get('event',{});subject=scope.get('identity',{})
    i,k=event.get('index'),event.get('kind')
    count=scope.get('evaluation_closed_count')
    if (type(i) is not int or type(last) is not int or type(count) is not int
        or not 0<=i<last<count<=len(rows) or k not in ('H','L')
        or scope.get('evaluation_known_index')!=count-1
        or scope.get('earliest_historical_group_admission_index') is not None):
        return refuse('invalid_evaluation_clock')
    scope_profile=dict(bsu_index=subject.get('origin_index'),kind=subject.get('kind'),price=subject.get('price'),
        independent_mirror_formation=scope.get('current_group'),
        mirror_pair_current_ordinary_scope=scope.get('current_pair_scope'),events=[event],
        later_ordinary_contact_certificates=scope.get('later_contact_certificates',[]))
    if current_scope(rows,event,scope.get('context'),scope_profile,count)!=scope:
        return refuse('invalid_current_admitted_scope')
    e=own.get('event',{})
    if (own.get('schema')!='closed_own_contact_geometry_for_negative_quality_only_v1'
        or own.get('verified') is not True or own.get('source_closed_count')!=i+1
        or own.get('known_index')!=i or own.get('known_at_ms')!=rows[i]['open_time_ms']+DAY
        or own.get('subject_identity')!=subject or own.get('native_foreign_roles_modified') is not False
        or own.get('historical_ordinary_admission_authorized') is not False
        or own.get('positive_strength_authorized') is not False or own.get('manual_constraints_retained') is not True
        or any(e.get(field)!=event.get(field) for field in ('index','kind','price','atr','contact_rule'))
        or e.get('known_index')!=i or e.get('role') not in ('touch','near_touch')
        or e.get('confirms_level') is not True or e.get('entry_context_only')
        or e.get('price')!=rows[i]['high' if k=='H' else 'low']
        or own.get('prefix_ohlc_sha256')!=fingerprint([[r['open_time_ms'],r['open'],r['high'],r['low'],r['close']] for r in rows[:i+1]])):
        return refuse('invalid_own_geometry_negative_scope')
    if not all(isinstance(b,dict) for b in (first_boundary,second_boundary)):
        return refuse('missing_boundary_proof')
    if any(first_boundary.get(f)!=second_boundary.get(f) for f in ('origin_index','origin_kind','price')):
        return refuse('different_boundaries')
    q=first_boundary.get('price');direction=1 if k=='L' else -1
    if type(q) not in (int,float) or direction*(q-subject['price'])<=0 or direction*(q-event['price'])<=0:
        return refuse('boundary_not_in_departure_direction')
    sequence=crossing_sequence(rows,i,last,k,q)
    if sequence is None:return refuse('no_closed_cross_reclaim_second_cross')
    for cutoff,boundary,priority,dependency in (
        (sequence['first_cross'],first_boundary,first_priority,first_dependencies),
        (sequence['second_cross'],second_boundary,second_priority,second_dependencies)):
        if not _priority_valid(rows,subject,boundary,priority,cutoff):return refuse('missing_prior_closed_priority')
        if i in boundary['proof_indices']:return refuse('boundary_uses_disputed_contact')
        if not isinstance(dependency,list) or any(d.get('dependent') is not False for d in dependency):
            return refuse('dependent_or_unchecked_boundary_quality')
        expected=boundary.get('native_boundary_qualification',{}).get('evidence',[])
        for evidence in expected:
            if evidence.get('kind')=='native_ordinary_departure' and not any(
                d.get('subject')==subject and d.get('candidate_price')==q
                and d.get('start')==evidence['indices'][0]
                and d.get('end')==evidence.get('reaction_end_index',evidence['known_index']) for d in dependency):
                return refuse('boundary_quality_dependency_proof_missing')
    from .breakout_path import observe_next_close_cross
    observations=[]
    for cross,boundary in ((sequence['first_cross'],first_boundary),(sequence['second_cross'],second_boundary)):
        found=observe_next_close_cross(rows[:cross+1],cross-1,k,subject['price'],event['atr'],[boundary],close_near_atr)
        eligible=[o for o in found if o['eligible_for_attribution_review']]
        if not eligible:return refuse('cross_fails_existing_proximity_contract')
        observations.append(eligible[0])
    return dict(result,accepted=True,reason='current_ordinary_contact_path_reenters_stronger_prior_boundary',
        scope=deepcopy(scope),own_contact=deepcopy(own),first_boundary=deepcopy(first_boundary),
        first_priority=deepcopy(first_priority),first_dependencies=deepcopy(first_dependencies),
        second_boundary=deepcopy(second_boundary),second_priority=deepcopy(second_priority),
        second_dependencies=deepcopy(second_dependencies),sequence=sequence,last_index=last,
        first_observation=observations[0],second_observation=observations[1],existing_close_near_atr=close_near_atr)


def partition(rows,proof,last,atr,excluded):
    if not isinstance(proof,dict) or not proof.get('accepted'):return None
    fresh=contract(rows,*(proof[k] for k in ('scope','own_contact','first_boundary','first_priority','first_dependencies',
        'second_boundary','second_priority','second_dependencies')),last=proof['last_index'],close_near_atr=proof['existing_close_near_atr'])
    if fresh!=proof:return None
    event=proof['scope']['event'];i,k=event['index'],event['kind'];second=proof['sequence']['second_cross']
    if type(last) is not int or not second<=last<=proof['last_index'] or atr!=event['atr']:return None
    direction=1 if k=='L' else -1;q=proof['second_boundary']['price'];price=proof['scope']['identity']['price']
    reclaim=next((j for j in range(second+1,last+1) if direction*(rows[j]['close']-q)<0),None)
    metadata=dict(route=ROUTE,engineering_hypothesis=True,historical_transition_known_index=second,
        current_evaluation_known_index=proof['scope']['evaluation_known_index'],negative_quality_only=True,
        own_strength_changed=False,contact_roles_changed=False,formation_existence_changed=False,
        historical_group_admission_established=False,entry_permission=False)
    if reclaim is not None:return dict(metadata,terminate_old_episode=True,reclaim_index=reclaim,known_index=reclaim,known_at_ms=rows[reclaim]['open_time_ms']+DAY)
    from .breakout_path import breakout_path_partition
    base=breakout_path_partition(rows,i,last,k,price,atr,None,excluded)
    suffix=breakout_path_partition(rows,second-1,last,k,price,atr,proof['second_observation'],{j:v for j,v in excluded.items() if j>=second})
    if not suffix['applied']:return None
    gains={s['index']:s['breakout_excluded_positive_gain'] for s in suffix['steps'] if s['index']>=second}
    for step in base['steps']:step['breakout_excluded_positive_gain']=gains.get(step['index'],0.)
    gain=sum(gains.values());displacement=max(0.,base['base_displacement']-gain);path=max(0.,base['base_path']-gain)
    return dict(base,**metadata,applied=True,refusals=[],breakout_excluded_positive_gain=gain,
        native_contact_and_strength_decisions_unchanged=False,
        adjusted_displacement=displacement,adjusted_path=path,adjusted_distance_atr=displacement/atr,
        adjusted_efficiency=displacement/path if path else 0.,preserved_through_index=second-1)


def prepare(late,event,context,profile,reaction_bars):
    from .detector_prototype import BREAKOUT_CLOSE_NEAR_LEVEL_ATR
    from .witness_dependency import filter_dependent_qualification
    rows,bars,offset=late.owner.rows,late.owner.full,late.owner.offset
    event,context,profile=(_rebase(x,offset) for x in (event,context,profile))
    scope=current_scope(rows,event,context,profile,len(rows))
    if scope is None:return dict(accepted=False,reason='not_current_formed_ordinary_tail')
    i,k=event['index'],event['kind'];end=min(len(rows)-1,i+reaction_bars);subject=scope['identity']
    proposals=[]
    for last in range(i+3,end+1):
        for seed in late.screen(last-1,k,subject['price'],event['atr']):
            seq=crossing_sequence(rows,i,last,k,seed[2])
            if seq and seq['second_cross']==last and seed[0]<seq['first_cross']:
                proposals.append((last,seed,seq))
    if not proposals:return dict(accepted=False,reason='no_cross_reclaim_recross_geometry')
    own=own_contact_evidence(late,event,profile)
    if own is None:return dict(accepted=False,reason='own_closed_geometry_not_verified')
    choices=[];refusals=[]
    for last,seed,seq in proposals:
        bs=[];ps=[];ds=[]
        for cutoff in (seq['first_cross'],last):
            candidates=late.certificates(cutoff,[seed])
            if not candidates:break
            boundary,dep=filter_dependent_qualification(late,subject,candidates[0])
            if boundary is None:break
            priority=late.priority.compare(subject,boundary,cutoff=cutoff,guarded_params=late.guarded_discovery_params[cutoff])
            if not priority['supported']:break
            bs.append(boundary);ps.append(priority);ds.append(dep)
        if len(bs)!=2:
            refusals.append(dict(seed=seed,sequence=seq,reason='two_independent_stronger_prior_boundaries_not_proved'));continue
        ticket=contract(rows,scope,own,bs[0],ps[0],ds[0],bs[1],ps[1],ds[1],last=end,close_near_atr=BREAKOUT_CLOSE_NEAR_LEVEL_ATR)
        if ticket['accepted']:choices.append(ticket)
        else:refusals.append(dict(seed=seed,sequence=seq,reason=ticket['reason']))
    if not choices:return dict(accepted=False,reason='no_eligible_retrospective_late_path',refusals=refusals)
    selected=min(choices,key=lambda c:(c['sequence']['second_cross'],c['second_observation']['distance_close_to_boundary_atr'],c['second_boundary']['price'],c['second_boundary']['origin_index']))
    return dict(accepted=True,contract=selected,refusals=refusals,
        clean_configuration_sha256=fingerprint(asdict(late.params)))


class CurrentMirrorReactionSubject:
    """Candidate adapter only; all previous producers and results take priority."""
    def __init__(self,base,original_subject,profile,reaction_bars):
        self.base=base;self.original_subject=original_subject;self.late=original_subject.late
        self.owner=self.late.owner;self.profile=profile;self.reaction_bars=reaction_bars
        self.origin_index=original_subject.origin_index;self.price=original_subject.price
        self.origin_kind=original_subject.origin_kind;self.offset=self.owner.offset
        self.lookup=base.lookup;self.refused=base.refused;self.prepared={};self.applied={};self.input_refusals={}
    def prepare(self,event,context,price):
        self.base.prepare(event,context,price)
        key=(event['index'],event['kind'],price)
        if key not in self.prepared:
            self.prepared[key]=(prepare(self.late,event,context,self.profile,self.reaction_bars)
                if self.identity_matches(price) else dict(accepted=False,reason='subject_profile_identity_mismatch'))
    def identity_matches(self,price):
        return (price==self.profile.get('price')==self.original_subject.price
            and self.profile.get('bsu_index')==self.original_subject.origin_index
            and self.profile.get('kind')==self.original_subject.origin_kind)
    def parameter_frames_match(self,prepared):
        if fingerprint(asdict(self.late.params))!=prepared.get('clean_configuration_sha256'):
            return False
        p=prepared['contract']
        expected={p['own_contact']['source_closed_count']:p['own_contact']['guarded_parameter_sha256'],
            p['sequence']['first_cross']:p['first_priority']['parameter_sha256'],
            p['sequence']['second_cross']:p['second_priority']['parameter_sha256']}
        return all(count in self.late.guarded_discovery_params
            and fingerprint(asdict(self.late.guarded_discovery_params[count]))==digest for count,digest in expected.items())
    def adjust(self,event,context,price,last,atr,excluded):
        old=self.base.adjust(event,context,price,last,atr,excluded)
        if old is not None:return old
        self.prepare(event,context,price);key=(event['index'],event['kind'],price);proof=self.prepared[key]
        if not proof.get('accepted'):return None
        offset=self.owner.offset
        now=current_scope(self.owner.rows,*(_rebase(x,offset) for x in (event,context,self.profile)),len(self.owner.rows))
        if not self.identity_matches(price) or now!=proof['contract']['scope'] or not self.parameter_frames_match(proof):
            self.input_refusals[key+(last,)]=dict(reason='current_consumer_input_mismatch');return None
        result=partition(self.owner.rows,proof['contract'],last+offset,atr,{j+offset:v for j,v in excluded.items()})
        if result is not None:self.applied[key+(last,)]=deepcopy(result)
        return result
