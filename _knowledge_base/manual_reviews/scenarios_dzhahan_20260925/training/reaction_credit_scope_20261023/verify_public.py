"""Verify public reconstruction and preserved confirmation scopes."""
from prepare import *
import importlib,time,ast
def main():
    c,f=fixture(OUT/'candidate');api=importlib.import_module(c['d'].__package__.rsplit('.',1)[0]+'.snapshot')
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path);trial=read(OUT/'result/snapshot.json');before=c['snap']
    start=time.perf_counter();public=api.discover_author_daily_levels(market['bars'],trial['as_of_ms'])
    write(OUT/'public_result/snapshot.json',public)
    b={r['price']:r for r in before['selection_audit']};a={r['price']:r for r in public['selection_audit']}
    groups=('dense_group','separated_stopping_group')
    checks=dict(full_public_all598_equals_replay=public['selection_audit']==trial['selection_audit'],
        public_PN_attribution_equal=public['breakout_attribution']==trial['breakout_attribution'],
        all598_native_stopping_contexts_preserved=all(a[p]['stopping_contacts']==b[p]['stopping_contacts'] for p in b),
        all598_groups_preserved=all(all(a[p]['origin_evidence'].get(k)==b[p]['origin_evidence'].get(k) for k in groups) for p in b),
        no_valid_foundation_losses=all(not b[p]['origin_evidence']['valid'] or a[p]['origin_evidence']['valid'] for p in b),
        only_closed701=public['closed_D1_count']==701<len(market['bars']),
        group62389_evidence_and_score_preserved=a[62389.4]['origin_evidence']==b[62389.4]['origin_evidence'] and a[62389.4]['strength_score']==b[62389.4]['strength_score'],
        target_Aug19_reaction_and_body_credit_absent=all(not any(e['best']['index']==666 for e in a[p]['reaction_episodes'])
            and not any(e['index']==666 for e in a[p]['origin_evidence']['body_strength_evidence']) for p in (64137.1,64136.)),
        all_v32_constraints=read(OUT/'result/verification.json')['passes_all_author_constraints'],
        no_active_runtime_change=all(sha(ROOT/p)==h for name in ('active_inputs_before.json','runtime_before.json') for p,h in read(OUT/name).items()))
    # Use the full pipeline snapshot rather than retaining older provenance in
    # the replay shell. Ordinary decisions were already compared above.
    (OUT/'result/snapshot.json').write_bytes((OUT/'public_result/snapshot.json').read_bytes())
    u=module(T/'sept20_breakout_attribution_20261021/shadow/run_replay.py','_public_credit_eval');u.PREFS=PREFS;u.OUT=OUT/'result'
    evaluation=u.evaluate(OUT/'result/snapshot.json',OUT/'result/working_selection.json',OUT/'result/author_evaluation.json')
    checks['full_public_evaluation_integrity']=evaluation['passes_all_author_constraints']
    for p in OUT.rglob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    report=dict(checks=checks,all_checks_passed=all(checks.values()),public_seconds=round(time.perf_counter()-start,2),
        source_hashes={rel(market_path):sha(market_path),**{rel(p):sha(p) for p in (OUT/'candidate').rglob('*.py')}},
        scope='bounded reaction-credit consumer; not universal accumulation detection',production_promoted=False)
    write(OUT/'public_result/verification.json',report)
    print({'all_checks_passed':all(checks.values()),'checks':checks},flush=True)
    assert all(checks.values())
if __name__=='__main__':main()
