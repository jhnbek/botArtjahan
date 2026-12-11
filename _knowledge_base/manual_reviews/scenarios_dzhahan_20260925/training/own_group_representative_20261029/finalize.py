"""Activate only the verified research selector and save the continuation."""
from datetime import datetime, timezone
from common import OUT, T, ROOT, BASE, PREVIOUS, PREFERENCES, read, save, sha, rel, assert_bindings


def main():
    assert not (OUT / 'completion_report.json').exists()
    reports = [OUT/'verification.json', OUT/'source_review/report.json', OUT/'independent_review/report.json']
    for path in reports:
        report = read(path)
        assert report['all_checks_passed'], path
        assert_bindings(report['source_hashes'])
    assert_bindings(read(OUT/'protected_inputs.json'))
    assert_bindings(read(OUT/'runtime_before.json'))
    evaluation = read(OUT/'result/author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    assert all(read(OUT/'role_evaluation/report.json')['checks'].values())
    save(OUT/'legacy_author_evaluation.json', evaluation['legacy_evaluation'])
    view = read(PREVIOUS/'author_reviewed_working_targets.json')
    for row in view['targets']:
        if row['price'] == 88560.1:
            row.update(native_selected=True, native_selection_evidence=OUT.name+'/result/working_selection.json')
    view.update(native_selection_crosscheck=OUT.name+'/verification.json', native_target_count=19,
        extra_native_prices_without_new_author_approval=[90025.0],
        source_hashes={rel(p):sha(p) for p in [PREFERENCES, PREVIOUS/'author_reviewed_working_targets.json',
            OUT/'result/working_selection.json', OUT/'verification.json']})
    save(OUT/'author_reviewed_working_targets.json', view)
    save(OUT/'questions.json', dict(pending=[], new_questions_asked=0,
        existing_robot_price_identified=True, repeat_price_or_choice_question_needed=False))
    save(OUT/'selection_coverage.json', dict(current_v38_constraints_pass=True,
        author_review_context_prices_covered=18, native_working_count=19,
        additional_native_price_without_new_author_approval=[90025.0],
        all_native_lines_author_approved=False, downstream_KB_count=3,
        accepted_robot88560_kept_in_working_and_downstream=True, withdrawn89828_not_selected=True))
    now = datetime.now(timezone.utc).isoformat()
    message = ('Продолжение own_group_representative_20261029. Робот изначально обнаруживал '
        '88 560,1 по High 2 апреля 2025; округление автора до 88 560 не являлось ошибкой. '
        'Поздний фильтр рабочего отбора терял эту линию: её вытесняла 88 539,9 от 20 декабря, '
        'которая затем сама исключалась как зеркало без самостоятельного сильного основания. '
        'Исправлена ограниченная коллизия представителей: уже допустимая группа обычных остановок '
        'с собственной опорой может вытеснить представителя, не проходящего прежнюю проверку '
        'самостоятельности зеркала. Все последующие фильтры сохранены. Это инженерное условие, '
        'не новое универсальное правило автора, не запрет зеркал/ЛП и не требование группы для '
        'любого уровня. Группа должна быть известна на закрытых барах; нынешний выбор не датировать '
        'апрелем. Полный прогон 701 D1: 687 исходных профилей, баллы, реакции и ПН-контекст '
        'не изменились; 18→19 рабочих линий, добавлена только 88 560,1, ни одна прежняя не удалена. '
        'Все v38 и 9 проверок ролей проходят. Слабые 83 755,3/88 539,9/76 200,9 и ранее исключённые '
        '114 710/63 770 не возвращены. Последующий KB-фильтр также сохраняет 88 560,1: теперь '
        'три близкие линии вместо двух; прежнее правило ближайшей границы переводит 90 025 '
        'из main/pass в local/reject, ближайшей верхней границей становится 88 560,1. '
        'Активный исследовательский candidate/result — этот этап; '
        'источник авторских решений остаётся author_88560_choice_20261029/source_preferences_v38.json. '
        '89 828 снят, его восстановление отменено. Все 18 цен текущего авторского контекста '
        'присутствуют; дополнительный native 90 025 не объявлять новым одобрением автора или '
        'обязательным авторским уровнем. Нового запрета 90 025 тоже нет. Вопросов автору сейчас '
        'нет. Следующее: продолжить сверку оставшегося рабочего набора и общей логики соседей '
        'по сохранённым объяснениям/базе, затем связь уровней со сценариями и итоговые проверки '
        'моделей. Торговый runtime и модель не менялись, доходность не пересчитана; общая работа открыта.')
    marker = 'BTC, 29 октября 2026: найденный роботом 88 560,1 сохранён исправленным отбором.'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        path = ROOT/name
        body = path.read_text(encoding='utf-8-sig')
        assert marker not in body
        notice = marker+'\n'+message+'\n\n'
        if name == 'AGENTS.md':
            title, rest = body.split('\n', 1)
            body = title+'\n\n'+notice+rest.lstrip('\n')
        else:
            body = notice+body
        path.write_text(body, encoding='utf-8')
    progress = dict(id=OUT.name, updated_utc=now, status='verified_bounded_representative_fix_active_v38_pass',
        report=OUT.name+'/README.md', candidate=OUT.name+'/candidate', result=OUT.name+'/result',
        preferences=PREVIOUS.name+'/source_preferences_v38.json',
        working_count=19, previous_working_count=18, automatically_added=[88560.1],
        all_current_author_constraints_pass=True, all_source_typed_roles_pass=True,
        all_native_levels_author_approved=False, pending_questions=[], research_candidate_activated=True,
        production_promoted=False, model_retrained=False, profitability_recalculated=False, overall_goal_complete=False)
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T/name
        state = read(path)
        assert state['current_level_research_candidate'] == BASE.name+'/candidate'
        state.update(updated_utc=now, current_next_action=message,
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=OUT.name+'/result/snapshot.json',
            current_level_working_selection=OUT.name+'/result/working_selection.json',
            current_level_combined_author_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_preference_source=progress['preferences'],
            current_level_native_satisfies_all_current_constraints=True,
            current_level_all_working_author_approved=False,
            current_author_reviewed_level_view=OUT.name+'/author_reviewed_working_targets.json',
            current_author_reviewed_level_view_source='author_context_crosschecked_against_fresh_native_selection',
            current_level_selected_author_coverage=OUT.name+'/selection_coverage.json',
            current_level_source_typed_role_evaluation=OUT.name+'/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_role_evaluator_arguments={'--snapshot':OUT.name+'/result/snapshot.json',
                '--preselection':OUT.name+'/result/preselection.json',
                '--working-evaluation':OUT.name+'/result/author_evaluation.json', '--output-dir':OUT.name+'/role_evaluation'},
            current_level_role_geometric_checks_pass=True, current_level_role_report_remaining_false_check=None,
            current_level_author_bar_review=progress['report'], current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None, current_level_pending_author_questions=[],
            current_pending_author_level_review=dict(status='no_pending_questions', questions=OUT.name+'/questions.json',
                pending_ids=[], independent_work_can_continue=True),
            current_level_neighbor88560_automatic_priority_resolved=True,
            current_level_selection_hypothesis_status=progress['status'], latest_own_group_representative_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'), overall_goal_complete=False)
        for old in state.get('current_next_actions', []):
            if old.get('id') == PREVIOUS.name:
                old.update(native_selection_followup_completed_by=OUT.name,
                    status='author_choice_saved_native_selection_now_resolved')
        state['current_next_actions'] = [progress]+state.get('current_next_actions', [])
        if 'latest_author88560_choice' in state:
            state['latest_author88560_choice'].update(native_matches_new_choice=True,
                native_followup_completed_by=OUT.name)
        for task in state.get('tasks', []):
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations', 'causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message, latest_report=progress['report'],
                    latest_research_progress=progress, pending_author_questions=[])
        save(path, state)
    path = ROOT/'.gitignore'
    body = path.read_text(encoding='utf-8')
    rule = '!/'+rel(OUT)+'/**/*.py'
    if rule not in body:
        path.write_text(body.rstrip()+'\n'+rule+'\n', encoding='utf-8')
    assert_bindings(read(OUT/'protected_inputs.json'))
    assert_bindings(read(OUT/'runtime_before.json'))
    save(OUT/'completion_report.json', dict(all_required_checks_passed=True, progress=progress,
        runtime_unchanged_file_count=len(read(OUT/'runtime_before.json')),
        protected_input_file_count=len(read(OUT/'protected_inputs.json')),
        verified_report_hashes={rel(p):sha(p) for p in reports},
        current_state_hashes={rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',
            T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    save(OUT/'manifest.json', {rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Verified research selector activated;88560 retained;allv38/roles pass;runtime unchanged.')


if __name__ == '__main__':
    main()
