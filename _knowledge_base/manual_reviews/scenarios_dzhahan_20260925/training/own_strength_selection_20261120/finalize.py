"""Checkpoint verified research selection, with unanswered quality work explicit."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists(), 'Already finalized'
    reports={
        'same_area_sources':OUT/'same_area_review/report.json',
        'same_area_implementation':OUT/'same_area_review/implementation_review.json',
        'same_area_collateral':OUT/'same_area_review/collateral_alias_review.json',
        'PN_sources':OUT/'PN_comparison/report.json',
        'PN_controls':OUT/'PN_comparison/controls.json',
        'PN_fresh_archive':OUT/'PN_comparison/fresh_graph_review.json',
        'integration':OUT/'integration_verification.json',
        'public_pipeline':OUT/'public_result/verification_reconciled.json',
        'source_areas':OUT/'area_coverage.json',
        'source_roles':OUT/'role_evaluation/report.json',
    }
    checked={}
    for name,path in reports.items():
        value=read(path)
        assert value['all_checks_passed'],name
        assert_bindings(value.get('source_hashes',{}))
        checked[name]=len(value.get('checks',{}))
    for path in (OUT/'candidate_author_evaluation_v39.json',OUT/'public_author_evaluation_v39.json'):
        value=read(path)
        assert value['passes_all_author_constraints']
        assert_bindings(value.get('source_hashes',{}))
    causal=read(OUT/'causal_credit_acceptance.json')
    assert not causal['all_checks_passed'], 'Update causal status if this gate changes'
    assert_bindings(causal['source_hashes'])
    runtime=read(OUT/'runtime_before.json')
    protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime)
    assert_bindings(protected)
    public=read(OUT/'public_result/verification_reconciled.json')
    questions=read(OUT/'questions.json')['pending_questions']
    stage=OUT.name
    now=datetime.now(timezone.utc).isoformat()
    actions=[
        dict(id='review_116123_and_114061_own_level_quality',status='in_progress_author_question_116123_pending',
            task='Получить разбор116123 по Low22июля2025 с поздними касаниями14/20сентября и13/28октября. '
                 'Вопрос уже отправлен с реальными барами. Ответ пока не получен; не переносить отказ '
                 'от High22июля120321 на Low. Продолжить отдельную сверку114061.7 и остальных новых '
                 'собственных оснований с базой; у этих двух цен нет прямой точной метки в проверенных '
                 '385registry/246journal/v39, что не означает завершённый смысловой аудит всего корпуса.',
            question=questions[0]['id']),
        dict(id='correct_remaining_own_reaction_quality',status='remaining_known_causal_gate_failure',
            task='Апрельское объяснение реакции83774.3 остаётся неверным: линия правильно исключена, '
                 'но рост21–22апреля всё ещё записан в её реакцию. Сверить собственный характер остановки '
                 'и последующего движения с первичной базой; не возвращать чужие LP/PN-маски и не '
                 'отнимать касания при независимом сравнении. Native causal gate повторён и FAIL сохранён.',
            evidence=f'{stage}/causal_credit_acceptance.json'),
        dict(id='update_catalog_display_after_review',status='remaining',
            task='Просмотрщик пока использует прежний проверенный архив19 линий+2группы. Подключить '
                 'новый исследовательский архив21 линии после проверки отображения и новых сравнений; '
                 'не выдавать сам рабочий отбор за разрешение ТВХ.'),
        dict(id='continue_full_author_level_and_scenario_review',status='in_progress',
            task='Продолжить смысловую сверку всех авторских уровней и отказов от баров робота с базой, '
                 'включая ранние неустановленные БСУ/области; затем другие истории/монеты, сценарии, '
                 'обучение и доходность. Задавать конкретные новые вопросы, не повторяя закрытые объяснения.')]
    decision=dict(status='verified_independent_strength_selection_research_active',
        author_rule_accepted=True,downstream_selection_integrated=True,
        research_candidate_promoted=True,production_strategy_promoted=False,
        candidate=f'{stage}/candidate',snapshot=f'{stage}/public_result/snapshot.json',
        working_selection=f'{stage}/public_result/working_selection.json',working_count=21,
        previous_candidate=f'{BASE.name}/candidate',previous_working_count=19,
        source_preferences=rel(PREFS),new_author_labels_created=False,
        all_known_v39_selection_constraints_pass=True,
        all_methodology_questions_resolved=False,causal_credit_passed=False,
        provisional_unreviewed_new_working_prices=[114061.7,116123.0],
        reason='Own-strength selection passes all stored exact author constraints, source roles/areas and fresh pipeline invariants. Research continuation only; new level quality and prior causal issue remain open.',
        pending_questions=questions,next_actions=actions)
    progress=dict(id=stage,updated_utc=now,status=decision['status'],report=f'{stage}/README.md',
        decision=f'{stage}/final_decision.json',checks=checked,
        current_working_count=21,previous_working_count=19,raw_count=687,closed_D1_count=701,
        full_pipeline_and_PN_recomputed=True,public_runtime_seconds=public['elapsed_seconds'],
        selected_added=public['added'],selected_removed=public['removed'],
        changes_are_not_all_new_geographic_areas=True,
        source_areas_working15_catalog16_preserved=True,
        selected_111968_and_117896_restored=True,September74900_holding_preserved=True,
        own_strength_PN_size_credit_added_with_existing_coefficients=True,
        initial_harness_type_error_resolved_in_separate_report=True,
        current_candidate=decision['candidate'],current_snapshot=decision['snapshot'],
        research_candidate_promoted=True,runtime_changed=[],
        runtime_guard=f'{stage}/runtime_after.json',runtime_file_count=len(runtime),
        frozen_source_count=len(protected),pending_questions=questions,
        causal_credit_passed=False,all385_semantically_reviewed=False,
        model_retrained=False,profitability_recalculated=False,overall_goal_complete=False)
    save(OUT/'final_decision.json',decision)
    save(OUT/'next_actions.json',actions)
    save(OUT/'completion_report.json',progress)
    save(OUT/'runtime_after.json',runtime)
    note=(
        'BTC, 20 ноября 2026: независимая сила подключена к рабочему исследовательскому отбору.\n'
        f'Продолжение {stage}/README.md; новый research candidate={stage}/candidate, '
        f'snapshot={stage}/public_result/snapshot.json,21 рабочая линия. '
        'Исправлены два пропуска: same-area tie-break использовал старый structural score; '
        'собственный подтверждённый PN не всегда давал прежний непрерывный body-вклад. '
        'Теперь111968 и117896.7 сохраняются,74900 с сентябрьским удержанием тоже. '
        'Ни чужие маски/штрафы, ни новые веса не введены. Подтверждённый PN-body доступен '
        'только после закрытия собственного доказательства; native admission всех687 прежний. '
        'Полный свежий701D1 расчёт126с, всеv39/source-role/area проверки пройдены. '
        'ПН JSON побайтно прежний; первоначальный harness FAIL был tuple/list сравнением, '
        'сохранён отдельно и проверен reconciliation. Все2 proved/133 pending каталога сохранены. '
        'Добавлены114061.7/116123, авторская оценка этих новых линий не присвоена. '
        '65770→65769.3 и67307.3→67300.1 сохраняют те же авторские области/контакты; '
        '67300 выбирается по собственной доказанной группе, не объявлять его максимальным scalar score. '
        '15 рабочих/16 каталожных обязательных областей прежние; M08 только в каталоге. '
        'Вопрос116123 Low22Jul2025 против117896.7 отправлен с графиком; ответа пока нет. '
        'Прежние74900/76053.9 иJuly10/Aug22/Aug23/Jul28 не спрашивать заново. '
        'Апрельская causal-credit ошибка83774.3 НЕ устранена: повторныйgateFAIL, несмотря на правильное '
        'исключение линии. Отдельный UI пока19+2 по прежнему manifest. '
        f'Все{len(runtime)} runtime и{len(protected)} frozen источников сохранены. '
        'Все385 смыслово, модели, обучение и доходность не завершены.\n')
    (OUT/'README.md').write_text(
        '# Независимая сила и рабочий отбор BTC\n\n'
        'Исправлено применение уже подтверждённого правила: сила каждой линии оценивается отдельно '
        'от соседних. При равных ранних признаках представитель области выбирается по этой оценке. '
        'Собственный подтверждённый ПН-бар включён в прежнюю непрерывную оценку размера; '
        'коэффициенты, определение ПН и условия допуска уровня не изменены.\n\n'
        '| Проверка | Результат |\n|---|---|\n'
        '| Все исходные кандидаты | 687; native геометрия и допуск сохранены |\n'
        '| Свежая дневная история | 701 закрытый D1; полный PN и catalog пересчитаны |\n'
        '| Авторские проверки v39 | Все проходят |\n'
        '| Прежние области | 15 рабочих и 16 каталожных сохранены |\n'
        '| Рабочие линии | 19 → 21 |\n'
        '| Торговая модель | Не изменена и не переобучена |\n\n'
        '111968 и117896.7 больше не вытесняются. У117896.7 оценка5.24683→6.75954; '
        '74900=20.11759 против76053.9=8.14239. Сентябрьские касания74900 сохранены; '
        'собственные LP/распил76053.9 не отменены. Новые веса и ценовые исключения не добавлены.\n\n'
        'Две новые рабочие линии114061.7 и116123 ещё требуют содержательной проверки. '
        'Замены65770→65769.3 и67307.3→67300.1 проверены по тем же авторским группам. '
        'У67300.1 выбор основан на собственной доказанной группе, а не на самом большом балле; '
        'порядок прохода отбора не объявлен универсально оптимальным.\n\n'
        '**Открытый вопрос:** [116123 по минимуму22июля2025](PN_comparison/116123_comparison.png), '
        'поздние касания14/20сентября и13/28октября. Нужна авторская оценка самостоятельной силы '
        'рядом с117896.7. Отказ от120321 по максимуму того же22июля на этот минимум не переносится. '
        '[Вопрос сохранён](questions.json); новой обучающей метки нет.\n\n'
        'Первичная проверка полного прогона зафиксировала tuple/list mismatch; оба сохранённых '
        'PN JSON побайтно совпадают. ИсходныйFAIL сохранён вpublic_result/verification.json; '
        'окончательная проверка — [verification_reconciled.json](public_result/verification_reconciled.json). '
        'Никакие поля графа при сравнении не исключались.\n\n'
        '**Незавершённое:** объяснение апрельской реакции83774.3 остаётся ошибочным '
        '([повторный causal gate](causal_credit_acceptance.json)). Линия исключена верно, '
        'но это не доказывает правильность её объяснения. Все385 разборов, перенос на другие '
        'истории/монеты, сценарии, обучение и доходность ещё не завершены.\n\n'
        'Новый активный исследовательский результат — [public_result/snapshot.json](public_result/snapshot.json). '
        'Просмотрщик пока читает прежний архив19линий+2группы; никакого разрешения торгового входа '
        'этот этап не даёт.\n\n'
        f'Сохранены{len(runtime)} runtime-файла и{len(protected)} ранее замороженных источников. '
        '[Дальнейшие действия](next_actions.json), [проверки интеграции](integration_verification.json), '
        '[сверка первичных источников](PN_comparison/report.json).\n',encoding='utf-8')
    agents=ROOT/'AGENTS.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==f'{BASE.name}/candidate'
        state.update(updated_utc=now,overall_goal_complete=False,latest_independent_strength_selection_progress=progress,
            previous_level_research_candidate=state['current_level_research_candidate'],
            current_level_research_candidate=decision['candidate'],current_level_experimental_candidate=decision['candidate'],
            current_level_research_snapshot=decision['snapshot'],current_level_working_selection=decision['working_selection'],
            current_level_author_evaluation=f'{stage}/public_author_evaluation_v39.json',
            current_level_selected_author_coverage=f'{stage}/area_coverage.json',
            current_level_catalog_author_coverage=f'{stage}/area_coverage.json',
            current_level_source_typed_role_evaluation=f'{stage}/role_evaluation/report.json',
            current_level_causal_credit_evaluation=f'{stage}/causal_credit_acceptance.json',
            current_level_causal_credit_expected_failure=True,
            current_level_strength_comparison_code=f'{stage}/candidate/engine/independent_strength.py',
            current_level_strength_comparison_status='verified_independent_strength_and_selection',
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_level_author_bar_review=f'{stage}/README.md',current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=questions,current_level_pending_author_question=questions[0],
            current_level_selection_hypothesis_status=decision['status'],
            current_level_v39_constraints_pass=True,current_level_native_satisfies_all_current_constraints=False,
            current_level_native_constraints_scope='v39 selection, reviewed source roles/areas, independent strength pass; new level questions and Apr20 reaction quality remain',
            current_level_catalog_display_is_latest_research_snapshot=False,
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        state['current_level_role_evaluator_arguments']={'--snapshot':decision['snapshot'],
            '--preselection':f'{stage}/public_result/preselection.json',
            '--working-evaluation':f'{stage}/public_author_evaluation_v39.json','--output-dir':'<new-stage>/role_evaluation'}
        state['current_level_causal_credit_evaluator_arguments']={'--snapshot':decision['snapshot'],
            '--raw':f'{stage}/public_result/preselection.json','--output':'<new-stage>/causal_credit_acceptance.json'}
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution'):
                task.update(status='in_progress_independent_strength_selection_integrated',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=questions,
                    foreign_suppression_not_permitted_for_strength=True)
        save(path,state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Saved research21: all stored selection constraints pass;116123 question and causal quality remain; runtime unchanged.')


if __name__=='__main__':main()
