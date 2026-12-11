"""Seven selection deltas only; exact author identities are not fuzzy price labels."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
T = OUT.parent
ROOT = T.parents[3]
BASE = T / 'author_97963_roles_20261015'
JOURNAL = ROOT / '_knowledge_base/user_level_feedback.jsonl'
REGISTRY = T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json'
JOURNAL_COVERAGE = T / 'author_correction_kb_alignment_20261007/levels/historical_author_journal_coverage.json'
REVIEW = ROOT / '_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
OLD = BASE / 'candidate_checks/baseline_snapshot.json'
NEW = OUT / 'result/snapshot.json'
ADDED = [83774.3, 86099., 90599.9, 97963.2]
REMOVED = [84244., 86753., 90589.8]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def bind(path, **extra):
    return {'path': path.relative_to(ROOT).as_posix(),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), **extra}


before = {r['price']: r for r in read(OLD)['selection_audit']}
after = {r['price']: r for r in read(NEW)['selection_audit']}
bars = read(RAW)['bars']
journal = [(i, json.loads(line)) for i, line in enumerate(JOURNAL.read_text(encoding='utf-8').splitlines(), 1) if line.strip()]
registry = read(REGISTRY)
source_fields = ['recorded_at', 'action', 'label', 'symbol', 'interval', 'price', 'side',
                 'bsu', 'review_mode', 'reason_labels', 'note', 'human_confirmation_bars']


def journal_record(line, row):
    return {'source': bind(JOURNAL, line=line),
            'saved_fields': {k: row[k] for k in source_fields if k in row},
            'origin_kind_saved': row.get('structure', {}).get('kind'),
            'text_is_saved_journal_wording_not_reconstructed_quote': True}


results = []
for price in ADDED + REMOVED:
    delta = 'added' if price in ADDED else 'removed'
    origin = after[price]
    bar = bars[origin['bsu_index']]
    kind = 'H' if bar['high'] == price else 'L' if bar['low'] == price else None
    assert kind is not None
    assert bar['open_time'][:10] == origin['bsu_time'][:10]
    exact = [(n, r) for n, r in journal if r.get('price') == price and r.get('symbol') == 'BTCUSDT']
    direct = []
    for n, r in exact:
        same_date = r.get('bsu', {}).get('time', '')[:10] == origin['bsu_time'][:10]
        same_kind = r.get('structure', {}).get('kind') == kind
        direct.append({**journal_record(n, r), 'exact_origin_date_match': same_date,
                       'exact_origin_wick_match': same_kind})
    row = {'delta': delta, 'price': price, 'origin': {
        'date_UTC': bar['open_time'][:10], 'wick': kind,
        'OHLC': {k: bar[k] for k in ('open', 'high', 'low', 'close')},
        'raw_source': bind(RAW, json_pointer=f"/bars/{origin['bsu_index']}"),
        'global_index': origin['bsu_index'], 'bsu_time': origin['bsu_time']},
        'old_selection': ({k: before[price].get(k) for k in ('decision', 'reasons', 'bsu_time', 'strength_score')}
                          if price in before else {'raw_candidate_present': False}),
        'new_selection': {k: origin.get(k) for k in ('decision', 'reasons', 'bsu_time', 'strength_score', 'type_confluence')},
        'exact_journal_origin_matches': direct,
        'known_contradiction': False,
        'direct_author_status': 'unknown',
        'interpretation': 'No exact positive or negative author label was found for this price/date/wick in the scoped journal and structured-review sources. Unknown is not rejection or approval.'}
    if price == 86753.:
        assert len(direct) == 1 and direct[0]['exact_origin_date_match'] and direct[0]['exact_origin_wick_match']
        row['direct_author_status'] = 'rejected_in_mirror_limit_review'
        row['interpretation'] = 'Removal agrees with the exact Dec29 Low origin rejection in journal line185. Added later PN classification does not turn the old weak-channel explanation into positive approval.'
        row['known_contradiction'] = origin['decision'] == 'kept'
    if price == 97963.2:
        instruction = read(BASE / 'author_instruction.json')
        assert instruction['origin']['date_UTC'] == bar['open_time'][:10]
        assert instruction['origin']['wick'] == kind and instruction['origin']['wick_price'] == price
        row['direct_author_status'] = 'confirmed_mirror_and_inflection_origin'
        row['direct_answer'] = {'source': bind(BASE / 'author_instruction.json'),
            'exact_user_answer': instruction['exact_user_answer'],
            'question': instruction['question']}
        row['structured_manual_review'] = {'source': bind(REVIEW, json_pointer='/levels/12'),
            'record': read(REVIEW)['levels'][12]}
        row['journal_manual_line_provenance'] = [journal_record(n, r) for n, r in journal
            if n in (35, 74, 82, 86, 90, 110)]
        row['interpretation'] = 'Addition restores the explicitly confirmed Jan14 High origin with mirror and inflection roles. The separate Nov13 confirmation gap remains unresolved by the algorithm; this check does not claim that all reviewed confirmations are now recognized.'
        row['known_contradiction'] = origin['decision'] != 'kept'
    results.append(row)

nearby_not_transferred = []
for n, r in journal:
    if n in (16, 49, 63, 184, 187, 232):
        nearby_not_transferred.append({**journal_record(n, r),
            'applied_to_changed_origin': False,
            'reason': 'Nearby price is a different origin identity or lacks the necessary matching origin date; it cannot be transferred as an exact negative label.'})

report = {'schema': 'bounded_seven_changed_origins_author_check_v1',
    'scope': 'Exactly four additions and three removals relative to the last accepted 24-level research selection.',
    'checked_sources': [bind(p) for p in [OLD, NEW, RAW, JOURNAL, REGISTRY, JOURNAL_COVERAGE,
        REVIEW, BASE / 'author_instruction.json', BASE / 'role_supervision.json']],
    'registry_coverage': {'records': len(registry),
        'journal_rows_current': len(journal),
        'historical_coverage_record': read(JOURNAL_COVERAGE),
        'historical_versions_not_reread_in_this_bounded_check': True},
    'matching_rule': 'Price, exchange/symbol/interval, BSU date, wick and review mode. Approximate manual line mapped to Jan14 only through explicit later author identity confirmation; numeric neighbourhood alone has no authority.',
    'records': results,
    'nearby_records_explicitly_not_transferred': nearby_not_transferred,
    'summary': {'added': ADDED, 'removed': REMOVED,
        'known_contradictions': [r['price'] for r in results if r['known_contradiction']],
        'added_origin_explicitly_approved': [97963.2],
        'removed_origin_explicitly_rejected': [86753.],
        'unknown_author_status': [r['price'] for r in results if r['direct_author_status'] == 'unknown'],
        'all_seven_author_approved': False,
        'runtime_or_candidate_changed': False,
        'user_question_sent': False},
    'limits': ['This is a narrow contradiction check, not an exhaustive validation of every automatically selected level.',
        'No known contradiction found does not imply that unknown added origins are author-approved.',
        'A scoped historic rejection is recorded with its original mode and reason, not converted into a price blacklist.']}
report['known_author_contradictions'] = report['summary']['known_contradictions']
report['checked_hashes'] = {b['path']: b['sha256'] for b in report['checked_sources']}
report['coverage_bounded'] = True
(OUT / 'changed_origins_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report['summary'], ensure_ascii=False, indent=2))
