"""Independent read-only annotation validation; writes this folder only."""
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
T = Path('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training')
STAGE = T / 'author_Aug29_neighbor_20261127'
EXPECTED_QUOTE = 'от 29 августа 2025. Там бар от 29 августа остаовил шорт, до этого цена отскакивала от этого уровня на барах от 7 июля 2025. было небольшое накопление у уровня с 5-8 июля 2025. Был ложный пробой 4 июля (признак рабочей ТВХ). 23 октября 2025 - лимитный бар'
HASHES = {}
CHECKS = {}


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    path = Path(path)
    HASHES[path.as_posix()] = digest(path)
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def check(name, result):
    CHECKS[name] = bool(result)


def main():
    reply = read(STAGE / 'author_reply.json')
    questions = read(STAGE / 'questions.json')
    new = read(STAGE / 'source_preferences_v47.json')
    old_path = Path(new['parent_binding']['path'])
    old = read(old_path)
    previous_question_path = Path(reply['prior_question_source']['path'])
    previous_questions = read(previous_question_path)
    old_question = next(x for x in previous_questions['pending'] if x['id'] == reply['question_id'])
    resolved = next(x for x in questions['resolved'] if x['id'] == reply['question_id'])
    new_pair = new['preferences'][-1]
    source = new['sources'][reply['id']]
    market_path = Path(new_pair['preferred']['observed_OHLC_identity']['source_path'])
    market = read(market_path)['bars']
    check('parent_v46_exact_hash', new['parent_binding']['sha256'] == HASHES[old_path.as_posix()])
    check('prior_question_exact_hash', reply['prior_question_source']['sha256'] == HASHES[previous_question_path.as_posix()])
    check('answer_verbatim_in_reply_questions_and_source', EXPECTED_QUOTE == reply['quote'] == resolved['answer'] == source['quote'])
    check('question_verbatim_in_old_new_reply', old_question['question'] == resolved['question'] == reply['question'])
    check('question_resolved_no_duplicate_pending', resolved['status'] == 'answered' and questions['pending'] == [] and
          resolved['source'] == (STAGE / 'author_reply.json').as_posix() and len(questions['resolved']) == 1)
    check('source_binds_exact_reply', source['path'] == (STAGE / 'author_reply.json').as_posix() and
          source['sha256'] == HASHES[source['path']] and source['json_pointer'] == '/quote')
    check('old_25_pairs_entirely_unchanged', len(old['preferences']) == 25 and new['preferences'][:25] == old['preferences'])
    check('exactly_one_new_pair_and_unique_ids', len(new['preferences']) == 26 and len({x['id'] for x in new['preferences']}) == 26 and
          new_pair['id'] == 'P107_AUG29_OVER_JUL3_108455')
    check('new_pair_explicit_source_bound', new_pair['status'] == 'explicit' and new_pair['pairwise_label'] == 1 and
          new_pair['author_source_ids'] == [reply['id']] and new_pair['author_claims'] == reply['author_reasons'])
    for side, index, price, date in [('preferred', 311, 107432.6, '2025-08-29'), ('disfavored', 254, 108455.1, '2025-07-03')]:
        identity = new_pair[side]['observed_OHLC_identity']
        bar = market[index]
        check(side + '_exact_full_market_identity', identity['source_path'] == market_path.as_posix() and
              identity['source_sha256'] == HASHES[market_path.as_posix()] and identity['json_pointer'] == '/bars/' + str(index) and
              identity['open_time_ms'] == bar['open_time_ms'] and identity['bar_open_UTC'] == bar['open_time'] and
              bar['open_time'][:10] == date and identity['actual_close_time_ms'] == bar['open_time_ms'] + 86400000 and
              identity['OHLC'] == {k: bar[k] for k in ('open', 'high', 'low', 'close')} and
              identity['wick'] == 'low' and identity['observed_wick_price'] == bar['low'] == price and
              new_pair[side]['reference_price'] == price)
    check('reply_exact_identities', reply['preferred'] == dict(price=107432.6, date='2025-08-29', wick='low') and
          reply['compared_neighbor'] == dict(price=108455.1, date='2025-07-03', wick='low'))
    by_id = {x['id']: x for x in new['preferences']}
    may27 = by_id['P107_MAY27']
    july7 = by_id['P107_JULY7']
    check('May27_stays_inferred_no_strict_label', may27['status'] == 'inferred' and may27['pairwise_label'] is None and
          not may27['strict_pairwise_training_eligible'] and not may27['exact_origin_learning_eligible'])
    check('July7_stays_unknown_positive_support_not_rejection', july7['status'] == 'unknown' and july7['pairwise_label'] is None and
          july7['disfavored']['role'] == 'positive_historical_support_named_by_author' and not july7['strict_pairwise_training_eligible'])
    october_close = market[366]['open_time_ms'] + 86400000
    check('October_date_index_exact', market[366]['open_time'][:10] == '2025-10-23')
    check('October_availability_not_before_closed_Oct23', new_pair['comparison_market_evidence_available_after_ms'] >= october_close)
    check('October_availability_exact_24Oct00UTC', new_pair['comparison_market_evidence_available_after_ms'] == october_close == 1761264000000)
    check('supervision_clock_separate_from_market_evidence', new_pair['author_supervision_received_utc'] == reply['received_utc'] and
          datetime.fromisoformat(reply['received_utc']).timestamp() * 1000 > october_close)
    check('no_new_selection_override', new['selection_overrides'] == old['selection_overrides'])
    check('constraints_and_all_old_review_collections_unchanged', all(new.get(k) == v for k, v in old.items()
          if k not in {'preferences', 'sources', 'parent_binding', 'version_note', 'summary', 'verification'}))
    check('old_sources_unchanged_and_only_reply_added', {k: v for k, v in new['sources'].items() if k != reply['id']} == old['sources'])
    check('explicit_no_runtime_blacklist_scope', 'No runtime blacklist' in new['scope'] and
          'No runtime price blacklist or deletion of the neighbor historical evidence.' in new_pair['constraints'] and
          new_pair['other_is_universally_bad'] is False and reply['neighbor_existence_denied'] is False)
    check('no_fitting_or_promotion_claim', new['verification']['pairwise_fit_performed'] is False and
          new['verification']['production_promoted'] is False)
    check('summary_exact_actual_counts', new['summary'] == dict(total_pairs=len(new['preferences']),
          status_counts=dict(Counter(x['status'] for x in new['preferences'])),
          strict_pairwise_eligible=sum(x.get('strict_pairwise_training_eligible', False) for x in new['preferences']),
          exact_origin_learning_eligible=sum(x.get('exact_origin_learning_eligible', False) for x in new['preferences'])))
    extension = new['v47_extension']
    check('extension_source_and_parent_bindings', extension['source'] == (STAGE / 'author_reply.json').as_posix() and
          extension['source_sha256'] == HASHES[extension['source']] and extension['previous'] == old_path.as_posix() and
          extension['previous_sha256'] == HASHES[old_path.as_posix()] and extension['old_labels_preserved'] is True)
    frozen_manifest = read(T / 'J0242_quality_20261125/manifest.json')
    candidate_files = {k: v for k, v in frozen_manifest.items() if '/J0242_quality_20261125/candidate/' in k}
    changed_candidate_files = [p for p, expected in candidate_files.items() if digest(Path(p)) != expected]
    check('all_frozen_candidate_files_match_manifest', bool(candidate_files) and not changed_candidate_files)
    source_review = read(STAGE / 'source_review/report.json')
    frozen_review_artifacts = source_review['artifact_hashes']
    check('frozen_source_review_artifacts_unchanged', all(digest(Path(p)) == expected for p, expected in frozen_review_artifacts.items()))
    script_relative = Path(__file__).relative_to(ROOT)
    HASHES[script_relative.as_posix()] = digest(script_relative)
    check('checked_inputs_unchanged_during_validation', all(digest(Path(p)) == expected for p, expected in HASHES.items()))
    report = dict(schema='independent_v47_annotation_validation_v1', all_checks_passed=all(CHECKS.values()),
        checks=CHECKS, check_count=len(CHECKS), old_pairs_unchanged=25, new_explicit_pairs=1,
        new_pair_id=new_pair['id'], new_pair_count=26, statuses=dict(May27=may27['status'], July7=july7['status']),
        October_evidence_lower_bound_UTC=datetime.fromtimestamp(october_close / 1000, timezone.utc).isoformat(),
        interpretation='Exact reviewed Aug29-versus-July3 preference is stage supervision. It does not deny the neighbor existence, add a runtime veto, or resolve May27/July7 labels.',
        limits=['October24 is only the full dated comparison evidence lower bound, not proof of first autonomous selection or an entry signal.',
                'The author supervision arrived in2026 and cannot itself be used as historical market evidence.',
                'July3 is the robot candidate identity explicitly supplied in the answered question; it is not newly author-approved as a valid working origin.',
                'Candidate immutability was checked against its frozen manifest; this is not a deployment or trading-system audit.',
                'Historical Jan14/Dec17 selection discrepancy remains unresolved by annotation alone.'],
        runtime_guard=dict(candidate_files_checked=len(candidate_files), changed_candidate_files=changed_candidate_files,
                           added_selection_overrides=0, pairwise_fit_performed=False, production_promoted=False),
        source_hashes=HASHES)
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], check_count=len(CHECKS),
                         failed=[k for k,v in CHECKS.items() if not v], candidate_files_checked=len(candidate_files))))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
