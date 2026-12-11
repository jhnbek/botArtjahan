"""Source-bound author group coverage. CLI --snapshot PATH --output PATH.

No engine/PN invocation or runtime price filter. Semantic failures are separate
from technical validity of this evaluator.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'AGENTS.md').is_file())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
HELPER = OUT / 'limit_group_identity.py'
CONTRACT = OUT / 'group_contract.json'
spec = importlib.util.spec_from_file_location('_author90422_limit_identity', HELPER)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
g = h.g


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def valid_hashes(bindings):
    failed = []
    for name, expected in bindings.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or sha(path) != expected:
            failed.append(name)
    return failed


def classify(row, contract, *, current_market=None):
    return h.compare(contract['source_profile']['structure'], contract['source_group_witness'],
        row.get('independent_strength', {}).get('profile'),
        row.get('origin_evidence', {}).get('separated_stopping_group'),
        contract['market_identity'], current_market=current_market)


def evaluate(snapshot_path, *, contract_override=None):
    snapshot_path = Path(snapshot_path).resolve()
    contract = read(CONTRACT) if contract_override is None else contract_override
    snapshot = read(snapshot_path)
    verification_path = snapshot_path.parent / 'verification.json'
    verification = read(verification_path) if verification_path.is_file() else {}
    failed_sources = valid_hashes(contract.get('source_hashes', {}))
    source = read(ROOT / contract['source_snapshot'])
    history = read(ROOT / contract['market_history_path'])
    answer = read(ROOT / contract['author_answer_path'])
    identity = contract['reviewed_identity']
    original = next((r for r in source['selection_audit'] if r['price'] == identity['observed_wick_price']
        and r['bsu_time'] == identity['bsu_time'] and r['independent_strength']['profile']['kind'] == identity['kind']), None)
    checks = {
        'contract_has_source_bindings': bool(contract.get('source_hashes')),
        'contract_source_hashes_valid': not failed_sources,
        'helper_and_frozen_wick_parser_bound': all(contract['source_hashes'].get(rel(p)) == sha(p) for p in [HELPER, h.FROZEN]),
        'direct_author_answer_rejects_working_selection': answer.get('verified_verbatim_chat') is True
            and answer.get('working_selection') is False and answer.get('source_id') == contract['author_answer_id'],
        'author_answer_and_identity_agree': answer.get('price') == identity['observed_wick_price']
            and answer.get('observed_bar_date') == identity['bsu_time'][:10] and answer.get('observed_wick') == identity['kind']
            and answer.get('symbol') == contract['market_identity']['symbol'] and answer.get('interval') == contract['market_identity']['interval'],
        'source_profile_and_witness_exactly_bound': original is not None
            and contract['source_profile'] == {'structure': original['independent_strength']['profile']}
            and contract['source_group_witness'] == original['origin_evidence'].get('separated_stopping_group'),
        'market_matches_bound_history': all(history['scope'].get(k) == v for k, v in contract['market_identity'].items()),
        'source_cutoff_exact': contract['reviewed_market_as_of_ms'] == source['as_of_ms'],
        'snapshot_cutoff_explicit': isinstance(snapshot.get('as_of_ms'), int),
        'snapshot_producer_binds_same_market': verification.get('source_hashes', {}).get(contract['market_history_path'])
            == contract['source_hashes'][contract['market_history_path']],
        'nonempty_full_audit': isinstance(snapshot.get('selection_audit'), list) and bool(snapshot['selection_audit']),
        'audit_count_matches_producer': len(snapshot.get('selection_audit', [])) == snapshot.get('breakout_attribution', {}).get('raw_origin_count'),
    }
    try:
        core = set(h.separated_signature(contract['source_profile']['structure'], contract['source_group_witness']))
        declared = {g.wick_identity(e) for e in contract['required_ordinary_contacts']}
        _, ordinary = h.ordinary(contract['source_profile']['structure'])
        checks['contract_core_exact_producer_witness'] = core == declared
        checks['reviewed_support_inventory_exact'] = ordinary == {g.wick_identity(e) for e in contract['reviewed_ordinary_contacts']}
        checks['formation_and_support_closed_at_review'] = all(t + contract['bar_duration_ms'] <= source['as_of_ms'] for t, _, _ in ordinary)
        checks['reviewed_contacts_match_physical_OHLC'] = all(
            history['bars'][e['index']]['open_time_ms'] == g.wick_identity(e)[0]
            and history['bars'][e['index']]['high' if e['kind'] == 'H' else 'low'] == e['price']
            for e in contract['reviewed_ordinary_contacts'])
    except (h.InvalidEvidence, KeyError, TypeError, IndexError):
        checks['contract_core_exact_producer_witness'] = False
    rows, missing = [], []
    for audit in snapshot.get('selection_audit', []):
        row = {'price': audit.get('price'), 'bsu_index': audit.get('bsu_index'), 'bsu_time': audit.get('bsu_time'),
               'selected': audit.get('decision') == 'kept', 'decision': audit.get('decision')}
        result = classify(audit, contract)
        row.update(result)
        if result['status'] == 'invalid_evidence':
            missing.append(row)
        if result.get('all_source_core_wicks_present'):
            row['support_delta'] = g.support_delta(contract['source_profile'],
                {'structure': audit['independent_strength']['profile']}, reviewed_as_of_ms=source['as_of_ms'],
                current_as_of_ms=snapshot['as_of_ms'], bar_duration_ms=contract['bar_duration_ms'])
        rows.append(row)
    checks['all_audit_profiles_valid'] = not missing
    conflicts = [r for r in rows if r['selected'] and r['historical_group_match']]
    unresolved = [r for r in rows if r['selected'] and r['reviewed_group_evidence_unresolved']]
    bindings = dict(contract['source_hashes'])
    for path in [CONTRACT, Path(__file__), snapshot_path, verification_path]:
        if path.is_file():
            bindings[rel(path)] = sha(path)
    checks['inputs_unchanged_during_evaluation'] = not valid_hashes(bindings)
    valid = all(checks.values())
    passed = valid and not conflicts and not unresolved
    return {'schema': 'author90422_separated_group_coverage_v1', 'evaluation_valid': valid,
        'all_input_checks_passed': valid, 'pass': passed, 'passes_current_review_gate': passed, 'checks': checks,
        'source_id': answer['source_id'], 'author_quote': answer['verbatim'], 'candidate_count': len(rows),
        'selected_count': sum(r['selected'] for r in rows),
        'matched_prices': [r['price'] for r in rows if r['historical_group_match']],
        'selected_historical_group_conflicts': conflicts, 'selected_unresolved_group_evidence': unresolved,
        'overlapping_distinct_foundations': [r for r in rows if r['different_explicit_foundation']],
        'candidate_results': rows, 'missing_profiles': missing, 'failed_source_bindings': failed_sources,
        'source_contract': rel(CONTRACT), 'source_hashes': bindings,
        'semantic_scope': 'Exact dated separated group coverage only. Distinct proven formations sharing bars '
            'are recorded separately; no verdict is transferred to them merely because their prices are nearby.',
        'material_new_support_caveat': contract['material_new_support_caveat'],
        'validation_only': True, 'runtime_filter_applied': False, 'price_radius_used': False,
        'new_binary_author_labels_created': False, 'algorithm_improvement_claimed': False, 'engine_runs': 0, 'PN_runs': 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.snapshot)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ['evaluation_valid', 'pass', 'candidate_count', 'matched_prices']}))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
