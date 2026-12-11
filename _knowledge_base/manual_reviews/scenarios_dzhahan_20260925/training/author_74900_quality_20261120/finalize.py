"""Checkpoint the verified own-strength rule separately from failed working selection."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists(), 'Stage already finalized'
    reports = {
        'author_source': OUT/'source_review/report.json',
        'September_geometry': OUT/'source_review/september_screen.json',
        'comparison_labels': OUT/'comparison_verification.json',
        'mechanism_controls': OUT/'mechanism_review/independent_strength_controls.json',
        'mechanism_summary': OUT/'mechanism_review/report.json',
        'independent_review': OUT/'source_review/implementation_review.json',
        'integration': OUT/'integration_verification.json',
        'native_selection_reproduction': OUT/'native_selector_replay/verification.json',
        'candidate_selection_replay': OUT/'result/verification.json',
    }
    checks = {}
    for name,path in reports.items():
        report = read(path)
        assert report['all_checks_passed'], name
        assert_bindings(report.get('source_hashes',{}))
        checks[name] = len(report['checks'])
    evaluation = read(OUT/'candidate_author_evaluation_v39.json')
    assert not evaluation['passes_all_author_constraints']
    failed = evaluation['legacy_evaluation']['failed_pair_ids']
    assert set(failed)=={'P117_AUG23','P117_AUG22','P117_JUL28'}
    assert read(OUT/'native_author_evaluation_v39.json')['passes_all_author_constraints']
    runtime, protected = read(OUT/'runtime_before.json'), read(OUT/'protected_inputs.json')
    assert_bindings(runtime)
    assert_bindings(protected)
    trial = read(OUT/'result/verification.json')
    integration = read(OUT/'integration_verification.json')
    stage = OUT.name
    now = datetime.now(timezone.utc).isoformat()
    actions = [
        dict(id='finish_independent_strength_selection_integration', status='in_progress',
             task='Сохранить независимую оценку каждого уровня: чужой распил/ЛП не подавляет его касания. '
                  'Исправить отдельное сравнение представителей одной области: 111968 имеет собственную '
                  'силу17.2803, но profile_priority выбирает111950 с15.4528. Проверить правила точной '
                  'цены/качества подтверждений по сохранённым источникам; не возвращать чужие маски и не '
                  'добавлять исключение цены ради теста.', evidence=f'{stage}/result/snapshot.json'),
        dict(id='compare_PN_boundary_with_nearby_local_levels', status='remaining',
             task='Разобрать качество собственных оснований117896.7/118900 и новых116123/114061.7. '
                  'July10 PN и его авторское преимущество уже объяснены; не задавать тот же вопрос заново. '
                  'У117896.7 собственная сила5.24683 сохранена, но118900 получает5.62717 и вытесняет его '
                  'в spacing. Снятие чужого штрафа не доказывает качество локальной линии. Нужна проверка '
                  'собственного характера удержаний и реакции с базой; сохранить принцип независимой силы.',
             evidence=f'{stage}/candidate_author_evaluation_v39.json'),
        dict(id='full_pipeline_after_selection_consistency', status='remaining_after_selection_fix',
             task='После исправления сравнительного выбора повторить весь snapshot/catalog/nearby pipeline '
                  'и source-bound регрессию. Текущий полный selector проверен на687 профилях с воспроизведённым '
                  'native admission и архивным PN; новый полный PN graph и catalog pipeline не запускались. '
                  'Не подключать trial21 как утверждённый рабочий набор.'),
        dict(id='continue_full_author_level_and_scenario_review', status='in_progress',
             task='Продолжить смысловую сверку всего корпуса авторских уровней, удалений робота и385 записей '
                  'с первичной базой. Затем перенос на другие истории/монеты, сценарии, обучение и доходность. '
                  'Задавать только новые конкретные вопросы после проверки сохранённых ответов.')]
    decision = dict(status='own_strength_core_verified_selection_integration_not_accepted',
        author_rule_accepted=True, generic_comparison_implemented=True,
        all_687_own_strengths_recomputed=True, September15_suppression_fixed_in_comparison=True,
        code=f'{stage}/candidate/engine/independent_strength.py',
        working_selection_trial_accepted=False, failed_author_pair_ids=failed,
        active_candidate=f'{BASE.name}/candidate', active_snapshot=f'{BASE.name}/result/snapshot.json',
        active_working_count=19, trial_working_count=21,
        reason='Own-level strength passes role/clock/manual invariants; downstream grouping/spacing fails three existing author pair constraints.',
        no_rule_rollback_to_hide_selection_regressions=True, pending_questions=[], next_actions=actions)
    save(OUT/'final_decision.json',decision)
    save(OUT/'next_actions.json',actions)
    progress = dict(id=stage, updated_utc=now, status=decision['status'],
        report=f'{stage}/README.md', decision=f'{stage}/final_decision.json',
        checks=checks, source_preferences=f'{stage}/source_preferences_v39.json',
        author_source=f'{stage}/author_independent_strength.json',
        generic_comparison_implemented=True, independent_strength_core_verified=True,
        September15_confirmation_retained=True, own_LP_chop_preserved=True,
        original_score_coefficients_preserved=True, own_comparison_ranking_scores={
            '74900':integration['preferred_score'],'76053.9':integration['other_score']},
        raw_count=687, full_selector_replay=True, fresh_PN_graph_recomputed=False,
        full_snapshot_catalog_recomputed=False, active_working_count=19, trial_working_count=21,
        changed_comparison_rows=integration['changed_count'], trial_added=trial['added'],
        trial_removed=trial['removed'], failed_author_pair_ids=failed,
        comparison_rule_is_not_rejected_with_selection_trial=True,
        active_candidate=f'{BASE.name}/candidate', research_candidate_promoted=False,
        runtime_changed=[], runtime_guard=f'{stage}/runtime_after.json',
        pending_questions=[], all385_semantically_reviewed=False, model_retrained=False,
        profitability_recalculated=False, production_strategy_promoted=False,
        overall_goal_complete=False)
    save(OUT/'completion_report.json',progress)
    save(OUT/'runtime_after.json',runtime)
    note = (
        'BTC, 20 ноября 2026: автор подтвердил независимое сравнение силы уровней.\n'
        'Продолжение author_74900_quality_20261120/README.md. Вопрос74900 против76053.9 закрыт: '
        'оба уровня хорошие,74900 предпочтительнее из-за разворотов16марта/29апреля, сентябрьского '
        'удержания и круглой цены. v39:25 пар,11 точных; прежние24 сохранены. '
        'Прямое общее правило: силу каждого уровня оценивать так, будто других линий нет; '
        'чужие LP/PN-распил не снимают его собственные подтверждения. Собственные LP/распил '
        'и ручные ограничения сохраняются. В новой функции independent_strength.py это реализовано '
        'для всех687 профилей. Sep15–16 у74900 ordinary clean_hold, у76053.9 сохраняютсяLP2/распил. '
        'Исправлен также порядок поздней own-role классификации: мартовская реакция не ретаймится. '
        'Сила74900=20.11759 против8.14239; прежняя формула/один round-бонус сохранены. '
        '75 контролей механизма,38 независимых и26 общей интеграции проходят. '
        'Native admission всех687 воспроизведён точно; архивный PN переиспользован. '
        'Полная замена рабочего отбора НЕ принята:trial21 теряет111968 и117896.7, '
        'добавляет111950/114061.7/116123/118900; три старые авторские парыP117 не проходят. '
        'Это отдельная ошибка группировки/приоритета соседей, а не отмена нового правила силы. '
        'Active snapshot/candidate held_PN_catalog_20261030 остаётся19working;194 runtime и1724 '
        'frozen источника сохранены. Новый полный PN/catalog прогон, все385, обучение и доходность '
        'не завершены. Вопросов автору сейчас нет; не повторять закрытый вопрос74900/76053.9. '
        'Далее независимая сила должна последовательно использоваться в выборе представителя области '
        'и сравнении собственного качества PN-границы с локальным уровнем; не возвращать чужие '
        'маски/штрафы и не подбирать веса/цены ради прохождения проверок.\n')
    (OUT/'README.md').write_text(
        '# Независимая сила уровня — BTC, 20 ноября 2026\n\n'
        'Прямое уточнение автора сохранено в [author_independent_strength.json](author_independent_strength.json). '
        'При сравнении силы каждая линия рассматривается отдельно. Распил чужой линии не отменяет '
        'её касание; собственные ЛП/распил и явные ручные исключения продолжают действовать.\n\n'
        'Общая реализация: [independent_strength.py](candidate/engine/independent_strength.py). '
        'Она пересчитывает собственную геометрию, подтверждения, удержания и реакции без чужих масок '
        'и перераспределения реакции между линиями. Прежняя формула силы сохранена, round учитывается один раз. '
        'Поздняя классификация излома больше не сдвигает дату уже доказанной мартовской реакции. '
        'Код не содержит BTC-цен или дат примера.\n\n'
        '| Линия | 15–16 сентября 2026 | Собственная сила |\n'
        '|---|---|---:|\n'
        f'| 74 900 | оба касания подтверждают удержание | {integration["preferred_score"]:.5f} |\n'
        f'| 76 053,9 | собственные ЛП2 и распил сохранены | {integration["other_score"]:.5f} |\n\n'
        'Автор считает оба уровня существующими и хорошими; преимущество74 900 не превращено '
        'в запрет цены76 053,9. Круглость и13 названных дат сохранены в v39, прежние24 предпочтения '
        'не изменены. Сентябрьские подтверждения не разрешено использовать в апрельском сравнении.\n\n'
        'Проверки:75 механизма,38 независимого review,26 интеграции всех687 профилей; '
        'дополнительно24 source-review,11 сентябрьской геометрии и25 разметки. Native replay '
        'воспроизвёл прежний отбор точно. Затем selector пересчитан на всех687 профилях; '
        'использован проверенный архивный PN-граф, а не новый полный discovery. Все собственные '
        'оценки рассчитаны заново. Native admission/roles не подменялись.\n\n'
        '**Общий рабочий отбор пока не заменён.** Trial дал21 линию вместо19 и не прошёл '
        'P117_AUG23/P117_AUG22/P117_JUL28:117 896,7 вытесняется118 900. Кроме того, '
        '111 950 выбирается вместо более сильной111 968 на стадии выбора представителя области. '
        'Эти ошибки сохранены в [candidate_author_evaluation_v39.json](candidate_author_evaluation_v39.json) '
        'и [result/snapshot.json](result/snapshot.json). Правило независимой силы остаётся подтверждённым; '
        'откатывать его для сокрытия ошибок отбора нельзя.\n\n'
        'Active: held_PN_catalog_20261030,19 рабочих линий и2 каталожные группы. '
        'Торговая модель, обучение и доходность не изменены. Все194 runtime-файла и1724 '
        'ранее замороженных источника сохранены. Новых вопросов автору нет. '
        'Следующие задачи: [next_actions.json](next_actions.json).\n', encoding='utf-8')
    agents=ROOT/'AGENTS.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==f'{BASE.name}/candidate'
        state.update(updated_utc=now, overall_goal_complete=False,
            latest_independent_strength_progress=progress,
            previous_level_preference_source=state.get('current_level_preference_source'),
            current_level_preference_source=f'{stage}/source_preferences_v39.json',
            current_level_strength_comparison_rule=f'{stage}/author_independent_strength.json',
            current_level_strength_comparison_code=f'{stage}/candidate/engine/independent_strength.py',
            current_level_strength_comparison_status='verified_core_downstream_selection_remaining',
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_level_author_bar_review=f'{stage}/README.md',
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=[], current_level_pending_author_question=None,
            current_level_unaccepted_candidate=f'{stage}/candidate',
            current_level_unaccepted_working_selection=f'{stage}/result/working_selection.json',
            current_level_unaccepted_evaluation=f'{stage}/candidate_author_evaluation_v39.json',
            current_level_unaccepted_candidate_review=f'{stage}/source_review/implementation_review.json',
            current_next_action=actions[0]['task'], current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        state.setdefault('current_level_rejected_experiments',[]).append(dict(
            candidate=f'{stage}/candidate',report=f'{stage}/final_decision.json',
            scope='working_selection_integration_only_core_rule_accepted',
            reason=decision['reason']))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution'):
                task.update(status='in_progress_independent_strength_comparison', latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[],
                    foreign_suppression_not_permitted_for_strength=True)
        save(path,state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Saved: generic independent strength verified; fullselection pending; no author question; runtime unchanged.')


if __name__=='__main__':
    main()
