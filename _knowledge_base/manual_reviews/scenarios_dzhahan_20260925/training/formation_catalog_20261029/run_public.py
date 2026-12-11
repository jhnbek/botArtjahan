"""Fresh full discovery: additive catalog must leave the native engine identical."""
import importlib
import importlib.util
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from common import OUT,T,ROOT,ACTIVE,MARKET,PREFERENCES,read,save,sha,rel

BOUND={}

def bind(path):
    BOUND[rel(path)]=sha(path)
    return path

def load(path):
    return read(bind(path))

def module(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,bind(path),
        submodule_search_locations=[str(path.parent)] if package else None)
    value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value
    spec.loader.exec_module(value)
    return value

def evaluate(result):
    evaluator=bind(T/'remaining_strength_review_20261020/evaluate_working_targets.py')
    bind(PREFERENCES)
    command=[sys.executable,'-X','utf8','-B',str(evaluator),'--preferences',str(PREFERENCES),
        '--preselection',str(result/'preselection.json'),'--snapshot',str(result/'snapshot.json'),
        '--working-selection',str(result/'working_selection.json'),'--symbol','BTCUSDT',
        '--interval','1d','--output',str(result/'author_evaluation.json')]
    completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    assert completed.returncode in [0,1],completed.stderr
    assert (result/'author_evaluation.json').exists(),completed.stderr
    evaluator=bind(T/'foundation_roles_resume_20261023/evaluate_known_roles.py')
    command=[sys.executable,'-X','utf8','-B',str(evaluator),'--snapshot',str(result/'snapshot.json'),
        '--preselection',str(result/'preselection.json'),'--working-evaluation',
        str(result/'author_evaluation.json'),'--output-dir',str(OUT/'role_evaluation')]
    completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    assert completed.returncode in [0,1],completed.stderr
    assert (OUT/'role_evaluation/report.json').exists(),completed.stderr
    return read(result/'author_evaluation.json'),read(OUT/'role_evaluation/report.json')

def main():
    started=time.perf_counter()
    before=load(ACTIVE/'result/snapshot.json')
    raw_before=load(ACTIVE/'result/preselection.json')
    pn_before=load(ACTIVE/'result/historical_PN_context.json')
    rows=load(MARKET)['bars']
    for path in sorted((OUT/'candidate').rglob('*.py')):bind(path)
    bind(Path(__file__));bind(OUT/'common.py')
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_formation_catalog_public'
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
    print('Full 701-D1 replay with separate formation catalog started.',flush=True)
    try:
        after=api.discover_author_daily_levels(rows,before['as_of_ms'])
    finally:
        select.select_working_levels=original
        historical.build_historical_PN_context=original_pn
    result=OUT/'result'
    for filename,value in [('snapshot.json',after),('preselection.json',captured['raw']),
                           ('historical_PN_context.json',captured['PN'])]:save(result/filename,value)
    selected=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(result/'working_selection.json',dict(as_of_ms=after['as_of_ms'],selection=selected,
                                            selection_count=len(selected)))
    evaluation,roles=evaluate(result)
    catalog=after.get('formation_catalog')
    checks=dict(
        closed701_local549=after['closed_D1_count']==701 and captured['local_count']==549,
        all_existing_snapshot_fields_exact=all(after.get(k)==v for k,v in before.items()),
        sole_additive_snapshot_field=set(after)-set(before)=={'formation_catalog'},
        raw687_exact_unchanged=len(captured['raw'])==687 and captured['raw']==raw_before,
        fresh_PN_context_exact=read(result/'historical_PN_context.json')==pn_before,
        native_working19_unchanged=len(selected)==19 and
            {r['price'] for r in selected}=={r['price'] for r in before['selection_audit'] if r['decision']=='kept'},
        catalog_is_separate_object=isinstance(catalog,dict),
        all_v38_author_constraints_pass=evaluation['passes_all_author_constraints'] is True,
        all_source_typed_roles_pass=all(roles['checks'].values()),
        source_bindings_unchanged=all(sha(ROOT/p)==h for p,h in BOUND.items()))
    save(OUT/'public_report.json',dict(all_regression_checks_passed=all(checks.values()),
        checks=checks,source_hashes=BOUND,seconds=round(time.perf_counter()-started,2),
        full_PN_recomputed=True,saved_PN_used_by_algorithm=False,
        native_working_count=len(selected),nearby_output_count=len(after['levels']),
        active_candidate_changed=False,production_promoted=False,
        model_retrained=False,profitability_recalculated=False,
        all_author_requirements_complete=False))
    print({'regressions_pass':all(checks.values()),'failed':[k for k,v in checks.items() if not v],
           'seconds':round(time.perf_counter()-started,2),'working_count':len(selected)},flush=True)

if __name__=='__main__':
    main()
