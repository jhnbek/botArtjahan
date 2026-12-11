"""Eight saved source gates; keep legacy catalogue failures visible."""
import subprocess
from common import *
BASE=T/'origin_group_quality_20261120'
FEEDBACK=T/'author_90597_rejection_20261120'
EPISODE=T/'episode_transition_quality_20261120'


def main():
    folder=OUT/'public_result'
    assert read(folder/'verification.json')['all_checks_passed']
    assert not (folder/'gate_summary.json').exists()
    snapshot=folder/'snapshot.json';raw=folder/'preselection.json'
    commands=[
        [ACTIVE/'evaluator_review/evaluate_working_targets.py','--preferences',PREFS,
         '--preselection',raw,'--snapshot',snapshot,'--working-selection',folder/'working_selection.json',
         '--symbol','BTCUSDT','--interval','1d','--preselection-offset','152',
         '--output',folder/'author_evaluation_v44.json'],
        [T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',snapshot,
         '--raw',raw,'--output',folder/'causal_credit_acceptance.json'],
        [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',snapshot,
         '--preselection',raw,'--working-evaluation',folder/'author_evaluation_v44.json',
         '--output-dir',folder/'role_evaluation'],
        [T/'formation_catalog_20261029/evaluate_catalog_coverage.py','--snapshot',snapshot,
         '--output',folder/'catalog_coverage.json'],
        [FEEDBACK/'group_review/evaluate.py','--snapshot',snapshot,'--output',folder/'group_evaluation.json'],
        [EPISODE/'native_stop_review/evaluate_81787.py','--snapshot',snapshot,'--output',folder/'author81787_evaluation.json'],
        [PREV/'source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author91227_group_evaluation.json'],
        [OUT/'source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author90422_group_evaluation.json']]
    runs=[]
    for command in commands:
        run=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=ROOT,
            capture_output=True,text=True,encoding='utf-8')
        runs.append(dict(command=list(map(str,command)),exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
        print(command[0].name,run.returncode,run.stdout[-550:],flush=True)
        assert run.returncode in (0,1) and not run.stderr,runs[-1]
    save(folder/'gate_runs.json',runs)
    evaluator=BASE/'full_review/verify_full.py'
    spec=importlib.util.spec_from_file_location('_group_native_catalog_review',evaluator)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    snap=read(snapshot)
    reconciliation,paths,_=module.reconcile_catalog(read(ACTIVE/'confirmations_result/snapshot.json'),
        snap,{(r['price'],r['bsu_index']):r for r in snap['selection_audit']})
    save(folder/'catalog_reconciliation.json',reconciliation)
    author=read(folder/'author_evaluation_v44.json');catalog=read(folder/'catalog_coverage.json')
    group=read(folder/'group_evaluation.json');identity=read(folder/'author81787_evaluation.json')
    new_group=read(folder/'author91227_group_evaluation.json')
    dec_group=read(folder/'author90422_group_evaluation.json')
    checks=dict(v44_pass=author['passes_all_author_constraints'],
        causal_credit_pass=read(folder/'causal_credit_acceptance.json')['all_checks_passed'],
        roles_pass=all(read(folder/'role_evaluation/report.json')['checks'].values()),
        group_inputs_pass=group['all_input_checks_passed'],group_gate_pass=group['passes_current_review_gate'],
        accepted81787_pass=identity['passes_current_review_gate'],
        catalog_reconciliation_pass=all(reconciliation['checks'].values()),
        new91227_group_input_valid=new_group['evaluation_valid'],new91227_group_pass=new_group['pass'],
        new90422_group_input_valid=dec_group['evaluation_valid'],new90422_group_pass=dec_group['pass'])
    sources=[Path(__file__),snapshot,raw,folder/'verification.json',PREFS,evaluator,*paths,
             *(command[0] for command in commands)]
    report=dict(checks=checks,all_required_checks_passed=all(checks.values()),
        legacy_catalog_pass=catalog['all_author_areas_represented_in_catalog'],
        legacy_catalog_missing_area_ids=catalog['missing_catalog_area_ids'],
        reconciled_catalog_missing_area_ids=reconciliation['reconciled_coverage']['missing_catalog_area_ids'],
        failed_author_ids=author['selection_overrides_evaluation']['failed_selection_override_ids'],
        selected_historical_group_conflicts=group['selected_historical_group_conflicts'],
        selected_91227_group_conflicts=new_group['selected_historical_group_conflicts'],
        selected_90422_group_conflicts=dec_group['selected_historical_group_conflicts'],
        source_hashes={rel(p):sha(p) for p in sources},
        all_historical_manual_groups_semantically_reviewed=False,active_promotion=False)
    save(folder/'gate_summary.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','selected_historical_group_conflicts')},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
