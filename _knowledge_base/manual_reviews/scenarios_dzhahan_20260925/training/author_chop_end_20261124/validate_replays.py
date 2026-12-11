"""Bind replay outputs and run existing acceptance gates; discovery is frozen."""
from pathlib import Path
import importlib.util,json,subprocess,sys
OUT=Path(__file__).resolve().parent;T=OUT.parent;BASE=T/'author_88560_group_20261124'
spec=importlib.util.spec_from_file_location('_gates_common',BASE/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
for date in ('2026-01-14','current'):
    folder=OUT/'replays'/date;report=c.read(folder/'report.json')
    assert report['all_checks_passed'],date
    old=c.read(T/'mirror_reaction_clock_20261124/replays'/date/'snapshot.json')
    audit=c.read(folder/'selection_audit.json')
    kept=[x for x in audit if x['decision']=='kept']
    old_kept=[x for x in old['selection_audit'] if x['decision']=='kept']
    by_price={x['price']:x for x in audit}
    # Preserve display-only subset; complete output is selected_levels.json.
    old['levels']=[x for x in old['levels'] if by_price[x['price']]['decision']=='kept']
    for level in old['levels']:level['selection']=by_price[level['price']]
    old['selection_audit']=audit
    old['breakout_attribution']=c.read(folder/'attribution.json')
    old['research_replay_provenance']=dict(discovery_recomputed=False,
        frozen_discovery_snapshot=c.rel(BASE/'prefixes'/date/'snapshot.json'),
        fresh_selection_report=c.rel(folder/'report.json'),
        display_scope='prior snapshot subset; full fresh selected objects in selected_levels.json',
        complete_selected_objects=c.rel(folder/'selected_levels.json'),
        selected_level_objects_unchanged=kept==old_kept)
    c.save(folder/'snapshot.json',old)
    c.save(folder/'verification.json',report)
    raw=BASE/'prefixes'/date/'preselection.json'
    c.save(folder/'manifest.json',{c.rel(p):c.sha(p) for p in [raw,folder/'snapshot.json',folder/'report.json',folder/'verification.json',folder/'working_selection.json']})
folder=OUT/'replays/current';snapshot=folder/'snapshot.json';raw=BASE/'prefixes/current/preselection.json'
prefs=BASE/'source_preferences_v46.json';offset=c.read(BASE/'prefixes/current/selection_params.json')['working_offset']
commands=[
 [T/'author_touch_entry_quality_20261120/evaluator_review/evaluate_working_targets.py','--preferences',prefs,'--preselection',raw,'--snapshot',snapshot,'--working-selection',folder/'working_selection.json','--symbol','BTCUSDT','--interval','1d','--preselection-offset',str(offset),'--output',folder/'author_evaluation_v46.json'],
 [T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',snapshot,'--raw',raw,'--output',folder/'causal_credit_acceptance.json'],
 [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',snapshot,'--preselection',raw,'--working-evaluation',folder/'author_evaluation_v46.json','--output-dir',folder/'role_evaluation'],
 [T/'level_group_coverage_20261123/catalog_reader_review/evaluate_catalog_coverage.py','--snapshot',snapshot,'--output',folder/'catalog_coverage.json'],
 [T/'author_90597_rejection_20261120/group_review/evaluate.py','--snapshot',snapshot,'--output',folder/'group_evaluation.json'],
 [T/'episode_transition_quality_20261120/native_stop_review/evaluate_81787.py','--snapshot',snapshot,'--output',folder/'author81787_evaluation.json'],
 [T/'author_91227_rejection_20261123/source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author91227_group_evaluation.json'],
 [T/'author_90422_rejection_20261123/source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author90422_group_evaluation.json'],
 [T/'conditional_local_coverage_20261123/conditional_review/evaluate.py','--preferences',prefs,'--snapshot',snapshot,'--preselection',raw,'--working',folder/'working_selection.json','--verification',folder/'report.json','--manifest',folder/'manifest.json','--market',c.MARKET,'--symbol','BTCUSDT','--interval','1d','--output',folder/'conditional_locals.json']]
runs=[]
for command in commands:
    run=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=c.ROOT,capture_output=True,text=True,encoding='utf-8')
    runs.append(dict(command=list(map(str,command)),exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
    print(command[0].name,run.returncode,run.stdout[-300:],flush=True)
c.save(folder/'gate_runs.json',runs)
checks={'all_processes_successful':all(x['exit_code']==0 and not x['stderr'] for x in runs)}
for filename,field in [('author_evaluation_v46.json','passes_all_author_constraints'),('causal_credit_acceptance.json','all_checks_passed'),('catalog_coverage.json','all_author_areas_represented_in_catalog'),('group_evaluation.json','passes_current_review_gate'),('author81787_evaluation.json','passes_current_review_gate'),('author91227_group_evaluation.json','pass'),('author90422_group_evaluation.json','pass'),('conditional_locals.json','input_checks_passed')]:
    checks[filename]=c.read(folder/filename).get(field,False) if (folder/filename).exists() else False
checks['roles_pass']=all(c.read(folder/'role_evaluation/report.json')['checks'].values())
bindings={c.rel(p):c.sha(p) for p in [Path(__file__),snapshot,raw,prefs,*(x[0] for x in commands)]}
c.save(folder/'gate_summary.json',dict(checks=checks,all_required_checks_passed=all(checks.values()),source_hashes=bindings))
print(json.dumps(checks),flush=True)
assert all(checks.values())
