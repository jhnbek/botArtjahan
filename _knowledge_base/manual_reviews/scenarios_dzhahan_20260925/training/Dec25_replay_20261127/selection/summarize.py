"""Read completed public runs; produce dated review without another engine run."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
DAY = 86400000
ASOF = 1766620800000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.resolve().relative_to(ROOT).as_posix()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def date(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).date().isoformat()


def main():
    assert not (OUT / 'summary.json').exists(), 'Completed summary is immutable'
    bars = read(OUT.parent / 'capture/closed_bars.json')
    market = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    sources = [Path(__file__), OUT / 'run_public.py', OUT / 'run_trial.py', OUT / 'baseline_verification.json', market,
        OUT.parent / 'capture/verification_final.json', OUT.parent / 'capture/closed_bars.json',
        T / 'author_Aug29_neighbor_20261127/source_review/report.json',
        T / 'author_88560_group_20261124/source_review/report.json',
        T / 'J0242_quality_20261125/source_review/report.json',
        T / 'J0242_quality_20261125/collateral_review/J0218_current_role_bridge.json']
    checks = {}
    cases = {}
    target_specs = {
        'Aug29_author_preferred': ('2025-08-29', 'L', 107432.6),
        'Jul3_comparison_neighbor': ('2025-07-03', 'L', 108455.1),
        'J0242_representative': ('2025-10-12', 'H', 115749.0),
        'Oct26_author_conditional_local': ('2025-10-26', 'H', 115583.0),
        'Apr2_88560_author_group': ('2025-04-02', 'H', 88560.1),
    }
    for case in ('baseline', 'trial'):
        folder = OUT / case
        report = read(folder / 'report.json')
        manifest = read(folder / 'manifest.json')
        authoritative = read(OUT / 'baseline_verification.json') if case == 'baseline' else report
        checks[case + '_complete_public_checks'] = authoritative['all_checks_passed']
        checks[case + '_manifest_exact'] = all(sha(folder / path) == digest for path, digest in manifest.items())
        snapshot = read(folder / 'snapshot.json')
        audit = snapshot['selection_audit']
        raw = read(folder / 'preselection.json')
        selector_selected = read(folder / 'selector_selected_levels.json')
        params = read(folder / 'selection_params.json')
        source_paths = [folder / name for name in ('report.json', 'manifest.json', 'snapshot.json', 'preselection.json',
            'selection_params.json', 'selector_context.json', 'selector_selected_levels.json', 'actual_modules.json')]
        sources.extend(source_paths)
        by_raw = {(x['bsu_index'], x['bsu_time'], x['price']): x for x in raw}
        selector_ids = {(x['bsu_index'], x['bsu_time'], x['price']) for x in selector_selected}
        kept_ids = {(x['bsu_index'], x['bsu_time'], x['price']) for x in audit if x['decision'] == 'kept'}
        public_ids = {(x['bsu_index'], x['bsu_time'], x['price']) for x in snapshot['levels']}
        checks[case + '_ordered_full_raw_identity_equals_full_audit'] = [
            (x['bsu_index'], x['bsu_time'], x['price']) for x in raw] == [
            (x['bsu_index'], x['bsu_time'], x['price']) for x in audit]
        checks[case + '_raw_identities_unique'] = len(by_raw) == len(raw)
        checks[case + '_selector_identities_unique'] = len(selector_ids) == len(selector_selected)
        checks[case + '_public_identities_unique'] = len(public_ids) == len(snapshot['levels'])
        checks[case + '_kept_count_equals_selected_object_count'] = sum(x['decision'] == 'kept' for x in audit) == len(selector_selected)
        checks[case + '_all_selector_objects_are_kept'] = selector_ids == kept_ids
        checks[case + '_public_tail_is_subset_of_kept'] = public_ids.issubset(kept_ids)
        checks[case + '_working_offset_zero'] = params['working_offset'] == 0
        clocks = []
        for row in audit:
            profile = row.get('independent_strength', {}).get('profile')
            if not isinstance(profile, dict):
                clocks.append({'identity': [row['bsu_index'], row['bsu_time'], row['price']], 'error': 'missing_own_profile'})
                continue
            for event in profile.get('events', []):
                idx = event.get('index')
                known = event.get('known_index')
                if not isinstance(idx, int) or not 0 <= idx < len(bars) or not isinstance(known, int) or not idx <= known < len(bars):
                    clocks.append({'identity': [row['bsu_index'], row['bsu_time'], row['price']], 'event': event, 'error': 'event_index_or_clock_not_closed'})
                elif date(bars[idx]['open_time_ms']) != event.get('time', '')[:10]:
                    clocks.append({'identity': [row['bsu_index'], row['bsu_time'], row['price']], 'event': event, 'error': 'event_date_index_mismatch'})
        checks[case + '_all_own_event_dates_and_clocks_closed'] = not clocks
        targets = {}
        for label, (day, kind, price) in target_specs.items():
            indices = [i for i, b in enumerate(bars) if date(b['open_time_ms']) == day]
            assert len(indices) == 1
            idx = indices[0]
            checks[case + '_' + label + '_dated_actual_wick'] = bars[idx]['high' if kind == 'H' else 'low'] == price
            rows = [x for x in audit if x['bsu_index'] == idx and x['bsu_time'][:10] == day and x['price'] == price]
            checks[case + '_' + label + '_no_duplicate_exact_identity'] = len(rows) <= 1
            if not rows:
                targets[label] = {'date': day, 'kind': kind, 'price': price, 'present': False}
                continue
            row = rows[0]
            key = (row['bsu_index'], row['bsu_time'], row['price'])
            raw_row = by_raw[key]
            own = row.get('independent_strength', {})
            profile = own.get('profile', {})
            native = raw_row.get('structure') or {}
            targets[label] = {
                'date': day, 'kind': kind, 'price': price, 'index': idx, 'present': True,
                'selected_by_working_selector': key in selector_ids, 'present_in_public_tail': key in public_ids,
                'decision': row['decision'], 'reasons': row['reasons'], 'scope_from_raw': raw_row.get('scope'),
                'native_strength_score': row.get('native_admission_strength_score'),
                'own_strength_score': own.get('score'), 'native_reaction_episodes': row.get('reaction_episodes'),
                'native_origin_evidence': row.get('origin_evidence'), 'own_origin_strength_evidence': own.get('origin_strength_evidence'),
                'own_touch_entry_evidence': own.get('touch_entry_evidence'),
                'native_profile': {k: native.get(k) for k in ('kind', 'mirror_pair', 'strong', 'basis_tags', 'qualified_index', 'qualified_time', 'events', 'rejection_reasons')},
                'own_profile': {k: profile.get(k) for k in ('kind', 'mirror_pair', 'strong', 'basis_tags', 'qualified_index', 'qualified_time', 'events', 'rejection_reasons')},
                'native_and_own_existence_not_equated_with_working_admission': True,
            }
        save(OUT / 'dated_review' / (case + '.json'), {'schema': 'Dec25_actual_dated_level_roles_v1',
            'as_of_ms': ASOF, 'targets': targets, 'own_event_clock_errors': clocks,
            'not_a_new_author_label_or_universal_selection_requirement': True})
        cases[case] = {
            'all_checks_passed': authoritative['all_checks_passed'], 'candidate': report['candidate'],
            'initial_strict_report_passed': report['all_checks_passed'],
            'authoritative_verification': rel(OUT / 'baseline_verification.json') if case == 'baseline' else rel(folder / 'report.json'),
            'raw_count': len(raw), 'selector_kept_count': len(selector_selected),
            'public_level_count': len(snapshot['levels']),
            'selector_kept': [{'price': x['price'], 'date': x['bsu_time'], 'index': x['bsu_index']} for x in selector_selected],
            'public_levels': [{'price': x['price'], 'date': x['bsu_time'], 'index': x['bsu_index'], 'scope': x['scope']} for x in snapshot['levels']],
            'seconds': report['timing'], 'paths': {name: rel(folder / name) for name in ('report.json', 'snapshot.json', 'preselection.json',
                'selection_params.json', 'selector_selected_levels.json', 'selection_audit.json', 'actual_modules.json', 'comparison_to_frozen.json', 'manifest.json')},
            'dated_role_review': rel(OUT / 'dated_review' / (case + '.json')),
        }
    baseline_verification = read(OUT / 'baseline_verification.json')
    checks['baseline_exact_all_engine_fields_excluding_one_measured_runtime_leaf'] = baseline_verification['all_checks_passed'] and baseline_verification['full_snapshot_engine_evidence_equality_excluding_exact_runtime_diagnostic']
    checks['baseline_verification_sources_unchanged'] = all(sha(ROOT / p) == h for p, h in baseline_verification['source_hashes'].items())
    j0218 = read(T / 'J0242_quality_20261125/collateral_review/J0218_current_role_bridge.json')
    future_core = j0218['source']['exact_dated_core']
    checks['J0218_dated_core_entirely_after_cutoff'] = all(x[0] >= '2025-12-25' for x in future_core)
    j0218_scope = {'status': 'NOT_APPLICABLE_AT_THIS_CUTOFF', 'source_core': future_core,
        'reason': 'Dated source core starts 2026-02-19, after the last available bar 2025-12-24. No historical negative or mandatory selection is inferred by price.',
        'current_J0218_PASS_reused_as_historical_PASS': False}

    # Existing J0242 evaluator needs a producer verification beside snapshot.
    # Make an explicit unchanged snapshot copy, with BTC source binding traced
    # through captured exact market rows. No snapshot fields are reconstructed.
    gate = OUT / 'dated_review/J0242_inputs'
    gate.mkdir(parents=True, exist_ok=True)
    (gate / 'snapshot.json').write_bytes((OUT / 'trial/snapshot.json').read_bytes())
    checks['J0242_gate_snapshot_byte_exact'] = sha(gate / 'snapshot.json') == sha(OUT / 'trial/snapshot.json')
    gate_sources = {rel(p): sha(p) for p in [market, OUT.parent / 'capture/closed_bars.json',
        OUT.parent / 'capture/verification_final.json', OUT / 'trial/report.json', OUT / 'trial/snapshot.json']}
    save(gate / 'verification.json', {'schema': 'fresh_public_replay_exact_BTC_input_binding_v1',
        'source_hashes': gate_sources, 'all_checks_passed': all(checks.values()),
        'as_of_ms': ASOF, 'input_closed_count': 429, 'raw_count': cases['trial']['raw_count'],
        'not_a_new_engine_run': True, 'snapshot_copy_is_byte_exact': checks['J0242_gate_snapshot_byte_exact']})
    evaluator = T / 'author_90597_rejection_20261120/group_review/evaluate.py'
    command = [sys.executable, '-X', 'utf8', '-B', str(evaluator), '--snapshot', str(gate / 'snapshot.json'), '--output', str(OUT / 'dated_review/J0242.json')]
    run = subprocess.run(command, cwd=ROOT, text=True, encoding='utf-8', capture_output=True)
    save(OUT / 'dated_review/J0242_process.json', {'command': command, 'exit_code': run.returncode, 'stdout': run.stdout, 'stderr': run.stderr})
    gate_result = read(OUT / 'dated_review/J0242.json')
    checks['J0242_existing_evaluator_inputs_valid'] = gate_result['all_input_checks_passed']
    checks['J0242_existing_review_contract_passed'] = gate_result['passes_current_review_gate'] and run.returncode == 0
    sources += [evaluator, evaluator.parent / 'group_identity.py', OUT / 'dated_review/J0242.json', gate / 'verification.json']
    identity = lambda x: (x['bsu_index'], x['bsu_time'], x['price'])
    before_audit = {identity(x): x for x in read(OUT / 'baseline/selection_audit.json')}
    after_audit = {identity(x): x for x in read(OUT / 'trial/selection_audit.json')}
    own_native_changes = []
    for key in sorted(before_audit.keys() & after_audit.keys()):
        before_row, after_row = before_audit[key], after_audit[key]
        own_before, own_after = before_row.get('independent_strength', {}), after_row.get('independent_strength', {})
        own_fields = sorted(k for k in own_before.keys() | own_after.keys() if own_before.get(k) != own_after.get(k))
        native_fields = [k for k in ('native_admission_strength_score', 'origin_evidence', 'reaction_episodes', 'confirmed_inflection', 'stopping_contacts') if before_row.get(k) != after_row.get(k)]
        if own_fields or native_fields:
            own_native_changes.append({'identity': list(key), 'changed_own_fields': own_fields, 'changed_native_fields': native_fields,
                'own_score_before': own_before.get('score'), 'own_score_after': own_after.get('score'),
                'native_score_before': before_row.get('native_admission_strength_score'), 'native_score_after': after_row.get('native_admission_strength_score'),
                'decision_before': before_row['decision'], 'decision_after': after_row['decision']})
    upstream = {'schema': 'Dec25_fresh_upstream_differences_v1',
        'same_parameters': read(OUT / 'baseline/selection_params.json') == read(OUT / 'trial/selection_params.json'),
        'raw': read(OUT / 'trial/comparison_to_frozen.json')['raw'],
        'shared_audit_own_or_native_changed': own_native_changes,
        'new_upstream_candidates_are_not_automatically_author_approved': True,
        'fresh_computation_expected_unlike_prior_suffix_invariant': True}
    save(OUT / 'upstream_comparison.json', upstream)
    sources.append(OUT / 'upstream_comparison.json')
    source_hashes = {rel(p): sha(p) for p in sources}
    checks['all_summary_sources_unchanged'] = all(sha(ROOT / p) == h for p, h in source_hashes.items())
    before = {(x['index'], x['date'], x['price']) for x in cases['baseline']['selector_kept']}
    after = {(x['index'], x['date'], x['price']) for x in cases['trial']['selector_kept']}
    result = {'schema': 'Dec25_baseline_trial_fresh_public_replay_summary_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'baseline': cases['baseline'], 'trial': cases['trial'],
        'selector_changes': {'added': [list(x) for x in sorted(after - before)], 'removed': [list(x) for x in sorted(before - after)]},
        'J0242': {'status': 'PASS' if gate_result['passes_current_review_gate'] else 'FAIL',
            'matched_prices': gate_result['matched_prices'], 'selected_conflicts': gate_result['selected_historical_group_conflicts'],
            'report': rel(OUT / 'dated_review/J0242.json')},
        'J0218': j0218_scope, 'upstream_comparison': rel(OUT / 'upstream_comparison.json'), 'source_hashes': source_hashes,
        'scope': {'full_public_API_baseline_and_trial': True,
            'baseline_raw_params_context_audit_and_public_levels_exact': True,
            'baseline_full_snapshot_literal_equality': False,
            'baseline_full_snapshot_engine_fields_exact_except_measured_PN_runtime': checks['baseline_exact_all_engine_fields_excluding_one_measured_runtime_leaf'],
            'baseline_sole_runtime_comparison_exception': baseline_verification['ignored_comparison_leaf_only'],
            'trial_uses_fresh_discovery_and_PN': True, 'same_frozen_raw_pool_forced': False,
            'selector_and_public_tail_counts_separated': True, 'catalogue_from_full_public_API': True,
            'new_author_labels_created': False, 'new_algorithm_edits': False,
            'full_current_review_or_all_author_groups_approval_claimed': False,
            'historical_earliest_trade_proven': False, 'trading_or_runtime_enabled': False,
            'historical_helper_resolution_proven': False},
        'remaining_scope': 'Dec25 research result only; historical formation/existence and working selection remain separate. Conditional local Oct26 is not a mandatory main-level inclusion.'}
    save(OUT / 'summary.json', result)
    save(OUT / 'summary_manifest.json', {p.relative_to(OUT).as_posix(): sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name != 'summary_manifest.json'})
    print(json.dumps({'all_checks_passed': result['all_checks_passed'], 'checks': checks,
        'baseline_kept': cases['baseline']['selector_kept_count'], 'trial_kept': cases['trial']['selector_kept_count'],
        'changes': result['selector_changes'], 'J0242': result['J0242']['status']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
