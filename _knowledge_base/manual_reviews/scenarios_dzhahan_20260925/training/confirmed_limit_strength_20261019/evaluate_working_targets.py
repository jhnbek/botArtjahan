"""Evaluate v16 working labels without turning unknown existence into false.

Inherits v15 exact pairs, existence/working unary checks and manual-price target.
New selection-only reviews match exact date/price/wick, but do not supervise raw
existence. Role/strength annotations require separate candidate diagnostics.
Exit 1 means a working constraint fails, including an expected baseline failure.
"""
from copy import deepcopy
from pathlib import Path
import argparse
import importlib.util
import json

HERE = Path(__file__).resolve().parent
T = HERE.parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').exists())
PARENT_PATH = T / 'author_90025_review_20261019/evaluate_working_targets.py'
SPEC = importlib.util.spec_from_file_location('_working_targets_v15', PARENT_PATH)
parent = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(parent)
Sources = parent.Sources
BASE = T / 'author_90025_review_20261019/result'


def evaluate(preferences, preselection, snapshot, working, sources, *, offset=None):
    labels = preferences.get('author_scoped_origin_selection_reviews')
    if not labels:
        raise ValueError('scoped_origin_selection_reviews_missing_use_v16_or_later')
    result = parent.evaluate(preferences, preselection, snapshot, working, sources, offset=offset)
    offset = result['preselection_index_offset']
    rows = []
    for label in labels:
        if label['type'] != 'author_scoped_exact_origin_working_selection_only':
            raise ValueError('unsupported_scoped_origin_selection_type')
        if label['existence'] is not None or label['existence_supervised'] is not False:
            raise ValueError('selection_only_review_must_not_supervise_existence')
        if type(label['working_selection']) is not bool:
            raise ValueError('working_selection_must_be_boolean')
        for source_id in label['author_source_ids']:
            source = preferences['sources'][source_id]
            sources.read(source['path'], source['sha256'], parse=False)
        ident = label['observed_origin_identity']
        bars = sources.read(ident['source_path'], ident['source_sha256'])['bars']
        index = int(ident['json_pointer'].rsplit('/', 1)[-1])
        bar = bars[index]
        field = ident['wick']
        if field not in ('high', 'low'):
            raise ValueError('unsupported_bound_wick')
        kind = 'H' if field == 'high' else 'L'
        if (bar['open_time_ms'] != ident['open_time_ms']
                or parent.legacy.opening_ms(ident['bar_open_UTC']) != bar['open_time_ms']
                or bar['open_time_ms'] + 86400000 != ident['actual_close_time_ms']
                or bar[field] != ident['observed_wick_price']
                or label['price'] != bar[field] or label['wick'] != kind
                or label['bsu_date'] != ident['bar_open_UTC'][:10]
                or any(bar[k] != ident['OHLC'][k] for k in ('open', 'high', 'low', 'close'))):
            raise ValueError('scoped_author_OHLC_identity_mismatch')
        # Parent evaluation already validates every input index, time, wick and
        # price against the frozen market source; this review also binds its own
        # exact source candle, so no nearby origin can satisfy the label.
        def matches(row, shift):
            return (row['bsu_index'] + shift == index
                    and parent.legacy.opening_ms(row['bsu_time']) == bar['open_time_ms']
                    and row['price'] == label['price']
                    and (row.get('structure') or {}).get('kind', kind) == kind)
        raw = [r for r in preselection if matches(r, offset)]
        audit = [r for r in snapshot['selection_audit'] if matches(r, 0)]
        kept = [r for r in audit if r['decision'] == 'kept']
        selected = [r for r in working['selection'] if matches(r, 0)]
        passed = (bool(kept) == label['working_selection']
                  and bool(selected) == label['working_selection'])
        rows.append(dict(id=label['id'], expected_existence=None,
            existence_supervised=False, existence_pass=None,
            expected_working_selection=label['working_selection'],
            matching_policy='exact_date_price_wick_no_tolerance_no_price_blacklist',
            observed=dict(global_index=index, opening_ms=bar['open_time_ms'],
                wick=kind, price=label['price'], raw_candidate_present=bool(raw),
                selection_audit_present=bool(audit), audit_selected=bool(kept),
                working_file_selected=bool(selected),
                decision=audit[0]['decision'] if audit else None,
                strength_score=audit[0].get('strength_score') if audit else None),
            working_selection_pass=passed, passes=passed,
            reasons=[] if passed else ['scoped_origin_working_selection_mismatch']))
    result['schema'] = 'author_exact_and_manual_and_scoped_working_targets_v16'
    result['evaluated_constraint_scope'] += '; author_scoped_origin_selection_reviews exact selection-only identities'
    result['scoped_selection_reviews'] = rows
    result['scoped_selection_pass'] = all(r['passes'] for r in rows)
    result['failed_scoped_selection_ids'] = [r['id'] for r in rows if not r['passes']]
    result['passes_all_author_constraints'] &= result['scoped_selection_pass']
    result['unknown_existence_converted_to_negative'] = False
    result['role_strength_annotations_evaluated'] = False
    result['manual_limit_reaffirmation_evaluated_as_new_exact_BSU'] = False
    result['unevaluated_annotation_scope'] = ('author_contact_role_strength_reviews and '
        'author_limit_confirmation_reviews require separate source-scoped role/strength diagnostics; '
        'a working-selection PASS does not prove correct reaction ownership or limit recognition')
    return result


