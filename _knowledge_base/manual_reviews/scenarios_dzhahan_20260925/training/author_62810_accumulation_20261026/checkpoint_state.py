"""Make the answered question and v34 the current continuation state."""
from datetime import datetime,timezone
from prepare import OUT,T,ROOT,BASE,PRIOR,read,save,sha,rel

if __name__=='__main__':
    evaluation=read(OUT/'evaluator_review/active_baseline/author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    for path in ('evaluator_review/report.json','reaction_scope_review/review.json'):
        report=read(OUT/path);assert report['all_checks_passed']
        assert all(sha(ROOT/p)==h for p,h in report.get('source_hashes',{}).items())
    for name in ('runtime_before.json','active_inputs_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items())
    message=(
        'Автор не считает62810 сильным уровнем. Накопление62240–65770 шло3июля–18августа2026; '
        'рост17–21августа не доказывает силу62810 и мог начаться между уровнями. '
        'Точный ответ author_62810_accumulation_20261026/author_reply.json; вопрос закрыт. '
        'Контакты12июня/13августа и существование линии не отменены. '
        'Текущая v34 добавляет оценку62810 и возвращает старый точный отказJ53/88560,1 '
        'в проверки, без ценового запрета в коде. Активный BASE687/20 проходитv34. '
        'Оба опыта contact_62810_resume_20261026 не активированы: первый возвращает119844,9; '
        'candidate_priority возвращаетJ53/88560,1 и теряет область67307,3. '
        'Далее изолированно проверить обрыв старого реакционного эпизода при собственном '
        'распиле; новые обычные контакты после распила разрешены, постоянного запрета нет. '
        'Диагностика28профилей показывает исчезновение необоснованного13,92ATR у62810, '
        'но затрагивает100688/94000/65770; нужен полный отбор, не вывод по одним эпизодам. '
        'Сохранить физический конец реакции59081 до более позднего распила. '
        'Параллельно разобрать J53 и допуск представителя до подавления соседей67307. '
        'Активный код/result limit_group_quality_20261023 прежний, модель/runtime не заменены. '
        'Общая работа продолжается; новых вопросов пока нет.')
    marker='BTC, 26 октября 2026: author_62810_accumulation_20261026 — ответ62810 и полная проверка старых отказов.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+message+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+message+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id=OUT.name,status='author_answer_recorded_v34_verified_episode_reset_in_progress',
        updated_utc=datetime.now(timezone.utc).isoformat(),report=OUT.name+'/README.md',
        source=OUT.name+'/author_reply.json',preferences=OUT.name+'/source_preferences_v34.json',
        current_candidate=BASE.name+'/candidate',current_result=BASE.name+'/result',
        raw_count=687,working_count=20,pending_questions=0,model_retrained=False,overall_goal_complete=False)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name)
        state.update(updated_utc=progress['updated_utc'],current_next_action=message,
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/evaluator_review/active_baseline/author_evaluation.json',
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',current_level_pending_author_question=None,
            latest_author62810_progress=progress,
            current_level_unaccepted_candidate=PRIOR.name+'/candidate_priority',
            current_level_unaccepted_candidate_review=PRIOR.name+'/collateral_review/report.json',
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB','audit_independent_or_combined_level_foundations'):
                task.update(current_next_action=message,latest_report=progress['report'],latest_research_progress=progress)
        save(T/name,state)
    ignore=ROOT/'.gitignore';text=ignore.read_text(encoding='utf-8')
    for stage in (OUT,PRIOR):
        rule='!/'+rel(stage)+'/**/*.py'
        if rule not in text:text=text.rstrip()+'\n'+rule+'\n'
    ignore.write_text(text,encoding='utf-8')
    save(OUT/'state_checkpoint_result.json',dict(saved=True,progress=progress,
        runtime_unchanged=True,previous_experiments_not_activated=True,
        answered_question=read(OUT/'author_reply.json')['question_id']))
    print('Current handoff/state now v34; question closed; algorithm work continues.')
