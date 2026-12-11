"""Reselect all native candidates with every relevant causal prefix covered."""
from common import *
from dataclasses import asdict
import argparse
import importlib
import time


def main(policy):
    result=OUT/('experiment' if policy=='nearest' else 'experiment_conservative')
    u=module(T/'sept20_breakout_attribution_20261021/shadow/run_replay.py','_general_eval_utils')
    u.OUT=result;u.PREFS=PREFS
    bundle=read(OUT/'catalogs.json');inventory=read(OUT/'inventory.json')
    assert bundle['all_checks_passed'] and inventory['all_checks_passed']
    for p,h in bundle['source_hashes'].items():u.bind(ROOT/p,h)
    for p in (Path(__file__),OUT/'catalogs.json',OUT/'common.py',OUT/'proposal/general_attribution.py',
              PREVIOUS/'proposal/recovery_observer.py',OUT/'source_scope/review.json'):
        u.bind(p)
    catalogs=bundle['catalogs']
    f,c=fixture();u.HASHES.update(c['bindings'])
    market=read(MARKET);bars=[b for b in market['bars'] if b['open_time_ms']+DAY<=c['snap']['as_of_ms']]
    full=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in bars]
    # Both observers consume this same verified causal catalog. Next-cross's
    # older API has a weaker clock contract, so validate the stronger one here.
    for key,certs in catalogs.items():
        i=int(key)
        for q in certs:
            assert 0<=q['origin_index']<=q['known_index']<=q['verification_known_index']<i
            assert q['source_closed_count']==i and q['verification_known_index']==i-1
            assert q['proof_indices'] and all(0<=j<=q['known_index'] for j in q['proof_indices'])
            assert bars[q['origin_index']]['high' if q['kind']=='H' else 'low']==q['price']
            quality=q['quality_certificate']
            assert quality['fresh_closed_prefix'] and quality['independent_foundation_established'] and quality['types']
            assert quality['prefix_last_index']==i-1
    subjects={r['price']:(r['bsu_index']+c['offset'],
        'H' if abs(bars[r['bsu_index']+c['offset']]['high']-r['price'])<=
               abs(bars[r['bsu_index']+c['offset']]['low']-r['price']) else 'L') for r in c['rows']}
    baseline_ids={(r['contact_index'],r['price'],r['kind']) for r in inventory['contexts']
                  if r['historical_extrema_geometry_count'] and r['baseline_qualifying_contribution']}
    helper=module(BASE/'candidate/engine/breakout_path.py','_general_trial_path')
    recovery=module(PREVIOUS/'proposal/recovery_observer.py','_general_trial_recovery')
    adapter=module(OUT/'proposal/general_attribution.py','_general_trial_adapter')
    detector=importlib.import_module(c['d'].__package__+'.detector_prototype')
    proximity=detector.BREAKOUT_CLOSE_NEAR_LEVEL_ATR
    original=c['selection'].ordinary_departures;outcomes={}
    for mode in ('control','trial'):
        diagnostics=adapter.diagnostics();native={}
        def departures(bars,price,events,params,minimum=None,*,contexts=None,attribution=None):
            if mode=='trial':
                attribution=adapter.GeneralAttribution(attribution,bars=full_dicts,offset=c['offset'],
                    subjects=subjects,catalogs=catalogs,baseline_ids=baseline_ids,params=params,minimum=minimum,
                    proximity=proximity,recovery=recovery,breakout=helper,report=diagnostics,policy=policy)
            return original(bars,price,events,params,minimum,contexts=contexts,attribution=attribution)
        full_dicts=bars
        def select(local_bars,levels,params,audit=None):
            return c['selection'].select_working_levels(local_bars,levels,params,audit=audit,
                full_bars=full,working_offset=c['offset'],attribution_audit=native)
        c['selection'].ordinary_departures=departures;started=time.perf_counter()
        try:levels,selected,audit=f.replay(c,select)
        finally:c['selection'].ordinary_departures=original
        outcomes[mode]=dict(levels=levels,selected=selected,audit=c['h'].rebase_bar_indices(audit,c['offset']),
            diagnostics=diagnostics,seconds=time.perf_counter()-started)
        print(dict(mode=mode,selected=len(selected),partitions=len(diagnostics['partitions']),
                   missing=len(diagnostics['missing']),seconds=outcomes[mode]['seconds']),flush=True)
    control,trial=outcomes['control'],outcomes['trial']
    assert control['audit']==c['snap']['selection_audit'],'native control mismatch'
    coverage=trial['diagnostics']
    write(result/'coverage.json',dict(qualifying_contexts=list(coverage['coverage'].values()),
        missing=list(coverage['missing'].values()),all_qualifying_context_dates_covered=not coverage['missing']))
    assert not coverage['missing'],'new qualifying contexts need additional fresh prefixes'
    before={a['price']:a for a in control['audit']};after={a['price']:a for a in trial['audit']}
    old={x.price for x in control['selected']};new={x.price for x in trial['selected']}
    display=module(T/'directional_reaction_resume_20261020/causal_replay/run_replay.py','_general_trial_display')
    display.BASE=BASE;shown=display.native_display(c,trial['selected'])
    snap=deepcopy(c['snap']);snap['selection_audit']=trial['audit']
    snap['levels']=c['h'].rebase_bar_indices([asdict(x) for x in shown],c['offset'])
    keep={(r['bsu_index'],r['price']) for r in trial['audit'] if r['decision']=='kept'}
    shown_ids={(r['bsu_index'],r['price']) for r in snap['levels']}
    observation=snap['historical_mirror_observation']
    for group in (observation['eligibility'],observation['relation_refusals'],snap['historical_mirror_relations']):
        for row in group:
            identity=row.get('origin_index',row.get('index')),row.get('quoted_price',row.get('price'))
            row['selected_in_working_snapshot']=identity in keep;row['returned_in_snapshot']=identity in shown_ids
    snap['general_reselection']=dict(all_qualifying_context_dates_covered=True,
        full_discovery_rerun=False,general_promotion_allowed=False,production_promoted=False,parent_policy=policy)
    write(result/'snapshot.json',snap)
    write(result/'working_selection.json',dict(as_of_ms=snap['as_of_ms'],
        selection=sorted([r for r in trial['audit'] if r['decision']=='kept'],key=lambda r:r['price']),
        selection_count=len(new),production_promoted=False))
    (result/'preselection.json').write_bytes((BASE/'result/preselection.json').read_bytes())
    write(result/'partitions.json',list(coverage['partitions'].values()))
    write(result/'protected_subjects.json',list(coverage['protected'].values()))
    write(result/'audit_global.json',trial['audit'])
    evaluated=u.evaluate(result/'snapshot.json',result/'working_selection.json',result/'author_evaluation.json')
    runtime=read(OUT/'runtime_before.json');active=read(OUT/'active_inputs_before.json')
    checks=dict(baseline598_exact=control['audit']==c['snap']['selection_audit'],
        all598_present=len(after)==598 and set(before)==set(after),
        all_trial_qualifying_contexts_covered=not coverage['missing'],
        native_geometry_unchanged=all(a.structure==b.structure for a,b in zip(control['levels'],trial['levels'])),
        no_production_or_active_changes=all(sha(ROOT/p)==h for p,h in {**runtime,**active}.items()),
        all_bound_sources_match=all(sha(ROOT/p)==h for p,h in u.HASHES.items()),
        evaluator_integrity=all(evaluated['legacy_evaluation']['integrity'].values())
            and all(evaluated['selection_overrides_evaluation']['integrity'].values()))
    for name in ('snapshot.json','working_selection.json','preselection.json','partitions.json','coverage.json',
                 'protected_subjects.json','audit_global.json','author_evaluation.json'):u.bind(result/name)
    report=dict(schema='general_closed_prefix_recovery_experiment_v1',checks=checks,
        all_checks_passed=all(checks.values()),source_hashes=u.HASHES,parent_policy=policy,
        counts=dict(raw=598,before=len(old),after=len(new),changed_audits=sum(before[p]!=after[p] for p in before),
                    fresh_prefixes=len(catalogs),partitions=len(coverage['partitions']),
                    parent_sensitive_paths=sum(r['numerically_distinct_parent_outcomes']>1 for r in coverage['partitions'].values())),
        removed=sorted(old-new),added=sorted(new-old),failed_author_constraints=u.failed_constraints(evaluated),
        changed_prices=[p for p in before if before[p]!=after[p]],
        author_regression_guards={str(p):before[p]==after[p] for p in (117896.7,80092.3)},
        scope=dict(verified_prefixes=sorted(map(int,catalogs)),all598_reselected=True,
            all_qualifying_reachable_reaction_dates_covered=True,full_discovery_rerun=False,
            causal_prefixes_precomputed_not_integrated=True),
        general_promotion_allowed=False,active_candidate_switch_allowed=False,production_promoted=False)
    write(result/'report.json',report)
    print({k:report[k] for k in ('all_checks_passed','counts','removed','added','failed_author_constraints')},flush=True)
    assert report['all_checks_passed']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--policy',choices=('nearest','least_subtraction'),default='nearest')
    main(p.parse_args().policy)
