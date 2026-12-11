"""Save an optional accepted level separately from mandatory inclusion labels."""
from copy import deepcopy
from datetime import datetime, timezone
from prepare_review import OUT, ROOT, RAW, BASE, PREVIOUS, read, write, sha


def main():
    reply_path = OUT / 'author_reply_104203.json'
    reply = read(reply_path)
    questions = read(OUT / 'questions.json')
    qid = reply['question_id']
    matches = [q for q in questions['pending'] + questions['resolved'] if q['id'] == qid]
    assert len(matches) == 1
    question = deepcopy(matches[0])
    assert question['price'] == reply['price'] and question['origin_date_UTC'] == reply['origin_date_UTC']
    question.update(status='answered_optional_working_level_with_spacing_caveat',
        answer=reply['answer'], answer_source=reply_path.relative_to(ROOT).as_posix(),
        answer_source_relative_to='repository_root', author_label_changed=True,
        interpretation=reply['interpretation'])
    questions['pending'] = [q for q in questions['pending'] if q['id'] != qid]
    questions['resolved'] = [q for q in questions['resolved'] if q['id'] != qid] + [question]
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(), new_questions_answered=1)
    write('questions.json', questions)

    raw = read(RAW)
    bars = [(i,b) for i,b in enumerate(raw['bars'])
            if datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat() == reply['origin_date_UTC']]
    assert len(bars) == 1
    index, bar = bars[0]
    assert bar['high'] == reply['price']
    parent_path = PREVIOUS / 'source_preferences_v16.json'
    parent = read(parent_path)
    preferences = deepcopy(parent)
    review = dict(id='A20261019_MAY15_OPTIONAL_WORKING_SPACING',
        symbol=reply['symbol'], interval=reply['interval'], price=reply['price'],
        bsu_date=reply['origin_date_UTC'], wick=reply['wick'],
        author_source=dict(path=reply_path.relative_to(ROOT).as_posix(),sha256=sha(reply_path)),
        observed_origin_identity=dict(source_path=RAW.relative_to(ROOT).as_posix(), source_sha256=sha(RAW),
            json_pointer='/bars/' + str(index), OHLC={k:bar[k] for k in ['open','high','low','close']},
            open_time_ms=bar['open_time_ms'], price_identity_exact=True),
        **reply['interpretation'])
    preferences['author_optional_working_level_reviews'] = [review]
    preferences['v17_extension'] = dict(
        parent_binding=dict(path=parent_path.relative_to(ROOT).as_posix(),sha256=sha(parent_path)),
        inherited_fields_preserved=True, new_optional_acceptance_reviews=1,
        new_required_selection_labels=0, new_pairwise_labels=0,
        legacy_evaluator_limit='Optional permission is not required inclusion and does not alter legacy pair/unary scores.',
        historical_metadata_scope='All inherited metadata and verification describe their original snapshots.',
        new_numeric_spacing_threshold=False, candidate_modified=False,
        model_retrained=False, production_promoted=False)
    assert all(preferences[k] == v for k,v in parent.items())
    write('source_preferences_v17.json', preferences)

    selection = read(BASE / 'result/working_selection.json')['selection']
    present = [r for r in selection if r['price'] == reply['price'] and
               str(r.get('bsu_time','')).startswith(reply['origin_date_UTC'])]
    assert len(present) == 1
    checks = dict(exact_bar_identity=True, all_v16_fields_preserved=True,
        optional_not_required=review['working_selection_permitted'] and not review['working_selection_required'],
        no_universal_percent_rule=review['universal_minimum_spacing_percent'] is None,
        not_negative=review['author_rejected'] is False,
        baseline_keeps_permitted_exact_level=True,
        question_resolved_once=sum(q['id'] == qid for q in questions['resolved']) == 1,
        unrelated_pending_preserved={q['id'] for q in questions['pending']} == {
            'BTC_86099_April13_origin_quality','BTC_100688_May12_long_LP_tail_working_quality'})
    assert all(checks.values())
    write('author_reply_verification.json', dict(checks=checks, all_checks_passed=True,
        interpretation=reply['interpretation'], inherited_preferences_unchanged=True,
        current_selection_observation='104203.9/High15May remains in baseline25; permitted by reply.',
        previous_reviews_scope='source_review/mechanism_review/independent_review were frozen before this reply; unknown is superseded for this one origin only.',
        binary_quality_score_recomputed=False, candidate_changed=False, runtime_changed=False,
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in [reply_path,parent_path,RAW,
            OUT/'source_preferences_v17.json',OUT/'questions.json',BASE/'result/working_selection.json']}))
    print({'checks':len(checks),'resolved':qid,'pending':len(questions['pending']),'v17_saved':True})


if __name__ == '__main__':
    main()
