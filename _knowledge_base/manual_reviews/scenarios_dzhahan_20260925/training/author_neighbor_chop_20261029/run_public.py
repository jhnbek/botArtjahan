"""Fresh701D1 public replay; preserve explicit residual114710 failure in the report."""
import importlib
import importlib.util
import json
import math
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from prepare import OUT,T,ROOT,BASE,MARKET,read,save,sha,rel

BOUND={}


def bind(path):
    BOUND[rel(path)]=sha(path)
    return path


def load(path):return read(bind(path))


def module(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,bind(path),
        submodule_search_locations=[str(path.parent)] if package else None)
    result=importlib.util.module_from_spec(spec);sys.modules[name]=result
    spec.loader.exec_module(result)
    return result


def run_evaluators(result):
    evaluator=bind(T/'remaining_strength_review_20261020/evaluate_working_targets.py')
    prefs=bind(OUT/'source_preferences_v36.json')
    command=[sys.executable,'-X','utf8','-B',str(evaluator),'--preferences',str(prefs),
        '--preselection',str(result/'preselection.json'),'--snapshot',str(result/'snapshot.json'),
        '--working-selection',str(result/'working_selection.json'),'--symbol','BTCUSDT',
        '--interval','1d','--output',str(result/'author_evaluation.json')]
    completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    assert completed.returncode in [0,1],completed.stderr
    assert (result/'author_evaluation.json').exists(),completed.stderr
    role=bind(T/'foundation_roles_resume_20261023/evaluate_known_roles.py')
    command=[sys.executable,'-X','utf8','-B',str(role),'--snapshot',str(result/'snapshot.json'),
        '--preselection',str(result/'preselection.json'),'--working-evaluation',
        str(result/'author_evaluation.json'),'--output-dir',str(OUT/'role_evaluation')]
    completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    assert completed.returncode in [0,1],completed.stderr
    assert (OUT/'role_evaluation/report.json').exists(),completed.stderr
    return read(result/'author_evaluation.json'),read(OUT/'role_evaluation/report.json')


def main():
    started=time.perf_counter()
    before=load(BASE/'result/snapshot.json')
    raw_before=load(BASE/'result/preselection.json')
    pn_before=load(BASE/'result/historical_PN_context.json')
    rows=load(MARKET)['bars']
    for path in sorted((OUT/'candidate').rglob('*.py')):bind(path)
    bind(Path(__file__))
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_author_stale_mirror_public'
    module(name,OUT/'candidate/__init__.py',True)
    api=importlib.import_module(name+'.snapshot')
    select=importlib.import_module(name+'.engine.level_selection')
    historical=importlib.import_module(name+'.engine.historical_PN_context')
    original,original_pn=select.select_working_levels,historical.build_historical_PN_context
    captured={}
    def capture(bars,levels,params,audit=None,**kwargs):
        captured['raw']=[asdict(v) for v in levels]
        captured['local_count']=len(bars)
        return original(bars,levels,params,audit=audit,**kwargs)
    def capture_pn(full,local,history,params):
        value=original_pn(full,local,history,params)
        if len(full)==701 and len(local)==549:captured['PN']=value
        return value
    select.select_working_levels=capture
    historical.build_historical_PN_context=capture_pn
    print('Fresh public701D1 replay started.',flush=True)
    try:after=api.discover_author_daily_levels(rows,before['as_of_ms'])
    finally:
        select.select_working_levels=original
        historical.build_historical_PN_context=original_pn
    result=OUT/'result'
    for filename,value in [('snapshot.json',after),('preselection.json',captured['raw']),
                           ('historical_PN_context.json',captured['PN'])]:save(result/filename,value)
    selected=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(result/'working_selection.json',dict(as_of_ms=after['as_of_ms'],selection=selected,selection_count=len(selected)))
    evaluation,roles=run_evaluators(result)
    a={r['price']:r for r in before['selection_audit']};b={r['price']:r for r in after['selection_audit']}
    old_kept={p for p,r in a.items() if r['decision']=='kept'}
    new_kept={r['price'] for r in selected}
    changes=sorted(p for p in a if a[p]!=b.get(p))
    save(OUT/'audit_changes.json',[dict(price=p,before=a[p],after=b.get(p)) for p in changes])
    legacy=evaluation['legacy_evaluation']
    residual=['A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION']
    role_failures=[k for k,v in roles['checks'].items() if not v]
    checks=dict(
        closed701_local549=after['closed_D1_count']==701 and captured['local_count']==549,
        raw687_exact_unchanged=len(captured['raw'])==687 and captured['raw']==raw_before,
        fresh_PN_context_exact=json.loads(json.dumps(captured['PN']))==pn_before,
        scores_exact_unchanged=all(a[p]['strength_score']==b[p]['strength_score'] for p in a),
        finite_scores=all(math.isfinite(r['strength_score']) for r in b.values()),
        only63770_removed=old_kept-new_kept=={63770.0} and not new_kept-old_kept,
        original_raw63770_exists=any(r['price']==63770.0 for r in captured['raw']),
        exact_new63770_exclusion_pass=next(r for r in legacy['scoped_selection_reviews']
            if r['id']=='A20261029_63770_AUG02_REPEATED_CHOP_WORKING_REJECTION')['passes'],
        only_known114710_author_failure=legacy['failed_scoped_selection_ids']==residual
            and not any(legacy[k] for k in ['failed_unary_ids','failed_pair_ids','failed_manual_target_ids'])
            and not evaluation['selection_overrides_evaluation']['failed_selection_override_ids'],
        source_typed_roles_preserved=role_failures==['existing_author_working_constraints_pass'],
        no_false_all_author_pass=evaluation['passes_all_author_constraints'] is False,
        old_negative_controls=all(b[p]['decision']=='rejected' for p in
            [84288,93538.4,103437.4,105442.9,93544.9,65666,67679,64250,80607.9,74221.4]),
        source_bindings_unchanged=all(sha(ROOT/p)==h for p,h in BOUND.items()))
    save(OUT/'public_report.json',dict(
        all_regression_checks_passed=all(checks.values()),checks=checks,source_hashes=BOUND,
        before_working_count=len(old_kept),after_working_count=len(new_kept),
        removed=sorted(old_kept-new_kept),added=sorted(new_kept-old_kept),
        audit_changed=changes,remaining_author_failures=legacy['failed_scoped_selection_ids'],
        all_author_constraints_pass=False,role_evaluation_false_checks=role_failures,
        full_PN_recomputed=True,saved_PN_used_by_algorithm=False,
        seconds=round(time.perf_counter()-started,2),candidate_activated=False,
        production_promoted=False,overall_goal_complete=False))
    print(json.dumps(dict(regressions_pass=all(checks.values()),working=len(new_kept),
        removed=sorted(old_kept-new_kept),failed_checks=[k for k,v in checks.items() if not v],
        remaining_author_failures=legacy['failed_scoped_selection_ids']),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
