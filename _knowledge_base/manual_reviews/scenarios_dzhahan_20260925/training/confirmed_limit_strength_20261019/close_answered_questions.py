"""Fill answered question text without changing the frozen history review."""
from prepare_context import OUT, ROOT, T, PREVIOUS, read, write


def main():
    data = read(OUT / 'questions.json')
    quote = read(OUT / 'author_reply.json')['exact_user_answer']
    ids = {'BTC_84244_April5_origin_quality', 'BTC_Dec1_late_reaction_attribution'}
    inherited = {
        'BTC_83774_April6_vs_author85211_origin_quality': 'author_local_strength_20261019',
        'BTC_winter_90599_90589_working_level_and_origin': 'author_90025_review_20261019',
    }
    for row in data['resolved']:
        if row['id'] in inherited:
            source = T / inherited[row['id']] / 'author_reply.json'
            assert source.is_file()
            row['answer_source'] = source.relative_to(ROOT).as_posix()
            row['answer_source_relative_to'] = 'repository_root'
        if row['id'] not in ids:
            continue
        row['answer'] = quote
        row['answer_source'] = 'author_reply.json'
        row['answer_source_relative_to'] = 'current_review_directory'
        row['author_label_changed'] = True
        if row.get('chart', '').startswith('charts/'):
            row['chart'] = (PREVIOUS / row['chart']).relative_to(ROOT).as_posix()
            row['chart_path_relative_to'] = 'repository_root'
            assert (ROOT / row['chart']).is_file()
        row['working_supervision_scope'] = (
            'explicit_weak_working_line' if 'April5' in row['id']
            else 'contextual_LP_tail_single_move_insufficient_not_permanent_blacklist'
        )
    assert all(row['status'] == 'answered' and row['answer'] == quote
               for row in data['resolved'] if row['id'] in ids)
    assert [row['id'] for row in data['pending']] == ['BTC_86099_April13_origin_quality']
    write('questions.json', data)
    print({'new_answers_recorded': 2, 'previous_question_pending': 1, 'new_questions_sent': 0})


if __name__ == '__main__':
    main()
