"""Persist the verified fix and its newly selected, unreviewed group."""
from datetime import datetime,timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    v=read(OUT/'public_result/verification.json');g=read(OUT/'public_result/gate_summary.json')
    review=read(OUT/'public_result/final_review.json')
    assert v['all_checks_passed'] and g['all_required_checks_passed'] and review['all_checks_passed']
    assert review['research_pointer_change_recommended'] is False
    assert v['added']==[90422.] and v['removed']==[91227.7] and v['working_count']==19
    for report in (v,g,review):assert_bindings(report['source_hashes'])
    runtime=read(OUT/'runtime_before.json');protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime);assert_bindings(protected)
    stage=OUT.name;now=datetime.now(timezone.utc).isoformat()
    qid='BTC_90422_HIGH_DEC29_GROUP_WORKING_QUALITY'
    question=dict(id=qid,status='asked_awaiting_author',price=90422.,origin_date_UTC='2025-12-29',wick='H',
        text='BTC: робот теперь выбирает 90 422 по верхнему хвосту 29 декабря 2025. Он видит близкие касания '
             '1, 14 и 17 декабря и 22 января 2026. Этот уровень оставляем рабочим, считаем только локальным '
             'или исключаем? Если не выбираете — объясните, что здесь решающее. Соседний принятый уровень — 88 560,1.',
        chart=rel(OUT/'new90422_real_OHLC_bars.png'),chart_sha256=sha(OUT/'new90422_real_OHLC_bars.png'),
        source_review=rel(OUT/'new90422_source_review.json'),source_review_sha256=sha(OUT/'new90422_source_review.json'),
        unknown_not_negative=True,independent_work_can_continue=True)
    questions=read(OUT/'questions.json');assert questions['pending']==[]
    questions.update(pending=[qid],questions=[question]);save(OUT/'questions.json',questions)
    progress=dict(id=stage,updated_utc=now,status='full_fix_verified_new90422_author_review_pending',
        report=f'{stage}/README.md',preferences=f'{stage}/source_preferences_v43.json',
        active_research_candidate=f'{ACTIVE.name}/candidate_confirmations',
        evaluated_candidate=f'{stage}/candidate',evaluated_snapshot=f'{stage}/public_result/snapshot.json',
        candidate_promoted=False,closed_bars_supplied=701,candidates_replayed=687,
        full_PN_recomputed=True,raw_geometry_recomputed=True,
        own_strength_all687_unchanged=True,own_scores_all687_unchanged=True,
        trial_working_count=19,trial_added=v['added'],trial_removed=v['removed'],
        author_v43_pass=True,historical_J0242_gate_pass=True,exact81787_identity_gate_pass=True,
        source_bound91227_group_gate_pass=True,causal_credit_gate_pass=True,typed_role_gate_pass=True,
        legacy_catalog_missing_area_ids=g['legacy_catalog_missing_area_ids'],
        existing_alias_and_PN_schema_reconciliation_pass=True,
        native_reaction_changes=review['changed_native_identities'],
        all_prior_contact_roles_and_independent_strength_preserved=True,
        explicit_price_date_rules_added=False,new_numeric_thresholds=False,
        runtime_file_count=len(runtime),runtime_changed=[],model_retrained=False,profitability_recalculated=False,
        resolved_question='BTC_91227_NOV17_MIRROR_GROUP_VS_88560',pending_author_questions=[qid],
        all385_semantically_reviewed=False,overall_goal_complete=False)
    actions=[
        dict(id='resolve_new90422_group_quality',status='in_progress_author_question_pending',
            task='Разобрать новую90 422 / High29декабря2025 по new90422_source_review.json и реальным барам. '
                 'Авторский ответ ещё ожидается; не переносить отказLow86753 того же дня,90597 или91227. '
                 'Также сверить разницу с90 440,7: ядро418H/433H общее, но результат weak_channel_interior разный. '
                 'Не считать весь хвост самостоятельной качественной реакцией без проверки контекста.'),
        dict(id='audit_J0233_entry_quality',status='in_progress_independent_work',
            task='Продолжить LEVEL-J0233/87521,9: next_source_review.json уже сверил четыре представителя '
                 'с новым снимком, всеисключены. Авторская причина распил/малоТВХ известна. '
                 'Проверить датированную доступность и качество входов;7–8геометрическихЛП не равны '
                 'исполненным/прибыльнымТВХ. Повторный вопрос автору не нужен.'),
        dict(id='retain_verified_current_reaction_fix',status='verified_unpromoted_research_candidate',
            task='Новыйcandidate/public_result прошёл свежие701D1/ПН/687опор и7предметныхпроверок. '
                 '91227/91180/91254,5 исключены. 81787 сохранён. Активный candidate_confirmations '
                 'пока прежний из-за нового неразобранного90422. Новая поправка не разрешает '
                 'исторические сделки и не меняет собственные касания/силу.'),
        dict(id='expand_source_group_review',status='remaining',
            task='Сверять остальные исторические группы и монеты с первичной базой и автором. '
                 'v43 и два контракта групп не равны проверке всех385разборов. СтарыйcatalogFAILM04/M05 '
                 'сохранять видимым; отдельная сверка прежнихaliases/PNschema проходит.'),
        dict(id='return_to_scenarios_training_and_returns',status='remaining',
            task='После качества уровней продолжить сценарии, обучение с авторскимATR и проверку доходности.')]
    save(OUT/'completion_report.json',progress);save(OUT/'next_actions.json',actions)
    summary=(f'BTC, 23 ноября 2026: {stage}. Автор исключил91 227,7 / Low17ноября2025: '
        'нет хорошей реакции. Ответ сохранён дословно, старый вопрос закрыт; предпочтенияv43. '
        'Новыйcandidate/public_result: свежие701D1+ПН+687опор, всеown-strength/own-score/геометрия/каталог '
        'прежние. Trial19→19: удалена91 227,7, добавлена90 422 / High29декабря2025. Та же ноябрьская '
        'группа под91 180/91 254,5 тоже не проходит. v43/J0242/91227/81787/causal/roles PASS; '
        'catalogFAILM04/M05 видим, отдельная сверкапрежнихaliases/PNschema PASS. Исправление текущей '
        'реакции не заявляет исторический native admission и сохраняет foreignLP-факты. Новыхпорогов '
        'и ценовыхзапретов нет. Активный author_touch_entry_quality_20261120/candidate_confirmations '
        'пока прежний: новая90422 требует авторскогоразбора, вопрос и график вquestions.json. '
        'ОтказLow86753/29декабря на High90422 не переносить. Независимо проверена J0233/87521,9, '
        '4представителяисключены; далее качество/доступностьТВХ по next_source_review.json. '
        '194runtimeфайла и модели прежние, доходность не пересчитана; все385семантическинепроверены.\n\n')
    agents=ROOT/'AGENTS.md';first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+summary+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md';handoff.write_text(summary+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/filename;state=read(path)
        assert state['current_level_research_candidate']==f'{ACTIVE.name}/candidate_confirmations'
        required=list(state.get('current_level_required_evaluators',[]))
        for item in ['episode_transition_quality_20261120/native_stop_review/evaluate_81787.py',f'{stage}/source_review/evaluate.py']:
            if item not in required:required.append(item)
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_BTC_91227_reaction_progress=progress,
            current_level_preference_source=f'{stage}/source_preferences_v43.json',
            current_level_latest_evaluated_candidate=f'{stage}/candidate',
            current_level_latest_evaluated_snapshot=f'{stage}/public_result/snapshot.json',
            current_level_latest_evaluated_gates=f'{stage}/public_result/gate_summary.json',
            current_level_latest_evaluated_candidate_promoted=False,
            current_level_latest_evaluated_v43_constraints_pass=True,
            current_level_author_evaluation=f'{stage}/active_evaluation_v43.json',
            current_level_combined_author_evaluation=f'{stage}/active_evaluation_v43.json',
            current_level_author_bar_review=f'{stage}/README.md',current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_author_reviewed_selection=f'{stage}/reviewed_selection.json',
            current_level_v43_constraints_pass=False,current_level_native_satisfies_all_current_constraints=False,
            current_level_required_evaluators=required,
            current_level_latest_trial_full_validation=f'{stage}/public_result/gate_summary.json',
            current_level_latest_91227_group_evaluation=f'{stage}/public_result/author91227_group_evaluation.json',
            current_level_selection_hypothesis_status='full_fix_verified_new90422_group_review_pending',
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff),
            current_level_pending_author_question=qid,current_level_pending_author_questions=[qid],
            current_pending_author_level_review=dict(status='awaiting_author',questions=f'{stage}/questions.json',
                pending_ids=[qid],independent_work_can_continue=True))
        args=state.get('current_level_author_evaluator_arguments',{})
        args['preferences']=f'{stage}/source_preferences_v43.json';state['current_level_author_evaluator_arguments']=args
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_new90422_group_review',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[qid])
        save(path,state)
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_after.json',{p:sha(ROOT/p) for p in runtime})
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print(json.dumps(progress,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