def scoped_selected_negative_control(preferences, preselection, snapshot, working, sources, offset):
    label = next(r for r in preferences['author_scoped_origin_selection_reviews']
                 if r['working_selection'] is False)
    ident = label['observed_origin_identity']
    index = int(ident['json_pointer'].rsplit('/', 1)[-1])
    def target(row):
        return (row['bsu_index'] == index and row['price'] == label['price']
                and parent.legacy.opening_ms(row['bsu_time']) == ident['open_time_ms'])
    snap, work = deepcopy(snapshot), deepcopy(working)
    rows = [r for r in snap['selection_audit'] if target(r)]
    if not rows:
        return dict(name='selected_scoped_negative_must_fail', exercised=False,
            reason='Input has no exact target audit row; no synthetic origin is invented.',
            negative_control_passed=None)
    row = rows[0]
    row['decision'], row['reasons'] = 'kept', []
    if not any(target(r) for r in work['selection']):
        work['selection'].append(deepcopy(row))
    work['selection_count'] = len(work['selection'])
    evaluated = evaluate(preferences, deepcopy(preselection), snap, work, sources, offset=offset)
    checked = next(r for r in evaluated['scoped_selection_reviews'] if r['id'] == label['id'])
    passed = (all(evaluated['integrity'].values())
              and checked['observed']['audit_selected']
              and checked['observed']['working_file_selected']
              and checked['existence_pass'] is None
              and not checked['working_selection_pass'] and not checked['passes']
              and not evaluated['passes_all_author_constraints'])
    if not passed:
        raise AssertionError('selected_scoped_negative_was_incorrectly_accepted')
    return dict(name='selected_scoped_negative_must_fail', exercised=True,
        in_memory_only=True, inputs_written=False, observed_review=checked,
        negative_control_passed=passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--preferences', type=Path, default=HERE / 'source_preferences_v16.json')
    parser.add_argument('--preselection', type=Path, default=BASE / 'preselection.json')
    parser.add_argument('--snapshot', type=Path, default=BASE / 'snapshot.json')
    parser.add_argument('--working-selection', type=Path, default=BASE / 'working_selection.json')
    parser.add_argument('--preselection-offset', type=int)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--negative-control', action='store_true')
    parser.add_argument('--expect-baseline-unresolved', action='store_true')
    args = parser.parse_args()
    sources = Sources(args.root.resolve())
    preferences, raw, snapshot, working = [sources.read(p) for p in
        [args.preferences, args.preselection, args.snapshot, args.working_selection]]
    result = evaluate(preferences, raw, snapshot, working, sources, offset=args.preselection_offset)
    result['expected_baseline_unresolved'] = args.expect_baseline_unresolved
    result['baseline_unresolved_observed'] = not result['passes_all_author_constraints']
    if args.negative_control:
        offset = result['preselection_index_offset']
        result['negative_controls'] = dict(
            raw_existence=parent.legacy.missing_origin_negative_control(
                preferences, raw, snapshot, working, sources, offset),
            raw_only_manual_target=parent.raw_only_manual_negative_control(
                preferences, raw, snapshot, working, sources, offset),
            selected_scoped_negative=scoped_selected_negative_control(
                preferences, raw, snapshot, working, sources, offset))
    for p in [Path(__file__).resolve(), PARENT_PATH, parent.LEGACY_PATH]:
        sources.read(p, parse=False)
    result['source_bindings'] = sources.bindings
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ['counts', 'integrity', 'unary_passes',
        'exact_pairs_pass', 'manual_working_targets_pass', 'scoped_selection_pass',
        'passes_all_author_constraints', 'failed_unary_ids', 'failed_scoped_selection_ids',
        'objective_complete']}, indent=2))
    return 0 if result['passes_all_author_constraints'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
