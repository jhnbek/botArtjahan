"""Save a rejected experiment and a new source-bound regression gate."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    replay=read(OUT/'selector_result/report.json')
    review=read(OUT/'native_stop_review/replay_review_preclock.json')
    regression=read(OUT/'native_stop_review/author81787_regression_checks.json')
    evaluator=OUT/'native_stop_review/evaluate_81787.py'
    assert replay['all_checks_passed'] and review['candidate_acceptable'] is False
    assert regression['all_checks_passed']
    assert_bindings(regression['source_contract']['source_hashes'])
    assert read(OUT/'native_stop_review/author81787_active.json')['passes_current_review_gate']
    assert read(OUT/'native_stop_review/author81787_previous.json')['passes_current_review_gate']
    assert not read(OUT/'native_stop_review/author81787_failed_candidate.json')['passes_current_review_gate']
    assert_bindings(replay['source_hashes'])
    assert_bindings(review['source_hashes'])
    for name in ['group_structure/report.json','historical_episode/checks.json',
                 'historical_episode/availability_result.json']:
        data=read(OUT/name)
        assert data['all_checks_passed'],name
        assert_bindings(data.get('source_hashes',{}))
    assert_bindings(read(OUT/'historical_episode/report.json')['source_hashes'])
    runtime=read(OUT/'runtime_before.json')
    protected=read(OUT/'protected_inputs.json')
    assert_bindings(runtime)
    assert_bindings(protected)
    groups=read(OUT/'native_stop_review/group_evaluation.json')
    evaluation=read(OUT/'native_stop_review/author_evaluation_v42.json')
    assert groups['all_input_checks_passed'] and groups['passes_current_review_gate']
    assert not evaluation['passes_all_author_constraints']
    now=datetime.now(timezone.utc).isoformat()
    stage=OUT.name
    progress=dict(id=stage,updated_utc=now,status='native_stop_generalization_rejected_81787_source_gate_added',
        report=f'{stage}/README.md',preferences=rel(PREFS),
        active_research_candidate=f'{ACTIVE.name}/candidate_confirmations',
        rejected_experiment=f'{stage}/candidate',experiment_promoted=False,
        candidates_replayed=687,closed_bars_supplied=701,full_PN_recomputed=False,
        raw_geometry_recomputed=False,selector_seconds=replay['seconds'],
        trial_working_count=replay['working_count'],trial_added=replay['added'],trial_removed=replay['removed'],
        own_strength_all687_unchanged=True,own_scores_all687_unchanged=True,
        native_changed_rows=review['changed_row_count'],candidate_quality_pass=False,
        rejected_reason='accepted81787_lost_and_delayed_refusal_metadata_incorrect',
        historical_J0242_gate_pass=True,author_v42_pass=False,
        failed_author_ids=evaluation['selection_overrides_evaluation']['failed_selection_override_ids'],
        source_bound_81787_gate=rel(evaluator),source_bound_81787_gate_connected_to_resume=True,
        active_and_previous_81787_gate_pass=True,rejected_trial_81787_gate_pass=False,
        geometry_vs_working_window_availability_distinguished=True,
        current90597_certificate_declared_invalid=False,
        historical_episode_consumer_connected=False,
        model_retrained=False,profitability_recalculated=False,
        runtime_file_count=len(runtime),runtime_changed=[],pending_author_questions=[],
        all385_semantically_reviewed=False,overall_goal_complete=False)
    actions=[
        dict(id='resolve_group_quality_without_losing_accepted_retests',status='in_progress',
            task='Продолжить общий отбор 90 597 и группы115750/J0242 с проверкой качества '
                 'самостоятельного основания и ТВХ. Новый blanket incoming_stop veto отвергнут: '
                 'теряет81 787; после собственногоLP2 обе сравниваемые реакции одинаковы по этому '
                 'признаку. Не повторять гипотезу без нового структурного доказательства. '
                 'Касания/ЛП сохранять; не вводить обязательную сильнуюБСУ, число касаний или цены в код.'),
        dict(id='separate_geometry_and_window_admission_clocks',status='in_progress',
            task='Читать historical_episode/availability_result.json и итоговый отчёт этого каталога. '
                 '439/456 доказана на460, текущая439/463 доказана в701; historical464 иcurrent701 '
                 'имеют разные рабочие окна. Не объявлятьcurrentcertificate недействительным. '
                 'Не переносить ограничение реакции456 на будущую90597 без контракта тождества '
                 'и времени; сравнительная сила исторической90542,2 не заменяет силу90597.'),
        dict(id='require81787_and_existing_source_gates',status='required_for_next_trials',
            task=f'Перед принятием следующего отбора запускать {stage}/native_stop_review/evaluate_81787.py '
                 'вместе с v42, J0242, ролями, каталогом и апрельской причинностью. Прежний ценовой '
                 'допуск v42 может пропустить подмену81 787 соседней82 276,6. Новая проверка — '
                 'sourcebound оценка одного подтверждённого случая, не productionpricefilter.'),
        dict(id='finish_remaining_levels_scenarios_and_training',status='remaining',
            task='Расширить сверку на оставшиеся исторические группы и монеты; затем вернуться '
                 'к сценариям, переобучению с авторскимATR и проверке доходности. Общая цель не завершена.')]
    save(OUT/'completion_report.json',progress)
    save(OUT/'next_actions.json',actions)
    save(OUT/'questions.json',dict(pending=[],new_author_clarification_required=False,
        prior_answers_preserved=True,do_not_repeat_90597_J0242_or_81787_rejection_questions=True))
    summary=(f'BTC, 20 ноября 2026: {stage} — blanket incoming_stop veto отвергнут.\n'
        f'См. {stage}/README.md. Replay687 со старым провереннымPN занял151с: удалил115750, '
        'но также принятый81 787; добавил82 276,6/86 753. Ownstrength/касания сохранены. '
        'У prototype есть10 преждевременных диагностических дат; не использовать candidate. '
        f'Новая обязательная оценка {stage}/native_stop_review/evaluate_81787.py: '
        'active/PREV PASS, rejectedtrial FAIL. v42 эту подмену пропускал. '
        'Активный author_touch_entry_quality_20261120/candidate_confirmations прежний; предпочтенияv42. '
        'У90597 различены геометрическая дата и допуск рабочего окна: full464 offset0, '
        'current701 offset152; это не доказанная ошибкаcurrentmirror и не futurePNreclassification. '
        'Не переносить ограничение исторической90542,2 на90597 без отдельного доказательства. '
        'Причины авторских отказов уже известны, вопросов нет. 194runtimeфайла прежние, '
        'модели/доходность не пересчитывались, общий отбор не исправлен полностью.\n\n')
    agents=ROOT/'AGENTS.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+summary+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(summary+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==f'{ACTIVE.name}/candidate_confirmations'
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_BTC_episode_transition_progress=progress,
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_level_rejected_stop_candidate=f'{stage}/candidate',
            current_level_rejected_stop_review=f'{stage}/native_stop_review/replay_review_preclock.json',
            current_level_81787_identity_evaluator=f'{stage}/native_stop_review/evaluate_81787.py',
            current_level_81787_identity_evaluator_arguments={'--snapshot':'<next-trial>/snapshot.json',
                '--output':'<next-trial>/author81787_evaluation.json'},
            current_level_episode_window_review=f'{stage}/historical_episode/availability_result.json',
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff),
            current_level_pending_author_question=None,
            current_pending_author_level_review=dict(status='no_pending_questions',
                questions=f'{stage}/questions.json',pending_ids=[],independent_work_can_continue=True))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'causal_channel_accumulation_reaction_attribution','audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_group_quality_and_source_bound_selection',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[])
        save(path,state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'runtime_after.json',{p:sha(ROOT/p) for p in runtime})
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        [agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print(json.dumps(progress,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
