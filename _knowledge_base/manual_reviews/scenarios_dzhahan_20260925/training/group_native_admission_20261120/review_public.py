"""Verify the full producer, proof scope, catalogue reconciliation and runtime."""
from common import *


def main():
    folder=OUT/'public_result'
    full=read(folder/'snapshot.json')
    producer=read(folder/'verification.json')
    gates=read(folder/'gate_summary.json')
    prior=read(BASE/'public_result/snapshot.json')
    runtime=read(OUT/'runtime_before.json')
    protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime);assert_bindings(protected)
    assert_bindings(producer['source_hashes']);assert_bindings(gates['source_hashes'])
    old={(r['price'],r['bsu_index']):r for r in prior['selection_audit']}
    rows={(r['price'],r['bsu_index']):r for r in full['selection_audit']}
    attribution=full['breakout_attribution']
    wrappers=attribution['historical_mirror_second_crossing']
    applied=[w for w in wrappers if w['applied']]
    native_changed=[k for k in rows if old[k]['reaction_episodes']!=rows[k]['reaction_episodes']]
    applied_ids={(w['price'],w['origin_index']) for w in applied}
    refused=[r for w in wrappers for r in w['cache_scope_refusals']]
    current_subjects=set()
    proof_checks=[]
    for wrapper in applied:
        contracts=[p['contract'] for p in wrapper['prepared'] if p.get('accepted')]
        for contract in contracts:
            current=contract['current_identity'];current_subjects.add((current['price'],current['origin_index']))
            proof_checks.append(dict(current_identity=current,
                physical_identity=contract['physical_identity'],
                second_cross=contract['sequence']['second_cross'],
                evaluation_known_index=contract['evaluation_known_index'],
                event_clock=contract['event']['known_index'],
                whole_view_is_current=contract['evaluation_known_index']==700,
                physical_wick_distinct_from_current=contract['physical_identity']!=current,
                no_historical_entry_permission=contract['earliest_historical_entry_authorized'] is False
                    if 'earliest_historical_entry_authorized' in contract else contract['entry_permission'] is False))
    checks=dict(full_pipeline_checks_pass=producer['all_checks_passed'],
        all_required_gates_pass=gates['all_required_checks_passed'],
        full_all687_equal_to_reviewed_replay=full['selection_audit']==read(OUT/'final_selector_result/snapshot.json')['selection_audit'],
        all_native_changes_exactly_match_applied_identities=set(native_changed)==applied_ids==current_subjects,
        no_real_consumer_cache_scope_refusal=not refused,
        all_current_view_clocks_separate=all(p['whole_view_is_current'] and p['no_historical_entry_permission'] for p in proof_checks),
        author81787_preserved=rows[(81787.0,560)]['decision']=='kept',
        all_runtime_hashes_equal=all(sha(ROOT/p)==h for p,h in runtime.items()),
        protected_inputs_unchanged=all(sha(ROOT/p)==h for p,h in protected.items()))
    sources=[Path(__file__),folder/'snapshot.json',folder/'verification.json',folder/'gate_summary.json',
        OUT/'final_selector_result/snapshot.json',BASE/'public_result/snapshot.json',
        OUT/'historical_consumer/result_v3.json',OUT/'foundation_review/helper_contracts.json']
    report=dict(checks=checks,all_checks_passed=all(checks.values()),proof_checks=proof_checks,
        changed_native_identities=sorted(native_changed),applied_historical_subjects=len(applied),
        historical_subjects_examined=len(wrappers),cache_scope_refusals=refused,
        runtime_files_checked=len(runtime),active_promoted=False,model_retrained=False,
        author_confirmation_of_new91227_established=False,
        source_hashes={rel(p):sha(p) for p in sources})
    save(folder/'final_review.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','proof_checks')},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
