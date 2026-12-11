"""Independent whole-output review of one full run and eight source evaluators.

Reads saved outputs; no discovery, PN, selector replay or runtime mutation.
The small final quality helper is re-evaluated against saved facts only.
"""
from copy import deepcopy
import json
from pathlib import Path
import evaluate as ev
from review_mechanism import fixture, review

OUT, T, ROOT = ev.OUT, ev.T, ev.ROOT
STAGE = OUT.parent
PUBLIC = STAGE / 'public_result'
PREV = T / 'author_91227_rejection_20261123'
ACTIVE = T / 'author_touch_entry_quality_20261120'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def main():
    required = ['snapshot.json', 'verification.json', 'gate_summary.json', 'gate_runs.json', 'preselection.json',
        'historical_PN_context.json', 'catalog_coverage.json', 'catalog_reconciliation.json',
        'author_evaluation_v44.json', 'causal_credit_acceptance.json', 'group_evaluation.json',
        'author81787_evaluation.json', 'author91227_group_evaluation.json', 'author90422_group_evaluation.json',
        'role_evaluation/report.json', 'changes.json', 'guarded_frames.json']
    missing = [name for name in required if not (PUBLIC / name).is_file()]
    if missing:
        raise RuntimeError('Producer/evaluators not finished: ' + repr(missing))
    snapshot = ev.read(PUBLIC / 'snapshot.json')
    previous = ev.read(PREV / 'public_result/snapshot.json')
    active = ev.read(ACTIVE / 'confirmations_result/snapshot.json')
    producer, gates, runs = [ev.read(PUBLIC / n) for n in ['verification.json', 'gate_summary.json', 'gate_runs.json']]
    rows = {(r['price'], r['bsu_index']): r for r in snapshot['selection_audit']}
    old = {(r['price'], r['bsu_index']): r for r in previous['selection_audit']}
    active_rows = {(r['price'], r['bsu_index']): r for r in active['selection_audit']}
    history = [r for r in ev.read(MARKET)['bars'] if r['open_time_ms'] + 86400000 <= snapshot['as_of_ms']]
    selected = {k for k, r in rows.items() if r['decision'] == 'kept'}
    old_selected = {k for k, r in old.items() if r['decision'] == 'kept'}
    active_selected = {k for k, r in active_rows.items() if r['decision'] == 'kept'}
    runtime = ev.read(STAGE / 'runtime_before.json')
    protected = ev.read(STAGE / 'protected_inputs.json')
    mechanism = ev.read(OUT / 'mechanism_review.json')
    source_scope = ev.read(OUT / 'boundary_source_review.json')
    bindings = ev.read(STAGE / 'integration_binding.json')
    bad_sources = {name: ev.valid_hashes(value) for name, value in {
        'producer': producer['source_hashes'], 'gates': gates['source_hashes'], 'runtime': runtime,
        'protected': protected, 'mechanism': mechanism['source_hashes'], 'boundary': source_scope['source_hashes']}.items()}
    identity_keys_equal = rows.keys() == old.keys() == active_rows.keys()
    if not identity_keys_equal:
        raise RuntimeError('Candidate identities changed: cannot claim exact comparative review')
    changed = {}
    fields = ['reaction_episodes', 'origin_evidence', 'native_admission_strength_score', 'stopping_contacts',
        'independent_strength', 'strength_score', 'independent_mirror_formation', 'postformation_confirmations',
        'later_ordinary_contact_certificates', 'later_ordinary_scoping_refusals', 'channel_standalone_stop_quality']
    for field in fields:
        changed[field] = sorted(k for k in rows if rows[k].get(field) != old[k].get(field))
    # The fresh run reuses all136 previously validated guarded frames instead
    # of recomputing27 of them. Only these two computational counters may
    # differ; every attribution fact, proof and clock must still be exact.
    attribution_before = deepcopy(previous['breakout_attribution'])
    attribution_after = deepcopy(snapshot['breakout_attribution'])
    diagnostic_differences = []
    for counter in ['PN_prefix_count', 'PN_seconds']:
        before = attribution_before['late_ordinary_contacts']['stats'].pop(counter)
        after = attribution_after['late_ordinary_contacts']['stats'].pop(counter)
        if before != after:
            diagnostic_differences.append({'path': ['breakout_attribution', 'late_ordinary_contacts', 'stats', counter],
                'old': before, 'new': after, 'meaning': 'Work performed to reconstruct guarded PN frames, not market evidence or historical availability.'})
    current_frames = ev.read(PUBLIC / 'guarded_frames.json')
    prior_frames = ev.read(PREV / 'public_result/guarded_frames.json')
    f = fixture(PUBLIC / 'snapshot.json', PUBLIC / 'preselection.json')
    proof_reviews = []
    for key, row in rows.items():
        proof = row.get('same_side_channel_quality_review')
        if proof is None:
            continue
        reproduced = review(f, row['price'])
        witness = proof['same_side_native_witness']
        ep = witness['reaction']
        checks = {
            'saved_global_proof_reproduced_exactly': reproduced == proof,
            'candidate_rejected_after_previously_selected': row['decision'] == 'rejected' and old[key]['decision'] == 'kept',
            'no_original_native_or_own_change': all(row.get(field) == old[key].get(field) for field in fields),
            'physical_rejection_same_bar': proof['physical_reaction']['index'] == proof['physical_reaction']['end_index'] == proof['contact_index'],
            'independent_same_side_witness': ep['best']['index'] == witness['origin_index']
                and ep['best']['kind'] == proof['kind'] and ep['end_index'] > witness['origin_index']
                and not ep['index'] <= proof['contact_index'] <= ep['end_index'],
            'closed_current_evaluation_clock': proof['evaluation_known_at_ms'] == history[-1]['open_time_ms'] + 86400000,
            'proof_available_at_current_evaluation': proof['quality_evidence_known_at_ms'] <= proof['evaluation_known_at_ms']
                and proof['context_known_at_ms'] <= proof['quality_evidence_known_at_ms']
                and witness['known_at_ms'] == history[witness['known_index']]['open_time_ms'] + 86400000,
            'no_historical_trade_or_causal_transfer': proof['historical_boundary_at_subject_contact_claimed'] is False
                and proof['earliest_historical_admission_or_trade_claimed'] is False
                and proof['reaction_causally_allocated_to_boundary'] is False,
            'no_new_threshold_or_evidence_rewrite': proof['new_numeric_threshold'] is False
                and proof['independent_strength_unchanged'] is True and proof['physical_reactions_preserved'] is True
                and proof['ordinary_contacts_and_LP_roles_preserved'] is True,
        }
        proof_reviews.append({'price': key[0], 'origin': key[1], 'checks': checks, 'all_checks_passed': all(checks.values()),
            'same_side_boundary_status': 'Computed eligible comparison witness; no author working-level approval inferred.'})
    controls = []
    for price in [81787., 74900., 117896.7, 88560.1, 85211.1, 71805.2, 104203.9, 62216.4, 67300.1, 94000., 97963.2]:
        key = next(k for k in rows if k[0] == price)
        controls.append({'price': price, 'origin': key[1], 'selected': key in selected,
            'same_native': rows[key]['reaction_episodes'] == old[key]['reaction_episodes'],
            'same_own': rows[key]['independent_strength'] == old[key]['independent_strength']})
    author = ev.read(PUBLIC / 'author_evaluation_v44.json')
    j0242 = ev.read(PUBLIC / 'group_evaluation.json')
    accepted = ev.read(PUBLIC / 'author81787_evaluation.json')
    rejected_nov = ev.read(PUBLIC / 'author91227_group_evaluation.json')
    rejected_dec = ev.read(PUBLIC / 'author90422_group_evaluation.json')
    causal = ev.read(PUBLIC / 'causal_credit_acceptance.json')
    roles = ev.read(PUBLIC / 'role_evaluation/report.json')
    catalog = ev.read(PUBLIC / 'catalog_coverage.json')
    reconciled = ev.read(PUBLIC / 'catalog_reconciliation.json')
    semantic = {
        'v44_author_constraints': author['passes_all_author_constraints'],
        'April20_causal_credit': causal['all_checks_passed'],
        'typed_roles': all(roles['checks'].values()),
        'source_bound_catalog_reconciliation': all(reconciled['checks'].values()),
        'J0242_group': j0242['all_input_checks_passed'] and j0242['passes_current_review_gate'],
        'exact_81787_identity': accepted['passes_current_review_gate'],
        'reviewed_91227_group': rejected_nov['evaluation_valid'] and rejected_nov['pass'],
        'reviewed_90422_group': rejected_dec['evaluation_valid'] and rejected_dec['pass'],
    }
    previous_files = {p.relative_to(PREV / 'candidate').as_posix(): ev.sha(p) for p in (PREV / 'candidate').rglob('*.py')}
    current_files = {p.relative_to(STAGE / 'candidate').as_posix(): ev.sha(p) for p in (STAGE / 'candidate').rglob('*.py')}
    delta = {'added': sorted(current_files.keys() - previous_files.keys()), 'removed': sorted(previous_files.keys() - current_files.keys()),
        'changed': sorted(k for k in previous_files.keys() & current_files.keys() if previous_files[k] != current_files[k])}
    contract = ev.read(OUT / 'group_contract.json')
    reviewed_identity = contract['reviewed_identity']
    reviewed_key = next(k for k, r in old.items() if r['price'] == reviewed_identity['observed_wick_price']
        and r['bsu_time'] == reviewed_identity['bsu_time'])
    technical = {
        'producer_all_checks_pass': producer['all_checks_passed'],
        'all_bound_sources_runtime_and_protected_unchanged': all(not v for v in bad_sources.values()),
        'independent_mechanism_and_boundary_reviews_pass': mechanism['all_checks_passed'] and source_scope['all_checks_passed'],
        'full701_closed_market_same_asof': len(history) == 701 and snapshot['as_of_ms'] == previous['as_of_ms'] == active['as_of_ms'],
        'all687_exact_identities': len(rows) == 687 and identity_keys_equal,
        'all687_raw_geometry_exact_previous': ev.read(PUBLIC / 'preselection.json') == ev.read(PREV / 'public_result/preselection.json'),
        'full701_PN_exact_active': ev.read(PUBLIC / 'historical_PN_context.json') == ev.read(ACTIVE / 'confirmations_result/historical_PN_context.json'),
        'all687_own_profiles_and_scores_exact_previous_and_active': all(rows[k]['independent_strength'] == old[k]['independent_strength'] == active_rows[k]['independent_strength']
            and rows[k]['strength_score'] == old[k]['strength_score'] == active_rows[k]['strength_score'] for k in rows),
        'all_native_and_formation_facts_exact_previous': all(not values for values in changed.values()),
        'all_previous_attribution_facts_and_closed_proof_clocks_exact': attribution_after == attribution_before,
        'reused_guarded_frames_exact_and_counter_difference_explained': current_frames == prior_frames
            and len(current_frames['frames']) == 136
            and set(producer['closed_frames_reused']) == {r['closed_count'] for r in current_frames['frames']}
            and snapshot['breakout_attribution']['late_ordinary_contacts']['stats']['PN_prefix_count'] == 0
            and snapshot['breakout_attribution']['late_ordinary_contacts']['stats']['PN_seconds'] == 0,
        'catalog_proved_equal_active': snapshot['formation_catalog']['proved_formation_records'] == active['formation_catalog']['proved_formation_records'],
        'catalog_pending_equal_active': snapshot['formation_catalog']['pending_candidates'] == active['formation_catalog']['pending_candidates'],
        'new_quality_proofs_revalidate': bool(proof_reviews) and all(r['all_checks_passed'] for r in proof_reviews),
        'only_author_reviewed_group_removed_no_new_selected': old_selected - selected == {reviewed_key} and not selected - old_selected,
        'accepted_controls_retained': all(c['selected'] and c['same_native'] and c['same_own'] for c in controls),
        'helper_copy_exact_frozen_reviewed_source': bindings['source_sha256'] == bindings['target_sha256'] == ev.sha(ROOT / bindings['source']) == ev.sha(ROOT / bindings['target']),
        'only_reviewed_helper_and_final_selector_composition_changed': delta == {'added': ['engine/side_channel_quality.py'], 'removed': [], 'changed': ['engine/level_selection.py']},
        'all8_evaluators_completed': len(runs) == 8 and all(r['exit_code'] in [0, 1] and not r['stderr'] for r in runs),
        'legacy_catalog_M04_M05_FAIL_visible': catalog['all_author_areas_represented_in_catalog'] is False and catalog['missing_catalog_area_ids'] == ['M04', 'M05'],
        'prior_catalog_alias_reconciliation_preserved': reconciled['alias_checks'] == ev.read(PREV / 'public_result/catalog_reconciliation.json')['alias_checks'],
        'runtime194_files_unchanged': len(runtime) == 194 and not bad_sources['runtime'],
        'trading_and_model_activation_disabled': snapshot['automatic_orders_allowed'] is False and snapshot['active_model_connected'] is False,
    }
    supported = all(technical.values()) and all(semantic.values()) and not selected - old_selected
    paths = [Path(__file__), OUT / 'review_mechanism.py', OUT / 'mechanism_review.json', OUT / 'boundary_source_review.json',
        OUT / 'group_contract.json', STAGE / 'integration_binding.json', STAGE / 'runtime_before.json', STAGE / 'protected_inputs.json',
        STAGE / 'source_preferences_v44.json', PREV / 'public_result/snapshot.json', PREV / 'public_result/preselection.json',
        PREV / 'public_result/catalog_reconciliation.json', PREV / 'public_result/guarded_frames.json',
        OUT / 'public_review_pre_cache_accounting.json', OUT / 'verify_public_pre_cache_accounting.py',
        ACTIVE / 'confirmations_result/snapshot.json',
        ACTIVE / 'confirmations_result/historical_PN_context.json', MARKET,
        *[PUBLIC / name for name in required], *[STAGE / 'candidate' / name for name in current_files]]
    report = {'schema': 'independent_author90422_full_output_review_v1',
        'all_checks_passed': all(technical.values()) and all(semantic.values()),
        'all_technical_checks_passed': all(technical.values()), 'technical_checks': technical,
        'all_required_semantic_gates_passed': all(semantic.values()), 'semantic_gate_checks': semantic,
        'research_pointer_change_recommended': supported, 'research_pointer_advance_supported': supported,
        'reason': 'The full candidate preserves all own/native/formation evidence, all accepted controls and all eight '
            'confirmed source contracts, while removing the reviewed weak group without adding an unreviewed group. '
            'It can replace the known-failing research pointer.' if supported else 'One or more technical, semantic '
            'or new-selection checks remain unresolved; do not advance the research pointer.',
        'changed_native_identities': changed['reaction_episodes'], 'working_count': len(selected),
        'removed_from_previous': sorted(old_selected - selected), 'added_from_previous': sorted(selected - old_selected),
        'removed_from_active': sorted(active_selected - selected), 'added_from_active': sorted(selected - active_selected),
        'changed_fields': changed, 'controls': controls, 'proof_reviews': proof_reviews, 'candidate_code_delta': delta,
        'attribution_computational_counter_differences': diagnostic_differences,
        'reader_correction': {'first_FAIL_preserved': ev.rel(OUT / 'public_review_pre_cache_accounting.json'),
            'first_reader_source_preserved': ev.rel(OUT / 'verify_public_pre_cache_accounting.py'),
            'scope': 'First reader compared computational work counters as though they were immutable market evidence. '
                'The corrected reader retains exact comparison of all other attribution content and additionally '
                'requires every reused guarded frame to equal the prior validated frame. No pipeline output changed.'},
        'invalid_source_bindings': bad_sources,
        'catalog_scope': {'legacy_missing': catalog['missing_catalog_area_ids'],
            'reconciled_missing': reconciled['reconciled_coverage']['missing_catalog_area_ids'],
            'reconciled_working_missing': reconciled['reconciled_coverage']['missing_working_area_ids'],
            'old_reader_report_rewritten': False, 'all385_semantically_reviewed': False},
        'source_hashes': {ev.rel(p): ev.sha(p) for p in paths},
        'restrictions': ['Research candidate/result pointer only; runtime, trading and model activation remain separate.',
            'No model retraining, profit improvement, entry-scenario completion or complete385-review claim.',
            'Computed upper boundary is not an author-approved working level.',
            'Negative current-quality comparison is an engineering hypothesis, not historical causal ownership or entry permission.',
            'The existing catalogue-reader M04/M05 FAIL is preserved; source-bound alias reconciliation is reported separately.'],
        'engine_runs': 0, 'PN_runs': 0, 'runtime_changed_by_review': False, 'active_pointer_changed_by_review': False}
    (OUT / 'public_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (PUBLIC / 'final_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'working_count': len(selected),
        'research_pointer_change_recommended': supported, 'changed_native_identities': report['changed_native_identities'],
        'failed': [k for k, v in {**technical, **semantic}.items() if not v]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
