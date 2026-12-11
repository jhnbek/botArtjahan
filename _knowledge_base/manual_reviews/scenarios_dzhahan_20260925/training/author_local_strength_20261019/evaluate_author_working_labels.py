"""Evaluate frozen author labels; never feed labels into discovery or scoring.

Exit 1 means an evaluated author constraint fails. Baseline failure is expected
and remains a failure even with --expect-baseline-unresolved.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import argparse
import json

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').exists())
T = HERE.parent
BASE = T / 'mirror_availability_20261016/result'
DAY = 86400000


def opening_ms(value):
    return int(datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp() * 1000)


class Sources:
    def __init__(self, root):
        self.root = root
        self.bindings = {}
        self.cache = {}

    def read(self, path, expected=None, *, parse=True):
        path = Path(path)
        path = path if path.is_absolute() else self.root / path
        path = path.resolve()
        data = path.read_bytes()
        actual = sha256(data).hexdigest()
        if expected is not None and actual != expected:
            raise ValueError('source_hash_mismatch: ' + str(path))
        try:
            name = path.relative_to(self.root).as_posix()
        except ValueError:
            name = str(path)
        self.bindings[name] = actual
        if not parse:
            return None
        if path not in self.cache:
            self.cache[path] = json.loads(data.decode('utf-8'))
        return self.cache[path]


def evaluate(preferences, preselection, snapshot, working, sources, *, offset=None):
    market = preferences['market_source']
    bars = sources.read(market['path'], market['sha256'])['bars']
    by_time = {b['open_time_ms']: i for i, b in enumerate(bars)}
    if len(by_time) != len(bars):
        raise ValueError('duplicate_market_bar_time')

    def row_key(row, shift):
        i = row['bsu_index'] + shift
        if type(row['bsu_index']) is not int or not 0 <= i < len(bars):
            raise ValueError('invalid_origin_index')
        bar = bars[i]
        if opening_ms(row['bsu_time']) != bar['open_time_ms']:
            raise ValueError('origin_index_time_mismatch')
        if bar['open_time_ms'] + DAY > snapshot['as_of_ms']:
            raise ValueError('future_origin_in_snapshot')
        kinds = [k for k, field in [('H', 'high'), ('L', 'low')] if bar[field] == row['price']]
        declared = (row.get('structure') or {}).get('kind')
        if declared in ('H', 'L'):
            if declared not in kinds:
                raise ValueError('declared_wick_price_mismatch')
            kind = declared
        elif len(kinds) == 1:
            kind = kinds[0]
        else:
            raise ValueError('origin_wick_identity_ambiguous')
        return (i, bar['open_time_ms'], kind, row['price'])

    offsets = {by_time[opening_ms(r['bsu_time'])] - r['bsu_index'] for r in preselection}
    if offset is None:
        if len(offsets) != 1:
            raise ValueError('cannot_infer_single_preselection_offset')
        offset = next(iter(offsets))
    if offsets and offsets != {offset}:
        raise ValueError('supplied_preselection_offset_mismatch')

    def index_rows(rows, shift):
        result = {}
        for row in rows:
            key = row_key(row, shift)
            if key in result:
                raise ValueError('duplicate_exact_origin_identity')
            result[key] = row
        return result

    raw = index_rows(preselection, offset)
    audit = index_rows(snapshot['selection_audit'], 0)
    kept = {k for k, r in audit.items() if r['decision'] == 'kept'}
    working_rows = working.get('selection', [])
    working_keys = set(index_rows(working_rows, 0))
    integrity = dict(raw_and_audit_origins_equal=set(raw) == set(audit),
        working_and_kept_origins_equal=working_keys == kept,
        working_count_matches=working.get('selection_count') == len(working_keys),
        working_asof_matches=working.get('as_of_ms') == snapshot['as_of_ms'])

    def check_author_sources(ids):
        for source_id in ids:
            source = preferences['sources'][source_id]
            sources.read(source['path'], source['sha256'], parse=False)

    def bound_identity(ident):
        rows = sources.read(ident['source_path'], ident['source_sha256'])['bars']
        i = int(ident['json_pointer'].rsplit('/', 1)[-1])
        bar = rows[i]
        field = ident['wick']
        if (bar['open_time_ms'] != ident['open_time_ms']
                or opening_ms(ident['bar_open_UTC']) != bar['open_time_ms']
                or bar[field] != ident['observed_wick_price']
                or bar['open_time_ms'] + DAY != ident['actual_close_time_ms']):
            raise ValueError('author_exact_OHLC_binding_mismatch')
        if any(bar[k] != ident['OHLC'][k] for k in ('open', 'high', 'low', 'close')):
            raise ValueError('author_OHLC_values_mismatch')
        global_i = by_time[bar['open_time_ms']]
        if bars[global_i][field] != bar[field]:
            raise ValueError('author_market_identity_mismatch')
        return (global_i, bar['open_time_ms'], 'H' if field == 'high' else 'L', bar[field])

    def presence(key):
        row = audit.get(key)
        return dict(global_index=key[0], opening_ms=key[1], wick=key[2], price=key[3],
            raw_candidate_present=key in raw, selection_audit_present=row is not None,
            selected=key in kept, working_file_selected=key in working_keys,
            decision=None if row is None else row['decision'],
            strength_score=None if row is None else row.get('strength_score'))

    unary = []
    for label in preferences.get('author_working_selection_reviews', []):
        check_author_sources(label['author_source_ids'])
        key = bound_identity(label['observed_origin_identity'])
        if label['price'] != key[3] or label['wick'] != key[2] or label['bsu_date'] != label['observed_origin_identity']['bar_open_UTC'][:10]:
            raise ValueError('unary_label_identity_fields_disagree')
        observed = presence(key)
        exists_ok = observed['raw_candidate_present'] == label['existence']
        selection_ok = observed['selected'] == label['working_selection']
        reasons = []
        if not exists_ok:
            reasons.append('required_existing_raw_candidate_missing' if label['existence'] else 'raw_existence_label_mismatch')
        if not selection_ok:
            reasons.append('weak_level_still_in_working_selection' if not label['working_selection'] else 'required_working_level_absent')
        unary.append(dict(id=label['id'], expected_existence=label['existence'],
            expected_working_selection=label['working_selection'], observed=observed,
            existence_pass=exists_ok, working_selection_pass=selection_ok,
            passes=exists_ok and selection_ok, reasons=reasons))

    pairs = []
    for pair in preferences['preferences']:
        if not pair['exact_origin_learning_eligible']:
            continue
        check_author_sources(pair['author_source_ids'])
        first = presence(bound_identity(pair['preferred']['observed_OHLC_identity']))
        second = presence(bound_identity(pair['disfavored']['observed_OHLC_identity']))
        if first['selected'] and second['selected']:
            status = 'violates_author_choice_both_retained'
        elif second['selected']:
            status = 'violates_author_choice_disfavored_retained'
        elif first['selected'] and second['selection_audit_present']:
            status = 'represented_pair_matches_selection'
        elif first['selected']:
            status = 'preferred_selected_other_origin_absent_not_a_complete_pair_test'
        else:
            status = 'unresolved_preferred_not_selected'
        passes = not status.startswith(('violates_', 'unresolved_'))
        pairs.append(dict(id=pair['id'], status=status, passes=passes, preferred=first, disfavored=second))
    all_pass = all(integrity.values()) and all(r['passes'] for r in unary + pairs)
    return dict(schema='author_exact_existence_and_working_selection_evaluation_v1',
        evaluated_constraint_scope='author_working_selection_reviews plus exact_origin_learning_eligible preference pairs; other role/standalone-override controls remain separate',
        counts=dict(raw=len(raw), audit=len(audit), working=len(kept), displayed=len(snapshot.get('levels', []))),
        displayed_levels_are_not_working_selection=True, preselection_index_offset=offset,
        integrity=integrity, unary_reviews=unary, exact_pairs=pairs,
        unary_passes=all(r['passes'] for r in unary), exact_pairs_pass=all(r['passes'] for r in pairs),
        passes_all_author_constraints=all_pass,
        failed_unary_ids=[r['id'] for r in unary if not r['passes']],
        failed_pair_ids=[r['id'] for r in pairs if not r['passes']],
        labels_used_only_for_evaluation=True, graph_recomputed=False, candidate_modified=False,
        model_retrained=False, root_state_changed=False, objective_complete=False)


def missing_origin_negative_control(preferences, preselection, snapshot, working, sources, offset):
    label = next(r for r in preferences['author_working_selection_reviews']
                 if r['existence'] is True and r['working_selection'] is False)
    def target(row):
        return row['price'] == label['price'] and row['bsu_time'][:10] == label['bsu_date']
    raw = [deepcopy(r) for r in preselection if not target(r)]
    snap = deepcopy(snapshot)
    snap['selection_audit'] = [r for r in snap['selection_audit'] if not target(r)]
    snap['levels'] = [r for r in snap.get('levels', []) if not target(r)]
    work = deepcopy(working)
    work['selection'] = [r for r in work['selection'] if not target(r)]
    work['selection_count'] = len(work['selection'])
    result = evaluate(preferences, raw, snap, work, sources, offset=offset)
    checked = next(r for r in result['unary_reviews'] if r['id'] == label['id'])
    passed = (not checked['observed']['raw_candidate_present'] and not checked['observed']['selected']
              and not checked['existence_pass'] and checked['working_selection_pass']
              and not checked['passes'] and not result['passes_all_author_constraints'])
    if not passed:
        raise AssertionError('missing_raw_origin_was_incorrectly_accepted')
    return dict(name='remove_raw_and_working_target_cannot_satisfy_positive_existence',
        in_memory_only=True, inputs_written=False, observed_unary=checked,
        evaluation_passes=result['passes_all_author_constraints'], negative_control_passed=passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--preferences', type=Path, default=HERE / 'source_preferences_v14.json')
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
        result['negative_control'] = missing_origin_negative_control(preferences, preselection, snapshot,
            working, sources, result['preselection_index_offset'])
    sources.bindings[Path(__file__).resolve().relative_to(sources.root).as_posix()] = sha256(Path(__file__).read_bytes()).hexdigest()
    result['source_bindings'] = sources.bindings
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding='utf-8')
    print(json.dumps({k: result[k] for k in ['counts', 'integrity', 'unary_passes', 'exact_pairs_pass',
        'passes_all_author_constraints', 'failed_unary_ids', 'failed_pair_ids', 'expected_baseline_unresolved',
        'baseline_unresolved_observed', 'objective_complete']}, indent=2))
    return 0 if result['passes_all_author_constraints'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
