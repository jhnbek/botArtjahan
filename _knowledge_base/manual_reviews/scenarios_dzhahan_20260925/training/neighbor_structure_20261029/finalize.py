"""Save the verified current-set improvement and the distinct unanswered question."""
from datetime import datetime, timezone
from common import OUT,T,ROOT,BASE,PREFERENCES,read,save,sha,rel,assert_bindings

QUESTION_ID='Q20261029_88560_VS90025_GROUP_PRIORITY'
QUESTION=(
    'По BTC 88\u202f560,1 и 90\u202f025 близость и ваше решение сохранить 90\u202f025 уже записаны. '
    'Осталось понять, почему сама группа 90\u202f025 сильнее: робот учитывает у 88\u202f560,1 '
    'верхний хвост 2 апреля 2025 и последующее падение; вы выделили бары 27–29 ноября 2025 '
    'и 12 января 2026 у 90\u202f025. Какой признак при сравнении этих баров для вас решающий? '
    '[Посмотреть сравнение реальными барами](C:/Projects/bot_treiding/botArtjahan/'
    '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/neighbor_structure_20261029/'
    'charts/BTC_88560_vs_90025_OHLC.png).')


def main():
    assert not (OUT/'completion_report.json').exists()
    reports=[OUT/'public_report.json',OUT/'source_review/report.json',
        OUT/'mechanism_review/report.json',OUT/'independent_review/verification.json',
        OUT/'independent_review/review.json']
    public=read(reports[0])
    assert public['all_regression_checks_passed'] and public['all_current_author_constraints_pass']
    assert public['removed']==[114710.0] and public['audit_changed']==[114710.0]
    assert public['after_working_count']==18 and not public['remaining_author_failures']
    assert read(OUT/'independent_review/review.json')['approved_for_research_candidate']
    for path in reports:
        report=read(path)
        if 'all_checks_passed' in report:
            assert report['all_checks_passed'],path
        assert_bindings(report.get('source_hashes',{}))
    protected=read(OUT/'protected_inputs.json')
    runtime=read(OUT/'runtime_before.json')
    assert_bindings(protected)
    assert_bindings(runtime)
    evaluation=read(OUT/'result/author_evaluation.json')
    save(OUT/'legacy_author_evaluation.json',evaluation['legacy_evaluation'])
    save(OUT/'questions.json',dict(
        questions=[dict(id=QUESTION_ID,status='asked_pending_author_reply',
            question=QUESTION,asked_via='request_user_input_async_in_current_conversation',
            prices=[88560.1,90025.0],
            already_confirmed=['exclude88560.1_for_proximity_to90025_only','retain90025',
                               'author90025_group_Nov27_29_and_Jan12'],
            clarification_scope='relative_quality_of_bar_groups_not_reconfirmation_of_rejection',
            independent_work_can_continue=True)],pending=[QUESTION_ID],
        resolved114710_by_verified_research_algorithm=True,
        chart=OUT.name+'/charts/BTC_88560_vs_90025_OHLC.png'))
    save(OUT/'selection_coverage.json',dict(
        native_selected_count=18,prior_role_group_or_permission_coverage=18,
        remaining_v36_selection_failures=[],
        automatic114710_removal=True,hand_filtered_output_used=False,
        geometric_coverage_does_not_mean_every_exact_price_mandatorily_author_approved=True,
        unexplained_relative_priority=[dict(rejected=88560.1,preferred=90025.0)],
        source_hashes={rel(p):sha(p) for p in [OUT/'result/working_selection.json',
            PREFERENCES,BASE/'selection_coverage.json']}))
    now=datetime.now(timezone.utc).isoformat()
    message=(
        'Продолжение neighbor_structure_20261029. Проверенный исследовательский candidate автоматически '
        'исключает 114 710 относительно ОБОИХ 111 968 и 117 896,7. Подтверждена связь границ: '
        'самостоятельный 111 968 до ПН 10 июля, предшествующий обычный контакт 9 июля, проход тела ПН '
        'через 111 968 и позднее зеркальное подтверждение. Все бары единственной сильной реакции '
        '114 710 от 25–27 июля относятся к собственному распилу 117 896,7. Поздние касания сентября '
        'остаются реальными локальными подтверждениями внутри границ. Ограниченная конъюнкция '
        'применяется только к текущему рабочему подмножеству; нового канала и исторической передачи '
        'реакции нет. Самостоятельные ПН/изломы/независимые основания и собственные каналы защищены; '
        'новая самостоятельная реакция вне распила прекращает условие. Это инженерная гипотеза, '
        'не универсальное правило запрета внутренних уровней. Полный прогон 701 D1: все 687 профилей, '
        'баллы и ПН-контекст прежние; 19→18 рабочих линий, изменён только отказ 114 710. Все v36 '
        'и 9 проверок ролей проходят. Последующий KB-фильтр по-прежнему возвращает прежние две линии. '
        'Активный код/result — neighbor_structure_20261029; разметка остаётся '
        'author_neighbor_chop_20261029/source_preferences_v36.json. Отказ 63 770 сохранён. '
        'Открыт один НОВЫЙ вопрос: решающий признак приоритета группы 90 025 (27–29 ноября 2025 '
        'и 12 января 2026) над 88 560,1 (максимум 2 апреля 2025). Сам отказ 88 560,1 и сравнение '
        'только с 90 025 уже подтверждены; не спрашивать их заново. Вопрос и реальный график сохранены '
        'в questions.json/charts этого этапа. Причина текущего отсутствия 88 560,1 ещё не воспроизводит '
        'авторское соседство; этот вопрос остаётся задачей даже при проходе v36. После ответа продолжить '
        'сравнительный отбор и остальные группы. Порог <1 авторского D1 ATR сохраняется; момент ATR, '
        'веса и проценты не подгонять, 3,5% не возвращать. Торговая модель/runtime прежние; '
        'переобучение и доходность на этом этапе не пересчитаны, общая задача не завершена.')
    marker='BTC, 29 октября 2026: автоматический отказ 114 710 относительно обеих соседних границ.'
    for filename in ['AGENTS.md','TRAINING_HANDOFF.md']:
        path=ROOT/filename
        body=path.read_text(encoding='utf-8-sig')
        assert marker not in body
        if filename=='AGENTS.md':
            title,rest=body.split('\n',1)
            body=title+'\n\n'+marker+'\n'+message+'\n\n'+rest.lstrip('\n')
        else:
            body=marker+'\n'+message+'\n\n'+body
        path.write_text(body,encoding='utf-8')
    progress=dict(id=OUT.name,updated_utc=now,
        status='verified_bounded_neighbor_fix_active_v36_pass_priority90025_pending',
        candidate=OUT.name+'/candidate',report=OUT.name+'/README.md',result=OUT.name+'/result',
        preferences=BASE.name+'/source_preferences_v36.json',working_count=18,
        previous_working_count=19,automatically_removed=[114710.0],
        current_v36_constraints_pass=True,source_typed_roles_pass=True,
        all_author_levels_complete=False,universal_neighbor_rule_validated=False,
        pending_questions=[QUESTION_ID],research_candidate_activated=True,
        production_promoted=False,model_retrained=False,profitability_recalculated=False,
        overall_goal_complete=False)
    for filename in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/filename
        state=read(path)
        assert state['current_level_research_candidate']==BASE.name+'/candidate'
        state.update(updated_utc=now,current_next_action=message,
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=OUT.name+'/result/snapshot.json',
            current_level_working_selection=OUT.name+'/result/working_selection.json',
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_native_satisfies_all_current_constraints=True,
            current_level_all_working_author_approved=False,
            current_author_reviewed_level_view=OUT.name+'/result/working_selection.json',
            current_author_reviewed_level_view_source='native_algorithm_output_not_manual_subset',
            current_level_selected_author_coverage=OUT.name+'/selection_coverage.json',
            current_level_source_typed_role_evaluation=OUT.name+'/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_role_evaluator_arguments={
                '--snapshot':OUT.name+'/result/snapshot.json',
                '--preselection':OUT.name+'/result/preselection.json',
                '--working-evaluation':OUT.name+'/result/author_evaluation.json',
                '--output-dir':OUT.name+'/role_evaluation'},
            current_level_role_geometric_checks_pass=True,current_level_role_report_remaining_false_check=None,
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=QUESTION_ID,
            current_level_pending_author_questions=[QUESTION_ID],
            current_pending_author_level_review=dict(status='group_priority_question_pending',
                questions=OUT.name+'/questions.json',pending_ids=[QUESTION_ID],independent_work_can_continue=True),
            current_level_neighbor_structure_review=OUT.name+'/independent_review/review.json',
            current_level_neighbor_structure_diagnostic=OUT.name+'/mechanism_review/report.json',
            current_level_neighbor114710_resolved=True,
            current_level_neighbor88560_priority_reason_resolved=False,
            current_level_selection_hypothesis_status=progress['status'],
            latest_neighbor_structure_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),overall_goal_complete=False)
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message,latest_report=progress['report'],
                    latest_research_progress=progress,pending_author_questions=[QUESTION_ID])
        save(path,state)
    path=ROOT/'.gitignore'
    content=path.read_text(encoding='utf-8')
    rule='!/'+rel(OUT)+'/**/*.py'
    if rule not in content:
        path.write_text(content.rstrip()+'\n'+rule+'\n',encoding='utf-8')
    assert_bindings(protected)
    assert_bindings(runtime)
    save(OUT/'completion_report.json',dict(
        all_regression_checks_passed=True,current_v36_constraints_pass=True,progress=progress,
        protected_input_file_count=len(protected),runtime_unchanged_file_count=len(runtime),
        verified_report_hashes={rel(p):sha(p) for p in reports},
        current_state_hashes={rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',
            T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Verified research candidate saved: 18 working levels, v36/roles pass; one group-priority question pending.')


if __name__=='__main__':
    main()
