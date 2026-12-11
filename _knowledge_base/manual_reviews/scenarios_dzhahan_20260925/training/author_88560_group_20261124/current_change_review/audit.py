"""Bounded saved-output comparison; no discovery, PN run, or candidate import."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
STAGE = T / 'author_88560_group_20261124'
OLD = T / 'author_90422_rejection_20261123/public_result'
NEW = STAGE / 'prefixes/current'
HASHES, CHECKS = {}, []


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    data = path.read_bytes()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return data.decode('utf-8-sig')


def load(path):
    return json.loads(read(path))


def save(name, data):
    (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def check(name, condition):
    CHECKS.append({'name': name, 'passed': bool(condition)})
    if not condition:
        raise AssertionError(name)


def identity(row):
    return row['price'], row['bsu_time'][:10], row['independent_strength']['profile']['kind']


def row_hash(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    check('only_authorized_output_directory', HERE == STAGE / 'current_change_review')
    read(Path(__file__))
    frozen = load(STAGE / 'frozen_baseline.json')
    producer_manifest = load(NEW / 'manifest.json')
    old, new = load(OLD / 'snapshot.json'), load(NEW / 'snapshot.json')
    old_ver, new_ver = load(OLD / 'verification.json'), load(NEW / 'verification.json')
    prefs = load(STAGE / 'source_preferences_v46.json')
    journal = [json.loads(s) for s in read(ROOT / '_knowledge_base/user_level_feedback.jsonl').splitlines() if s.strip()]
    for name in ['snapshot.json', 'preselection.json', 'verification.json', 'working_selection.json']:
        path = OLD / name
        digest = sha(path)
        HASHES[path.relative_to(ROOT).as_posix()] = digest
        check('frozen_BASE_' + name, frozen[path.relative_to(ROOT).as_posix()] == digest)
    for relative, digest in producer_manifest.items():
        actual = sha(ROOT / relative)
        HASHES[relative] = actual
        check('new_manifest_' + Path(relative).name, actual == digest)
    for label, verification in [('old', old_ver), ('new', new_ver)]:
        check(label + '_producer_checks_passed', verification['all_checks_passed'])
        check(label + '_producer_sources_unchanged', all(sha(ROOT / p) == v for p, v in verification['source_hashes'].items()))
    check('same_closed_history_cutoff', old['as_of_ms'] == new['as_of_ms'] == 1790143200000)
    check('same_701_closed_bars', old['closed_D1_count'] == new['closed_D1_count'] == 701)
    old_rows = {identity(r): r for r in old['selection_audit']}
    new_rows = {identity(r): r for r in new['selection_audit']}
    check('distinct_dated_identities', len(old_rows) == len(old['selection_audit']) and len(new_rows) == len(new['selection_audit']))
    check('expected_raw_counts', len(old_rows) == 687 and len(new_rows) == 690)
    added, removed = sorted(new_rows.keys() - old_rows.keys()), sorted(old_rows.keys() - new_rows.keys())
    old_kept = {k for k, r in old_rows.items() if r['decision'] == 'kept'}
    new_kept = {k for k, r in new_rows.items() if r['decision'] == 'kept'}
    selected_added, selected_removed = sorted(new_kept - old_kept), sorted(old_kept - new_kept)

    def explicit_author_reviews(key):
        return [{'section': name, 'review': r} for name, records in prefs.items()
            if name.startswith('author_') and isinstance(records, list)
            for r in records if isinstance(r, dict)
            and r.get('price') == key[0] and r.get('bsu_date') == key[1]
            and str(r.get('wick', '')).upper().startswith(key[2])]

    def exact_journal_origins(key):
        # Literal source origin only. No nearby prices or changed core equivalence.
        links = []
        for number, r in enumerate(journal, 1):
            structure = r.get('structure') or {}
            date = (structure.get('bsu_time') or (r.get('bsu') or {}).get('time') or '')[:10]
            kind = structure.get('kind')
            if (r.get('price'), date, kind) == key:
                links.append({'journal_line': number, 'action': r.get('action'),
                    'review_mode': r.get('review_mode'), 'reason_codes': r.get('reason_codes'),
                    'note': r.get('note'), 'not_automatic_rejection': True})
        return links

    new_subjects = []
    for key in sorted(set(added) | set(selected_added)):
        r = new_rows[key]
        own = r['independent_strength']['profile']
        group = r['origin_evidence'].get('independent_mirror_group_admission') or {}
        new_subjects.append({'identity': {'price': key[0], 'date_UTC': key[1], 'wick': key[2], 'global_index': r['bsu_index']},
            'raw_added': key in added, 'selected_added': key in selected_added,
            'decision': r['decision'], 'reasons': r['reasons'],
            'representative_price': r.get('representative_price'), 'stronger_price': r.get('stronger_price'),
            'own_mirror_pair': own.get('mirror_pair'),
            'independent_mirror_formation_group': group.get('formation_group'),
            'exact_current_author_reviews': explicit_author_reviews(key),
            'exact_journal_origin_links': exact_journal_origins(key),
            'no_matching_annotation_is_not_author_approval': True})
        check('new_identity_events_closed_' + str(key), all(e.get('known_index', e['index']) < 701 for e in own['events']))

    kept_comparison = [{'identity': k, 'old_decision': old_rows[k]['decision'],
        'new_decision': new_rows[k]['decision'] if k in new_rows else 'absent',
        'old_global_index': old_rows[k]['bsu_index'],
        'new_global_index': new_rows[k]['bsu_index'] if k in new_rows else None,
        'same_complete_audit_row': k in new_rows and row_hash(old_rows[k]) == row_hash(new_rows[k])}
        for k in sorted(old_kept)]
    changes = [{'identity': k, 'old_decision': old_rows[k]['decision'], 'new_decision': new_rows[k]['decision'],
        'old_reasons': old_rows[k]['reasons'], 'new_reasons': new_rows[k]['reasons']}
        for k in sorted(old_rows.keys() & new_rows.keys())
        if any(old_rows[k].get(f) != new_rows[k].get(f)
               for f in ['decision', 'reasons', 'representative_price', 'stronger_price'])]
    check('expected_three_added_and_no_removed', len(added) == 3 and not removed)
    check('all_added_rejected', all(new_rows[k]['decision'] == 'rejected' for k in added))
    check('all_18_old_kept_dated_identities_retained', old_kept == new_kept and len(old_kept) == 18)
    check('all_18_kept_audit_rows_unchanged', all(r['same_complete_audit_row'] for r in kept_comparison))
    check('working_selection_files_byte_identical', sha(OLD / 'working_selection.json') == sha(NEW / 'working_selection.json'))
    check('all_read_sources_unchanged', all(sha(ROOT / p) == v for p, v in HASHES.items()))
    report = {'schema': 'current_changed_dated_identity_review_v1',
        'reproduce': 'python -B ' + Path(__file__).relative_to(ROOT).as_posix(),
        'old_snapshot': (OLD / 'snapshot.json').relative_to(ROOT).as_posix(),
        'new_snapshot': (NEW / 'snapshot.json').relative_to(ROOT).as_posix(),
        'as_of_ms': new['as_of_ms'], 'closed_D1_count': 701,
        'counts': {'old_raw': len(old_rows), 'new_raw': len(new_rows), 'raw_added': len(added), 'raw_removed': len(removed),
            'old_kept': len(old_kept), 'new_kept': len(new_kept), 'selected_added': len(selected_added), 'selected_removed': len(selected_removed)},
        'new_identity_reviews': new_subjects, 'removed_raw_identities': removed,
        'selected_added_identities': selected_added, 'selected_removed_identities': selected_removed,
        'all_old_kept_dated_comparison': kept_comparison,
        'shared_decision_or_reason_changes': changes,
        'findings': 'All three new raw identities are rejected. All 18 selected identities and their complete selection audit rows are unchanged, and working_selection.json is byte-identical. No newly selected identity requires an additional author-constraint review.',
        'scope': {'root_current_gates_are_separate': True, 'new_selected_author_constraint_review_required': bool(selected_added),
            'new_author_question': None, 'all_author_semantic_coverage_claimed': False,
            'no_new_author_label_or_price_blacklist': True, 'historical_reports_unchanged': True,
            'candidate_or_runtime_or_root_files_edited': False, 'engine_runs': 0, 'PN_runs': 0},
        'checks': CHECKS, 'check_summary': {'passed': sum(c['passed'] for c in CHECKS), 'total': len(CHECKS), 'all_passed': all(c['passed'] for c in CHECKS)},
        'source_hashes': HASHES}
    save('report.json', report)
    save('manifest.json', {name: sha(HERE / name) for name in ['audit.py', 'report.json']})
    print(json.dumps({'counts': report['counts'], 'checks': report['check_summary'], 'report_sha256': sha(HERE / 'report.json')}))


if __name__ == '__main__':
    main()
