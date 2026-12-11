"""Activate only the verified research termination fix and checkpoint remaining work."""
from datetime import datetime, timezone
from prepare import OUT,T,ROOT,BASE,AUTH,read,save,sha,rel


def main():
    report_paths=[OUT/'public_report.json',OUT/'role_evaluation/report.json',
        OUT/'reaction_review/review.json',OUT/'reaction_review/integration_review.json',
        OUT/'contrast_review/report.json']
    for path in report_paths:
        report=read(path)
        assert report['all_checks_passed'],path
        for source,digest in report.get('source_hashes',{}).items():
            assert sha(ROOT/source)==digest,source
    for name in ('runtime_before.json','active_inputs_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items()),name
    public=read(OUT/'public_report.json')
    assert public['working_after']==20 and not public['raw_changed']
    assert not public['audit_changed'] and not public['score_changed']
    evaluation=read(OUT/'result/author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    save(OUT/'legacy_author_evaluation.json',evaluation['legacy_evaluation'])
    message=(
        'Проверенный исследовательский кандидат: foundation_quality_20261027/candidate, результат result. '
        'Исправлена потеря уже закрытого условия завершения старой реакции при смене собственного ЛП '
        'на распил. Сохраняется только доказанное прежнее завершение при двух одновременно известных '
        'событиях; общий cutoff после распила, изменение ordinary-role или математики движения не вводятся. '
        'Полный контекст передан также в origin_evidence и prior_original_foundations для свежего ретеста. '
        'Полный прогон 701 D1: все 687 профилей/баллов/audit и 20 рабочих уровней прежние, v34 и роли '
        '71805/97963 проходят. Отдельное восстановленное касание 62810/13 августа больше не получает '
        'ошибочные 13,92 ATR после распила 16–17 августа; в прежнем активном наборе это касание не '
        'участвовало в расчёте, поэтому не выдавать исправление за улучшение доходности. '
        'Оценка силы оснований внутри накопления остаётся открытой: J53/88560,1 и 83755,3 по-прежнему '
        'нельзя возвращать перестановкой соседей. Общий cap на чужой ПН-границе и обязательная вторая '
        'сильная реакция источниками не подтверждены. Далее самостоятельная сила и принадлежность '
        'движения, затем восстановление контактов/отбор соседей и остальные группы уровней. '
        'Ответ по 62810 и прежние вопросы закрыты; новых вопросов нет. Подтверждённый порог 1 авторского '
        'D1 ATR сохраняется, 59081 исключён в пользу 58042. Торговая модель/runtime не заменены, '
        'доходность не пересчитана, общее обучение не завершено.')
    marker='BTC, 27 октября 2026: foundation_quality_20261027 — сохранено прежнее завершение реакции.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+message+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+message+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id=OUT.name,status='verified_research_prior_termination_fix_active_general_quality_remaining',
        updated_utc=datetime.now(timezone.utc).isoformat(),report=OUT.name+'/README.md',
        candidate=OUT.name+'/candidate',result=OUT.name+'/result',
        preferences=AUTH.name+'/source_preferences_v34.json',
        raw_count=687,working_count=20,active_scores_changed=False,
        scoped_restored_contact_termination_fixed=True,late_contact_admission_not_activated=True,
        pending_questions=0,production_promoted=False,model_retrained=False,
        profit_evaluated=False,overall_goal_complete=False)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name)
        state.update(updated_utc=progress['updated_utc'],current_next_action=message,
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=OUT.name+'/result/snapshot.json',
            current_level_working_selection=OUT.name+'/result/working_selection.json',
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_source_typed_role_evaluation=OUT.name+'/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_role_evaluator_arguments={
                '--snapshot':OUT.name+'/result/snapshot.json',
                '--preselection':OUT.name+'/result/preselection.json',
                '--working-evaluation':OUT.name+'/result/author_evaluation.json',
                '--output-dir':OUT.name+'/role_evaluation'},
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=AUTH.name+'/questions.json',
            current_level_pending_author_question=None,
            current_level_full_contact_context=OUT.name+'/context_inventory.json',
            current_level_reaction_termination_review=OUT.name+'/reaction_review/integration_review.json',
            current_level_foundation_quality_contrasts=OUT.name+'/contrast_review/report.json',
            current_level_selection_hypothesis_status='verified_causal_termination_fix_general_quality_remaining',
            latest_foundation_quality_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                                 'audit_independent_or_combined_level_foundations',
                                 'causal_channel_accumulation_reaction_attribution'):
                task.update(current_next_action=message,latest_report=progress['report'],
                    latest_research_progress=progress)
                if task['id']=='causal_channel_accumulation_reaction_attribution':
                    task['status']='in_progress_prior_termination_fixed_general_quality_remaining'
        save(T/name,state)
    p=ROOT/'.gitignore';text=p.read_text(encoding='utf-8');rule='!/'+rel(OUT)+'/**/*.py'
    if rule not in text:p.write_text(text.rstrip()+'\n'+rule+'\n',encoding='utf-8')
    save(OUT/'completion_report.json',dict(all_checks_passed=True,progress=progress,
        verified_reports={rel(p):sha(p) for p in report_paths},
        protected_input_file_count=len(read(OUT/'active_inputs_before.json')),
        runtime_unchanged_files=len(read(OUT/'runtime_before.json')),
        research_candidate_activated=True,production_promoted=False,
        previous_rejected_experiments_not_activated=True,
        current_state_hashes={rel(p):sha(p) for p in (
            ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json')}))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Verified prior-termination fix activated for research; working20/runtime unchanged.')


if __name__=='__main__':main()
