"""Compare two frozen 14-Jan-2026 outputs without executing market discovery.

Run after the new prefix snapshot, raw output, and verification are complete.
Only files beside this script are written. Generic source links are observations;
the unchanged J0242 evaluator retains its own stricter reviewed contract.
"""
import importlib.util
import json
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
STAGE = T / 'author_88560_group_20261124'
OLD = T / 'J0234_january_admission_20261124/prefixes/2026-01-14'
NEW = STAGE / 'prefixes/2026-01-14'
MATCHER = T / 'author_90597_rejection_20261120/group_review'
DAY = 86_400_000
HASHES, CHECKS = {}, []


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    p = Path(p)
    text = p.read_bytes()
    HASHES[p.relative_to(ROOT).as_posix()] = hashlib.sha256(text).hexdigest()
    return text.decode('utf-8-sig')


def load(p):
    return json.loads(read(p))


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def check(name, value):
    CHECKS.append({'name': name, 'passed': bool(value)})
    if not value:
        raise AssertionError(name)


def dated_key(row):
    profile = row.get('independent_strength', {}).get('profile', row.get('structure', {}))
    return row['price'], row['bsu_time'][:10], profile.get('kind')


def source_origin(row, bars_by_date):
    s = row.get('structure') or {}
    date = (s.get('bsu_time') or row.get('bsu_time') or (row.get('bsu') or {}).get('time') or '')[:10]
    price = row.get('price')
    bar = bars_by_date.get(date)
    if bar is None:
        return None
    sides = [k for k, field in [('H', 'high'), ('L', 'low')] if bar[field] == price]
    return (price, date, sides[0]) if len(sides) == 1 else None


