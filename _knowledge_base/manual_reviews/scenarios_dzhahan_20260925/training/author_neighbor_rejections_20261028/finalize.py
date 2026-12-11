"""Persist confirmed exclusions, unresolved neighbour context and honest native status."""
from datetime import datetime, timezone
from prepare import OUT, T, ROOT, BASE, PREVIOUS, read, save, sha, rel


def main():
    assert not (OUT/'checkpoint_report.json').exists()
    reports = [OUT/'source_review/report.json', OUT/'spacing_review/review.json',
               OUT/'evaluation_summary.json', OUT/'next_63770/source.json']
    for path in reports:
        report = read(path)
        if 'all_checks_passed' in report:
            assert report['all_checks_passed'], path
        for source, digest in report.get('source_hashes', {}).items():
            assert sha(ROOT/source) == digest, source
    for name in ['protected_inputs.json', 'runtime_before.json']:
        assert all(sha(ROOT/p) == h for p, h in read(OUT/name).items()), name
    evaluation = read(OUT/'native_author_evaluation_v35.json')
    assert not evaluation['passes_all_author_constraints']
    assert evaluation['legacy_evaluation']['failed_scoped_selection_ids'] == [
        'A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION']
    save(OUT/'legacy_author_evaluation_v35.json', evaluation['legacy_evaluation'])
    questions = read(OUT/'questions.json')
    questions['resolved_followups'] = [dict(
        id='BTC_114710_NEIGHBOR_IDENTITY', status='answered_both_neighbors',
        lower_neighbor=111968.0, upper_neighbor=117896.7,
        source='author_114710_both_neighbors.json')]
    questions['pending'] = [dict(
        id='BTC_88560_NEIGHBOR_IDENTITY', status='asked_awaiting_author_answer',
        question='По 88 560,1 от 2 апреля 2025 тоже сравниваем с обеими соседними линиями — '
                 '85 211,1 и 90 025, — или здесь решающий только один из этих уровней?',
        working_exclusion_already_confirmed=True, answer=None), dict(
        id='BTC_63770_AUG02_FEB23_GROUP_WORKING_QUALITY', status='asked_awaiting_author_answer',
        question='Следующая группа BTC — около 63 770. Робот учитывает минимумы 23 и 25 февраля 2026, '
                 'касания в июле и максимум 2 августа. Считаете эту группу рабочим уровнем, '
                 'допустимым локальным или её исключаем? Что здесь решающее?',
        chart='next_63770/BTC_63770_group_OHLC.png',
        preparation_record='next_63770/queue.json',
        preparation_NOT_ASKED_superseded_by_this_record=True, answer=None)]
    questions['queued_not_asked'] = []
    save(OUT/'questions.json', questions)
    relation = read(OUT/'author_114710_both_neighbors.json')
    assert relation['resolved_interpretation']['compare_both_neighboring_levels']
    now = datetime.now(timezone.utc).isoformat()
    message = (
        'Продолжение author_neighbor_rejections_20261028. Автор прямо исключил 114710/Low25 июля2025 '
        'и 88560,1/High2 апреля2025 из рабочего набора из-за близости других уровней. Оба прежних '
        'вопроса закрыты; это не отрицание геометрического существования или типов касаний. '
        'Для114710 автор затем подтвердил сравнение с ОБОИМИ соседями111968 снизу и117896,7 сверху '
        '(author_114710_both_neighbors.json). По88560,1 сосед ещё уточняется. '
        'Текущие требования source_preferences_v35.json. Повторная проверка сохранённого '
        'foundation_quality_20261027/result: native20, одна подтверждённая ошибка выбора114710; '
        'прежние остальные проверки v35 проходят. Не утверждать, что текущий алгоритм полностью '
        'соответствует новым ответам. Отдельный author_reviewed_working_view.json содержит19 '
        'линий после авторского исключения; это производная разметки для просмотра, НЕ выход '
        'исправленного алгоритма и НЕ runtime. 88560 уже отсутствует, но текущая причина '
        'same_area_qualified_origin отличается от нового объяснения близостью. '
        'Фильтр использует1370,58 авторскогоD1ATR; диагностическая замена момента расчёта на3179,1 '
        'сокращает набор до14 и затрагивает100688/71805 и другие группы; отдельная проверка '
        'подтверждённых ролей обнаружила потерю выбранной группы71805. Этот вариант не включён; '
        'проход одних бинарных проверок не оправдывает побочные удаления. Правило<1ATR '
        'сохраняется как условие удаления более слабого соседа, но расстояние>1ATR не гарантирует '
        'качество или допуск линии. Новый порог/датаATR/запрет всех средних линий не выводятся '
        'из слов «примерно одинаковое расстояние». Отправлены уточнение соседа88560 и следующий '
        'разбор группы63770 с OHLC-графиком. После ответов уточнить общую оценку качества '
        'и соседства, проверить роли71805/97963 вместе с бинарными требованиями, затем остальные '
        'группы. Старые отчёты сохранены. Торговая модель/runtime не менялись, переобучение '
        'и доходность на этом этапе не пересчитывались, общая задача открыта.')
    marker = 'BTC, 28 октября 2026: автор исключил 114 710 и 88 560,1 из-за соседства.'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        path = ROOT/name
        text = path.read_text(encoding='utf-8-sig')
        assert marker not in text
        if name == 'AGENTS.md':
            title, body = text.split('\n', 1)
            text = title+'\n\n'+marker+'\n'+message+'\n\n'+body.lstrip('\n')
        else:
            text = marker+'\n'+message+'\n\n'+text
        path.write_text(text, encoding='utf-8')
    progress = dict(
        id=OUT.name, updated_utc=now, status='author_exclusions_saved_native_mismatch_diagnosed',
        report=OUT.name+'/README.md', preferences=OUT.name+'/source_preferences_v35.json',
        native_evaluation=OUT.name+'/native_author_evaluation_v35.json',
        reviewed_view=OUT.name+'/author_reviewed_working_view.json',
        questions=OUT.name+'/questions.json', native_working_count=20, reviewed_subset_count=19,
        native_confirmed_mismatches=[114710.0], active_algorithm_changed=False,
        new_neighbour_context_114710=[111968.0, 117896.7], pending_questions=2,
        model_retrained=False, production_promoted=False, overall_goal_complete=False)
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        state = read(T/name)
        assert state['current_level_research_candidate'] == 'foundation_quality_20261027/candidate'
        state.update(
            updated_utc=now, current_next_action=message,
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=progress['native_evaluation'],
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation_v35.json',
            current_level_native_satisfies_all_current_constraints=False,
            current_author_reviewed_level_view=progress['reviewed_view'],
            current_level_neighbor_relation_supervision=OUT.name+'/author_114710_both_neighbors.json',
            current_level_neighbor_spacing_diagnostic=OUT.name+'/spacing_review/review.json',
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=questions['pending'][0]['id'],
            current_level_pending_author_questions=[q['id'] for q in questions['pending']],
            current_pending_author_level_review=dict(
                status='awaiting_neighbor_identity_and_next_group_review', questions=progress['questions'],
                pending_ids=[q['id'] for q in questions['pending']], independent_work_can_continue=True),
            latest_author_neighbor_rejection_progress=progress,
            current_level_selection_hypothesis_status='native_one_confirmed_neighbor_exclusion_mismatch',
            current_level_all_working_author_approved=False,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'), overall_goal_complete=False)
        state['current_next_actions'] = [progress]+state.get('current_next_actions', [])
        for task in state.get('tasks', []):
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                                 'audit_independent_or_combined_level_foundations',
                                 'causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message, latest_report=progress['report'],
                            latest_research_progress=progress)
        save(T/name, state)
    path = ROOT/'.gitignore'
    text = path.read_text(encoding='utf-8')
    rule = '!/'+rel(OUT)+'/**/*.py'
    if rule not in text:
        path.write_text(text.rstrip()+'\n'+rule+'\n', encoding='utf-8')
    for name in ['protected_inputs.json', 'runtime_before.json']:
        assert all(sha(ROOT/p) == h for p, h in read(OUT/name).items()), name
    save(OUT/'checkpoint_report.json', dict(
        all_integrity_checks_passed=True, native_all_author_constraints_pass=False,
        progress=progress, runtime_unchanged_files=len(read(OUT/'runtime_before.json')),
        protected_input_files=len(read(OUT/'protected_inputs.json')),
        diagnostic_spacing_clock_not_activated=True,
        verified_report_hashes={rel(p):sha(p) for p in reports},
        current_state_hashes={rel(p):sha(p) for p in [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md',
                                                   T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']}))
    save(OUT/'manifest.json', {rel(p):sha(p) for p in sorted(OUT.rglob('*'))
                             if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Confirmed exclusions/current native mismatch and next author questions saved; runtime unchanged.')


if __name__ == '__main__':
    main()
