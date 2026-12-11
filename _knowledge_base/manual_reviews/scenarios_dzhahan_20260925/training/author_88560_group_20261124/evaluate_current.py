"""Run the saved current-source acceptance gates on the isolated candidate."""
from common import *
import subprocess

folder=OUT/'prefixes/current'
assert read(folder/'verification.json')['all_checks_passed']
assert not (folder/'gate_summary.json').exists()
snapshot=folder/'snapshot.json';raw=folder/'preselection.json'
prefs=OUT/'source_preferences_v46.json'
offset=read(folder/'selection_params.json')['working_offset']
commands=[
    [T/'author_touch_entry_quality_20261120/evaluator_review/evaluate_working_targets.py',
     '--preferences',prefs,'--preselection',raw,'--snapshot',snapshot,
     '--working-selection',folder/'working_selection.json','--symbol','BTCUSDT','--interval','1d',
     '--preselection-offset',str(offset),'--output',folder/'author_evaluation_v46.json'],
    [T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',snapshot,
     '--raw',raw,'--output',folder/'causal_credit_acceptance.json'],
    [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',snapshot,
     '--preselection',raw,'--working-evaluation',folder/'author_evaluation_v46.json',
     '--output-dir',folder/'role_evaluation'],
    [T/'level_group_coverage_20261123/catalog_reader_review/evaluate_catalog_coverage.py',
     '--snapshot',snapshot,'--output',folder/'catalog_coverage.json'],
    [T/'author_90597_rejection_20261120/group_review/evaluate.py','--snapshot',snapshot,
     '--output',folder/'group_evaluation.json'],
    [T/'episode_transition_quality_20261120/native_stop_review/evaluate_81787.py','--snapshot',snapshot,
     '--output',folder/'author81787_evaluation.json'],
    [T/'author_91227_rejection_20261123/source_review/evaluate.py','--snapshot',snapshot,
     '--output',folder/'author91227_group_evaluation.json'],
    [BASE/'source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author90422_group_evaluation.json'],
    [T/'conditional_local_coverage_20261123/conditional_review/evaluate.py',
     '--preferences',prefs,'--snapshot',snapshot,'--preselection',raw,
     '--working',folder/'working_selection.json','--verification',folder/'verification.json',
     '--manifest',folder/'manifest.json','--market',MARKET,'--symbol','BTCUSDT','--interval','1d',
     '--output',folder/'conditional_locals.json']]
runs=[]
for command in commands:
    run=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=ROOT,
        capture_output=True,text=True,encoding='utf-8')
    runs.append(dict(command=list(map(str,command)),exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
    print(command[0].name,run.returncode,run.stdout[-550:],flush=True)
save(folder/'gate_runs.json',runs)
checks={'all_evaluator_processes_successful':all(r['exit_code']==0 and not r['stderr'] for r in runs)}
for filename,field in [('author_evaluation_v46.json','passes_all_author_constraints'),
    ('causal_credit_acceptance.json','all_checks_passed'),
    ('catalog_coverage.json','all_author_areas_represented_in_catalog'),
    ('group_evaluation.json','passes_current_review_gate'),('author81787_evaluation.json','passes_current_review_gate'),
    ('author91227_group_evaluation.json','pass'),('author90422_group_evaluation.json','pass'),
    ('conditional_locals.json','input_checks_passed')]:
    checks[filename]=read(folder/filename)[field] if (folder/filename).exists() else False
checks['roles_pass']=all(read(folder/'role_evaluation/report.json')['checks'].values())
before=read(BASE/'public_result/snapshot.json');after=read(snapshot)
key=lambda r:(r['price'],r['bsu_index'])
old={key(r):r for r in before['selection_audit']};new={key(r):r for r in after['selection_audit']}
old_kept={k for k,r in old.items() if r['decision']=='kept'}
new_kept={k for k,r in new.items() if r['decision']=='kept'}
comparison=dict(old_raw=len(old),new_raw=len(new),old_working=len(old_kept),new_working=len(new_kept),
    added_working=sorted(new_kept-old_kept),removed_working=sorted(old_kept-new_kept),
    raw_added=sorted(new.keys()-old.keys()),raw_removed=sorted(old.keys()-new.keys()),
    changed_rows=[dict(price=k[0],origin=k[1],fields=sorted(f for f in old[k].keys()|new[k].keys()
        if old[k].get(f)!=new[k].get(f))) for k in old.keys()&new.keys() if old[k]!=new[k]])
save(folder/'baseline_comparison.json',comparison)
save(folder/'gate_summary.json',dict(checks=checks,all_required_checks_passed=all(checks.values()),
    source_hashes={rel(p):sha(p) for p in [Path(__file__),snapshot,raw,prefs,BASE/'public_result/snapshot.json',
        *(command[0] for command in commands)]},
    historical_J0242_fixed=False,new_author_group_annotations_validated_by_separate_source_review=True,
    model_retrained=False,profitability_evaluated=False))
print(json.dumps(dict(checks=checks,comparison={k:v for k,v in comparison.items() if k!='changed_rows'})))
