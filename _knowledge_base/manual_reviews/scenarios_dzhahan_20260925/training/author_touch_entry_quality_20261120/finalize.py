"""Persist direct feedback and verified evidence, without promoting rejected scores."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    reports=('source_review/report.json','contact_review/report.json',
             'evaluator_review/report.json','feature_review/report.json',
             'confirmations_result/verification.json','next_task_83774/report.json',
             'next_task_priority/report.json','next_task_priority/implementation_plan.json',
             'entry_availability_review/report.json')
    checks={}
    for name in reports:
        report=read(OUT/name)
        assert report['all_checks_passed'],name
        assert_bindings(report.get('source_hashes',{}))
        checks[name]=len(report.get('checks',{}))
    evaluation=read(OUT/'confirmations_author_evaluation_v41.json')
    failures=['A20261120_REMOVE116123_WEAKER_THAN114710',
              'A20261120_REMOVE114061_NEIGHBOR114710_ENTRY_QUALITY']
    assert evaluation['legacy_evaluation']['passes_all_author_constraints']
    assert evaluation['selection_overrides_evaluation']['failed_selection_override_ids']==failures
    assert not evaluation['passes_all_author_constraints']
    assert_bindings(evaluation['source_hashes'])
    assert not read(OUT/'numeric_trial_decision.json')['promote_numeric_trial']
    assert read(OUT/'questions.json')['pending']==[]
    assert len(read(OUT/'questions.json')['resolved'])==2
    prefs,old=read(OUT/'source_preferences_v41.json'),read(PREFS)
    assert prefs['preferences']==old['preferences']
    reviewed=read(OUT/'reviewed_selection.json')
    assert reviewed['reviewed_retained_working_count']==19
    assert not reviewed['is_recomputed_algorithm_output']
    runtime,protected=read(OUT/'runtime_before.json'),read(OUT/'protected_inputs.json')
    assert_bindings(runtime)
    assert_bindings(protected)
    stage,now=OUT.name,datetime.now(timezone.utc).isoformat()
    actions=[
        dict(id='native_causal_credit_83774_with_closed_priority',status='in_progress_closed_prefix_contrasts_checked',
            task='Продолжить распределение апрельской реакции83774,3 в исходном отборе отдельно от собственной силы. '
                 'Сначала читать next_task_83774 и next_task_priority, включая implementation_plan.json. '
                 'Сравнивать основания, известные до движения; '
                 'будущую85211,1 не подставлять в апрель,85150 не выдавать за ту же точную линию. '
                 'Проверить общий механизм и прежние контрпримеры, не возвращать отвергнутый qualified-boundary '
                 'или own-chop reset без исправления причины регрессии.'),
        dict(id='touch_LP_entry_quality_in_strength',status='evidence_connected_numeric_ranking_unresolved',
            task='Учесть каждый собственный контакт и ЛП в полезности уровня вместе с качеством основания и ТВХ. '
                 'Признаки уже доступны всем687 профилям; простой равный числовой бонус отвергнут из-за86099/85211. '
                 'Отделять исторический ЛП от входа, доступного на известном в тот момент уровне, и от исхода сделки. '
                 'Сначала читать entry_availability_review. Не обрезать историю автоматически по техническойБСУ '
                 'или началу рабочего окна; отличать полную ретроспективную геометрию от доказанного обнаружения '
                 'линии тогда. Не подбирать веса или blacklist ради116123/114061. Причины их отказа уже объяснены.'),
        dict(id='continue_full_level_and_training_work',status='remaining',
            task='Продолжить остальные уровни и монеты по полному корпусу авторских исправлений с первичной базой, '
                 'затем полный пересчёт, отображение, перенос в сценарии, обучение и доходность. '
                 '114710 остаётся условным локальным ориентиром; очень хорошаяТВХ пока не имеет численного определения.')]
    progress=dict(id=stage,updated_utc=now,status='author_answers_saved_confirmation_features_verified_ranking_remaining',
        report=f'{stage}/README.md',research_candidate=f'{stage}/candidate_confirmations',
        source_preferences=f'{stage}/source_preferences_v41.json',
        public_snapshot=f'{stage}/confirmations_result/snapshot.json',checks=checks,
        tested_closed_bars=701,tested_candidates=687,working_count=21,
        confirmation_profile_window_bars=549,full_history_discovery_at_each_LP_proved=False,
        reviewed_retained_count=19,reviewed_conditional_local_count=1,
        evidence_features_connected=True,numeric_ranking_changed=False,
        rejected_numeric_trial=f'{stage}/numeric_trial_decision.json',
        all_previous_scores_and_decisions_preserved=True,legacy_constraints_pass=True,
        native_passes_current_v41=False,failed_author_override_ids=failures,
        next_native_causal_task_started=True,native_causal_fix_completed=False,
        model_retrained=False,profitability_recalculated=False,
        runtime_changed=[],runtime_file_count=len(runtime),frozen_source_count=len(protected),
        pending_author_questions=[],all385_semantically_reviewed=False,overall_goal_complete=False)
    save(OUT/'completion_report.json',progress)
    save(OUT/'next_actions.json',actions)
    save(OUT/'runtime_after.json',runtime)
    note=(
        'BTC, 20 ноября 2026: касания и ЛП подтверждают уровень; оба новых вопроса закрыты.\n'
        f'Продолжение {stage}/README.md; текущий research candidate_confirmations и confirmations_result. '
        'Предпочтенияv41. Каждый контакт усиливает существующий уровень; ЛП подтверждает способность датьТВХ. '
        'Это не новаяБСУ из хвоста и не доказанный прибыльный исход.116123 остаётся исключён,114061,7 тоже '
        'исключён в пользу условного локального114710; причины повторно не спрашивать. '
        'Всем687 профилям добавлены отдельные own-touch/LP признаки с контролем закрытости/времени; LP2 одинпаттерн. '
        'Свежий701D1+PN: прежние поля/баллы/геометрия/каталог/21линия сохранены. Числовой равный бонус отвергнут: '
        'вернул86099 и вытеснил85211. Числовое включение подтверждений вранжирование НЕ завершено. '
        'v41FAIL по116123/114061,7; прежние ограниченияPASS. Авторский список19+условный114710 — разметка, '
        'не результат исправленного отбора. Использовать stage-local evaluator_review/evaluate_working_targets.py '
        'с поддержкойJSON Pointer массивов. Следующая задача уже начата: native causal83774,3 отдельно от ownstrength, '
        'контрасты на закрытых срезах до роста. Будущая85211,1 недоступна вапреле; историческая85150 — отдельнаялиния. '
        'entry_availability_review отделяет паттерны от доказанной доступности уровня; не отсекать историю просто '
        'поиндексуБСУ. Вопросовавтору сейчаснет. '
        f'{len(runtime)} торговых файлов прежние; модели/доходность не пересчитаны, общаяцель незавершена.\n')
    agents,handoff=ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==f'{PREV.name}/candidate'
        evaluator=f'{stage}/evaluator_review/evaluate_working_targets.py'
        required=list(state.get('current_level_required_evaluators',[]))
        required=[evaluator if item==state.get('current_level_author_evaluator') else item for item in required]
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_touch_entry_quality_progress=progress,
            previous_level_research_candidate=state['current_level_research_candidate'],
            previous_level_combined_author_evaluation=state.get('current_level_combined_author_evaluation'),
            current_level_preference_source=f'{stage}/source_preferences_v41.json',
            current_level_research_candidate=f'{stage}/candidate_confirmations',
            current_level_experimental_candidate=f'{stage}/candidate_confirmations',
            current_level_research_snapshot=f'{stage}/confirmations_result/snapshot.json',
            current_level_working_selection=f'{stage}/confirmations_result/working_selection.json',
            current_level_author_evaluation=f'{stage}/confirmations_author_evaluation_v41.json',
            current_level_combined_author_evaluation=f'{stage}/confirmations_author_evaluation_v41.json',
            current_level_author_evaluator=evaluator,current_level_required_evaluators=required,
            current_level_author_evaluator_arguments=dict(
                preferences=f'{stage}/source_preferences_v41.json',
                preselection=f'{stage}/confirmations_result/preselection.json',
                snapshot=f'{stage}/confirmations_result/snapshot.json',
                working_selection=f'{stage}/confirmations_result/working_selection.json',
                symbol='BTCUSDT',interval='1d',preselection_offset=152),
            current_level_inherited_role_and_area_reports_scope='Exact equality of old audit fields, geometry, catalog, scores and selection verified by fresh full701 run; historical role/area reports retained, not freshly rerun.',
            current_level_strength_comparison_code=f'{stage}/candidate_confirmations/engine/independent_strength.py',
            current_level_touch_entry_evidence_code=f'{stage}/candidate_confirmations/engine/touch_entry_strength.py',
            current_level_touch_entry_review=f'{stage}/feature_review/report.json',
            current_level_LP_entry_availability_review=f'{stage}/entry_availability_review/report.json',
            current_level_native_causal_priority_review=f'{stage}/next_task_priority/report.json',
            current_level_native_causal_fix_completed=False,
            current_level_author_reviewed_selection=f'{stage}/reviewed_selection.json',
            current_level_author_reviewed_selection_is_model_output=False,
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_level_author_bar_review=f'{stage}/README.md',
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=[],current_level_pending_author_question=None,
            current_pending_author_level_review=dict(status='no_pending_questions',questions=f'{stage}/questions.json',
                pending_ids=[],independent_work_can_continue=True),
            current_level_v41_constraints_pass=False,current_level_native_satisfies_all_current_constraints=False,
            current_level_all_working_author_approved=False,
            current_level_selection_hypothesis_status='own_confirmation_evidence_added_numeric_ranking_unresolved',
            current_level_unaccepted_candidate=f'{stage}/candidate',
            current_level_unaccepted_working_selection=f'{stage}/result/working_selection.json',
            current_level_unaccepted_evaluation=f'{stage}/candidate_author_evaluation_v41.json',
            current_level_unaccepted_candidate_review=f'{stage}/numeric_trial_decision.json',
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        state.setdefault('current_level_rejected_experiments',[]).append(dict(
            candidate=f'{stage}/candidate',report=f'{stage}/numeric_trial_decision.json',
            scope='uniform_uncapped_ordinary_and_LP_bonus',
            reason='Restores rejected86099 and displaces85211; two current author failures remain.'))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution'):
                task.update(status='in_progress_confirmation_quality_and_native_causal_priority',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[])
        save(path,state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        (agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore')})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Saved v41 and evidence-only candidate;21 automatic/19 reviewed;2 author failures;next causal task started.')


if __name__=='__main__':main()
