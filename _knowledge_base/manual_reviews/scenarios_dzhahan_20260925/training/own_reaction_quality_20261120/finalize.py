"""Checkpoint a verified clock fix without claiming the author-quality task done."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'completion_report.json').exists()
    reports=('result/verification.json','public_result/verification.json','integration_verification.json',
             'clock_review/report.json','episode_review/report.json','source_review/report.json',
             'next_level_review/report.json')
    checks={}
    for name in reports:
        report=read(OUT/name)
        assert report['all_checks_passed'],name
        assert_bindings(report.get('source_hashes',{}))
        checks[name]=len(report.get('checks',{}))
    evaluation=read(OUT/'candidate_author_evaluation_v40.json')
    assert evaluation['legacy_evaluation']['passes_all_author_constraints']
    assert evaluation['selection_overrides_evaluation']['failed_selection_override_ids']==['A20261120_REMOVE116123_WEAKER_THAN114710']
    assert not evaluation['passes_all_author_constraints']
    assert_bindings(evaluation['source_hashes'])
    runtime,protected=read(OUT/'runtime_before.json'),read(OUT/'protected_inputs.json')
    assert_bindings(runtime)
    assert_bindings(protected)
    pending=read(OUT/'questions.json')['pending']
    stage,now=OUT.name,datetime.now(timezone.utc).isoformat()
    actions=[
        dict(id='correct_own_reaction_quality_116123_114710',status='awaiting_october_role_explanation_parallel_work_possible',
            task='Уточнить роль собственных октябрьских касаний116123 по отправленному барному графику. '
                 'Авторское исключение116123 и локальный114710 уже подтверждены. Не повторять итог; '
                 'вопрос только о том, поздние реакции усиливают недостаточный уровень или неверно приписаны ему. '
                 'Общего численного фильтра качества из базы не следует. Не возвращать чужие маски/обязательныйПН '
                 'и не подбирать веса/blacklist ради этого примера.'),
        dict(id='review_114061_own_holding_and_reaction',status='question_sent_awaiting_author_role',
            task='Разобрать114061.7 Low4Aug2025, свои касанияAug4/Aug7 иOct21. Различать историческую группу '
                 'и единый эпизод реакции. Прежний blanket own-chop reset отвергнут, непрерывность удержания '
                 'отменена автором. Проверить ответ автора/вопрос вnext_level_review прежде новых изменений.'),
        dict(id='continue_full_level_and_training_work',status='in_progress',
            task='После собственных реакций продолжить апрельскую ошибку83774.3, остальные уровни и монеты '
                 'по всему корпусу авторских исправлений и первичной базе. Затем общий пересчёт, отображение, '
                 'перенос в сценарии, переобучение и доходность. Очень хорошуюТВХ для локального114710 '
                 'не превращать в произвольный числовой порог или безусловное разрешение входа.')]
    progress=dict(id=stage,updated_utc=now,status='clock_fix_verified_author_reaction_quality_remaining',
        report=f'{stage}/README.md',research_candidate=f'{stage}/candidate',
        source_preferences=f'{PREV.name}/source_preferences_v40.json',
        public_snapshot=f'{stage}/public_result/snapshot.json',checks=checks,
        tested_closed_bars=701,tested_candidates=687,working_count=21,
        availability_only_changed_prices=[114710.0],all_scores_and_decisions_preserved=True,
        native_passes_current_v40=False,native_relative_strength_order_correct=False,
        new_numeric_threshold=False,model_retrained=False,profitability_recalculated=False,
        runtime_changed=[],runtime_file_count=len(runtime),frozen_source_count=len(protected),
        pending_author_questions=[q['id'] for q in pending],all385_semantically_reviewed=False,
        overall_goal_complete=False)
    save(OUT/'completion_report.json',progress)
    save(OUT/'next_actions.json',actions)
    save(OUT/'runtime_after.json',runtime)
    note=(
        'BTC, 20 ноября 2026: исправлены часы допуска реакции; качество сравнения ещё требует работы.\n'
        f'Продолжение {stage}/README.md; исследовательский candidate и public_result этого этапа. '
        'Предпочтения остаютсяv40 изauthor_116123_rejection_20261120. Если реакция принимается по '
        'поздней clean_limit_group/reinforced_round_origin, её доступность не может предшествовать '
        'этому доказательству; физический конец сохраняется отдельно. Для114710 конец27Jul2025, '
        'доступность после закрытия17Sep2025. Общий код не содержит целевых цен/дат; пороги и веса прежние. '
        'Все687 кандидатов и свежий полный701D1+PN пересчитаны: только clocks114710 и зависимых evidence '
        'изменились; 21линия, все баллы, геометрия и каталог прежние. Независимый clock_review24/24PASS. '
        'v40 по-прежнемуFAIL только116123; новые часы не исправляют качество поздних октябрьских реакций. '
        'Исключение116123/локальность114710 уже решены, не повторять их. Новый вопрос только о собственной '
        'роли касаний13/28Oct2025: см.questions.json иepisode_review/episode_comparison.png. '
        'По114061.7 отдельно проверитьnext_level_review и очередь вопросов. Не возвращать отклонённый '
        'generic own-chop reset, чужие маски при сравнении или непрерывное удержание. '
        f'{len(runtime)} runtime-файла прежние, обучение/доходность не пересчитаны; общая цель не завершена.\n')
    agents=ROOT/'AGENTS.md'
    first,rest=agents.read_text(encoding='utf-8').split('\n',1)
    agents.write_text(first+'\n\n'+note+'\n'+rest.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(note+'\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path=T/name
        state=read(path)
        assert state['current_level_research_candidate']==f'{BASE.name}/candidate'
        state.update(updated_utc=now,overall_goal_complete=False,
            latest_reaction_availability_progress=progress,
            previous_level_research_candidate=state['current_level_research_candidate'],
            current_level_research_candidate=f'{stage}/candidate',
            current_level_experimental_candidate=f'{stage}/candidate',
            current_level_research_snapshot=f'{stage}/public_result/snapshot.json',
            current_level_working_selection=f'{stage}/public_result/working_selection.json',
            current_level_author_evaluation=f'{stage}/candidate_author_evaluation_v40.json',
            previous_level_combined_author_evaluation=state.get('current_level_combined_author_evaluation'),
            current_level_combined_author_evaluation=f'{stage}/candidate_author_evaluation_v40.json',
            current_level_inherited_role_and_area_reports_scope='Unchanged geometry, catalog, scores and selected prices verified here; historical role/area report paths retained, not claimed freshly rerun.',
            current_level_strength_comparison_code=f'{stage}/candidate/engine/independent_strength.py',
            current_level_runtime_guard_baseline=f'{stage}/runtime_after.json',
            current_level_reaction_availability_review=f'{stage}/clock_review/report.json',
            current_level_author_bar_review=f'{stage}/README.md',
            current_level_author_bar_questions=f'{stage}/questions.json',
            current_level_pending_author_questions=[q['id'] for q in pending],
            current_level_pending_author_question=pending[0]['id'] if pending else None,
            current_level_v40_constraints_pass=False,current_level_native_satisfies_all_current_constraints=False,
            current_level_selection_hypothesis_status='reaction_clock_fixed_own_quality_regression_pending',
            current_next_action=actions[0]['task'],current_next_actions=actions,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations','causal_channel_accumulation_reaction_attribution'):
                task.update(status='in_progress_own_reaction_quality_comparison',latest_progress=progress,
                    latest_report=f'{stage}/README.md',current_next_action=actions[0]['task'],
                    current_remaining_work=actions,pending_author_questions=[q['id'] for q in pending])
        save(path,state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'state_after_hashes.json',{rel(p):sha(p) for p in
        (agents,handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore')})
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'})
    print('Clock fix checkpointed; author quality regression remains; pending',progress['pending_author_questions'])


if __name__=='__main__':main()
