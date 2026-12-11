"""Add one source-bound comparison; keep every previous label unchanged."""
from collections import Counter
from copy import deepcopy
from prepare import OUT, BASE, ROOT, RAW, read, write, sha


def main():
    original = read(BASE/'source_preferences_v12.json')
    preferences = deepcopy(original)
    instruction = OUT/'author_instruction.json'
    source_id = 'A20261016_JUNE16_WEAK_AUG29_STRONG_REACTION'
    preferences['sources'][source_id] = dict(
        path=instruction.relative_to(ROOT).as_posix(), sha256=sha(instruction),
        source_kind='direct_user_reply_to_comparison', quote=read(instruction)['quote'])
    journal = ROOT/'_knowledge_base/user_level_feedback.jsonl'
    row = read(RAW)['bars'][237]
    old_record = __import__('json').loads(journal.read_text(encoding='utf-8-sig').splitlines()[49])
    assert old_record['price'] == row['high'] == 108955.5
    assert old_record['bsu']['time'][:10] == row['open_time'][:10] == '2025-06-16'
    preferences['sources']['J50'] = dict(
        path=journal.relative_to(ROOT).as_posix(), sha256=sha(journal), line=50,
        source_kind='historical_author_feedback', review_mode='inflection',
        record=old_record, scope='Prior inflection rejection; later direct reply resolves the new comparison.')
    preferred = deepcopy(next(p for p in preferences['preferences'] if p['id'] == 'P107_MAY19')['preferred'])
    identity = dict(source_path=RAW.relative_to(ROOT).as_posix(), source_sha256=sha(RAW),
                    json_pointer='/bars/237', open_time_ms=row['open_time_ms'],
                    bar_open_UTC=row['open_time'], actual_close_time_ms=row['open_time_ms']+86400000,
                    OHLC={k: row[k] for k in ['open', 'high', 'low', 'close']},
                    wick='high', observed_wick_price=row['high'], price_identity_exact=True)
    preferences['preferences'].append(dict(
        id='P107_JUN16', status='explicit', preferred=preferred,
        disfavored=dict(reference_price=108955.5, manual_line_price=None,
            author_explicitly_assigned_this_BSU=True, role='candidate_origin',
            exchange='bybit', market='linear', symbol='BTCUSDT', interval='1d',
            observed_OHLC_identity=identity, other_author_observed_bars=[]),
        relation_scope='strong_own_movement_over_weak_matching_neighbor',
        author_source_ids=[source_id, 'J50'], primary_context_ids=['origin_quality', 'history'],
        interpretation=(
            'Author sees no strong reaction or strong beginning at June16, only two matching bars. '
            'August29 has strong movement away and remains the preferred neighboring origin. '
            'This direct reply resolves the comparison despite the late mirror evidence described '
            'in the preceding question; it supplies no universal numeric reaction threshold.'),
        strict_pairwise_training_eligible=True, exact_origin_learning_eligible=True,
        pairwise_label=1, supersession=['Pending June16 versus August29 comparison is now resolved.'],
        constraints=[
            'Do not replace the author observation with a universal maximum of two contacts.',
            'Do not classify every departure above3ATR as strong; this rejected example exceeds3ATR.',
            'Do not deny every late mirror confirmation or every local foundation.',
            'No permanent symbol/date/price blacklist or absolute inflection-first ranking.',
            'Comparison labels are evaluator inputs; they are not detector inputs.',
            'No changes to ATR, PN range1.8, LP preceding-bar rule, piercing0.03% or entry rules.'
        ]))
    statuses = Counter(p['status'] for p in preferences['preferences'])
    preferences['summary'] = dict(total_pairs=len(preferences['preferences']), status_counts=dict(statuses),
        strict_pairwise_eligible=sum(p['strict_pairwise_training_eligible'] for p in preferences['preferences']),
        exact_origin_learning_eligible=sum(p['exact_origin_learning_eligible'] for p in preferences['preferences']))
    preferences['parent_binding'] = dict(path=(BASE/'source_preferences_v12.json').relative_to(ROOT).as_posix(),
                                         sha256=sha(BASE/'source_preferences_v12.json'))
    preferences['version_note'] = 'v13: direct author comparison June16weak/Aug29strong; one new exact pair, no new numeric threshold.'
    preferences['created_date'] = '2026-10-16'
    preferences['verification'] = dict(exact_origin_learning_pairs=10, existing_labels_changed=False,
        new_pairs=1, pairwise_fit_performed=False, production_promoted=False)
    assert preferences['preferences'][:-1] == original['preferences']
    for source in preferences['sources'].values():
        assert sha(ROOT/source['path']) == source['sha256'], source['path']
    write('source_preferences_v13.json', preferences)
    write('preference_verification.json', dict(summary=preferences['summary'],
        old_pairs_unchanged=23, new_exact_pairs=1, source_bindings_verified=len(preferences['sources']),
        no_detector_input=True, question_resolved=True))
    source = (BASE/'evaluate_preferences.py').read_text(encoding='utf-8')
    source = source.replace('source_preferences_v12.json', 'source_preferences_v13.json')
    source = source.replace("('validated_baseline',BASE/'own_origin/snapshot.json'),",
                            "('accepted_research',BASE/'candidate_checks/baseline_snapshot.json'),")
    source = source.replace("('rejected_parent_removal',PREVIOUS/'shadow_removal/snapshot.json')",
                            "('previous_PN_variant',PREVIOUS/'mirror_result/snapshot.json')")
    (OUT/'evaluate_preferences.py').write_text(source, encoding='utf-8')
    print(preferences['summary'], flush=True)


if __name__ == '__main__':
    main()
