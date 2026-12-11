"""Evaluate v14 origin labels plus v15 exact manual working-price targets.

The manual target matches price exactly, without assigning a BSU or tolerance.
Confirmation dates are source annotations, never inputs to discovery/scoring.
Exit 1 reports failed constraints, including an explicitly expected baseline.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import importlib.util
import json
import math

HERE = Path(__file__).resolve().parent
T = HERE.parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').exists())
BASE = T / 'mirror_availability_20261016/result'
LEGACY_PATH = T / 'author_local_strength_20261019/evaluate_author_working_labels.py'
SPEC = importlib.util.spec_from_file_location('_author_working_label_evaluator_v14', LEGACY_PATH)
legacy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(legacy)
Sources = legacy.Sources


def evaluate(preferences, preselection, snapshot, working, sources, *, offset=None):
    """Same arguments as v14 evaluate; returns v14 checks plus manual targets."""
    if not preferences.get('author_manual_working_level_reviews'):
        raise ValueError('manual_working_price_reviews_missing_use_v15_or_later')
    result = legacy.evaluate(preferences, preselection, snapshot, working, sources, offset=offset)
    targets = []
    for label in preferences.get('author_manual_working_level_reviews', []):
        if label['type'] != 'author_manual_working_price_with_confirming_bars':
            raise ValueError('unsupported_manual_working_target_type')
        price = label['author_price']
        if type(price) not in (int, float) or not math.isfinite(price) or price <= 0:
            raise ValueError('invalid_manual_target_price')
        if label['fixed_BSU_assigned'] or label['observed_origin_identity'] is not None:
            raise ValueError('manual_price_target_must_not_assign_exact_BSU')
        for source_id in label['author_source_ids']:
            source = preferences['sources'][source_id]
            sources.read(source['path'], source['sha256'], parse=False)
        raw = [r for r in preselection if r['price'] == price]
        audit = [r for r in snapshot['selection_audit'] if r['price'] == price]
        kept = [r for r in audit if r['decision'] == 'kept']
        selected = [r for r in working['selection'] if r['price'] == price]
        exists_ok = bool(raw) == label['existence']
        selection_ok = bool(kept) == label['working_selection'] and bool(selected) == label['working_selection']
        reasons = []
        if not exists_ok:
            reasons.append('manual_price_raw_candidate_missing')
        if not selection_ok:
            reasons.append('manual_exact_price_not_in_working_selection')
        targets.append(dict(id=label['id'], author_price=price,
            expected_existence=label['existence'], expected_working_selection=label['working_selection'],
            matching_policy='numeric_exact_working_price_without_fixed_BSU_or_approximate_tolerance',
            approximate_tolerance=None, BSU_required=False, dates_used_to_select_target=False,
            observed=dict(raw_candidate_present=bool(raw), audit_candidate_present=bool(audit),
                audit_selected=bool(kept), working_file_selected=bool(selected),
                raw_matches=[dict(price=r['price'], bsu_time=r['bsu_time'], local_index=r['bsu_index'],
                    global_index=r['bsu_index'] + result['preselection_index_offset']) for r in raw],
                audit_matches=[{k: r.get(k) for k in ['price', 'bsu_time', 'bsu_index', 'decision', 'reasons', 'strength_score']} for r in audit]),
            raw_existence_pass=exists_ok, working_selection_pass=selection_ok,
            passes=exists_ok and selection_ok, reasons=reasons,
            observed_candidate_BSU_is_diagnostic_not_author_assignment=True))
    result['schema'] = 'author_exact_origin_and_manual_working_price_evaluation_v1'
    result['evaluated_constraint_scope'] += '; author_manual_working_level_reviews exact price targets without fixed BSU'
    result['manual_working_targets'] = targets
    result['manual_working_target_count'] = len(targets)
    result['manual_working_targets_pass'] = all(r['passes'] for r in targets)
    result['failed_manual_target_ids'] = [r['id'] for r in targets if not r['passes']]
    result['passes_all_author_constraints'] = result['passes_all_author_constraints'] and result['manual_working_targets_pass']
    result['neighbor_negative_labels_added'] = False
    result['confirmation_history_used_as_algorithm_input'] = False
    return result


def raw_only_manual_negative_control(preferences, preselection, snapshot, working, sources, offset):
    label = next(r for r in preferences['author_manual_working_level_reviews'] if r['working_selection'] is True)
    price = label['author_price']
    if not any(r['price'] == price for r in preselection):
        return dict(name='raw_presence_without_selection_cannot_satisfy_manual_target',
            exercised=False, reason='Input already lacks the required raw target; the main existence check fails.',
            negative_control_passed=None)
    snap, work = deepcopy(snapshot), deepcopy(working)
    for row in snap['selection_audit']:
        if row['price'] == price:
            row['decision'] = 'rejected'
            row['reasons'] = ['negative_control_unselected_exact_manual_price']
    snap['levels'] = [r for r in snap.get('levels', []) if r['price'] != price]
    work['selection'] = [r for r in work['selection'] if r['price'] != price]
    work['selection_count'] = len(work['selection'])
    result = evaluate(preferences, deepcopy(preselection), snap, work, sources, offset=offset)
    target = next(r for r in result['manual_working_targets'] if r['id'] == label['id'])
    passed = (target['observed']['raw_candidate_present'] and target['raw_existence_pass']
              and not target['observed']['audit_selected'] and not target['observed']['working_file_selected']
              and not target['working_selection_pass'] and not target['passes']
              and not result['passes_all_author_constraints'])
    if not passed:
        raise AssertionError('raw_only_manual_target_was_incorrectly_accepted')
    return dict(name='raw_presence_without_selection_cannot_satisfy_manual_target',
        exercised=True, in_memory_only=True, inputs_written=False,
        observed_target=target, evaluation_passes=result['passes_all_author_constraints'],
        negative_control_passed=passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--preferences', type=Path, default=HERE / 'source_preferences_v15.json')
    parser.add_argument('--preselection', type=Path, default=BASE / 'preselection.json')
    parser.add_argument('--snapshot', type=Path, default=BASE / 'snapshot.json')
    parser.add_argument('--working-selection', type=Path, default=BASE / 'working_selection.json')
    parser.add_argument('--preselection-offset', type=int)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--negative-control', action='store_true')
    parser.add_argument('--expect-baseline-unresolved', action='store_true')
    args = parser.parse_args()
    sources = Sources(args.root.resolve())
    preferences, preselection, snapshot, working = [sources.read(p) for p in
        [args.preferences, args.preselection, args.snapshot, args.working_selection]]
    result = evaluate(preferences, preselection, snapshot, working, sources, offset=args.preselection_offset)
    result['expected_baseline_unresolved'] = args.expect_baseline_unresolved
    result['baseline_unresolved_observed'] = not result['passes_all_author_constraints']
    if args.negative_control:
        result['negative_controls'] = dict(
            raw_existence=legacy.missing_origin_negative_control(preferences, preselection, snapshot,
                working, sources, result['preselection_index_offset']),
            raw_only_manual_target=raw_only_manual_negative_control(preferences, preselection, snapshot,
                working, sources, result['preselection_index_offset']))
    for path in [Path(__file__).resolve(), LEGACY_PATH]:
        sources.read(path, parse=False)
    result['source_bindings'] = sources.bindings
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ['counts', 'integrity', 'unary_passes', 'exact_pairs_pass',
        'manual_working_targets_pass', 'passes_all_author_constraints', 'failed_unary_ids',
        'failed_manual_target_ids', 'expected_baseline_unresolved', 'objective_complete']}, indent=2))
    return 0 if result['passes_all_author_constraints'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
