"""Activate the verified research subset, preserve trading runtime and save handoff."""
from prepare import *
from datetime import datetime,timezone
import ast
def main():
    names=('registration.json','source_review.json','result_monotonic/verification.json',
        'public_result_monotonic/verification.json','mechanism_review.json')
    for name in names:
        r=read(OUT/name);assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    assert read(OUT/'mechanism_review.json')['research_activation_allowed']
    r=read(OUT/'result_monotonic/verification.json')
    assert r['changed_audits']==[70066.] and r['removed']==[70066.] and r['added']==[] and not r['changed_scores']
    assert r['passes_all_author_constraints'] and r['full_public_pipeline_verified']
    assert not read(OUT/'result/verification.json')['passes_all_author_constraints']
    assert read(OUT/'questions.json')['pending_count']==0
    for name in ('runtime_before.json','active_inputs_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items())
    assert len(read(OUT/'runtime_before.json'))==191
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    evaluation=read(OUT/'result_monotonic/author_evaluation.json')
    write(OUT/'result_monotonic/legacy_author_evaluation.json',evaluation['legacy_evaluation'])
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить с author_mar2_noise_20261023/README.md и предпочтений v32. Автор ответил: '
        '70 066 / High2March2026 слабый, много шума и ожидаются частые стопы. Одна точная '
        'отрицательная working-метка сохранена; existence не размечена, все v31 прежние. '
        'Исправлено слишком широкое исключение собственной границы канала: реакция должна '
        'иметь записанный boundary-wave witness той же стороны/цены, не просто попасть во '
        'временное окно. Это инженерное сужение исключения, visits сжаты и не являются всем '
        'реестром касаний. Непрерывность удержания и новые численные пороги не введены. '
        'Ранний candidate/result отклонён из-за возврата119844 и потери117896. Активен '
        'author_mar2_noise_20261023/candidate_monotonic и result_monotonic: проверка после '
        'окончательного отбора снимает только70066, не возвращая отвергнутых соседей. '
        'Все598 опор и полный публичный OHLC701 проверены; остальные597аудитов целиком '
        'прежние, все598баллов/оснований прежние, рабочий набор19→18 без добавлений, всеv32 '
        'проходят. Нативная временная причинность проверена на текущем закрытом срезе, '
        'earliest historical availability не доказана. Независимый mechanism_review '
        'разрешает исследовательское подключение. ВопросBTC_70066_MAR2_AUG19_VS_71805 '
        'закрыт, новых вопросов нет; не повторять объяснение шумногоMar2. Принятая область '
        '~71805 не переименована в70066 и еёБСУ не назначена. Далее: отделить реакционный '
        'вес от самостоятельных оснований по continuation_reaction_review_20261022, '
        'не активировать его старые wick/chain варианты; проверить покрытие~71805, роли '
        '97963,2 и остальные уровни/монеты. ПоясненияAug6иотмена непрерывного удержания '
        'сохранены. Торговая модель/191runtime-файл не менялись, доходность не пересчитана, '
        'полнота общего обучения не заявлена.')
    marker='BTC, 23 октября 2026: author_mar2_noise_20261023 — слабый шумный уровень 2 марта исключён из исследовательского рабочего набора.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf8')
    progress=dict(id='author_mar2_noise_20261023',updated_utc=now,status='author_rejection_applied_verified_research_candidate_active',
        report=OUT.name+'/README.md',preferences=OUT.name+'/source_preferences_v32.json',
        candidate=OUT.name+'/candidate_monotonic',working_selection=OUT.name+'/result_monotonic/working_selection.json',
        snapshot=OUT.name+'/result_monotonic/snapshot.json',verification=OUT.name+'/public_result_monotonic/verification.json',
        independent_review=OUT.name+'/mechanism_review.json',questions=OUT.name+'/questions.json',pending_questions=0,
        working_count=18,old_other597_audits_preserved=True,raw598_preserved=True,production_promoted=False,
        profits_evaluated=False,overall_goal_complete=False)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name);assert state['current_level_research_candidate']==BASE.name+'/candidate_typed'
        state.update(updated_utc=now,current_next_action=next_action,
            previous_level_research_candidate=state['current_level_research_candidate'],
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_research_candidate=progress['candidate'],current_level_experimental_candidate=progress['candidate'],
            current_level_working_selection=progress['working_selection'],current_level_research_snapshot=progress['snapshot'],
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/result_monotonic/author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/result_monotonic/legacy_author_evaluation.json',
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=None,
            current_level_selection_hypothesis_status='weak_channel_exception_witness_verified_research_active',
            latest_BTC_March2_noise_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        pending=state['current_pending_author_level_review']
        pending.update(status='answered_working_rejection',questions=progress['questions'],pending_ids=[],
            resolved_ids=list(dict.fromkeys(pending.get('resolved_ids',[])+['BTC_70066_MAR2_AUG19_VS_71805'])),independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        write(T/name,state)
    files=list(OUT.rglob('*.py'))
    for p in files:ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(all_source_and_review_bindings_verified=True,all_v32_author_constraints_pass=True,
        other597_audits_and_all598_strength_foundations_preserved=True,
        raw_public598_and_closed701_verified=True,only70066_removed_no_neighbors_restored=True,
        runtime191_and_previous_candidates_unchanged=all(sha(ROOT/p)==h for name in ('runtime_before.json','active_inputs_before.json') for p,h in read(OUT/name).items()),
        state_consistent=all(read(T/n)['current_level_research_candidate']==progress['candidate'] and read(T/n)['current_level_preference_source']==progress['preferences'] and read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md') and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,parsed_python_files=len(files),
        active_working_count=18,new_author_working_labels=1,pending_questions=0,research_candidate_updated=True,
        production_promoted=False,overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths += [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,research_active=True,working=18,changed_origin=70066.,remaining597_exact=True,pending_questions=0))
if __name__=='__main__':main()
