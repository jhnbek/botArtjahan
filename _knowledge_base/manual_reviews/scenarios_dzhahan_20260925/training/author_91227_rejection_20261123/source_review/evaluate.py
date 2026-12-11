"""Source-bound review gate, not a runtime selection or price filter.

The reusable frozen matcher compares dated observed wicks and an explicit mirror.
This adapter binds one author answer to the exact evidence the author reviewed.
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
HELPER = T / 'author_90597_rejection_20261120/group_review/group_identity.py'
CONTRACT = OUT / 'group_contract.json'
spec = importlib.util.spec_from_file_location('_author91227_frozen_group_identity', HELPER)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def valid_hashes(bindings):
    failures = []
    for name, expected in bindings.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or sha(path) != expected:
            failures.append(name)
    return failures


def classify(profile, contract, *, current_market=None):
    """No price-radius lookup and no inferred rejection of different foundations."""
    source = contract['source_profile']
    core = contract['required_ordinary_contacts']
    adapted = {'structure': profile}
    result = g.compare_reviewed_group(source, adapted, contract['market_identity'],
        required_contacts=core, current_market_identity=current_market)
    try:
        actual = {g.wick_identity(e) for e in profile.get('events', [])
                  if e.get('role') in g.ORDINARY_ROLES and e.get('confirms_level') is True}
        core_present = {g.wick_identity(e) for e in core}.issubset(actual)
    except (g.InvalidEvidence, AttributeError, TypeError):
        core_present = True
    result['reviewed_core_present_with_unresolved_or_changed_mirror'] = bool(
        core_present and not result['historical_group_match'])
    result['new_price_specific_author_label_created'] = False
    return result


def evaluate(snapshot_path, *, contract_override=None):
    snapshot_path = Path(snapshot_path).resolve()
    contract = read(CONTRACT) if contract_override is None else contract_override
    snapshot = read(snapshot_path)
    verification_path = snapshot_path.parent / 'verification.json'
    verification = read(verification_path) if verification_path.is_file() else {}
    failed_sources = valid_hashes(contract.get('source_hashes', {}))
    source_path = ROOT / contract['source_snapshot']
    source = read(source_path)
    history = read(ROOT / contract['market_history_path'])
    original = next((r for r in source['selection_audit']
                     if r['bsu_time'] == contract['reviewed_identity']['bsu_time']
                     and r['independent_strength']['profile']['kind'] == contract['reviewed_identity']['kind']
                     and r['price'] == contract['reviewed_identity']['observed_wick_price']), None)
    author = read(ROOT / contract['author_answer_path'])
    checks = {
        'contract_source_hashes_valid': not failed_sources,
        'contract_has_source_bindings': bool(contract.get('source_hashes')),
        'contract_binds_frozen_generic_helper': contract['source_hashes'].get(rel(HELPER)) == sha(HELPER),
        'direct_author_answer_rejects_working_selection': author.get('verified_verbatim_chat') is True
            and author.get('working_selection') is False
            and author.get('source_id') == contract['author_answer_id'],
        'author_answer_and_reviewed_identity_agree': author.get('price') == contract['reviewed_identity']['observed_wick_price']
            and author.get('observed_bar_date') == contract['reviewed_identity']['bsu_time'][:10]
            and author.get('symbol') == contract['market_identity']['symbol']
            and author.get('interval') == contract['market_identity']['interval'],
        'market_identity_matches_bound_history': all(history['scope'].get(k) == v for k, v in contract['market_identity'].items()),
        'source_profile_exactly_matches_reviewed_snapshot': original is not None
            and contract['source_profile'] == {'structure': original['independent_strength']['profile']},
        'source_snapshot_cutoff_exact': contract['reviewed_market_as_of_ms'] == source['as_of_ms'],
        'snapshot_cutoff_explicit': isinstance(snapshot.get('as_of_ms'), int),
        'snapshot_producer_binds_same_market_history': verification.get('source_hashes', {}).get(
            contract['market_history_path']) == contract['source_hashes'][contract['market_history_path']],
        'nonempty_full_audit': isinstance(snapshot.get('selection_audit'), list) and bool(snapshot['selection_audit']),
        'audit_count_matches_producer_raw_count': len(snapshot.get('selection_audit', []))
            == snapshot.get('breakout_attribution', {}).get('raw_origin_count'),
    }
    try:
        sig = g.signature(contract['source_profile'], contract['market_identity'],
                          required_contacts=contract['required_ordinary_contacts'])
        checks['contract_core_equals_formation_pair'] = set(sig['ordinary_wicks']) == set(sig['mirror_pair'])
        checks['contract_formation_not_future'] = all(t + contract['bar_duration_ms'] <= source['as_of_ms']
                                                     for t, _, _ in sig['ordinary_wicks'])
    except g.InvalidEvidence:
        checks['contract_core_equals_formation_pair'] = False
        checks['contract_formation_not_future'] = False
    rows = []
    missing = []
    for audit in snapshot.get('selection_audit', []):
        row = {'price': audit.get('price'), 'bsu_index': audit.get('bsu_index'),
               'bsu_time': audit.get('bsu_time'), 'selected': audit.get('decision') == 'kept',
               'decision': audit.get('decision')}
        profile = audit.get('independent_strength', {}).get('profile')
        if not isinstance(profile, dict):
            missing.append(row)
            rows.append({**row, 'status': 'missing_independent_profile'})
            continue
        result = classify(profile, contract)
        row.update(result)
        if result['historical_group_match']:
            row['support_delta'] = g.support_delta(contract['source_profile'], {'structure': profile},
                reviewed_as_of_ms=contract['reviewed_market_as_of_ms'],
                current_as_of_ms=snapshot['as_of_ms'], bar_duration_ms=contract['bar_duration_ms'])
        rows.append(row)
    checks['all_rows_have_profiles'] = not missing
    selected_conflicts = [r for r in rows if r['selected'] and r.get('historical_group_match')]
    unresolved = [r for r in rows if r['selected'] and r.get('reviewed_core_present_with_unresolved_or_changed_mirror')]
    bindings = dict(contract['source_hashes'])
    for path in (CONTRACT, Path(__file__), snapshot_path, verification_path):
        if path.is_file():
            bindings[rel(path)] = sha(path)
    checks['inputs_unchanged_during_evaluation'] = not valid_hashes(bindings)
    valid = all(checks.values())
    return {'schema': 'author91227_reviewed_group_gate_v1', 'evaluation_valid': valid,
        'all_input_checks_passed': valid, 'checks': checks,
        'passes_current_review_gate': valid and not selected_conflicts and not unresolved,
        'pass': valid and not selected_conflicts and not unresolved,
        'source_id': contract['author_answer_id'], 'author_quote': author.get('verbatim'),
        'candidate_count': len(rows), 'selected_count': sum(r['selected'] for r in rows),
        'matched_prices': [r['price'] for r in rows if r.get('historical_group_match')],
        'selected_historical_group_conflicts': selected_conflicts,
        'selected_unresolved_group_evidence': unresolved, 'candidate_results': rows,
        'missing_profiles': missing, 'failed_source_bindings': failed_sources,
        'source_hashes': bindings, 'source_contract': rel(CONTRACT),
        'validation_only': True, 'runtime_filter_applied': False, 'price_radius_used': False,
        'new_binary_author_labels_created': False, 'algorithm_improvement_claimed': False,
        'semantic_scope': 'This one reviewed group must not silently return under a different observed wick. '
            'Matching aliases are coverage conflicts, not new verbatim author labels or a production blacklist.',
        'material_new_support_caveat': 'Historical core identity is not lifelong rejection. '
            'A genuinely new independent formation, additional post-review closed bars or later author decision '
            'requires separate evidence and explicit scope reconciliation. Changed roles of already reviewed bars '
            'are not new chronological support. Different genuine groups do not inherit this rejection.',
        'engine_runs': 0, 'PN_runs': 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.snapshot)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'evaluation_valid': result['evaluation_valid'], 'pass': result['pass'],
                      'candidates': result['candidate_count'], 'matched_prices': result['matched_prices'],
                      'selected_conflicts': [r['price'] for r in result['selected_historical_group_conflicts']]}))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
