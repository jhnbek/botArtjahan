"""Clock, identity and mirrored path controls for the isolated origin proposal."""
from copy import deepcopy
import importlib
import importlib.util
import json
from pathlib import Path
from run_closed import common, HERE, PRIOR, T, read, save, sha, rel


def main():
    assert not (HERE/'proposal_checks.json').exists()
    helper_path=HERE/'proposal/origin_closed_priority.py'
    spec=importlib.util.spec_from_file_location('_origin_contract',helper_path)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    common.package(PRIOR/'candidate_scope','_origin_contract_source')
    path_module=importlib.import_module('_origin_contract_source.engine.breakout_path')
    market=read(common.MARKET)['bars'];closed=read(HERE/'closed_result.json')
    pre=read(HERE/'precontact_result.json');subject=pre['subject']
    chosen=next(r for r in pre['comparisons'] if r['after_origin_comparison']['supported'])
    certificate,comparison=chosen['certificate'],chosen['after_origin_comparison']
    frame=market[:subject['origin_index']+1]
    original_inputs=deepcopy((subject,certificate,comparison,frame))
    accepted=helper.origin_closed_boundary(subject,certificate,comparison,frame)
    checks=dict(real_independent_certificate_accepted=accepted['accepted'],
        older_formation_clock_preserved=accepted['boundary']['known_index']==certificate['known_index'],
        older_proof_indices_preserved=accepted['boundary']['proof_indices']==certificate['proof_indices'],
        comparison_clock_separate=accepted['boundary']['comparison_known_index']==subject['origin_index'],
        own_strength_input_unchanged=original_inputs==(subject,certificate,comparison,frame))
    refusals=[]
    def reject(name,change):
        s,b,c,rows=deepcopy(original_inputs);change(s,b,c,rows)
        value=helper.origin_closed_boundary(s,b,c,rows)
        checks[name]=not value['accepted'];refusals.append(dict(test=name,result=value))
    reject('future_comparison_cutoff_refused',lambda s,b,c,r:c.update(cutoff=465))
    reject('comparison_before_origin_close_refused',lambda s,b,c,r:c.update(cutoff=463))
    reject('future_compare_clock_refused',lambda s,b,c,r:c.update(as_of_ms=c['as_of_ms']+common.DAY))
    reject('boundary_using_disputed_origin_refused',lambda s,b,c,r:b['proof_indices'].append(s['origin_index']))
    reject('same_origin_certificate_refused',lambda s,b,c,r:b.update(known_index=s['origin_index']))
    reject('future_boundary_frame_refused',lambda s,b,c,r:b.update(source_closed_count=464,verification_known_index=463))
    reject('boundary_changed_price_refused',lambda s,b,c,r:b.update(price=b['price']+1.))
    reject('subject_changed_identity_refused',lambda s,b,c,r:s.update(origin_index=462))
    reject('comparison_other_subject_refused',lambda s,b,c,r:c['subject']['identity'].update(price=s['price']+1.))
    reject('comparison_other_boundary_refused',lambda s,b,c,r:c['boundary']['identity'].update(price=b['price']+1.))
    reject('score_order_refused',lambda s,b,c,r:c['boundary'].update(score=c['subject']['score']-1.))
    reject('mismatched_certificate_clock_refused',lambda s,b,c,r:c['proof_clock'].update(known_index=428))
    reject('future_bar_frame_refused',lambda s,b,c,r:r.append(market[464]))
    event=dict(index=463,kind='H',role='touch',contact_rule='close_wick',confirms_level=True,
               entry_context_only=False,known_index=463,atr=closed['contact_ATR']['value'])
    context=dict(basis='rejection_tail',known_index=463)
    checks['origin_contact_admitted']=helper.eligible_origin_contact(event,context,463,701)
    checks['late_contact_not_routed_as_origin']=not helper.eligible_origin_contact(event,context,462,701)
    checks['LP_contact_not_routed_as_origin']=not helper.eligible_origin_contact(dict(event,role='false_breakout'),context,463,701)
    checks['delayed_contact_not_backdated']=not helper.eligible_origin_contact(dict(event,known_index=464),context,463,701)
    checks['delayed_context_not_backdated']=not helper.eligible_origin_contact(event,dict(context,known_index=464),463,701)

    # Symmetry check of contract and signed path arithmetic only. This does not
    # claim a second fully recomputed market/PN mirror certificate.
    center=300000.
    mirrored=deepcopy(market)
    for row in mirrored:
        row.update(open=center-row['open'],high=center-row['low'],low=center-row['high'],close=center-row['close'])
    ms,mb,mc=deepcopy((subject,certificate,comparison))
    ms.update(kind='L',price=center-subject['price'])
    mb.update(origin_kind='L',price=center-certificate['price'])
    for view in ('subject','boundary'):
        ident=mc[view]['identity'];ident.update(kind='L' if ident['kind']=='H' else 'H',price=center-ident['price'])
    mirrored_contract=helper.origin_closed_boundary(ms,mb,mc,mirrored[:464])
    checks['mirrored_long_contract_accepted']=mirrored_contract['accepted']
    observations=path_module.observe_next_close_cross(mirrored[:465],463,'L',ms['price'],event['atr'],
        [mirrored_contract['boundary']],.5)
    mo=next((o for o in observations if o['eligible_for_attribution_review']),None)
    checks['mirrored_long_next_close_cross']=mo is not None
    mirrored_partition=path_module.breakout_path_partition(mirrored[:467],463,466,'L',ms['price'],event['atr'],mo,{})
    original_partition=pre['conditional_path_partitions'][-1]['partition']
    checks['mirrored_signed_partition_equal']=abs(mirrored_partition['adjusted_distance_atr']-
        original_partition['adjusted_distance_atr'])<1e-10
    report=dict(schema='origin_closed_contract_checks_v1',all_checks_passed=all(checks.values()),checks=checks,
        accepted_real_contract=accepted,refusals=refusals,
        mirrored_test=dict(kind='synthetic_price_reflection_contract_and_path_only',
            full_native_PN_mirror_recalculated=False,partition=mirrored_partition),
        source_hashes={rel(p):sha(p) for p in [Path(__file__),helper_path,HERE/'closed_result.json',
            HERE/'precontact_result.json',common.MARKET,
            PRIOR/'candidate_scope/engine/breakout_path.py']},
        engine_not_integrated=True,active_snapshot_unchanged=True)
    save(HERE/'proposal_checks.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=checks),ensure_ascii=False))


if __name__=='__main__':main()
