"""Fresh public replay of causal reaction termination after LP reclassification."""
import importlib
import importlib.util
import sys
import time
from dataclasses import asdict
from pathlib import Path
from prepare import OUT,T,ROOT,BASE,AUTH,read,save,sha,rel

BOUND={}
def bind(p):
    BOUND[rel(p)]=sha(p)
    return p
def load(p): return read(bind(p))
def module(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,bind(path),
        submodule_search_locations=[str(path.parent)] if package else None)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod

def main():
    started=time.perf_counter()
    before=load(BASE/'result/snapshot.json')
    old_raw=load(BASE/'result/preselection.json')
    old_PN=load(BASE/'result/historical_PN_context.json')
    market=load(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    for p in sorted((OUT/'candidate').rglob('*.py')):bind(p)
    bind(Path(__file__))
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_ordinary_contact_public'
    module(name,OUT/'candidate/__init__.py',True)
    api=importlib.import_module(name+'.snapshot')
    selection=importlib.import_module(name+'.engine.level_selection')
    historical=importlib.import_module(name+'.engine.historical_PN_context')
    original,original_PN=selection.select_working_levels,historical.build_historical_PN_context
    captured={}
    def capture(bars,levels,params,audit=None,**kwargs):
        captured['raw']=[asdict(v) for v in levels]
        captured['local_count']=len(bars)
        return original(bars,levels,params,audit=audit,**kwargs)
    def capture_PN(full,local,history,params):
        value=original_PN(full,local,history,params)
        if len(full)==701 and len(local)==549:
            assert 'PN' not in captured
            captured['PN']=value
        return value
    selection.select_working_levels=capture
    historical.build_historical_PN_context=capture_PN
    try: after=api.discover_author_daily_levels(market,before['as_of_ms'])
    finally:
        selection.select_working_levels=original
        historical.build_historical_PN_context=original_PN
    result=OUT/'result'
    save(result/'snapshot.json',after)
    save(result/'preselection.json',captured['raw'])
    save(result/'historical_PN_context.json',captured['PN'])
    kept=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(result/'working_selection.json',dict(as_of_ms=after['as_of_ms'],selection=kept,selection_count=len(kept)))
    evaluator=module('_ordinary_contact_eval',T/'sept20_breakout_attribution_20261021/shadow/run_replay.py')
    evaluator.PREFS=bind(AUTH/'source_preferences_v34.json');evaluator.OUT=result
    evaluation=evaluator.evaluate(result/'snapshot.json',result/'working_selection.json',result/'author_evaluation.json')
    a={r['price']:r for r in before['selection_audit']};b={r['price']:r for r in after['selection_audit']}
    u={r['price']:r for r in old_raw};v={r['price']:r for r in captured['raw']}
    changed=sorted(p for p in a if a[p]!=b.get(p))
    raw_changed=sorted(p for p in u if u[p]!=v.get(p))
    old_kept={p for p in a if a[p]['decision']=='kept'};new_kept={r['price'] for r in kept}
    save(OUT/'all_changes.json',[dict(price=p,before=a[p],after=b[p]) for p in changed])
    save(OUT/'raw_changes.json',[dict(price=p,before=u[p],after=v[p]) for p in raw_changed])
    import json
    def without_context(value):
        if isinstance(value,dict):
            return {k:without_context(v) for k,v in value.items()
                    if k!='historical_foreign_contact_context'}
        if isinstance(value,list): return [without_context(v) for v in value]
        return value
    native_raw_changes=sorted(p for p in u if u[p]!=v.get(p))
    native_audit_changes=sorted(p for p in a if a[p]!=b.get(p))
    contexts=[r['structure']['historical_foreign_contact_context']
              for r in captured['raw'] if r.get('structure')]
    associations=[r for c in contexts for r in c['associations']]
    save(OUT/'context_inventory.json',dict(
        structured_profiles=len(contexts),association_count=len(associations),
        matching_profiles=len({r['profile_price'] for r in associations}),
        prewindow_associations=sum(r['owner']['window_relation']=='prewindow' for r in associations),
        refusals=[r for c in contexts for r in c['refusals']],
        native_raw_changes=native_raw_changes,native_audit_changes=native_audit_changes))
    checks=dict(same687_raw_prices=set(u)==set(v) and len(v)==687,
        closed701_and_local549=after['closed_D1_count']==701 and captured['local_count']==549,
        fresh_PN_context_exact=json.loads(json.dumps(captured['PN']))==old_PN,
        all_v34_constraints=evaluation['passes_all_author_constraints'],
        prior8_plus2_negative_controls_preserved=all(b[p]['decision']=='rejected'
            for p in (84288,93538.4,103437.4,105442.9,93544.9,65666,67679,64250,80607.9,74221.4)),
        known71805_and97963_kept=all(b[p]['decision']=='kept' for p in (71805.2,97963.2)),
        confirmed59081_out58042_kept=b[59081.4]['decision']=='rejected' and b[58042.6]['decision']=='kept',
        all_native_raw_fields_unchanged=not native_raw_changes,
        finite_nonnegative_scores=all(__import__('math').isfinite(b[p]['strength_score']) and b[p]['strength_score']>=0 for p in b),
        all_raw_context_records_unchanged=old_raw==captured['raw'],
        full_context_present=bool(associations) and len(contexts)==673,
        source_bindings_unchanged=all(sha(ROOT/p)==h for p,h in BOUND.items()))
    report=dict(checks=checks,all_checks_passed=all(checks.values()),source_hashes=BOUND,
        raw_changed=raw_changed,audit_changed=changed,working_before=len(old_kept),working_after=len(new_kept),
        score_changed=sorted(p for p in a if a[p]['strength_score']!=b[p]['strength_score']),
        added_working=sorted(new_kept-old_kept),removed_working=sorted(old_kept-new_kept),
        seconds=round(time.perf_counter()-started,2),full_PN_recomputed=True,saved_PN_used_by_algorithm=False,
        experiment_not_promoted=True,requires_reaction_attribution_review=True, diagnostic_metadata_only=False,overall_goal_complete=False)
    save(OUT/'public_report.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','raw_changed','audit_changed')},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
