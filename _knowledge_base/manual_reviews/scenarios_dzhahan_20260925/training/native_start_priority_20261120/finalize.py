"""Save tested causal mechanism and source conflict without adopting its selection."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    names=('controls_review/report.json','priority_review/report.json',
           'integration_review/scope_review.json','reclaim_scope_review/report.json',
           'scope_result/report.json','next_quality_review/report.json',
           'next_quality_review/new_level_source_review.json')
    counts={}
    for name in names:
        report=read(OUT/name)
        assert report['all_checks_passed'],name
        assert_bindings(report.get('source_hashes',{}))
        counts[name]=len(report.get('checks',{}))
    public=read(OUT/'public_result/verification.json')
    full=read(OUT/'integration_review/full_review.json')
    conflict=read(OUT/'next_quality_review/new_level_source_review.json')
    for report in (public,full,conflict):assert_bindings(report.get('source_hashes',{}))
    assert full['recommendation_accept_research'] is False
    assert conflict['recommendation_accept_research'] is False
    assert [k for k,v in public['checks'].items() if not v]==['author_catalog_areas_pass']
    assert full['reconciled_public_checks']['author_catalog_areas_pass']
    assert public['full_v41_pass'] and not public['failed_selection_override_ids']
    assert public['old_working']==21 and public['new_working']==20
    assert public['added']==[90597.0,115750.0]
    assert public['removed']==[90025.0,114061.7,116123.0]
    runtime,protected=read(OUT/'runtime_before.json'),read(OUT/'protected_inputs.json')
    assert_bindings(runtime);assert_bindings(protected)
    stage,now=OUT.name,datetime.now(timezone.utc).isoformat()
    pending=dict(id='BTC_90597_JAN28_2026_GROUP_ROLE',status='asked_waiting_author',
        price=90597.0,origin='High 2026-01-28 UTC',
        question='BTC 90 597: максимумы 13/22 декабря 2025 и 28 января 2026. Рабочий, локальный или исключить? Что решающее относительно 88 560,1?',
        chart=f'{stage}/new_level_review/BTC_90597_OHLC.png',
        independent_work_can_continue=True)
    actions=[
        dict(id='rejected_group_reappearance_under_another_wick',status='in_progress_source_identity_proved',
            task='Исправить возвращение ранее отвергнутой группы 115 738,1 под представителем 115 750. '
                 'Читать next_quality_review/new_level_source_review.json: одинаковые обычные контакты '
                 '266L/281L/286H и зеркало 266/286, J0242 hide_robot_level с причинами запиленный/внутри канала/нет реакции. '
                 'Не спрашивать причины повторно; переносить объяснение по общей группе, не произвольному ценовому радиусу '
                 'или чёрному списку. Расширить такую сверку по всем старым разборам; v41 PASS недостаточно. '
                 'Сохранить апрельское исправление и собственную силу всех 687 линий; затем повторить полный отбор.'),
        dict(id='touch_LP_entry_quality_in_strength',status='source_review_ready_numeric_ranking_remaining',
            task='Продолжить качество касаний/ТВХ по next_quality_review/report.json. '
                 'Различать геометрию ЛП, известность уровня в момент входа и результат сделки. '
                 'Не возвращать одинаковый бонус количества, восстановивший 86 099 и вытеснивший 85 211. '
                 'Причины отказа 116 123/114 061,7 и локальная роль 114 710 уже объяснены; '
                 'новое исключение этих цен в trial не доказывает полного воспроизведения авторского сравнения.'),
        dict(id='author_review_90597',status='waiting_author_independent_work_continues',
            task='Учесть ответ на вопрос BTC 90 597; до ответа не приписывать авторское одобрение или отказ.'),
        dict(id='continue_full_level_and_training_work',status='remaining',
            task='После исправления отбора продолжить остальные уровни/монеты с первичной базой и полным корпусом '
                 'исправлений, отображение, сценарии, обучение и доходность. Общая цель не завершена.')]
    progress=dict(id=stage,updated_utc=now,status='causal_mechanism_verified_full_selection_not_adopted_source_conflict',
        report=f'{stage}/README.md',active_research_candidate=f'{BASE.name}/candidate_confirmations',
        tested_candidate=f'{stage}/candidate_scope',tested_snapshot=f'{stage}/public_result/snapshot.json',
        tested_closed_bars=701,tested_candidates=687,active_working_count=21,tested_working_count=20,
        raw_geometry_unchanged=True,independent_strength_all687_unchanged=True,
        trial_Apr20_causal_gate_pass=True,active_Apr20_causal_gate_still_fails=True,
        trial_v41_pass=True,active_v41_pass=False,trial_matches_all_source_explanations=False,
        trial_added=public['added'],trial_removed=public['removed'],
        full_run_seconds=public['seconds'],fresh_PN_calls=len(public['PN_calls']),
        verification_reports=counts,source_conflict='J0242 rejected115738.1 group reappears as115750',
        candidate_adopted=False,numeric_touch_LP_ranking_completed=False,
        model_retrained=False,profitability_recalculated=False,runtime_changed=[],
        runtime_file_count=len(runtime),frozen_source_count=len(protected),
        pending_author_questions=[pending['id']],all385_semantically_reviewed=False,overall_goal_complete=False)
    save(OUT/'completion_report.json',progress)
    save(OUT/'next_actions.json',actions)
    save(OUT/'questions.json',dict(pending=[pending],not_reasked=['J0242_115738_group','116123_rejection','114061_rejection','114710_local_role']))
    save(OUT/'runtime_after.json',runtime)
    note=(
        'BTC, 20 ноября 2026: причинное исправление проверено; полный новый отбор не принят.\n'
        f'Продолжение {stage}/README.md. Активный research остаётся {BASE.name}/candidate_confirmations '
        'и confirmations_result; предпочтения v41 прежние. Новый candidate_scope исправляет ошибочную '
        'привязку апрельского роста к 83 774,3, сохраняет подтверждения 74 900/117 896,7 и независимую '
        'силу всех 687 линий. Полный свежий 701 D1+ПН: raw/PN/catalog и own scores прежние; '
        'trial 21→20, добавлены 90 597/115 750, исключены 90 025/114 061,7/116 123; trial v41 PASS. '
        'Но первичный J0242 уже отвергает группу 115 738,1 как запиленную/внутри канала/без реакции. '
        '115 750 использует те же контакты 266L/281L/286H и зеркало 266/286; смена хвоста не отменяет '
        'объяснение автора. Это выявлено сверкой старого разбора, а не новой отрицательной меткой. '
        'Не спрашивать повторно про эту группу; source-review отдельно сохраняет not-verbatim caveat. '
        'Из-за этого кандидат не принят, активный causal gate и два active v41 FAIL пока остаются. '
        'В trial 116 123 снят через границу 114 825,7, а 114 061,7 — соседством с 115 750: это не '
        'завершённое авторское сравнение с 114 710. Исходный FAIL старого reader каталога сохранён '
        'и отдельно сверён по уже подтверждённым aliases и PN-held schema. '
        'Далее устранить возвращение отвергнутой группы, расширить сверку групп по всему корпусу '
        'и продолжить качество ТВХ без произвольных весов. Единственный новый вопрос — 90 597 '
        '(High 28 января 2026, группа максимумов 13/22 декабря 2025) относительно 88 560,1; '
        'график и вопрос в questions.json. Ожидание не блокирует независимую работу. '
        '194 торговых файла прежние; модели и доходность не пересчитаны, общая цель не завершена.\n')
    agents,handoff=ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for filename in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/filename;state=read(path)
        assert state['current_level_research_candidate']==f'{BASE.name}/candidate_confirmations'
        state.update(updated_utc=now,overall_goal_complete=False,latest_native_start_priority_progress=progress,
            current_level_unaccepted_candidate=f'{stage}/candidate_scope',
            current_level_unaccepted_working_selection=f'{stage}/public_result/working_selection.json',
            current_level_unaccepted_evaluation=f'{stage}/public_result/author_evaluation_v41.json',
            current_level_unaccepted_candidate_review=f'{stage}/integration_review/full_review.json',
            current_level_latest_causal_trial=f'{stage}/public_result/causal_credit_acceptance.json',
            current_level_latest_causal_trial_decision=f'{stage}/integration_review/full_review.json',
            current_level_latest_causal_trial_scope='full701_raw687_causal_PASS_selection_not_adopted_J0242_group_conflict',
            current_level_native_causal_fix_completed=False,
            current_level_native_causal_fix_tested_not_adopted=True,
            current_level_author_bar_review=f'{stage}/README.md',
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=[pending],current_level_pending_author_question=pending,
            current_pending_author_level_review=dict(status='one_question_waiting_independent_work_continues',
                questions=f'{stage}/questions.json',pending_ids=[pending['id']],independent_work_can_continue=True),
            current_level_selection_hypothesis_status='active_unchanged_trial_causal_fixed_prior_rejected_group_returned',
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        state.setdefault('current_level_rejected_experiments',[]).append(dict(
            candidate=f'{stage}/candidate_scope',report=f'{stage}/integration_review/full_review.json',
            reason='Causal gate corrected and v41 passes, but old rejected group115738.1 returns as115750; not adopted.'))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution'):
                task.update(status='in_progress_causal_trial_source_group_conflict',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[pending['id']])
        save(path,state)
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        (agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore')})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Saved causal progress and old-source conflict; active candidate unchanged; one new author question.')


if __name__=='__main__':main()
