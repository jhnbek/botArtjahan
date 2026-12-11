"""Full source-bound late-contact trial with complete collateral inventory."""
from dataclasses import asdict
import importlib
import importlib.util
import subprocess
import sys
import time
from common import *


def main():
    result=OUT/'result';assert not (result/'snapshot.json').exists()
    before=read(BASE/'result/snapshot.json');before_raw=read(BASE/'result/preselection.json')
    rows=read(MARKET)['bars']
    bound={rel(p):sha(p) for p in [MARKET,PREFERENCES,Path(__file__),OUT/'common.py',
        BASE/'result/snapshot.json',BASE/'result/preselection.json',*(OUT/'candidate').rglob('*.py')]}
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_qualified_boundary_trial'
    spec=importlib.util.spec_from_file_location(name,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    api=importlib.import_module(name+'.snapshot');selector=importlib.import_module(name+'.engine.level_selection')
    pn=importlib.import_module(name+'.engine.historical_PN_context')
    original,original_pn=selector.select_working_levels,pn.build_historical_PN_context
    captured={};prefix_calls=[]
    def capture(bars,levels,params,audit=None,**kwargs):
        captured['raw']=[asdict(v) for v in levels];captured['local_count']=len(bars)
        return original(bars,levels,params,audit=audit,**kwargs)
    def capture_pn(full,local,history,params):
        start=time.perf_counter()
        if len(prefix_calls)%5==0:print(f'PN proof call {len(prefix_calls)+1}, closed prefix {len(full)}',flush=True)
        value=original_pn(full,local,history,params)
        prefix_calls.append(dict(full_count=len(full),local_count=len(local),seconds=round(time.perf_counter()-start,3)))
        if len(full)==701 and len(local)==549 and 'PN' not in captured:captured['PN']=value
        return value
    selector.select_working_levels=capture;pn.build_historical_PN_context=capture_pn
    print('Fresh701D1 qualified-boundary trial started; all candidate prices discovered natively.',flush=True)
    started=time.perf_counter()
    try:after=api.discover_author_daily_levels(rows,before['as_of_ms'])
    finally:selector.select_working_levels=original;pn.build_historical_PN_context=original_pn
    for filename,value in [('snapshot.json',after),('preselection.json',captured['raw']),('historical_PN_context.json',captured['PN'])]:save(result/filename,value)
    # Compare the actual persisted JSON artifacts on both sides, including
    # tuple/list normalization performed by the same serialization boundary.
    after=read(result/'snapshot.json')
    selected=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(result/'working_selection.json',dict(as_of_ms=after['as_of_ms'],selection=selected,selection_count=len(selected)))
    before_by={(r['price'],r['bsu_index']):r for r in before['selection_audit']}
    after_by={(r['price'],r['bsu_index']):r for r in after['selection_audit']}
    changes=[]
    for key in sorted(before_by.keys()|after_by.keys()):
        a,b=before_by.get(key),after_by.get(key)
        if a==b:continue
        changes.append(dict(price=key[0],bsu_index=key[1],
            old_decision=a.get('decision') if a else None,new_decision=b.get('decision') if b else None,
            old_score=a.get('strength_score') if a else None,new_score=b.get('strength_score') if b else None,
            changed_fields=[k for k in set(a or {})|set(b or {}) if (a or {}).get(k)!=(b or {}).get(k)],
            old_reaction_episodes=a.get('reaction_episodes') if a else None,new_reaction_episodes=b.get('reaction_episodes') if b else None,
            old_origin_evidence=a.get('origin_evidence') if a else None,new_origin_evidence=b.get('origin_evidence') if b else None))
    old_kept={r['price'] for r in before['selection_audit'] if r['decision']=='kept'}
    new_kept={r['price'] for r in selected}
    collateral=dict(changed_row_count=len(changes),rows=changes,
        old_working_count=len(old_kept),new_working_count=len(new_kept),
        added_working=sorted(new_kept-old_kept),removed_working=sorted(old_kept-new_kept),
        changed_working_scores=[r['price'] for r in changes if r['price'] in old_kept and r['old_score']!=r['new_score']],
        no_new_author_labels=True)
    save(OUT/'collateral_inventory.json',collateral)
    commands=[
        [T/'remaining_strength_review_20261020/evaluate_working_targets.py','--preferences',PREFERENCES,
         '--preselection',result/'preselection.json','--snapshot',result/'snapshot.json',
         '--working-selection',result/'working_selection.json','--symbol','BTCUSDT','--interval','1d',
         '--output',result/'author_evaluation.json'],
        [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',result/'snapshot.json',
         '--preselection',result/'preselection.json','--working-evaluation',result/'author_evaluation.json','--output-dir',OUT/'role_evaluation'],
        [T/'formation_catalog_20261029/evaluate_catalog_coverage.py','--snapshot',result/'snapshot.json','--output',OUT/'catalog_coverage.json'],
        [T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',result/'snapshot.json','--raw',result/'preselection.json',
         '--output',OUT/'causal_credit_acceptance.json']]
    exits=[]
    for command in commands:
        bound[rel(command[0])]=sha(command[0])
        completed=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        assert completed.returncode in (0,1),completed.stderr
        exits.append(completed.returncode);print(completed.stdout[-900:],flush=True)
    checks=dict(raw687_unchanged=len(captured['raw'])==687 and read(result/'preselection.json')==before_raw,
        PN_graph_unchanged=read(result/'historical_PN_context.json')==read(BASE/'result/historical_PN_context.json'),
        native_source_identities_preserved=before_by.keys()==after_by.keys(),
        all_nonselection_fields_exact=all(after.get(k)==v for k,v in before.items() if k not in ('levels','selection_audit','breakout_attribution','formation_catalog')),
        original_catalog_proofs_exact=after['formation_catalog']['proved_formation_records']==before['formation_catalog']['proved_formation_records'],
        original_catalog_pending_exact=after['formation_catalog']['pending_candidates']==before['formation_catalog']['pending_candidates'],
        v38_pass=read(result/'author_evaluation.json')['passes_all_author_constraints'],
        roles_pass=all(read(OUT/'role_evaluation/report.json')['checks'].values()),
        historical_catalog_coverage_pass=read(OUT/'catalog_coverage.json')['all_author_areas_represented_in_catalog'],
        Apr20_causal_gate_pass=read(OUT/'causal_credit_acceptance.json')['all_checks_passed'],
        sources_unchanged=all(sha(ROOT/p)==h for p,h in bound.items()),
        automatic_trading_not_enabled=after['automatic_orders_allowed'] is False and after['active_model_connected'] is False)
    report=dict(all_required_trial_checks_passed=all(checks.values()),checks=checks,source_hashes=bound,
        seconds=round(time.perf_counter()-started,2),PN_calls=prefix_calls,evaluator_exit_codes=exits,
        collateral_summary={k:v for k,v in collateral.items() if k!='rows'},
        causal_generalization_requires_collateral_review=True,active_candidate_promoted=False,model_retrained=False,
        profitability_recalculated=False)
    save(OUT/'trial_report.json',report)
    print('Trial:',checks,collateral['changed_row_count'],'changed rows',report['seconds'],'seconds',flush=True)
    return 0 if all(checks.values()) else 1

if __name__=='__main__':raise SystemExit(main())
