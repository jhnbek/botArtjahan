"""Activate a verified partial research fix while retaining the 114710 failure."""
from datetime import datetime,timezone
from pathlib import Path
from prepare import OUT,T,ROOT,BASE,PREVIOUS,read,save,sha,rel


def main():
    assert not (OUT/'completion_report.json').exists()
    public=read(OUT/'public_report.json')
    assert public['all_regression_checks_passed'] and public['audit_changed']==[63770.0]
    assert public['after_working_count']==19 and public['remaining_author_failures']==[
        'A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION']
    reports=[OUT/'public_report.json',OUT/'source_review/report.json',
             OUT/'independent_review/verification.json',OUT/'independent_review/review.json',
             OUT/'mechanism_review/review.json']
    assert read(OUT/'independent_review/review.json')['approved_for_research_candidate']
    for path in reports:
        report=read(path)
        if 'all_checks_passed' in report:assert report['all_checks_passed'],path
        for source,digest in report.get('source_hashes',{}).items():
            assert sha(ROOT/source)==digest,source
    for filename in ['protected_inputs.json','runtime_before.json']:
        assert all(sha(ROOT/p)==h for p,h in read(OUT/filename).items())
    evaluation=read(OUT/'result/author_evaluation.json')
    save(OUT/'legacy_author_evaluation.json',evaluation['legacy_evaluation'])
    selected=read(OUT/'result/working_selection.json')
    expected=[r for r in selected['selection'] if not(r['price']==114710.0 and r['bsu_time'][:10]=='2025-07-25')]
    assert len(expected)==18 and all(r['price']!=63770 for r in selected['selection'])
    save(OUT/'author_reviewed_working_view.json',dict(
        schema='author_exclusion_review_view_not_automatic_model_output_v1',as_of_ms=selected['as_of_ms'],
        selection=expected,selection_count=18,native_selection_count=19,
        derived_from_author_labels_not_model_prediction=True,runtime_input=False,
        remaining_native_mismatch=114710.0,automatically_resolved_working_exclusion=63770.0,
        all_remaining_exact_quotes_author_approved=False,
        source_hashes={rel(p):sha(p) for p in [OUT/'result/working_selection.json',
            OUT/'source_preferences_v36.json',PREVIOUS/'author_reply.json',OUT/'author_reply.json']}))
    save(OUT/'selection_coverage.json',dict(
        native_selected_count=19,prior_role_group_or_permission_coverage=18,
        selected_despite_explicit_author_exclusion=[114710.0],
        formerly_unlabelled63770_now_author_rejected_and_automatically_removed=True,
        exact_price_or_mandatory_selection_approval_not_inferred=True,
        source_hashes={rel(p):sha(p) for p in [OUT/'result/working_selection.json',
            OUT/'source_preferences_v36.json',T/'bar_quality_review_20261027/coverage_review/review.json']}))
    message=(
        'Продолжение author_neighbor_chop_20261029. Автор уточнил:88560,1 исключается из-за90025 '
        '(только этот сосед);63770 исключается из-за распила и отсутствия реакции4июня–17августа2026. '
        'Год2026 подтверждён отдельно, исходное написание2025 сохранено. Все текущие вопросы закрыты. '
        'source_preferences_v36.json сохраняет рабочие отказы без удаления геометрии/касания. '
        'Включён проверенный исследовательский candidate: исправлен прежний обход проверки текущего '
        'качества старым held-limit/clean-hold доказательством только для слабого собственного '
        'зеркального допуска без самостоятельного сильного основания. Подтверждённый последующий '
        'собственный распил больше не забывается просто по истечении40 баров; новое самостоятельное '
        'удержание может восстановить допуск. Старые реакции, роли,ATR,баллы и общий порог40 не изменены. '
        'Полный публичный прогон701D1:687raw и баллы прежние;20→19 рабочих линий, удалён только63770, '
        'изменён только его audit. Подтверждённые роли71805/97963 сохранены. Общий v36 ещё НЕ проходит: '
        'остаётся выбор114710 против подтверждённого отказа автора; это единственная оставшаяся '
        'проверяемая ошибка рабочего выбора. Проверка ролей имеет false только для общего '
        'existing_author_working_constraints_pass из-за этого114710, не из-за потери роли. '
        'author_reviewed_working_view.json содержит18 после известного ручного исключения114710; '
        'не выдавать этот вид за автоматический результат19. Следующее: автоматическое соседство114710 '
        'с ОБОИМИ111968/117896,7 и приоритет90025 над88560,1; затем остальные группы. '
        'Не менять моментATR или численные веса только ради этих случаев, не вводить blacklistцен '
        'и общий запрет всех распилов. Отменённые3,5% не возвращать; подтверждённое<1D1ATR сохраняется. '
        'Торговая модель/runtime не заменены, доходность не пересчитана, общая задача не завершена.')
    marker='BTC, 29 октября 2026: исправлено возвращение 63 770 после старого распила.'
    for filename in ['AGENTS.md','TRAINING_HANDOFF.md']:
        path=ROOT/filename;text=path.read_text(encoding='utf-8-sig');assert marker not in text
        if filename=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+message+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+message+'\n\n'+text
        path.write_text(text,encoding='utf-8')
    progress=dict(id=OUT.name,updated_utc=datetime.now(timezone.utc).isoformat(),
        status='verified_partial_research_fix63770_active_remaining114710',report=OUT.name+'/README.md',
        candidate=OUT.name+'/candidate',result=OUT.name+'/result',preferences=OUT.name+'/source_preferences_v36.json',
        working_count=19,previous_working_count=20,automatically_removed=[63770.0],
        remaining_author_mismatches=[114710.0],all_author_constraints_pass=False,
        source_typed_roles_preserved=True,pending_questions=0,research_candidate_activated=True,
        production_promoted=False,model_retrained=False,profitability_recalculated=False,overall_goal_complete=False)
    for filename in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        state=read(T/filename)
        assert state['current_level_research_candidate']=='foundation_quality_20261027/candidate'
        state.update(updated_utc=progress['updated_utc'],current_next_action=message,
            current_level_research_candidate=progress['candidate'],current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=OUT.name+'/result/snapshot.json',
            current_level_working_selection=OUT.name+'/result/working_selection.json',
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_native_satisfies_all_current_constraints=False,
            current_author_reviewed_level_view=OUT.name+'/author_reviewed_working_view.json',
            current_level_selected_author_coverage=OUT.name+'/selection_coverage.json',
            current_level_source_typed_role_evaluation=OUT.name+'/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_role_evaluator_arguments={
                '--snapshot':OUT.name+'/result/snapshot.json','--preselection':OUT.name+'/result/preselection.json',
                '--working-evaluation':OUT.name+'/result/author_evaluation.json','--output-dir':OUT.name+'/role_evaluation'},
            current_level_role_geometric_checks_pass=True,
            current_level_role_report_remaining_false_check='existing_author_working_constraints_pass',
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None,current_level_pending_author_questions=[],
            current_pending_author_level_review=dict(status='all_current_questions_answered',
                questions=OUT.name+'/questions.json',pending_ids=[],independent_work_can_continue=True),
            current_level_neighbor_relation_supervision=OUT.name+'/author_reply.json',
            current_level_neighbor_relation_sources=[OUT.name+'/author_reply.json',
                PREVIOUS.name+'/author_114710_both_neighbors.json'],
            current_level_held_salience_clock_review=OUT.name+'/independent_review/verification.json',
            current_level_held_salience_mechanism_review=OUT.name+'/mechanism_review/review.json',
            current_level_selection_hypothesis_status=progress['status'],latest_author_neighbor_chop_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),overall_goal_complete=False)
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                                 'audit_independent_or_combined_level_foundations',
                                 'causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message,latest_report=progress['report'],
                    latest_research_progress=progress,pending_author_questions=[])
        save(T/filename,state)
    path=ROOT/'.gitignore';text=path.read_text(encoding='utf-8');rule='!/'+rel(OUT)+'/**/*.py'
    if rule not in text:path.write_text(text.rstrip()+'\n'+rule+'\n',encoding='utf-8')
    for filename in ['protected_inputs.json','runtime_before.json']:
        assert all(sha(ROOT/p)==h for p,h in read(OUT/filename).items())
    save(OUT/'completion_report.json',dict(
        all_regression_checks_passed=True,all_author_constraints_pass=False,progress=progress,
        protected_input_file_count=len(read(OUT/'protected_inputs.json')),
        runtime_unchanged_file_count=len(read(OUT/'runtime_before.json')),
        verified_report_hashes={rel(p):sha(p) for p in reports},
        current_state_hashes={rel(p):sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',
                                                    T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Verified research63770 fix activated:19 working;114710 remains unresolved; runtime unchanged.')


if __name__=='__main__':main()
