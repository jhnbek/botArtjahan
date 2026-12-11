"""Run six frozen evaluators; clearly label selector-only inherited catalog."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import subprocess
import sys

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent))
import common as c


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--result',required=True)
    args=parser.parse_args();source=c.OUT/args.result
    folder=OUT/('six_gates_'+args.result);folder.mkdir(exist_ok=True)
    snapshot=c.read(source/'snapshot.json')
    full='formation_catalog' in snapshot
    if full:
        view=snapshot;raw=source/'preselection.json';producer=source/'verification.json'
    else:
        view=deepcopy(c.read(c.BASE/'public_result/snapshot.json'));view['selection_audit']=snapshot['selection_audit'];view['levels']=[]
        view['breakout_attribution']=c.read(source/'attribution.json')
        view['validation_scope']='selector replay with inherited unchanged raw/PN/formation catalog; no fresh full pipeline'
        view['formation_catalog_recomputed']=False;view['full_PN_recomputed']=False;view['raw_candidate_prices_recomputed']=False
        raw=c.BASE/'public_result/preselection.json';producer=source/'report.json'
    view['automatic_orders_allowed']=False;view['active_model_connected']=False
    c.save(folder/'snapshot.json',view)
    (folder/'verification.json').write_bytes(producer.read_bytes())
    c.save(folder/'scope.json',dict(full_pipeline_output=full,selection_source=c.rel(source/'snapshot.json'),raw_source=c.rel(raw),
        inherited_catalog_from=None if full else c.rel(c.BASE/'public_result/snapshot.json'),
        exact_selection_audit_preserved=view['selection_audit']==snapshot['selection_audit'],
        producer_verification_copy=c.rel(producer),producer_verification_sha256=c.sha(producer)))
    targets=[
        [c.ACTIVE/'evaluator_review/evaluate_working_targets.py','--preferences',c.PREFS,'--preselection',raw,
         '--snapshot',folder/'snapshot.json','--working-selection',source/'working_selection.json',
         '--symbol','BTCUSDT','--interval','1d','--preselection-offset','152','--output',folder/'author_evaluation_v42.json'],
        [c.T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',folder/'snapshot.json','--raw',raw,
         '--output',folder/'causal_credit_acceptance.json'],
        [c.T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',folder/'snapshot.json','--preselection',raw,
         '--working-evaluation',folder/'author_evaluation_v42.json','--output-dir',folder/'role_evaluation'],
        [c.T/'formation_catalog_20261029/evaluate_catalog_coverage.py','--snapshot',folder/'snapshot.json',
         '--output',folder/'catalog_coverage.json'],
        [c.FEEDBACK/'group_review/evaluate.py','--snapshot',folder/'snapshot.json','--output',folder/'group_evaluation.json'],
        [c.PREV/'native_stop_review/evaluate_81787.py','--snapshot',folder/'snapshot.json','--output',folder/'author81787.json']]
    calls=[]
    for target in targets:
        process=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,target)],cwd=c.ROOT,capture_output=True,text=True,encoding='utf-8')
        calls.append(dict(command=list(map(str,target)),returncode=process.returncode,stdout=process.stdout,stderr=process.stderr))
        print(target[0].name,process.returncode,process.stdout[-250:],flush=True)
    c.save(folder/'runs.json',calls)
    author=c.read(folder/'author_evaluation_v42.json');causal=c.read(folder/'causal_credit_acceptance.json')
    roles=c.read(folder/'role_evaluation/report.json');catalog=c.read(folder/'catalog_coverage.json')
    group=c.read(folder/'group_evaluation.json');exact=c.read(folder/'author81787.json')
    passes=dict(author_v42=author['passes_all_author_constraints'],causal_april20=causal['all_checks_passed'],
        known_typed_roles=roles['all_checks_passed'],catalog_contract=catalog['all_checks_passed'],
        historical_J0242_group=group['passes_current_review_gate'],accepted81787_identity=exact['passes_current_review_gate'])
    output_paths=[folder/name for name in ('author_evaluation_v42.json','causal_credit_acceptance.json','role_evaluation/report.json',
        'catalog_coverage.json','group_evaluation.json','author81787.json','snapshot.json','verification.json','scope.json','runs.json')]
    c.save(folder/'summary.json',dict(schema='six_source_bound_level_gates_v1',passes=passes,all_six_pass=all(passes.values()),
        process_calls_valid=all(r['returncode'] in (0,1) and not r['stderr'] for r in calls),full_pipeline_output=full,
        all_historical_catalog_areas_present=catalog['all_author_areas_represented_in_catalog'],
        general_training_complete=False,all385_reviews_complete=False,active_promotion_authorized=False,
        source_hashes={c.rel(p):c.sha(p) for p in [Path(__file__),source/'snapshot.json',producer,raw,c.PREFS,*output_paths,*[cmd[0] for cmd in targets]]}))
    print(json.dumps(dict(passes=passes,all_six_pass=all(passes.values()),full_pipeline_output=full)))


if __name__=='__main__':main()
