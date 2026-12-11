"""Compare all saved raw origins, leaving historical PN and active runtime fixed."""
from prepare import *
import importlib,time
sys.dont_write_bytecode=True
def main():
    c,f=fixture(OUT/'candidate_monotonic')
    helper=importlib.import_module(c['d'].__package__+'.channel_reaction_evidence')
    u=module(T/'sept20_breakout_attribution_20261021/shadow/run_replay.py','_continuation_eval')
    u.PREFS=PREFS;u.OUT=OUT/'result_monotonic'
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    full=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market['bars']
          if b['open_time_ms']+86400000<=c['snap']['as_of_ms']]
    original=helper.weak_boundary_exception
    def legacy(profile,episodes):
        return any(ch['start_index']<=e['best']['index']<=ch['end_index'] for ch in profile.get('channels',[]) for e in episodes)
    # Existing causal PN certificates do not depend on this strength-only helper.
    # Reuse only within this same process/identical prefix across control/trial.
    attribution=importlib.import_module(c['d'].__package__+'.breakout_attribution')
    real_cert=attribution.boundary_certificates;cache={}
    def cached(prefix,params):
        key=tuple((b.open_time,b.open,b.high,b.low,b.close) for b in prefix)
        if key not in cache:cache[key]=real_cert(prefix,params)
        return deepcopy(cache[key])
    attribution.boundary_certificates=cached
    outcomes={}
    for mode in ('control','candidate'):
        helper.weak_boundary_exception=(lambda *a:None) if mode=='control' else original
        native={};start=time.perf_counter()
        def select(bars,levels,params,audit=None):
            return c['selection'].select_working_levels(bars,levels,params,audit=audit,
                full_bars=full,working_offset=c['offset'],attribution_audit=native)
        levels,selected,audit=f.replay(c,select)
        audit=c['h'].rebase_bar_indices(audit,c['offset'])
        outcomes[mode]=dict(audit=audit,levels=levels,kept={x.price for x in selected},attribution=native)
        print(dict(mode=mode,seconds=round(time.perf_counter()-start,2),selected=len(selected)),flush=True)
    helper.weak_boundary_exception=original
    before,after=outcomes['control'],outcomes['candidate']
    assert before['audit']==c['snap']['selection_audit'],'Control baseline drift'
    result=OUT/'result_monotonic';result.mkdir(exist_ok=True)
    for name in ('preselection.json','historical_PN_context.json'):
        (result/name).write_bytes((BASE/'result_typed'/name).read_bytes())
    snap=deepcopy(c['snap']);snap['selection_audit']=after['audit'];snap['breakout_attribution']=after['attribution']
    write(result/'snapshot.json',snap)
    write(result/'working_selection.json',dict(as_of_ms=snap['as_of_ms'],selection=[a for a in after['audit'] if a['decision']=='kept'],
        selection_count=len(after['kept']),production_promoted=False))
    evaluation=u.evaluate(result/'snapshot.json',result/'working_selection.json',result/'author_evaluation.json')
    b={a['price']:a for a in before['audit']};a={a['price']:a for a in after['audit']}
    checks=dict(control598_exact=True,raw598_preserved=set(a)==set(b) and len(a)==598,
        raw_geometry_preserved=all(x.structure==y.structure for x,y in zip(before['levels'],after['levels'])),
        PN_attribution_preserved=before['attribution']==after['attribution'],
        active_runtime_preserved=all(sha(ROOT/p)==h for name in ('active_inputs_before.json','runtime_before.json')
            for p,h in read(OUT/name).items()))
    report=dict(checks=checks,all_checks_passed=all(checks.values()),passes_all_author_constraints=evaluation['passes_all_author_constraints'],
        failed_author_constraints=u.failed_constraints(evaluation),raw=598,working_before=len(before['kept']),working_after=len(after['kept']),
        removed=sorted(before['kept']-after['kept']),added=sorted(after['kept']-before['kept']),
        changed_audits=[p for p in a if a[p]!=b[p]],changed_scores=[p for p in a if a[p]['strength_score']!=b[p]['strength_score']],
        target_before_after={str(p):dict(before=f.compact(b[p]),after=f.compact(a[p])) for p in (70066.,107432.6,90025.,117896.7,97963.2,67307.3)},
        full_public_pipeline_verified=False,hypothesis_not_author_rule=True,research_activated=False,production_promoted=False,
        source_hashes={**c['bindings'],**{rel(p):sha(p) for p in (OUT/'candidate_monotonic').rglob('*.py')}})
    write(result/'verification.json',report)
    print({k:report[k] for k in ('all_checks_passed','passes_all_author_constraints','working_before','working_after','removed','added','changed_scores','failed_author_constraints')},flush=True)
    assert all(checks.values())
if __name__=='__main__':main()
