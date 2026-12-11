"""Complete standard evaluations on an explicitly inherited catalog view.

This is selector replay validation, not fresh discovery/PN/catalog execution.
The rejected trial is retained to document the regression.
"""
from copy import deepcopy
import subprocess
from common import *


def main():
    folder=OUT/'standard_evaluations'
    base=read(PREV/'public_result/snapshot.json')
    replay=read(OUT/'selector_result/snapshot.json')
    view=deepcopy(base)
    view['selection_audit']=replay['selection_audit']
    view['levels']=[]
    view['validation_scope']='selector replay; raw geometry, PN and formation catalog inherited unchanged; not fresh full pipeline'
    view['full_PN_recomputed']=False
    view['raw_candidate_prices_recomputed']=False
    view['formation_catalog_recomputed']=False
    view['active_model_connected']=False
    view['automatic_orders_allowed']=False
    save(folder/'snapshot.json',view)
    save(folder/'scope.json',dict(
        inherited_fields=[k for k in base if k not in ('selection_audit','levels')],
        replacement_field='selection_audit',levels_omitted=True,
        full_pipeline_claimed=False,trial_rejected=True,
        sources={rel(PREV/'public_result/snapshot.json'):sha(PREV/'public_result/snapshot.json'),
            rel(OUT/'selector_result/snapshot.json'):sha(OUT/'selector_result/snapshot.json')}))
    raw=PREV/'public_result/preselection.json'
    commands=[
        [ACTIVE/'evaluator_review/evaluate_working_targets.py','--preferences',PREFS,
         '--preselection',raw,'--snapshot',folder/'snapshot.json',
         '--working-selection',OUT/'selector_result/working_selection.json','--symbol','BTCUSDT',
         '--interval','1d','--preselection-offset','152','--output',folder/'author_evaluation_v42.json'],
        [T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',folder/'snapshot.json',
         '--raw',raw,'--output',folder/'causal_credit_acceptance.json'],
        [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',folder/'snapshot.json',
         '--preselection',raw,'--working-evaluation',folder/'author_evaluation_v42.json',
         '--output-dir',folder/'role_evaluation'],
        [T/'formation_catalog_20261029/evaluate_catalog_coverage.py','--snapshot',folder/'snapshot.json',
         '--output',folder/'catalog_coverage.json']]
    results=[]
    for command in commands:
        result=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],
            cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        results.append(dict(command=list(map(str,command)),exit_code=result.returncode,
            stdout=result.stdout,stderr=result.stderr))
        print(command[0].name,result.returncode,result.stdout[-400:],flush=True)
    save(folder/'runs.json',results)
    assert all(r['exit_code'] in (0,1) and not r['stderr'] for r in results)


if __name__=='__main__':main()
