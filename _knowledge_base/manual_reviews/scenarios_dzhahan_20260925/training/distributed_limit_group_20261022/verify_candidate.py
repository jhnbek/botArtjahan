"""Replay all origins and verify the candidate through fresh public discovery."""
from prepare import *
from dataclasses import asdict
import importlib
import importlib.util
import inspect
import sys
import time

sys.dont_write_bytecode=True
RESULT=OUT/'result'
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def main():
    u=module(T/'sept20_breakout_attribution_20261021/shadow/run_replay.py','_salience_utils')
    u.OUT=RESULT;u.PREFS=PREFS;u.bind(Path(__file__))
    for p in (OUT/'candidate').rglob('*.py'):u.bind(p)
    f=module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_salience_fixture')
    text=inspect.getsource(f.fixture);needle="T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert text.count(needle)==1
    ns=dict(f.__dict__,BASE=BASE,PREFS_PATH=PREFS)
    exec(compile(text.replace(needle,'PREFS_PATH'),'<salience_fixture>','exec'),ns)
    c=ns['fixture'](OUT/'candidate');u.HASHES.update(c['bindings'])
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=u.read(market_path)
    full=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)
          for b in market['bars'] if b['open_time_ms']+86400000<=c['snap']['as_of_ms']]
    salience=importlib.import_module(c['d'].__package__+'.origin_salience')
    original=salience.review_origin_salience;mirror_original=salience.reinforced_own_mirror;outcomes={}
    for mode in ('control','candidate'):
        salience.review_origin_salience=(lambda *a,**kw:None) if mode=='control' else original
        salience.reinforced_own_mirror=(lambda *a,**kw:None) if mode=='control' else mirror_original
        native={};started=time.perf_counter()
        def select(bars,levels,params,audit=None):
            return c['selection'].select_working_levels(bars,levels,params,audit=audit,
                full_bars=full,working_offset=c['offset'],attribution_audit=native)
        try:levels,selected,audit=f.replay(c,select)
        finally:
            salience.review_origin_salience=original
            salience.reinforced_own_mirror=mirror_original
        outcomes[mode]=dict(levels=levels,selected=selected,audit=c['h'].rebase_bar_indices(audit,c['offset']),
            attribution=native,seconds=time.perf_counter()-started)
        print(dict(mode=mode,working=len(selected),seconds=outcomes[mode]['seconds']),flush=True)
    control,trial=outcomes['control'],outcomes['candidate']
    assert control['audit']==c['snap']['selection_audit'],'baseline598 differs'
    before={r['price']:r for r in control['audit']};after={r['price']:r for r in trial['audit']}
    old={x.price for x in control['selected']};new={x.price for x in trial['selected']}
    RESULT.mkdir(parents=True,exist_ok=True)
    for name in ('preselection.json','historical_PN_context.json'):
        (RESULT/name).write_bytes((BASE/'result'/name).read_bytes())
    baseline=u.evaluate(BASE/'result/snapshot.json',BASE/'result/working_selection.json',OUT/'baseline_author_evaluation.json')
    write(RESULT/'audit_global.json',trial['audit'])
    print('Recompute public OHLC pipeline.',flush=True)
    api=importlib.import_module(c['d'].__package__.rsplit('.',1)[0]+'.snapshot')
    started=time.perf_counter();snapshot=api.discover_author_daily_levels(market['bars'],c['snap']['as_of_ms'])
    public_seconds=time.perf_counter()-started
    write(RESULT/'snapshot.json',snapshot)
    write(RESULT/'working_selection.json',dict(as_of_ms=snapshot['as_of_ms'],selection=sorted(
        [r for r in snapshot['selection_audit'] if r['decision']=='kept'],key=lambda r:r['price']),
        selection_count=sum(r['decision']=='kept' for r in snapshot['selection_audit']),production_promoted=False))
    evaluated=u.evaluate(RESULT/'snapshot.json',RESULT/'working_selection.json',RESULT/'author_evaluation.json')
    runtime=read(OUT/'runtime_before.json');active=read(OUT/'active_inputs_before.json')
    checks=dict(control598_exact=control['audit']==c['snap']['selection_audit'],
        raw598_all_retained=set(before)==set(after) and len(after)==598,
        raw_geometry_unchanged=all(a.structure==b.structure for a,b in zip(control['levels'],trial['levels'])),
        public_OHLC_all598_equals_native=snapshot['selection_audit']==trial['audit'],
        public_and_native_attribution_equal=snapshot['breakout_attribution']==trial['attribution'],
        unfinished_D1_excluded=snapshot['closed_D1_count']==len(full)==701<len(market['bars']),
        baseline_evaluator_integrity=all(baseline['legacy_evaluation']['integrity'].values())
            and all(baseline['selection_overrides_evaluation']['integrity'].values()),
        trial_evaluator_integrity=all(evaluated['legacy_evaluation']['integrity'].values())
            and all(evaluated['selection_overrides_evaluation']['integrity'].values()),
        active_and_runtime191_unchanged=len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        source_hashes_current=all(sha(ROOT/p)==h for p,h in u.HASHES.items()))
    for p in [OUT/'baseline_author_evaluation.json',*(RESULT/n for n in ('snapshot.json','audit_global.json',
        'working_selection.json','author_evaluation.json','preselection.json','historical_PN_context.json'))]:u.bind(p)
    report=dict(checks=checks,all_checks_passed=all(checks.values()),source_hashes=u.HASHES,
        counts=dict(raw=598,working_before=len(old),working_after=len(new),
            changed_audits=sum(before[p]!=after[p] for p in before)),
        removed=sorted(old-new),added=sorted(new-old),changed_prices=[p for p in before if before[p]!=after[p]],
        baseline_failed_author_constraints=u.failed_constraints(baseline),
        failed_author_constraints=u.failed_constraints(evaluated),
        passes_all_author_constraints=evaluated['passes_all_author_constraints'],
        full_public_pipeline_verified=checks['public_OHLC_all598_equals_native'],public_seconds=public_seconds,
        engineering_working_admission_hypothesis=True,raw_geometric_origins_not_relabelled=True,
        production_promoted=False,research_activation_pending_review=True)
    write(RESULT/'verification.json',report)
    print({k:report[k] for k in ('all_checks_passed','counts','removed','added','failed_author_constraints')},flush=True)
    assert all(checks.values())

if __name__=='__main__':main()
