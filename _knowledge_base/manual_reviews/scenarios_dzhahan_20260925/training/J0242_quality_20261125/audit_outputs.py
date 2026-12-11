"""Compare complete frozen selections and independently evaluate source groups."""
from pathlib import Path
import copy, importlib.util, json, runpy, subprocess, sys
OUT=Path(__file__).resolve().parent;T=OUT.parent
spec=importlib.util.spec_from_file_location('_quality_audit_common',T/'author_88560_group_20261124/common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
checks,changes={},{}
for date in ('current','2026-01-14'):
    old=c.read(T/'chop_contact_reinforcement_20261124/replays'/date/'selection_audit.json')
    new=c.read(OUT/'replays'/date/'selection_audit.json')
    old_by={r['price']:r for r in old};new_by={r['price']:r for r in new}
    diffs=[]
    for price,row in new_by.items():
        before=old_by[price]
        if before!=row:
            diffs.append(dict(price=price,date=row['bsu_time'],before=before['decision'],after=row['decision'],
                reasons=row['reasons'],fields=[k for k in sorted(set(before)|set(row)) if before.get(k)!=row.get(k)],
                proof=row.get('same_side_channel_quality_review')))
    changes[date]=diffs
    if date=='current': checks['current_full_audit_unchanged']=old==new
    else:
        checks['January_only_target_changed']=[r['price'] for r in diffs]==[115749.0]
        checks['January_target_removed_without_replacement']=len([r for r in old if r['decision']=='kept'])==15 and len([r for r in new if r['decision']=='kept'])==14
        checks['January_only_selection_fields_changed']=all(set(r['fields'])=={'decision','reasons','same_side_channel_quality_review'} for r in diffs)
        a,b=new_by[115749.],new_by[115583.]
        proof=a.get('same_side_channel_quality_review',{})
        checks['same_side_proof_found']=proof.get('reason')=='single_multibar_local_rejection_below_independent_same_side_boundary'
        physical=proof.get('physical_reaction',{})
        # The native-quality adapter adds contact index/kind to stopping_context.
        # Compare every physical field after removing only those derived copies.
        normalized=copy.deepcopy(physical)
        context=normalized.get('best',{}).get('stopping_context',{})
        checks['proof_contact_index_matches_physical_origin']=context.get('index')==physical.get('index')
        checks['proof_contact_kind_matches_physical_side']=context.get('kind')==physical.get('best',{}).get('kind')
        context.pop('index',None)
        context.pop('kind',None)
        checks['full_Oct26_Nov4_reaction_retained']=physical.get('index')==369 and physical.get('end_index')==378 and normalized in a['reaction_episodes']
        checks['separate_local_reaction_retained']=any(e['index']==369 and e['end_index']==378 for e in b['independent_strength']['reaction_episodes'])
        checks['local_115583_not_promoted']=b['decision']=='rejected'
    checks[date+'_own_strength_and_geometry_identical']=all(r['independent_strength']==old_by[r['price']]['independent_strength'] for r in new)
    checks[date+'_native_reactions_identical']=all(r['reaction_episodes']==old_by[r['price']]['reaction_episodes'] for r in new)
gate_script=T/'author_90597_rejection_20261120/group_review/evaluate.py'
out=OUT/'replays/2026-01-14/J0242_evaluation.json'
run=subprocess.run([sys.executable,'-X','utf8','-B',str(gate_script),'--snapshot',str(OUT/'replays/2026-01-14/snapshot.json'),'--output',str(out)],cwd=c.ROOT,capture_output=True,text=True,encoding='utf8')
gate=c.read(out)
checks['J0242_January_source_gate_pass']=run.returncode==0 and gate['passes_current_review_gate'] and gate['all_input_checks_passed']
guard=T/'nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py'
result=runpy.run_path(str(guard))['evaluate'](OUT/'replays/current/selection_audit.json')
c.save(OUT/'collateral_review/J0218_current_role_bridge.json',result)
checks['J0218_current_group_guard_pass']=result['status']=='PASS'
checks['all_current_gates_pass']=c.read(OUT/'replays/current/gate_summary.json')['all_required_checks_passed']
bindings={c.rel(path):c.sha(path) for path in [Path(__file__),gate_script,guard,
    *[T/'chop_contact_reinforcement_20261124/replays'/date/'selection_audit.json' for date in ('current','2026-01-14')],
    *[OUT/'replays'/date/'selection_audit.json' for date in ('current','2026-01-14')],out]}
c.save(OUT/'output_audit.json',dict(checks=checks,all_checks_passed=all(checks.values()),changes=changes,
    gate_run=dict(returncode=run.returncode,stdout=run.stdout,stderr=run.stderr),source_hashes=bindings))
print(json.dumps(checks));assert all(checks.values())
