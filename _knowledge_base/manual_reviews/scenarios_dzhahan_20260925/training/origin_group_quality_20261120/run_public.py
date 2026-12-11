"""Full public pipeline with fresh701PN and source-verified closed frame reuse."""
from dataclasses import asdict
import importlib
import subprocess
import sys
import time
from common import *
QUALIFIED = T / 'qualified_boundary_20261120'
from inspect_origin_scope import params_from_dict

def main():
    out=OUT/'public_result';assert not (out/'snapshot.json').exists()
    before=read(ACTIVE/'confirmations_result/snapshot.json')
    raw_before=read(ACTIVE/'confirmations_result/preselection.json')
    prefs=PREFS;rows=read(MARKET)['bars']
    sources=[MARKET,prefs,Path(__file__),OUT/'common.py',OUT/'inspect_origin_scope.py',
        ACTIVE/'confirmations_result/snapshot.json',ACTIVE/'confirmations_result/preselection.json',
        ACTIVE/'confirmations_result/historical_PN_context.json',
        QUALIFIED/'mechanism_review/guarded_frames.json',TRIAL/'dependency_result/guarded_frames.json',
        OUT/'origin_review/precontact_463_guarded_frame.json',
        OUT/'origin_review/closed_464_guarded_frame.json',
        *(OUT/'candidate').rglob('*.py')]
    bound={rel(p):sha(p) for p in sources}
    frames={}
    for path in (QUALIFIED/'mechanism_review/guarded_frames.json',TRIAL/'dependency_result/guarded_frames.json'):
        saved=read(path);assert saved['source_market_sha256']==sha(MARKET)
        for f in saved['frames']:frames[f['closed_count']]=f['params']
    for path in (OUT/'origin_review/precontact_463_guarded_frame.json', OUT/'origin_review/closed_464_guarded_frame.json'):
        saved=read(path);assert saved['source_market_sha256']==sha(MARKET)
        frames[saved['closed_count']]=saved['params']
    name='_origin_group_public';m=package(OUT/'candidate',name)
    d,s=m['engine.level_discovery'],m['engine.level_selection']
    g=importlib.import_module(name+'.engine.level_structure')
    pn=importlib.import_module(name+'.engine.historical_PN_context')
    late=importlib.import_module(name+'.engine.late_contact_attribution')
    old_select,old_pn,old_init=s.select_working_levels,pn.build_historical_PN_context,late.LateContactAttribution.__init__
    captured={};pn_calls=[];reuse=[]
    def cached_init(self,owner,params):
        old_init(self,owner,params)
        if len(owner.full)!=701 or owner.offset!=152:return
        for count,values in frames.items():
            gp=params_from_dict(d,values)
            if asdict(late.clean_params(gp))!=asdict(self.params):
                reuse.append(dict(count=count,reused=False,reason='parameter_frame_differs'))
                continue
            self.guarded_discovery_params[count]=gp
            self.prefixes[count]=(d.structure_params(gp),g.atr_series(owner.full[:count],gp.atr_period))
            reuse.append(dict(count=count,reused=True,market_sha256=sha(MARKET)))
        captured['late_owner']=self
    def capture(bars,levels,params,audit=None,**kwargs):
        captured['raw']=[asdict(x) for x in levels]
        print('Raw geometry ready',len(levels),'native selection starts',flush=True)
        return old_select(bars,levels,params,audit=audit,**kwargs)
    def capture_pn(full,local,history,params):
        start=time.perf_counter();print('PN closed prefix',len(full),flush=True)
        result=old_pn(full,local,history,params)
        pn_calls.append(dict(full_count=len(full),local_count=len(local),seconds=round(time.perf_counter()-start,3)))
        if len(full)==701 and len(local)==549 and 'PN' not in captured:captured['PN']=result
        return result
    s.select_working_levels=capture;pn.build_historical_PN_context=capture_pn;late.LateContactAttribution.__init__=cached_init
    started=time.perf_counter()
    try:after=m['snapshot'].discover_author_daily_levels(rows,before['as_of_ms'])
    finally:s.select_working_levels=old_select;pn.build_historical_PN_context=old_pn;late.LateContactAttribution.__init__=old_init
    for filename,value in [('snapshot.json',after),('preselection.json',captured['raw']),('historical_PN_context.json',captured['PN'])]:save(out/filename,value)
    owner=captured['late_owner']
    save(out/'guarded_frames.json',dict(source_market_sha256=sha(MARKET),
        frames=[dict(closed_count=c,params=asdict(p)) for c,p in sorted(owner.guarded_discovery_params.items())]))
    after=read(out/'snapshot.json')
    kept=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(out/'working_selection.json',dict(as_of_ms=after['as_of_ms'],selection=kept,selection_count=len(kept)))
    oldmap={(r['price'],r['bsu_index']):r for r in before['selection_audit']}
    newmap={(r['price'],r['bsu_index']):r for r in after['selection_audit']}
    changes=[]
    for key in oldmap.keys()|newmap.keys():
        old,new=oldmap.get(key,{}),newmap.get(key,{})
        if old==new:continue
        changes.append(dict(price=key[0],bsu_index=key[1],old_decision=old.get('decision'),new_decision=new.get('decision'),
            old_score=old.get('strength_score'),new_score=new.get('strength_score'),
            changed_fields=sorted(k for k in old.keys()|new.keys() if old.get(k)!=new.get(k))))
    old_kept={r['price'] for r in before['selection_audit'] if r['decision']=='kept'};new_kept={r['price'] for r in kept}
    save(out/'changes.json',dict(rows=changes,added=sorted(new_kept-old_kept),removed=sorted(old_kept-new_kept)))
    commands=[
        [ACTIVE/'evaluator_review/evaluate_working_targets.py','--preferences',prefs,
         '--preselection',out/'preselection.json','--snapshot',out/'snapshot.json',
         '--working-selection',out/'working_selection.json','--symbol','BTCUSDT','--interval','1d',
         '--preselection-offset','152','--output',out/'author_evaluation_v42.json'],
        [T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',out/'snapshot.json',
         '--raw',out/'preselection.json','--output',out/'causal_credit_acceptance.json'],
        [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',out/'snapshot.json',
         '--preselection',out/'preselection.json','--working-evaluation',out/'author_evaluation_v42.json','--output-dir',out/'role_evaluation'],
        [T/'formation_catalog_20261029/evaluate_catalog_coverage.py','--snapshot',out/'snapshot.json','--output',out/'catalog_coverage.json']]
    for command in commands:
        bound[rel(command[0])]=sha(command[0])
        run=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        assert run.returncode in (0,1),run.stderr
        print(run.stdout[-1100:],flush=True)
    evaluation=read(out/'author_evaluation_v42.json')
    checks=dict(raw687_exact=read(out/'preselection.json')==raw_before and len(raw_before)==687,
        full701_PN_exact=read(out/'historical_PN_context.json')==read(ACTIVE/'confirmations_result/historical_PN_context.json'),
        same_raw_identities=oldmap.keys()==newmap.keys(),
        independent_strength_all687_exact=all(oldmap[k].get('independent_strength')==newmap[k].get('independent_strength') for k in oldmap),
        independent_scores_all687_exact=all(oldmap[k].get('strength_score')==newmap[k].get('strength_score') for k in oldmap),
        proved_catalog_exact=after['formation_catalog']['proved_formation_records']==before['formation_catalog']['proved_formation_records'],
        pending_catalog_exact=after['formation_catalog']['pending_candidates']==before['formation_catalog']['pending_candidates'],
        legacy_author_constraints_pass=evaluation['legacy_evaluation']['passes_all_author_constraints'],
        Apr20_causal_gate_pass=read(out/'causal_credit_acceptance.json')['all_checks_passed'],
        author_roles_pass=all(read(out/'role_evaluation/report.json')['checks'].values()),
        author_catalog_areas_pass=read(out/'catalog_coverage.json')['all_author_areas_represented_in_catalog'],
        sources_unchanged=all(sha(ROOT/p)==h for p,h in bound.items()),
        trading_disabled=after['automatic_orders_allowed'] is False and after['active_model_connected'] is False)
    report=dict(schema='full_origin_closed_priority_pipeline_v1',all_checks_passed=all(checks.values()),checks=checks,
        full_v42_pass=evaluation['passes_all_author_constraints'],
        failed_selection_override_ids=evaluation['selection_overrides_evaluation']['failed_selection_override_ids'],
        old_working=len(old_kept),new_working=len(new_kept),added=sorted(new_kept-old_kept),removed=sorted(old_kept-new_kept),
        changed_rows=len(changes),source_hashes=bound,PN_calls=pn_calls,closed_frame_reuse=reuse,
        seconds=round(time.perf_counter()-started,3),active_candidate_promoted=False,model_retrained=False)
    save(out/'verification.json',report)
    command=[sys.executable,'-X','utf8','-B',str(PREV/'group_review/evaluate.py'),
        '--snapshot',str(out/'snapshot.json'),'--output',str(out/'group_evaluation.json')]
    run=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    assert run.returncode in (0,1),run.stderr
    print(run.stdout[-1500:],flush=True)
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','PN_calls','closed_frame_reuse')},ensure_ascii=False),flush=True)
    return 0 if report['all_checks_passed'] else 1

if __name__=='__main__':raise SystemExit(main())
