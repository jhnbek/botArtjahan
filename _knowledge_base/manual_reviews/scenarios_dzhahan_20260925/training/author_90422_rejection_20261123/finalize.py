"""Promote only a verified research pointer; trading files and models stay fixed."""
from datetime import datetime,timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    v=read(OUT/'public_result/verification.json');g=read(OUT/'public_result/gate_summary.json')
    review=read(OUT/'public_result/final_review.json')
    assert v['all_checks_passed'] and g['all_required_checks_passed'] and review['all_checks_passed']
    assert review['research_pointer_change_recommended'] is True
    assert v['added']==[] and v['removed']==[90422.] and v['working_count']==18
    for report in (v,g,review):assert_bindings(report['source_hashes'])
    runtime=read(OUT/'runtime_before.json');protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime);assert_bindings(protected)
    assert read(OUT/'questions.json')['pending']==[]
    old_working=read(ACTIVE/'confirmations_result/working_selection.json')
    new_working=read(OUT/'public_result/working_selection.json')
    old_prices={r['price'] for r in old_working['selection'] if r['decision']=='kept'}
    new_prices={r['price'] for r in new_working['selection'] if r['decision']=='kept'}
    assert len(old_prices)==21 and len(new_prices)==18
    assert sorted(old_prices-new_prices)==[90025.,114061.7,116123.] and not new_prices-old_prices
    entry=read(OUT/'entry_policy_replay/report.json')
    assert len(entry['checks'])==16 and all(v is True for v in entry['checks'].values())
    for name in ('entry_quality_review','entry_policy_replay'):
        bound_report=read(OUT/name/'report.json')
        assert_bindings({r['path']:r['sha256'] for r in bound_report['source_bindings']})
    for name,item in read(OUT/'entry_policy_replay/artifact_manifest.json').items():
        assert sha(OUT/'entry_policy_replay'/name)==item['sha256'],name
    stage=OUT.name;now=datetime.now(timezone.utc).isoformat()
    progress=dict(id=stage,updated_utc=now,status='full_quality_fix_verified_research_pointer_updated',
        report=f'{stage}/README.md',preferences=f'{stage}/source_preferences_v44.json',
        previous_research_candidate=f'{ACTIVE.name}/candidate_confirmations',
        active_research_candidate=f'{stage}/candidate',evaluated_snapshot=f'{stage}/public_result/snapshot.json',
        research_pointer_updated=True,production_promoted=False,model_retrained=False,
        closed_bars_supplied=701,candidates_replayed=687,full_PN_recomputed=True,raw_geometry_recomputed=True,
        own_strength_all687_unchanged=True,own_scores_all687_unchanged=True,
        trial_working_count=18,trial_added=v['added'],trial_removed=v['removed'],
        previous_active_working_count=len(old_prices),
        compared_to_previous_active_removed=sorted(old_prices-new_prices),
        compared_to_previous_active_added=sorted(new_prices-old_prices),
        author_v44_pass=True,historical_J0242_gate_pass=True,exact81787_identity_gate_pass=True,
        source_bound91227_group_gate_pass=True,source_bound90422_group_gate_pass=True,
        causal_credit_gate_pass=True,typed_role_gate_pass=True,
        legacy_catalog_missing_area_ids=g['legacy_catalog_missing_area_ids'],
        existing_alias_and_PN_schema_reconciliation_pass=True,
        native_reaction_changes=review.get('changed_native_identities',[]),
        all_prior_contact_roles_and_independent_strength_preserved=True,
        explicit_price_date_rules_added=False,new_numeric_thresholds=False,
        runtime_file_count=len(runtime),runtime_changed=[],profitability_recalculated=False,
        J0233_entry_quality_report=f'{stage}/entry_quality_review/report.json',
        J0233_entry_policy_report=f'{stage}/entry_policy_replay/report.json',
        J0233_conditional_30h_windows_checked=2,J0233_historical_level_admission_proved=False,
        J0233_executed_or_profitable_trade_count=None,
        pending_author_questions=[],all385_semantically_reviewed=False,overall_goal_complete=False)
    actions=[
        dict(id='audit_J0233_entry_quality',status='in_progress',
            task='Продолжить LEVEL-J0233 / 87 521,9 по entry_quality_review и entry_policy_replay этого этапа. '
                 'Исходные источники: author_91227_rejection_20261123/next_source_review.json. '
                 'Причина автора — распил и мало ТВХ — уже известна; не спрашивать повторно. '
                 'Два окна 17–18 и 25–26 декабря проверены полным текущим API: первое без сигналов, '
                 'второе с условными LONG в 02:00 и 16:00 UTC 25 декабря. Следующее: доказать историческую '
                 'доступность рабочего уровня и проверить оставшиеся события, учитывая неполный реестр предпосылок D1. '
                 'Различать геометрические ЛП, доступность формирования и рабочего уровня, направление D1, '
                 'разрешение H1 и исполнение входа. Число ЛП не равно числу прибыльных сделок.'),
        dict(id='retain_verified_research_baseline',status='completed_for_reviewed_constraints',
            task='Использовать новый candidate/public_result/v44: 18 линий, 90 422 удалён, добавлений нет. '
                 'Восемь обязательных оценок пройдены с отдельной сверкой старого читателя каталога. '
                 'Сохранять три проверенные исторические группы J0242 / 91 227 / 90 422 '
                 'и точную идентичность 81787. Обновляется исследовательский кандидат; торговая модель остаётся прежней.'),
        dict(id='expand_source_group_review',status='remaining',
            task='Продолжить остальные авторские группы уровней и монеты с первичной базой и '
                 'сохранёнными объяснениями. v44 и три групповых контракта не заменяют смысловую проверку '
                 'всех 385 разборов. Старый результат каталога M04/M05 сохранять вместе с отдельной '
                 'проверкой прежних соответствий и формата ПН.'),
        dict(id='return_to_scenarios_training_and_returns',status='remaining',
            task='После проверки качества уровней продолжить сценарии, обучение с авторским ATR и оценку доходности. '
                 'На этом этапе модель и процент успешных сделок не пересчитывались.')]
    save(OUT/'completion_report.json',progress);save(OUT/'next_actions.json',actions)
    summary=(f'BTC, 23 ноября 2026: {stage} — исправление проверено; исследовательская версия обновлена. '
        'Автор исключил 90 422 / High 29 декабря 2025: нет сильной реакции. Вопрос закрыт, предпочтения v44. '
        f'Текущий исследовательский кандидат: {stage}/candidate; результаты в public_result. '
        'Свежий расчёт 701 D1 + ПН + 687 опор: 18 рабочих линий вместо 19 в предыдущем полном кандидате; '
        'удалена только 90 422, добавлений нет. Геометрия, ПН, каталог, собственные баллы, касания и реакции сохранены. '
        'Ограниченная завершающая проверка локальной реакции сравнивает H с самостоятельной верхней границей, '
        'L — зеркально; прежние исключения ПН, удержания, зеркальных и лимитных оснований сохранены. '
        'Новых численных порогов и универсального запрета одиночных баров нет. 90 542,2 — вычисленная граница, '
        'не новый положительный авторский уровень; её доступность 29 декабря не утверждается, реакция 90 422 ей не передаётся. '
        'v44 / J0242 / 91 227 / 90 422 / 81 787 / причинность / роли: PASS. Старый FAIL каталога M04/M05 '
        'сохранён; отдельная сверка прежних соответствий и формата ПН: PASS. 194 торговых файла и модель прежние, '
        'доходность не пересчитана. Продолжение: entry_quality_review, entry_policy_replay и next_actions.json — '
        'J0233 и остальные группы. Все 385 разборов смыслово ещё не проверены, общая цель не завершена.\n\n')
    agents=ROOT/'AGENTS.md';first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+summary+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md';handoff.write_text(summary+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/filename;state=read(path)
        assert state['current_level_research_candidate']==f'{ACTIVE.name}/candidate_confirmations'
        required=list(state.get('current_level_required_evaluators',[]))
        for item in [f'{PREV.name}/source_review/evaluate.py',f'{stage}/source_review/evaluate.py',
            'episode_transition_quality_20261120/native_stop_review/evaluate_81787.py']:
            if item not in required:required.append(item)
        state.update(updated_utc=now,overall_goal_complete=False,latest_BTC_90422_quality_progress=progress,
            current_level_preference_source=f'{stage}/source_preferences_v44.json',
            current_level_research_candidate=f'{stage}/candidate',current_level_experimental_candidate=f'{stage}/candidate',
            current_level_research_snapshot=f'{stage}/public_result/snapshot.json',
            current_level_working_selection=f'{stage}/public_result/working_selection.json',
            current_level_latest_evaluated_candidate=f'{stage}/candidate',
            current_level_latest_evaluated_snapshot=f'{stage}/public_result/snapshot.json',
            current_level_latest_evaluated_gates=f'{stage}/public_result/gate_summary.json',
            current_level_latest_evaluated_candidate_promoted=True,
            current_level_latest_evaluated_candidate_promotion_scope='research_pointer_only',
            current_level_author_evaluation=f'{stage}/public_result/author_evaluation_v44.json',
            current_level_combined_author_evaluation=f'{stage}/public_result/author_evaluation_v44.json',
            current_level_author_bar_review=f'{stage}/README.md',current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_author_reviewed_selection=f'{stage}/reviewed_selection.json',
            current_level_v44_constraints_pass=True,current_level_native_satisfies_all_current_constraints=True,
            current_level_legacy_constraint_fields_scope='Older version flags describe archived baselines; current result is v44.',
            current_level_native_constraints_scope='Latest explicit BTC working/role/causal constraints and three reviewed historical groups; not all385semantic cases.',
            current_level_all_working_author_approved=False,
            current_level_selection_hypothesis_status='verified_research_current_same_side_channel_quality',
            current_level_required_evaluators=required,current_level_full_validation_summary=f'{stage}/public_result/gate_summary.json',
            current_level_group_coverage_evaluation=f'{stage}/public_result/group_evaluation.json',
            current_level_91227_group_evaluation=f'{stage}/public_result/author91227_group_evaluation.json',
            current_level_90422_group_evaluation=f'{stage}/public_result/author90422_group_evaluation.json',
            current_level_group_coverage_source_count=3,
            current_level_81787_identity_evaluation=f'{stage}/public_result/author81787_evaluation.json',
            current_level_causal_credit_evaluation=f'{stage}/public_result/causal_credit_acceptance.json',
            current_level_causal_credit_expected_failure=False,current_level_native_causal_fix_completed=True,
            current_level_native_causal_fix_tested_not_adopted=False,
            current_level_native_causal_fix_scope='Reviewed source examples only; broader attribution research remains.',
            current_level_source_typed_role_evaluation=f'{stage}/public_result/role_evaluation/report.json',
            current_level_strength_comparison_code=f'{stage}/candidate/engine/independent_strength.py',
            current_level_touch_entry_evidence_code=f'{stage}/candidate/engine/touch_entry_strength.py',
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff),
            current_level_pending_author_question=None,current_level_pending_author_questions=[],
            current_pending_author_level_review=dict(status='no_pending_questions',questions=f'{stage}/questions.json',
                pending_ids=[],independent_work_can_continue=True))
        state['current_level_author_evaluator_arguments']=dict(preferences=f'{stage}/source_preferences_v44.json',
            preselection=f'{stage}/public_result/preselection.json',snapshot=f'{stage}/public_result/snapshot.json',
            working_selection=f'{stage}/public_result/working_selection.json',symbol='BTCUSDT',interval='1d',preselection_offset=152)
        state['current_level_causal_credit_evaluator_arguments']={'--snapshot':f'{stage}/public_result/snapshot.json',
            '--raw':f'{stage}/public_result/preselection.json','--output':'<new-stage>/causal_credit_acceptance.json'}
        state['current_level_role_evaluator_arguments']={'--snapshot':f'{stage}/public_result/snapshot.json',
            '--preselection':f'{stage}/public_result/preselection.json','--working-evaluation':f'{stage}/public_result/author_evaluation_v44.json',
            '--output-dir':'<new-stage>/role_evaluation'}
        state['current_level_group_coverage_evaluator_arguments']={'--snapshot':f'{stage}/public_result/snapshot.json','--output':'<new-stage>/historical_group_evaluation.json'}
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_remaining_source_groups',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[])
        save(path,state)
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_after.json',{p:sha(ROOT/p) for p in runtime})
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print(json.dumps(progress,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
