"""Bounded source/identity audit; no detector, selector or market recomputation."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
bound = {}


def read(path):
    path = Path(path)
    if not path.is_absolute():
        path = T / path
    data = path.read_bytes()
    bound[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def primary(path, start, end, meaning):
    source = ROOT / path
    data = source.read_bytes()
    bound[path] = hashlib.sha256(data).hexdigest()
    return dict(path=path, line_start=start, line_end=end,
                excerpt='\n'.join(data.decode('utf-8').splitlines()[start-1:end]),
                scope=meaning)


registry = read('author_correction_kb_alignment_20261007/levels/correction_registry.json')
archive = read('level_revision_20261013/history/archive_resolution.json')
journal_path = ROOT / '_knowledge_base/user_level_feedback.jsonl'
journal_bytes = journal_path.read_bytes()
bound[journal_path.relative_to(ROOT).as_posix()] = hashlib.sha256(journal_bytes).hexdigest()
journal = [json.loads(line) for line in journal_bytes.decode('utf-8').splitlines() if line.strip()]
prefs = read('author_88560_choice_20261029/source_preferences_v38.json')
latest_choice = read('author_88560_choice_20261029/author_reply.json')
december_answer = read('confirmed_limit_strength_20261019/author_reply.json')
read('bar_quality_review_20261027/coverage_review/review.json')
manual_coverage = read('formation_catalog_20261029/working_coverage.json')
catalog_coverage = read('formation_catalog_20261029/source_review/catalog_coverage.json')
read('formation_catalog_20261029/combined_author_evaluation.json')
snapshot = read('formation_catalog_20261029/result/snapshot.json')
raw = read('formation_catalog_20261029/result/preselection.json')
working = read('formation_catalog_20261029/result/working_selection.json')['selection']
registry_by_id = {r['id']: r for r in registry}
audit_by_price = {r['price']: r for r in snapshot['selection_audit']}
working_prices = {r['price'] for r in working}

early_rows = []
raw_matches = []
for old in archive['old_deletions']:
    rec = registry_by_id[old['id']]
    line = rec['author_source']['line']
    matches = [p for p in raw if p['price'] == old['price']]
    early_rows.append(dict(id=old['id'], price=old['price'],
                           original_saved_side=old['original_saved_side'],
                           original_reason_labels=old['original_saved_reason_labels'],
                           journal_line=line, historical_origin_or_scope_unresolved=True,
                           exact_current_raw_price_matches=len(matches),
                           selected_same_price=old['price'] in working_prices))
    for profile in matches:
        current = audit_by_price[profile['price']]
        raw_matches.append(dict(
            old_id=old['id'], price=profile['price'],
            source=f'_knowledge_base/user_level_feedback.jsonl:{line}',
            saved_reason_labels=journal[line-1].get('reason_labels'),
            saved_note=journal[line-1].get('note', ''),
            current_bsu_date=current['bsu_time'][:10],
            current_bsu_global_index=current['bsu_index'],
            current_profile_local_index=profile['bsu_index'],
            current_native_kind=profile.get('structure', {}).get('kind'),
            current_decision=current['decision'], current_reasons=current['reasons'],
            representative_price=current.get('representative_price'),
            representative_bsu_time=current.get('representative_bsu_time'),
            old_journal_is_exact_current_origin_label=False,
            mapping_basis='Exact price join only; the early journal contains no BSU/date assignment.',
            latest_named_case_answer=(
                'confirmed_limit_strength_20261019/author_reply.json: Dec1 LP tail; one large bar is insufficient by itself. Do not ask this again.'
                if old['id'] == 'LEVEL-J0016' else None)))

by_covered_price = {r.get('reviewed_quote'): r for r in manual_coverage['rows'] if r.get('covered')}
current_rows = []
for item in working:
    price = item['price']
    covered = by_covered_price.get(price)
    if covered:
        status = 'source_named_accepted_area_or_group'
        scope = covered['mapping_basis']
    elif price == 100688.0:
        status = 'latest_optional_local_permission'
        scope = 'Local use is allowed; this is not a new mandatory strongest/main-level target.'
    elif price == 104203.9:
        status = 'latest_optional_working_permission'
        scope = 'Existing optional author permission; no reason to repeat the prior bar question.'
    elif price == 88560.1:
        status = 'explicit_latest_keep'
        scope = 'v38 keeps the existing robot line and withdraws89828. No price reverification.'
    elif price == 90025.0:
        status = 'unconstrained_native_line'
        scope = 'Mandatory author target was withdrawn; native presence is neither a new approval nor a new rejection. No repeat question.'
    else:
        status, scope = 'unresolved', 'Not mapped in this bounded review.'
    current_rows.append(dict(price=price, current_bsu_date=item['bsu_time'][:10],
                             current_bsu_global_index=item['bsu_index'], status=status, scope=scope))

kb = [
    primary('knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md', 463, 473,
            'Historical stop/departure explains an origin. This example does not impose a single PN origin on every limit or mirror group.'),
    primary('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md', 339, 369,
            'Independent strong boundaries and an enclosed local turn are distinguished by what movement they changed. No universal price blacklist or new numerical threshold follows.'),
    primary('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md', 641, 691,
            'Chop concerns tradability and must be distinguished from LP2. Existence, present working quality and entry readiness are separate; do not erase all separated contacts.')
]

checks = {
    'preserved_registry_has_385_unique_records':len(registry)==385 and len(registry_by_id)==385,
    'primary_journal_has_246_records':len(journal)==246,
    'archived_unknown_scope_set_has_26_records':len(early_rows)==26,
    'all_26_have_saved_reason_labels':all(r['original_reason_labels'] for r in early_rows),
    'seven_current_exact_price_matches':len(raw_matches)==7,
    'all_seven_current_candidates_rejected':all(r['current_decision']=='rejected' for r in raw_matches),
    'no_early_unknown_price_is_in_current_working_set':not any(r['selected_same_price'] for r in early_rows),
    'current_native_working_count_is_19':len(working)==19,
    'current_raw_count_is_687':len(raw)==687,
    'current_working_rows_scoped_without_new_labels':all(r['status']!='unresolved' for r in current_rows),
    'catalog_covers_16_current_areas_separately_from_working':catalog_coverage['represented_catalog_area_count']==16 and catalog_coverage['represented_working_area_count']==15,
    'latest_choice_keeps_existing_88560_and_withdraws_89828':latest_choice['keep_existing_robot_price']==88560.1 and latest_choice['remove_current_author_price']==89828.0,
    'no_early_price_match_promoted_to_author_origin_label':all(r['old_journal_is_exact_current_origin_label'] is False for r in raw_matches),
    'snapshot_and_working_asof_match':snapshot['as_of_ms']==read('formation_catalog_20261029/result/working_selection.json')['as_of_ms']
}
bound[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
report = dict(
    schema='bounded_remaining_level_quality_source_audit_v1', date='2026-10-30',
    all_checks_passed=all(checks.values()), checks=checks,
    all_checks_passed_meaning='Source inventory, current identity join and scope consistency only; not proof that every385 record or quality mechanism is complete.',
    scope=dict(registry_records=385, primary_journal_records=246,
               registry_source_kinds=dict(Counter(r['source_kind'] for r in registry)),
               historical_archive_review_reused=dict(commits=archive['available_commits'], document_versions=archive['source_document_versions_examined']),
               new_all_git_blob_search_performed=False, current_raw_profiles=687, current_working=19,
               current_preferences='author_88560_choice_20261029/source_preferences_v38.json'),
    conclusion='No newly unanswered current-working comparison was established. Do not manufacture a question. The26 historical records have saved reason categories but lack a source-bound origin/scope;7 exact prices occur in current raw, all7 are rejected.',
    old_26_scope_inventory=early_rows, current_exact_price_matrix=raw_matches,
    current_19_source_status=current_rows,
    coverage_distinctions=dict(historical_manual_areas=19, current_areas=16, superseded=3,
                              catalog_represented=16, working_represented=15, missing_working=['M08'],
                              M08='Source-named group is proved in the separate catalog. Current absence from the working subset does not prove methodology failure or justify repeating its accepted-area question.'),
    no_repeat_cases=['88560/89828 latest choice','114710 neighbour explanation','63770 chop period corrected to2026','83755 Dec1 LP-tail explanation','current M08 accepted area and named group','90025 mandatory target not reinstated'],
    proposed_author_questions=[],
    reserved_source_mapping_cases=[
        dict(price=78332.6, current_candidate='High17Apr2026', old_id='LEVEL-J0006',
             possible_comparison='Accepted79423 source group (Feb1/2, Apr22, May3) versus the earlier78332.6 technical parent.',
             status='not_queued_no_current_selection_conflict',
             missing_fact='J6 does not identifyApr17 as its rejected origin. A structural PN parent is not automatically an author-approved working rival. Inspect actual mechanism need before any new question.'),
        dict(price=80607.9, current_candidate='Low21Nov2025', old_id='LEVEL-J0011',
             possible_comparison='Accepted81787 High5May2026 and its named confirmations.',
             status='not_queued_no_current_selection_conflict',
             missing_fact='v38 P817_80607 explicitly says separate positive/negative records, not a direct pairwise preference or exact negativeNov21 origin.')],
    primary_KB=kb,
    next_action='Use this seven-row matrix as a source-scope guard in subsequent mechanism work. Ask only after a concrete differing quality/identity case remains; no current author message is necessary from this audit.',
    limitations=['This does not close all385 semantic reviews or reconstruct every early BSU.',
                 'Price matches are candidate identities from saved outputs, not newly verified market prices and not inferred author labels.',
                 'The historical26 count is retained as an archive fact. Dec1 has a later named answer; it must not be treated as a fresh unanswered question.',
                 'Primary KB context supports distinctions, not numeric2ATR/10bar thresholds or a mandatory single strong origin.',
                 'No detector, selector, runtime, preference, state or frozen source file was changed.'],
    source_hashes=bound)
assert report['all_checks_passed'], checks
OUT.mkdir(parents=True, exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=True, checks=len(checks), raw_matches=len(raw_matches),
                     report_sha256=hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest())))
