"""Do not bootstrap native allocation from a reaction across the same subject.

This is a bounded dependency check, not an own-strength penalty. Formation
groups remain separate; no observation here deletes a touch, LP or own score.
"""
from copy import deepcopy

DAY=86400000


def pre_start_subject_certificates(late, subject, start):
    """Use native pre-start producers, not a late quote or a positive score."""
    from .independent_strength import _own_proof_closed
    origin,kind,price=(subject[k] for k in ('origin_index','kind','price'))
    if not 0 <= origin < start:
        return []
    frame=late.guarded_prefix(start)
    if frame is None:
        return []
    prefix=late.owner.full[:start];params=late.guarded_discovery_params[start]
    result=[]
    for proof in params.research_PN_lineage_origins:
        if (proof.get('index')==origin and proof.get('kind')==kind and proof.get('price')==price
                and _own_proof_closed(proof,prefix,origin,kind,price,PN=True)):
            known=proof['known_index']
            result.append(dict(price=price,origin_index=origin,origin_kind=kind,
                known_index=known,known_at_ms=prefix[known].open_time+DAY,
                proof_indices=[origin,known],source_closed_count=start,
                verification_known_index=start-1,
                source_field='fresh_closed_native_PN_before_qualification_reaction',
                native_PN_witness=deepcopy(proof)))
    # The established guarded mirror/group route is also allowed. This does
    # not recursively apply attribution or this dependency check.
    result.extend(late.certificates(start,[(origin,kind,price)]))
    return result


def reaction_dependency(late, subject, boundary, evidence):
    start=evidence['indices'][0]
    end=evidence.get('reaction_end_index',evidence['known_index'])
    side=evidence['contact_kind'];direction=1 if side=='L' else -1
    result=dict(kind='native_quality_witness_dependency_v1',dependent=False,
        subject=deepcopy(subject),candidate_price=boundary['price'],start=start,end=end,
        observation_known_index=end,observation_known_at_ms=late.owner.full[end].open_time+DAY,
        own_strength_changed=False,formation_existence_changed=False,comparisons=[])
    bar=late.owner.full[start]
    # The physical reaction can cross the other boundary in its FIRST body.
    # The later-contact next-close observer intentionally does not cover this.
    body_cross=(direction*(subject['price']-boundary['price'])>0
        and direction*(bar.open-subject['price'])<0
        and direction*(bar.close-subject['price'])>0)
    result['body_cross_at_witness_start']=body_cross
    if not body_cross:
        return dict(result,reason='no_first_body_cross_of_this_subject',
                    exhaustive_path_ownership_proved=False)
    certificates=pre_start_subject_certificates(late,subject,start)
    candidate=dict(origin_index=boundary['origin_index'],kind=boundary['origin_kind'],price=boundary['price'])
    for certificate in certificates:
        comparison=late.priority.compare(candidate,certificate,cutoff=start,
            guarded_params=late.guarded_discovery_params[start])
        result['comparisons'].append(comparison)
        if comparison['supported']:
            result.update(dependent=True,reason='qualifying_reaction_crosses_stronger_preexisting_subject',
                pre_start_certificate=certificate,
                limitation='Cannot alone establish exclusive native ownership; no numerical residual or own-strength deduction.')
            break
    if not result['dependent']:
        result['reason']='no_verified_stronger_subject_at_witness_start'
    return result


def filter_dependent_qualification(late, subject, boundary):
    """Keep every independent group; audit every reaction token, not just first."""
    qualification=boundary.get('native_boundary_qualification')
    if not qualification:
        return boundary,[]
    retained=[];observations=[]
    for proof in qualification['evidence']:
        if proof['kind']!='native_ordinary_departure':
            retained.append(proof)
            continue
        key=(subject['origin_index'],subject['kind'],subject['price'],
            boundary['source_closed_count'],boundary['origin_index'],boundary['origin_kind'],
            boundary['price'],tuple(proof['indices']),proof['contact_kind'],
            proof.get('reaction_end_index',proof['known_index']),proof['known_index'])
        if key not in late.dependencies:
            late.dependencies[key]=reaction_dependency(late,subject,boundary,proof)
        observation=late.dependencies[key];observations.append(observation)
        if not observation['dependent']:
            retained.append(proof)
    if not retained:
        return None,observations
    if len(retained)==len(qualification['evidence']):
        return boundary,observations
    value=deepcopy(boundary);qualified=value['native_boundary_qualification']
    qualified.update(evidence=retained,known_index=retained[0]['known_index'],
        known_at_ms=retained[0]['known_at_ms'],reaction_dependency_checked=True)
    mirror=value['native_mirror_witness'];selected=retained[0]
    known=max(mirror['known_index'],selected['known_index'])
    indices=mirror['indices']+[mirror['ordinary_close_cross']['index']]+selected['indices']+[selected['known_index']]
    if type(selected.get('reaction_end_index')) is int:indices.append(selected['reaction_end_index'])
    value.update(known_index=known,known_at_ms=late.owner.full[known].open_time+DAY,
                 proof_indices=sorted(set(indices)))
    return value,observations