def main():
    check('only_authorized_output_directory', HERE == STAGE / 'historical_change_review')
    read(Path(__file__))
    for folder in [OLD, NEW]:
        for name in ['snapshot.json', 'preselection.json', 'verification.json', 'manifest.json']:
            if not (folder / name).is_file():
                raise FileNotFoundError('Prefix publication is not complete: ' + str(folder / name))
    old, new = load(OLD / 'snapshot.json'), load(NEW / 'snapshot.json')
    raw_old, raw_new = load(OLD / 'preselection.json'), load(NEW / 'preselection.json')
    ver_old, ver_new = load(OLD / 'verification.json'), load(NEW / 'verification.json')
    manifest_old, manifest_new = load(OLD / 'manifest.json'), load(NEW / 'manifest.json')
    previous = load(STAGE / 'frozen_previous_stage.json')
    market_path = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars = load(market_path)['bars']
    bars_by_date = {b['open_time'][:10]: b for b in bars}
    journal = [json.loads(x) for x in read(ROOT / '_knowledge_base/user_level_feedback.jsonl').splitlines() if x.strip()]
    prefs = load(STAGE / 'source_preferences_v46.json')
    author_reply = load(STAGE / 'author_reply.json')
    read(T / 'J0234_january_admission_20261124/source_review.json')
    read(T / 'conditional_local_coverage_20261123/next_group_review/report.json')
    for label, folder, verification, manifest in [('old', OLD, ver_old, manifest_old), ('new', NEW, ver_new, manifest_new)]:
        check(label + '_producer_checks_passed', verification['all_checks_passed'])
        check(label + '_manifest_matches', all(sha(ROOT / p) == digest for p, digest in manifest.items()))
        check(label + '_producer_sources_frozen', all(sha(ROOT / p) == digest for p, digest in verification['source_hashes'].items()))
        check(label + '_market_source_bound', verification['source_hashes'][market_path.relative_to(ROOT).as_posix()] == sha(market_path))
    for name in ['snapshot.json', 'preselection.json', 'verification.json']:
        path = (OLD / name).relative_to(ROOT).as_posix()
        check('old_prefix_frozen_previous_' + name, sha(ROOT / path) == previous[path])
    check('same_closed_asof', old['as_of_ms'] == new['as_of_ms'] == 1768348800000)
    check('same_449_closed_bars', old['closed_D1_count'] == new['closed_D1_count'] == 449)
    check('same_candidate_raw_and_audit_counts', len(raw_old) == len(old['selection_audit']) and len(raw_new) == len(new['selection_audit']))

    # Import unchanged read-only identity and required J0242 evaluator, never candidate code.
    read(MATCHER / 'group_identity.py')
    read(MATCHER / 'evaluate.py')
    sys.path.insert(0, str(MATCHER))
    from group_identity import compare_reviewed_group, signature, InvalidEvidence, ORDINARY_ROLES
    spec = importlib.util.spec_from_file_location('_unchanged_J0242_gate', MATCHER / 'evaluate.py')
    gate_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate_module)
    gates = {}
    for label, folder in [('old', OLD), ('new', NEW)]:
        gate = gate_module.evaluate(folder / 'snapshot.json')
        save(label + '_J0242_evaluation.json', gate)
        gates[label] = gate
        check(label + '_J0242_input_valid', gate['all_input_checks_passed'])
        HASHES.update(gate['source_hashes'])

    old_rows = {dated_key(r): r for r in old['selection_audit']}
    new_rows = {dated_key(r): r for r in new['selection_audit']}
    old_kept = {k for k, r in old_rows.items() if r['decision'] == 'kept'}
    new_kept = {k for k, r in new_rows.items() if r['decision'] == 'kept'}
    raw_added, raw_removed = sorted(new_rows.keys() - old_rows.keys()), sorted(old_rows.keys() - new_rows.keys())
    selected_added, selected_removed = sorted(new_kept - old_kept), sorted(old_kept - new_kept)
    subjects = sorted(set(raw_added) | set(raw_removed) | set(selected_added) | set(selected_removed))
    check('old_raw_553', len(old_rows) == 553)
    check('all_added_origins_have_exact_market_wick', all(source_origin(new_rows[k], bars_by_date) == k for k in raw_added))

    # Narrow source cores are the explicit source mirror endpoints plus its exact
    # ordinary originating wick, where present. These are audit links, not newly
    # established universal rejection contracts. All other source types stay open.
    contracts, unavailable = [], []
    negatives = [(i, r) for i, r in enumerate(journal, 1) if r.get('action') == 'hide_robot_level' or r.get('label') == 'human_rejected']
    for line, row in negatives:
        structure = row.get('structure') or {}
        pair = structure.get('mirror_pair')
        if not isinstance(pair, list) or len(pair) != 2:
            unavailable.append({'journal_line': line, 'reason': 'no_explicit_source_mirror_pair'})
            continue
        ordinary = [e for e in structure.get('events', []) if e.get('role') in ORDINARY_ROLES and e.get('confirms_level') is True]
        wanted = set(pair)
        if any(e['index'] == structure.get('bsu_index') for e in ordinary):
            wanted.add(structure['bsu_index'])
        core = [e for e in ordinary if e['index'] in wanted]
        market_identity = {'exchange': row.get('exchange', 'bybit'), 'market': row.get('market', 'linear'),
                           'symbol': row.get('symbol', 'BTCUSDT'), 'interval': row.get('interval', '1d')}
        try:
            sig = signature(row, market_identity, required_contacts=core)
        except InvalidEvidence as exc:
            unavailable.append({'journal_line': line, 'reason': str(exc)})
            continue
        if any(t + DAY > new['as_of_ms'] for t, _, _ in sig['ordinary_wicks']):
            unavailable.append({'journal_line': line, 'reason': 'reviewed_core_not_yet_closed_at_Jan14'})
            continue
        contracts.append({'line': line, 'row': row, 'market': market_identity, 'core': core})

    def group_links(row, only_line=None):
        profile = row['independent_strength']['profile']
        links = []
        for contract in contracts:
            if only_line is not None and contract['line'] != only_line:
                continue
            result = compare_reviewed_group(contract['row'], {'structure': profile}, contract['market'], required_contacts=contract['core'])
            if result['historical_group_match']:
                source = contract['row']
                links.append({'source_id': 'LEVEL-J%04d' % contract['line'], 'journal_line': contract['line'],
                    'source_price': source['price'], 'review_mode': source.get('review_mode'),
                    'reason_codes': source.get('reason_codes'), 'exact_note': source.get('note'),
                    'source_core_derivation': 'explicit source mirror endpoints plus exact ordinary source BSU if present',
                    'identity_comparison': result, 'automatic_rejection': False})
        return links

    def describe(row):
        key = dated_key(row)
        own = row['independent_strength']
        profile = own['profile']
        group = row.get('origin_evidence', {}).get('independent_mirror_group_admission') or {}
        exact_links = [{'journal_line': i, 'source_id': 'LEVEL-J%04d' % i,
            'action': r.get('action'), 'review_mode': r.get('review_mode'), 'reason_codes': r.get('reason_codes'),
            'note': r.get('note'), 'scope_requires_later_amendment_review': True}
            for i, r in enumerate(journal, 1) if source_origin(r, bars_by_date) == key]
        direct = [{'preference_section': name, 'review': r}
                  for name, records in prefs.items()
                  if name.startswith('author_') and isinstance(records, list)
                  for r in records if isinstance(r, dict)
                  and r.get('price') == key[0] and r.get('bsu_date') == key[1]
                  and str(r.get('wick', '')).upper().startswith(key[2])]
        return {'identity': {'price': key[0], 'date_UTC': key[1], 'wick': key[2], 'global_index': row['bsu_index']},
            'decision': row['decision'], 'reasons': row['reasons'], 'representative_price': row.get('representative_price'),
            'stronger_price': row.get('stronger_price'), 'own_score': own['score'],
            'ordinary_contacts': [{k: e.get(k) for k in ['index', 'time', 'kind', 'price', 'role', 'known_index']}
                for e in profile['events'] if e.get('confirms_level')],
            'mirror_pair': profile.get('mirror_pair'), 'precise_mirror': profile.get('precise_mirror'),
            'original_foundation_valid': row.get('origin_evidence', {}).get('original_foundation_valid'),
            'independent_mirror_formation_group': group.get('formation_group'),
            'foreign_context_retained': [{k: e.get(k) for k in ['index','indices','kind','role','known_index','origin_index','origin_price']}
                for e in group.get('foreign_context_evidence', [])],
            'native_reaction_episodes': row.get('reaction_episodes'),
            'own_reaction_episodes': own['reaction_episodes'],
            'exact_origin_journal_links': exact_links, 'matched_rejected_source_mirror_links': group_links(row),
            'current_exact_working_review_annotations': direct,
            'later_88560_author_amendment': author_reply if key[:2] == (88560.1, '2025-04-02') else None,
            'all_author_coverage_claimed': False}

    changed = [{'raw_added': k in raw_added, 'raw_removed': k in raw_removed,
                'selected_added': k in selected_added, 'selected_removed': k in selected_removed,
                'old': describe(old_rows[k]) if k in old_rows else None,
                'new': describe(new_rows[k]) if k in new_rows else None} for k in subjects]
    J0234 = {}
    for label, rows in [('old', old_rows), ('new', new_rows)]:
        matches = []
        for row in rows.values():
            links = group_links(row, only_line=234)
            if links:
                matches.append({'price': row['price'], 'bsu_time': row['bsu_time'], 'decision': row['decision'],
                    'reasons': row['reasons'], 'link': links[0], 'native_reaction_episodes': row['reaction_episodes'],
                    'scope_note': 'Same reviewed dated core and mirror; new support materiality is not inferred from the identity match.'})
        J0234[label] = matches
    check('J0234_source_contract_available', any(c['line'] == 234 for c in contracts))
    check('J0242_old_failure_preserved', gates['old']['passes_current_review_gate'] is False and any(r['price'] == 115749.0 for r in gates['old']['selected_historical_group_conflicts']))
    shared_decision_changes = [
        {'identity': k, 'old_decision': old_rows[k]['decision'], 'new_decision': new_rows[k]['decision'],
         'old_reasons': old_rows[k]['reasons'], 'new_reasons': new_rows[k]['reasons'],
         'old_representative': old_rows[k].get('representative_price'),
         'new_representative': new_rows[k].get('representative_price')}
        for k in sorted(old_rows.keys() & new_rows.keys())
        if any(old_rows[k].get(f) != new_rows[k].get(f)
               for f in ['decision', 'reasons', 'representative_price', 'stronger_price'])]
    check('all_inspected_new_events_closed', all(e.get('known_index', e['index']) < new['closed_D1_count']
        for k in set(raw_added) | set(selected_added) for e in new_rows[k]['independent_strength']['profile']['events']))
    check('all_read_sources_unchanged', all(sha(ROOT / p) == digest for p, digest in HASHES.items()))

    result = {'schema': 'Jan14_changed_dated_identity_source_review_v1',
        'reproduce': 'python -B ' + Path(__file__).relative_to(ROOT).as_posix(),
        'as_of_ms': new['as_of_ms'], 'as_of_UTC': datetime.fromtimestamp(new['as_of_ms']/1000, timezone.utc).isoformat(),
        'counts': {'old_raw': len(old_rows), 'new_raw': len(new_rows), 'raw_added': len(raw_added), 'raw_removed': len(raw_removed),
            'old_selected': len(old_kept), 'new_selected': len(new_kept), 'selected_added': len(selected_added), 'selected_removed': len(selected_removed)},
        'raw_added_identities': raw_added, 'raw_removed_identities': raw_removed,
        'selected_added_identities': selected_added, 'selected_removed_identities': selected_removed,
        'changed_identity_reviews': changed,
        'shared_identity_decision_or_reason_changes': shared_decision_changes,
        'findings': {
            'all_new_raw_identities_rejected': all(new_rows[k]['decision'] == 'rejected' for k in raw_added),
            'selected_dated_identities_unchanged': old_kept == new_kept,
            'raw_admission_is_not_working_selection': True,
            '88560_scope': 'Apr2 High88560.1 is newly raw and still rejected by no_fast_strong_reaction/unresolved_chop. Its old J0053 working rejection was explicitly superseded by A20261029_APR02_88560_WORKING_ACCEPTED; the Nov24 group answer adds dated reinforcement. This is a known remaining selection mismatch, not a new rejected-group conflict or new author question. Jan22/23 bars are unavailable at Jan14 and cannot be backdated.',
            '86099_scope': 'Apr13 High86099 is newly raw and rejected. Active exact author scoped/sparse-contact rejection remains attached; existence and all later contexts are not universally rejected.',
            '87400_scope': 'Mar20 High87400 is newly raw and rejected; exact J0054 inflection review exists. No neighboring price identity is inferred.',
            'J0234_scope': 'New Nov18 Low89243.1 matches the dated Nov18/Nov24 mirror core of J0188 and J0234, and collapses to already-selected Dec11 Low89198.9. That representative matched J0234 before this change too. Raw rediscovery does not create a new selected conflict; later support materiality remains subject to the preceding J0234 review.',
            'J0242_scope': 'The unchanged required evaluator fails for both frozen prefixes because selected Oct12 High115749 matches the reviewed group. Input integrity passing is not a quality gate pass.',
            'remaining_coverage': 'Other new identities have no link in the bounded exact-origin plus explicit-mirror-core scan. This is not a claim of author approval or exhaustive semantic review of all records.',
        },
        'J0234_exact_dated_source_links': J0234,
        'J0242_unchanged_required_gate': {label: {'all_input_checks_passed': g['all_input_checks_passed'],
            'passes_current_review_gate': g['passes_current_review_gate'],
            'selected_historical_group_conflicts': g['selected_historical_group_conflicts'],
            'selected_unresolved_mirror_evidence': g['selected_unresolved_mirror_evidence']}
            for label, g in gates.items()},
        'coverage': {'journal_records': len(journal), 'rejected_journal_records': len(negatives),
            'available_explicit_mirror_source_links': len(contracts), 'unavailable_mirror_contracts': unavailable,
            'source_pair_identity_not_price_radius': True,
            'source_link_is_not_automatic_rejection_or_new_author_label': True,
            'exact_origin_links_keep_review_mode_and_later_amendment_scope': True,
            'nonmirror_groups_not_exhaustively_semantically_reviewed': True,
            'all_385_author_records_completed': False},
        'scope': {'candidate_or_runtime_or_root_edited': False, 'engine_runs': 0, 'PN_runs': 0,
            'saved_output_comparison_only': True, 'earliest_historical_admission_claimed': False,
            'full_history_quality_or_profit_claimed': False, 'new_author_question': None,
            'new_question_policy': 'Known source refusal reasons are not asked again. Identity links need support/amendment scope review, not an automatic price ban.'},
        'checks': CHECKS, 'check_summary': {'passed': sum(x['passed'] for x in CHECKS), 'total': len(CHECKS), 'all_passed': all(x['passed'] for x in CHECKS)},
        'source_hashes': HASHES}
    save('report.json', result)
    print(json.dumps({'counts': result['counts'], 'checks': result['check_summary'],
        'J0242': {k: g['passes_current_review_gate'] for k, g in gates.items()},
        'selected_added': selected_added, 'selected_removed': selected_removed}))


if __name__ == '__main__':
    main()
