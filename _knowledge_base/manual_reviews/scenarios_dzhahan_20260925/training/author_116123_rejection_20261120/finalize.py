"""Save the corrected review and an explicit failing native regression."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    reports=[OUT/'source_review/report.json',OUT/'source_context/report.json',OUT/'review_verification.json']
    checks={}
    for path in reports:
        report=read(path)
        assert report['all_checks_passed'],path
        assert_bindings(report.get('source_hashes',{}))
        checks[path.relative_to(OUT).as_posix()]=len(report.get('checks',{}))
    evaluation=read(OUT/'native_author_evaluation_v40.json')
    assert not evaluation['passes_all_author_constraints']
    assert evaluation['legacy_evaluation']['passes_all_author_constraints']
    assert evaluation['selection_overrides_evaluation']['failed_selection_override_ids']==['A20261120_REMOVE116123_WEAKER_THAN114710']
    assert_bindings(evaluation['source_hashes'])
    runtime,protected=read(OUT/'runtime_before.json'),read(OUT/'protected_inputs.json')
    assert_bindings(runtime)
    assert_bindings(protected)
    assert not read(OUT/'questions.json')['pending']
    stage=OUT.name
    now=datetime.now(timezone.utc).isoformat()
    actions=[
        dict(id='correct_own_reaction_quality_116123_114710',status='native_regression_reproduced_general_fix_remaining',
            task='Исправить сравнительную оценку собственных реакций:116123 получает силу10.26470 '
                 'заOct13→17 иOct28→Nov4, а114710 с собственнойJuly25→27 реакцией иSep16/17 '
                 'удержанием получает8.06018. Вследствие этого spacing выбирает116123 и снимает114710. '
                 'Авторский итог обратный:116123 исключён,114710 сильнее него, но только локальный. '
                 'Проверить качество/роль и завершение каждого позднего эпизода по собственной линии '
                 'и первичной базе; не вводить обязательныйПН/сильный одиночныйбар, чужойLP-veto, '
                 'ценовой blacklist или новые веса ради одного примера. Отозванную причину2026 не использовать.',
            evidence=f'{stage}/source_review/report.json',
            acceptance=f'{stage}/native_author_evaluation_v40.json'),
        dict(id='honor_114710_local_entry_condition',status='local_role_recorded_entry_automation_not_defined',
            task='114710 разрешён как слабее основных соседей локальный уровень. Для сделки автор '
                 'требует только очень хорошуюТВХ. Сохранять условие; не превращать его в безусловный '
                 'вход, произвольный числовой quality threshold или обязательный основной уровень. '
                 'Уточнять машинный критерий только при переносе этого условия в торговые сценарии.',
            evidence=f'{stage}/local_status_reply.json'),
        dict(id='continue_remaining_level_quality_work',status='in_progress',
            task='Продолжить114061.7, прежнюю ошибку апрельской реакции83774.3, остальные авторские '
                 'уровни и отказы из всего корпуса. Сохранять независимое сравнение каждой линии, '
                 'собственныеLP/распил, закрытые часы доказательств и исключения для групп/зеркал. '
                 'Затем общий пересчёт, отображение, сценарии, обучение и доходность. '
                 'Вопрос по116123 и роли114710 закрыт; не спрашивать повторно.')]
    progress=dict(id=stage,updated_utc=now,status='corrected_author_labels_saved_native_strength_fix_remaining',
        report=f'{stage}/README.md',source_preferences=f'{stage}/source_preferences_v40.json',
        author_reviewed_selection=f'{stage}/reviewed_selection.json',
        native_evaluation=f'{stage}/native_author_evaluation_v40.json',checks=checks,
        rejected_working_price=116123.0,conditional_local_price=114710.0,
        wrong_year_explanation_withdrawn=True,previous_blanket114710_exclusion_superseded=True,
        existing25_pairs_preserved=True,new_numeric_threshold=False,
        native_working_count=21,reviewed_retained_working_count=20,conditional_local_reference_count=1,
        native_passes_current_v40=False,native_relative_strength_order_correct=False,
        generic_detector_changed=False,model_retrained=False,profitability_recalculated=False,
        runtime_changed=[],runtime_guard=f'{stage}/runtime_after.json',
        runtime_file_count=len(runtime),frozen_source_count=len(protected),
        pending_author_questions=[],all385_semantically_reviewed=False,overall_goal_complete=False)
    save(OUT/'completion_report.json',progress)
    save(OUT/'next_actions.json',actions)
    save(OUT/'runtime_after.json',runtime)
    note=(
        'BTC, 20 ноября 2026: исправленный ответ по116123 и локальная роль114710.\n'
        f'Продолжение {stage}/README.md, предпочтенияv40. '
        'Автор перепутал годы в первом ответе: причина«обычныйбар/неПН/сосед65770» '
        'ОТОЗВАНА и к Low22Jul2025 не применяется. Новый прямой ответ:116123 исключить '
        'из-за слабой реакции;114710 сильнее. Уточнение114710:можно оставить локальным, '
        'слабее основных соседей, только при очень хорошейТВХ. Старое blanket исключение114710 '
        'архивировано; optional local permitted=True/required=False по прежней схеме100688. '
        'Числовое определение хорошейТВХ не дано, автоматический вход не разрешён. '
        'Вопросы116123/роль114710 закрыты, не повторять. '
        'Отдельный авторский список содержит20 прежних retained линий без116123 и отдельную '
        'условную локальную114710. Это review-данные, НЕ результат исправленного детектора. '
        'Текущий native own_strength_selection_20261120 по-прежнему21линия и теперьFAILv40 '
        'только по новому116123. Также обратная сила:116123=10.26470 против114710=8.06018; '
        'бот засчитывает октябрьские эпизоды116123 и spacing снимает114710. Арифметика '
        'воспроизведена, ошибка качества реакций ещё не исправлена. Нельзя лечить её '
        'обязательнымПН/одиночной сильнойБСУ: автор допускает самостоятельные группы и зеркала. '
        'Нельзя возвращать чужие маски при сравнении силы. '
        f'Все{len(runtime)} runtime и{len(protected)} frozen источников сохранены; модели прежние. '
        'Далее собственные late reaction roles,114061.7,апрельская causal ошибка83774.3, '
        'остальные385 разборов, перенос, обучение и доходность.\n')
    (OUT/'README.md').write_text(
        '# Исправленный разбор116123 и локальный114710\n\n'
        'Автор исключил116123 по минимуму22июля2025: слабая реакция, рядом более сильный114710. '
        'Предыдущее объяснение было дано по2026году и отозвано. Его аргументы про65770, '
        'отсутствиеПН и обычный бар не перенесены на этот пример.\n\n'
        '114710 разрешён как локальный уровень, уступающий основным соседям. Условие автора: '
        '«только очено хорошая ТВХ». Это не разрешение автоматического входа и не новый '
        'числовой порог. Прежнее полное исключение архивировано; используется тот же тип '
        'optional local permission, что у100688.\n\n'
        'Источники: [исправленный ответ](author_instruction.json), '
        '[уточнение локальной роли](local_status_reply.json), '
        '[предпочтенияv40](source_preferences_v40.json). Все прежние25пар сохранены.\n\n'
        '**Применено в разборе:** [reviewed_selection.json](reviewed_selection.json) содержит '
        '20 прежних строк без116123 и отдельную условную локальную114710. Это явно авторский '
        'список, не выданный за автоматический результат.\n\n'
        '**Автоматическая ошибка остаётся:** native алгоритм выбирает116123(10.26470), '
        'усиливая его двумя октябрьскими эпизодами, и снимает114710(8.06018) по близости. '
        'Новая [проверкаv40](native_author_evaluation_v40.json) закономерноFAIL; прежние '
        'проверки продолжают проходить. [Аудит реакции](source_review/report.json) '
        'воспроизвёл арифметику и локализовал источник оценки.\n\n'
        'Новый универсальный фильтр из этого ответа не выдуман. Нужна проверка собственного '
        'качества поздних реакций, с сохранением допустимых лимитных/зеркальных групп и '
        'независимой силы. [Сверка базы и прежних решений](source_context/report.json).\n\n'
        'Новых вопросов по этому решению нет. [Следующие задачи](next_actions.json). '
        'Торговой модели, обучения, прибыли и полной смысловой сверки385разборов этот этап '
        'не завершает.\n',encoding='utf-8')
    agents=ROOT/'AGENTS.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==f'{PREV.name}/candidate'
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_corrected_level_rejection_progress=progress,
            previous_level_preference_source=state.get('current_level_preference_source'),
            current_level_preference_source=f'{stage}/source_preferences_v40.json',
            current_level_author_evaluation=f'{stage}/native_author_evaluation_v40.json',
            current_level_author_reviewed_selection=f'{stage}/reviewed_selection.json',
            current_level_author_reviewed_selection_is_model_output=False,
            current_level_conditional_local_prices=[114710.0],
            current_level_conditional_local_entry_rules_defined=False,
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_level_author_bar_review=f'{stage}/README.md',
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=[],current_level_pending_author_question=None,
            current_level_v40_constraints_pass=False,
            current_level_native_satisfies_all_current_constraints=False,
            current_level_native_constraints_scope='New corrected116123 exclusion and relative114710 quality fail; local114710 condition recorded. Prior exact constraints pass; Apr20 causal quality remains unresolved.',
            current_level_selection_hypothesis_status='independent_strength_implemented_new_author_quality_regression_pending',
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution'):
                task.update(status='in_progress_own_reaction_quality_comparison',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[])
        save(path,state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Saved:116123 rejected in review;114710 local-only;native regression explicit; no pending author questions.')


if __name__=='__main__':main()
