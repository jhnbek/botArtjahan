"""Close the author question, require group coverage, and preserve active code."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    for name in ('source_review.json','group_review/report.json','local_context_review/report.json'):
        value=read(OUT/name)
        assert value['all_checks_passed'],name
        assert_bindings(value.get('source_hashes',{}))
    source=read(OUT/'author_answer.json')
    questions=read(OUT/'questions.json')
    assert questions['pending']==[] and len(questions['resolved'])==1
    old,new=read(PREFS),read(OUT/'source_preferences_v42.json')
    assert new['preferences']==old['preferences'] and new['selection_overrides'][:-1]==old['selection_overrides']
    active,trial=(read(OUT/f'{name}_author_evaluation_v42.json') for name in ('active','trial'))
    active_group,trial_group=(read(OUT/f'group_review/{name}_evaluation.json') for name in ('active','trial'))
    for value in (active,trial,active_group,trial_group):assert_bindings(value['source_hashes'])
    expected_active=['A20261120_REMOVE116123_WEAKER_THAN114710','A20261120_REMOVE114061_NEIGHBOR114710_ENTRY_QUALITY']
    assert active['selection_overrides_evaluation']['failed_selection_override_ids']==expected_active
    assert trial['selection_overrides_evaluation']['failed_selection_override_ids']==[source['source_id']]
    assert active['legacy_evaluation']['passes_all_author_constraints'] and trial['legacy_evaluation']['passes_all_author_constraints']
    assert active_group['all_input_checks_passed'] and trial_group['all_input_checks_passed']
    assert active_group['passes_current_review_gate'] and not trial_group['passes_current_review_gate']
    assert [r['price'] for r in trial_group['selected_historical_group_conflicts']]==[115750.0]
    assert active_group['snapshot_candidate_count']==trial_group['snapshot_candidate_count']==687
    runtime,protected=read(OUT/'runtime_before.json'),read(OUT/'protected_inputs.json')
    assert_bindings(runtime);assert_bindings(protected)
    stage,now=OUT.name,datetime.now(timezone.utc).isoformat()
    actions=[
        dict(id='local_group_quality_and_origin_contact_attribution',status='in_progress_concrete_path_gap_identified',
            task='Продолжить обобщённый отбор слабых локальных групп и качество их подтверждений. '
                 '90 597 автор исключил: мало касаний, очень локальный. Читайте local_context_review/report.json: '
                 'у контакта 28 января совпадают БСУ и реакционный бар, поэтому late-route его не рассматривает. '
                 'Нельзя просто заменить < на <=: сравнение до контакта ещё не знает новую БСУ. '
                 'Изучить отдельный причинно корректный путь после закрытия опорного бара, до следующего движения; '
                 'сопоставить с 88 560,1 и принятыми контрпримерами, не вводить ценовой чёрный список. '
                 'Исправление апрельской ошибки и собственная сила всех линий должны сохраниться.'),
        dict(id='rejected_group_reappearance_under_another_wick',status='required_validation_connected_engine_fix_remaining',
            task='Проверка group_review/evaluate.py теперь обязательна: J0242 ловится по датированным ordinary-контактам '
                 'и зеркальной паре при смене выбранного хвоста. Шесть текущих координат представляют это ядро; '
                 'в trial выбран 115 750, поэтому gate FAIL. Устранить ошибку качества самой группы, '
                 'а не скрывать цену. Расширить source contracts на остальные разборы; проверка всех 687 '
                 'кандидатов по одному контракту не означает проверку всех 385 объяснений. '
                 'Новые независимые подтверждения и смену классификации старых баров оценивать отдельно.'),
        dict(id='touch_LP_entry_quality_in_strength',status='remaining',
            task='Продолжить качество ТВХ по native_start_priority_20261120/next_quality_review/report.json. '
                 'Не задавать универсальное число касаний по ответу о 90 597; числовой одинаковый бонус '
                 'ранее восстановил 86 099 и вытеснил 85 211. Прежние разрешения локальных 114 710/100 688 сохраняются.'),
        dict(id='continue_full_level_and_training_work',status='remaining',
            task='После исправления отбора продолжить остальные уровни/монеты, отображение, сценарии, обучение '
                 'и доходность. Новых авторских вопросов сейчас нет; при неясном новом случае спрашивать.')]
    summary=dict(schema='author_and_historical_group_validation_summary_v1',
        active=dict(author_constraints_pass=False,failed_author_ids=expected_active,group_gate_pass=True,working_count=21),
        trial=dict(author_constraints_pass=False,failed_author_ids=[source['source_id']],group_gate_pass=False,
                   historical_group_conflict_prices=[115750.0],working_count=20),
        trial_adopted=False,scope='One historical group plus current v42 labels, not all385 semantic targets.',
        source_hashes={rel(OUT/n):sha(OUT/n) for n in ('active_author_evaluation_v42.json','trial_author_evaluation_v42.json',
            'group_review/active_evaluation.json','group_review/trial_evaluation.json')})
    save(OUT/'evaluation_summary.json',summary)
    progress=dict(id=stage,updated_utc=now,status='author90597_saved_group_gate_connected_algorithm_quality_remaining',
        report=f'{stage}/README.md',source_preferences=f'{stage}/source_preferences_v42.json',
        active_research_candidate=f'{ACTIVE.name}/candidate_confirmations',
        author_90597_working_excluded=True,author_question_closed=True,
        group_identity_validation_connected=True,group_sources_evaluated=1,candidates_evaluated_per_snapshot=687,
        active_group_gate_pass=True,trial_group_gate_pass=False,trial_group_conflict=115750.0,
        active_author_constraints_pass=False,trial_author_constraints_pass=False,
        active_working_count=21,reviewed_retained_count=19,reviewed_conditional_local_count=1,
        selection_engine_changed=False,model_retrained=False,profitability_recalculated=False,
        runtime_changed=[],runtime_file_count=len(runtime),frozen_source_count=len(protected),
        pending_author_questions=[],all385_semantically_reviewed=False,overall_goal_complete=False)
    save(OUT/'completion_report.json',progress);save(OUT/'next_actions.json',actions);save(OUT/'runtime_after.json',runtime)
    note=(
        'BTC, 20 ноября 2026: 90 597 исключён автором; вопрос закрыт, подключена проверка исторической группы.\n'
        f'Продолжение {stage}/README.md; актуальные предпочтения {stage}/source_preferences_v42.json. '
        'Прямой ответ: мало касаний и очень локальный уровень. Это не универсальный минимальный счётчик '
        'и не запрет остальных локальных 114 710/100 688. Активный код и снимок остаются '
        'author_touch_entry_quality_20261120/candidate_confirmations и confirmations_result. '
        'В активных 21 линиях 90 597 отсутствует; v42 всё ещё FAIL по прежним 116 123/114 061,7. '
        'Непринятый native_start_priority trial из 20 линий теперь FAIL также по явному исключению 90 597. '
        f'Новая обязательная проверка {stage}/group_review/evaluate.py сопоставляет ранее разобранные группы '
        'по датированным ordinary-хвостам и явной зеркальной паре, без ценового радиуса. '
        'Все 687 профилей обоих снимков проверены по одному контракту J0242: active PASS; trial FAIL '
        'по 115 750, которая возвращает отвергнутую 115 738,1. Контракт не переносится на 90 597, '
        '114 710 или 117 896,7. Это расширение проверки, не готовое улучшение алгоритма и не проверка '
        'всех 385 смысловых разборов. Изменившиеся роли старых баров не равны новым барным доказательствам; '
        'тождество исторического ядра не означает пожизненный запрет новой самостоятельной формации. '
        'Следующий конкретный разбор — origin-контакт 90 597 и общий отбор локальных групп: '
        'local_context_review/report.json. Простая замена строгого сравнения индексов недопустима без '
        'правильного момента доступности новой БСУ. Не спрашивать заново причины отказов 90 597, '
        'J0242/115 750, 116 123 и 114 061,7. Новых вопросов сейчас нет. '
        '194 торговых файла прежние; модели и доходность не пересчитаны, общая цель не завершена.\n')
    agents,handoff=ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    gate=f'{stage}/group_review/evaluate.py'
    for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/filename;state=read(path)
        assert state['current_level_research_candidate']==f'{ACTIVE.name}/candidate_confirmations'
        required=list(state.get('current_level_required_evaluators',[]))
        if gate not in required:required.append(gate)
        state.update(updated_utc=now,overall_goal_complete=False,latest_author90597_progress=progress,
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_preference_source=f'{stage}/source_preferences_v42.json',
            current_level_author_evaluation=f'{stage}/active_author_evaluation_v42.json',
            current_level_combined_author_evaluation=f'{stage}/active_author_evaluation_v42.json',
            current_level_author_evaluator_arguments=dict(preferences=f'{stage}/source_preferences_v42.json',
                preselection=f'{ACTIVE.name}/confirmations_result/preselection.json',
                snapshot=f'{ACTIVE.name}/confirmations_result/snapshot.json',
                working_selection=f'{ACTIVE.name}/confirmations_result/working_selection.json',
                symbol='BTCUSDT',interval='1d',preselection_offset=152),
            current_level_required_evaluators=required,current_level_group_coverage_evaluator=gate,
            current_level_group_coverage_evaluator_arguments={'--snapshot':f'{ACTIVE.name}/confirmations_result/snapshot.json',
                '--output':'<new-stage>/historical_group_evaluation.json'},
            current_level_group_coverage_evaluation=f'{stage}/group_review/active_evaluation.json',
            current_level_group_coverage_source_count=1,current_level_full_validation_summary=f'{stage}/evaluation_summary.json',
            current_level_unaccepted_evaluation=f'{stage}/trial_author_evaluation_v42.json',
            current_level_unaccepted_group_evaluation=f'{stage}/group_review/trial_evaluation.json',
            current_level_v42_constraints_pass=False,current_level_native_satisfies_all_current_constraints=False,
            current_level_author_reviewed_selection=f'{stage}/reviewed_selection.json',
            current_level_author_bar_review=f'{stage}/README.md',current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=[],current_level_pending_author_question=None,
            current_pending_author_level_review=dict(status='no_pending_questions',questions=f'{stage}/questions.json',
                pending_ids=[],independent_work_can_continue=True),
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution'):
                task.update(status='in_progress_local_quality_and_origin_attribution',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[])
        save(path,state)
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in (agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore')})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Saved v42, closed90597 question, required historical group gate; active code/runtime unchanged.')


if __name__=='__main__':main()
