"""Verify integrated accounting, then rerun the public OHLC discovery pipeline."""
from copy import deepcopy
from dataclasses import asdict, replace
import importlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'weak_68839_continuation_20261020'
PREVIOUS=T/'sept20_breakout_attribution_20261021'
PREFS=PREVIOUS/'source_preferences_v28.json'
RESULT=OUT/'result'

def main():
    spec=importlib.util.spec_from_file_location('_native_verification_utils',PREVIOUS/'shadow/run_replay.py')
    u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
    u.OUT=RESULT;u.PREFS=PREFS
    u.bind(Path(__file__))
    for p in (OUT/'candidate').rglob('*.py'):u.bind(p)
    runtime=u.read(OUT/'runtime_before.json');frozen=u.read(OUT/'active_inputs_before.json')
    fixture=u.module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_integrated_fixture')
    source=inspect.getsource(fixture.fixture)
    needle="T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert source.count(needle)==1
    namespace=dict(fixture.__dict__,BASE=BASE,PREFS_PATH=PREFS)
    exec(compile(source.replace(needle,'PREFS_PATH'),'<native_verification_fixture>','exec'),namespace)
    c=namespace['fixture'](OUT/'candidate');u.HASHES.update(c['bindings'])
    market=u.read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    full=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)
          for b in market['bars'] if b['open_time_ms']+86400000<=c['snap']['as_of_ms']]
    outcomes={}
    for mode,enabled in [('disabled',False),('native',True)]:
        diagnostic={};started=time.perf_counter()
        def selector(bars,levels,params,audit=None):
            return c['selection'].select_working_levels(bars,levels,
                replace(params,working_breakout_attribution=enabled),audit=audit,
                full_bars=full,working_offset=c['offset'],attribution_audit=diagnostic)
        levels,selected,audit=fixture.replay(c,selector)
        outcomes[mode]=dict(levels=levels,selected=selected,
            audit=c['h'].rebase_bar_indices(audit,c['offset']),diagnostic=diagnostic,
            seconds=time.perf_counter()-started)
        print(json.dumps(dict(mode=mode,raw=len(audit),selected=len(selected),
            matched=diagnostic.get('matched_origin_count'),seconds=outcomes[mode]['seconds'])),flush=True)
    control,trial=outcomes['disabled'],outcomes['native']
    old_shadow=u.read(PREVIOUS/'shadow/audit_global.json')
    assert control['audit']==c['snap']['selection_audit'],'disabled baseline differs'
    assert trial['audit']==old_shadow,'native accounting differs from reviewed shadow'
    old_kept={x.price for x in control['selected']};new_kept={x.price for x in trial['selected']}
    before={x['price']:x for x in control['audit']};after={x['price']:x for x in trial['audit']}
    changed=[p for p in before if before[p]!=after[p]]
    u.write(RESULT/'audit_global.json',trial['audit'])
    u.write(RESULT/'native_attribution.json',trial['diagnostic'])
    print('Public pipeline: fresh raw discovery, complete current PN graph and closed-prefix PN graphs.',flush=True)
    snapshot_module=importlib.import_module(c['d'].__package__.rsplit('.',1)[0]+'.snapshot')
    started=time.perf_counter()
    # Include the original unfinished bar. The public API must discard it by opening+DAY.
    snapshot=snapshot_module.discover_author_daily_levels(market['bars'],c['snap']['as_of_ms'])
    public_seconds=time.perf_counter()-started
    u.write(RESULT/'snapshot.json',snapshot)
    print(json.dumps(dict(mode='public_OHLC_pipeline',seconds=public_seconds,
        raw=len(snapshot['selection_audit']),displayed=len(snapshot['levels']))),flush=True)
    assert snapshot['selection_audit']==trial['audit'],'public discovery differs from native saved-profile replay'
    assert snapshot['breakout_attribution']==trial['diagnostic'],'public attribution history differs'
    working=dict(as_of_ms=snapshot['as_of_ms'],selection=sorted(
        [r for r in trial['audit'] if r['decision']=='kept'],key=lambda r:r['price']),
        selection_count=len(new_kept),production_promoted=False)
    u.write(RESULT/'working_selection.json',working)
    # Inputs preserved for downstream review; full discovery equality is checked above.
    for name in ('preselection.json','historical_PN_context.json'):
        (RESULT/name).write_bytes((BASE/'result'/name).read_bytes())
    evaluated=u.evaluate(RESULT/'snapshot.json',RESULT/'working_selection.json',RESULT/'author_evaluation.json')
    legacy=deepcopy(evaluated['legacy_evaluation'])
    legacy['combined_evaluation_source']=dict(path=(RESULT/'author_evaluation.json').relative_to(ROOT).as_posix(),
        sha256=u.sha(RESULT/'author_evaluation.json'))
    u.write(RESULT/'legacy_author_evaluation.json',legacy)
    checks=dict(
        baseline_all598_exact=control['audit']==c['snap']['selection_audit'] and len(before)==len(after)==598,
        integrated_all598_equals_reviewed_shadow=trial['audit']==old_shadow,
        public_OHLC_pipeline_all598_equals_native=snapshot['selection_audit']==trial['audit'],
        public_pipeline_attribution_equals_native=snapshot['breakout_attribution']==trial['diagnostic'],
        public_excludes_unfinished_bar=snapshot['closed_D1_count']==len(full)==701<len(market['bars']),
        all_native_geometry_roles_preserved=all(a.structure==b.structure for a,b in zip(control['levels'],trial['levels'])),
        raw_origin_identities_preserved={(p,r['bsu_index']) for p,r in before.items()}=={(p,r['bsu_index']) for p,r in after.items()},
        only_author_rejected_sept20_removed=old_kept-new_kept=={80092.3} and not new_kept-old_kept,
        other597_entire_audits_preserved=changed==[80092.3],
        prefix_PN_recomputed=bool(trial['diagnostic']['prefixes']) and all(
            x['status']=='verified' and x['full_closed_prefix_PN_recomputed']
            and not x['current_saved_PN_subset_used'] for x in trial['diagnostic']['prefixes']),
        native_boundaries_independent_and_prePN=all(x['prior_boundary_independent_of_origin']
            and x['boundary']['verification_known_index']<x['PN_index']
            for x in trial['diagnostic']['observations']),
        no_saved_chain_input=trial['diagnostic']['no_teacher_or_saved_chain_inputs'],
        snapshot_integrity=all(evaluated['legacy_evaluation']['integrity'].values())
            and all(evaluated['selection_overrides_evaluation']['integrity'].values()),
        frozen_active_inputs_unchanged=all(u.sha(ROOT/p)==h for p,h in frozen.items()),
        runtime191_unchanged=len(runtime)==191 and all(u.sha(ROOT/p)==h for p,h in runtime.items()),
        candidate_and_bound_sources_unchanged=all(u.sha(ROOT/p)==h for p,h in u.HASHES.items()))
    for name in ('audit_global.json','native_attribution.json','snapshot.json','working_selection.json',
                 'preselection.json','historical_PN_context.json','author_evaluation.json','legacy_author_evaluation.json'):
        u.bind(RESULT/name)
    report=dict(schema='native_breakout_attribution_verification_v1',checks=checks,
        all_checks_passed=all(checks.values()),source_hashes=u.HASHES,
        counts=dict(raw=len(after),working_before=len(old_kept),working=len(new_kept),
            displayed=len(snapshot['levels']),changed_audit_rows=len(changed)),
        selected_removed=sorted(old_kept-new_kept),selected_added=sorted(new_kept-old_kept),
        changed_prices=changed,failed_author_constraints=u.failed_constraints(evaluated),
        public_pipeline_seconds=public_seconds,
        replay_seconds={k:v['seconds'] for k,v in outcomes.items()},
        fresh_full_discovery_completed=True,current_and_prefix_PN_recomputed=True,
        raw_export_preserved_from_baseline=True,
        same_as_prior_shadow_without_saved_ledger=True,
        research_activation_pending_independent_review=True,production_promoted=False,
        complete_level_learning_claimed=False,pattern_is_bounded_engineering_hypothesis=True)
    u.write(RESULT/'verification.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],counts=report['counts'],
        failures=[k for k,v in checks.items() if not v],failed_author_constraints=report['failed_author_constraints'])),flush=True)
    assert report['all_checks_passed']

if __name__=='__main__':main()
