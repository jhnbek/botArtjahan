"""Source-bound review of all completed v2 replay routes and frozen v3 guard tests.

Read-only toward candidates, source frames, runtime and previous results.
This is a review of the completed selector replay, not a new full discovery run.
"""
from collections import Counter
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL, STAGE = HERE.parent, HERE.parent.parent
T = STAGE.parent
spec = importlib.util.spec_from_file_location('_final_historical_review_common', T/'native_start_priority_20261120/common.py')
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
read, save, sha, rel = common.read, common.save, common.sha, common.rel

basefile = T/'origin_group_quality_20261120/public_result/snapshot.json'
replay = STAGE/'final_selector_result'
baseline, current = read(basefile), read(replay/'snapshot.json')
old = {(r['price'],r['bsu_index']):r for r in baseline['selection_audit']}
new = {(r['price'],r['bsu_index']):r for r in current['selection_audit']}
attribution = read(replay/'attribution.json')
old_attribution = baseline['breakout_attribution']
replay_report = read(replay/'report.json')
integration = read(HERE/'report.json')
v3 = read(LOCAL/'result_v3.json')

wrappers = attribution['historical_mirror_second_crossing']
route_rows, contracts, applied = [], [], []
refusals = Counter()
for row in wrappers:
    accepted = [p['contract'] for p in row['prepared'] if p.get('accepted')]
    contracts.extend(accepted)
    applied.extend(row['applied'])
    refusals.update(p.get('reason','unspecified') for p in row['prepared'] if not p.get('accepted'))
    route_rows.append(dict(origin=row['origin_index'],price=row['price'],kind=row['kind'],
        prepared_count=len(row['prepared']),accepted_count=len(accepted),applied_count=len(row['applied']),
        accepted_contract_identity_matches=all(c['current_identity']==dict(origin_index=row['origin_index'],price=row['price'],kind=row['kind']) for c in accepted)))

def contract_clock_ok(c):
    seq = c['sequence']
    return (c['physical_identity']['origin_index'] < seq['first_cross'] < seq['reclaim'] < seq['second_cross']
        <= c['reaction_last_index'] < c['evaluation_closed_count']
        and c['first_priority']['cutoff']==seq['first_cross']
        and c['second_priority']['cutoff']==seq['second_cross']
        and c['evaluation_known_index']==c['evaluation_closed_count']-1
        and c['historical_transition_known_index']==seq['second_cross']
        and c['earliest_current_group_admission_index'] is None)

def application_ok(a):
    transition = a['historical_transition_known_index']
    return (a['preserved_path_through_index']==transition-1
        and a['positive_partition_starts_index']==transition
        and a['current_evaluation_known_index']==700
        and a['earliest_historical_entry_authorized'] is False
        and a['actual_historical_candidate_availability_established'] is False
        and a['native_contacts_unchanged'] is True
        and a['own_strength_changed'] is False
        and a['contact_roles_changed'] is False
        and a['formation_existence_changed'] is False
        and all(s['breakout_excluded_positive_gain']==0 for s in a['steps'] if s['index']<transition))

binding_failures = []
for label, result in [('selector', replay_report),('integration', integration),('v3', v3)]:
    for path,digest in result['source_hashes'].items():
        if sha(common.ROOT/path)!=digest:
            binding_failures.append(dict(report=label,path=path,expected_sha256=digest,actual_sha256=sha(common.ROOT/path)))

reaction_changes = [dict(price=k[0],origin=k[1],before=old[k].get('reaction_episodes'),after=new[k].get('reaction_episodes'))
    for k in old if old[k].get('reaction_episodes')!=new[k].get('reaction_episodes')]
new_applied_identity = sorted({(a['current_identity']['price'],a['current_identity']['origin_index']) for a in applied})
checks = dict(
    source_bindings_current=not binding_failures,
    integration_routing_checks=integration['all_integration_checks_passed'],
    guard_v3_checks=v3['all_checks_passed'],
    all687_identities_preserved=len(old)==len(new)==687 and old.keys()==new.keys(),
    all687_own_strength_preserved=all(old[k]['independent_strength']==new[k]['independent_strength'] for k in old),
    all687_own_scores_preserved=all(old[k]['strength_score']==new[k]['strength_score'] for k in old),
    old_adjacent_applied_paths_identical=attribution['applied_paths']==old_attribution['applied_paths'],
    old_late_applied_paths_identical=attribution['late_ordinary_contacts']['applied_paths']==old_attribution['late_ordinary_contacts']['applied_paths'],
    every_wrapper_reviewed=len(route_rows)==len(wrappers)==89,
    every_accepted_contract_identity_matches=all(r['accepted_contract_identity_matches'] for r in route_rows),
    every_accepted_contract_clock_separated=bool(contracts) and all(contract_clock_ok(c) for c in contracts),
    every_application_preserves_earlier_path_and_own_view=bool(applied) and all(application_ok(a) for a in applied),
    one_accepted_contract_three_paths=len(contracts)==1 and len(applied)==3,
    native_reaction_changes_only_at_applied_subject={(r['price'],r['origin']) for r in reaction_changes}==set(new_applied_identity),
    valid_v3_results_equal_v2=v3['checks']['all_valid_outputs_match_v2'],
    no_runtime_promotion=replay_report['active_promoted'] is False)

sources = [Path(__file__),basefile,replay/'snapshot.json',replay/'attribution.json',replay/'report.json',
    HERE/'review.py',HERE/'report.json',LOCAL/'run_v3.py',LOCAL/'result_v3.json',
    HERE/'historical_second_crossing_v3.py',STAGE/'candidate_final/engine/breakout_attribution.py',
    STAGE/'candidate_final/engine/historical_second_crossing.py']
report = dict(schema='historical_consumer_final_integration_review_v1',checks=checks,
    all_checks_passed=all(checks.values()),source_binding_failures=binding_failures,
    scope=dict(completed_candidate='candidate_final',helper_in_completed_replay='v2',
        helper_v3_direct_checks=len(v3['checks']),integration_routing_checks=len(integration['integration_checks']),
        full_discovery_or_PN_recomputed=False,active_runtime_changed=False),
    historical_routes=route_rows,prepared_refusal_counts=dict(refusals),
    accepted_contract_count=len(contracts),applied_path_count=len(applied),native_reaction_changes=reaction_changes,
    old_adjacent_applied_path_count=len(attribution['applied_paths']),
    old_late_applied_path_count=len(attribution['late_ordinary_contacts']['applied_paths']),
    selected_result=dict(added=replay_report['added'],removed=replay_report['removed'],working_count=replay_report['working_count']),
    guard_fix=dict(path=rel(HERE/'historical_second_crossing_v3.py'),sha256=sha(HERE/'historical_second_crossing_v3.py'),
        observed_gap='v2 cached contracts could be reused after event/context changes; actual selector error not demonstrated',
        implementation='direct semantic comparison; only top-level context index/kind annotations ignored; current profile event membership and roles verified',
        current_producer_effect='all bounded valid native outputs equal v2',
        next_validation='root candidate_validated full discovery/public replay and all687 comparison; not replaced by this review'),
    limitations=['Historical current-group geometry is not earliest tradable availability.',
        'Partition is an engineering causal hypothesis using existing policy; exclusive cause is not claimed.',
        'The new working candidate 91227.7 needs separate whole-selection review.',
        'Source owner bars/rows are immutable inside one attribution instance; cache scope does not fingerprint mutable OHLC on each call.'],
    source_hashes={rel(p):sha(p) for p in sources})
save(HERE/'final_report.json',report)
print(json.dumps(dict(checks=checks,all_checks_passed=report['all_checks_passed'],
    new_applied_identity=new_applied_identity,native_changes=[(r['price'],r['origin']) for r in reaction_changes],
    final_report_sha256=sha(HERE/'final_report.json')),ensure_ascii=False))
