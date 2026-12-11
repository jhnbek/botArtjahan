"""Save verified research activation and a pending author bar-association question."""
from prepare import *
from datetime import datetime,timezone
import ast

def main():
    reports=('result/verification.json','public_result/verification.json',
        'final_public_review.json','collateral_review.json','source_review.json',
        'next_bar_review/chart.json')
    for name in reports:
        data=read(OUT/name)
        assert data['all_checks_passed'],name
        for p,h in data.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    review=read(OUT/'final_public_review.json')
    assert review['activation_advice']['research_activation_allowed']
    result=read(OUT/'result/verification.json')
    assert result['full_public_pipeline_verified'] and result['passes_all_author_constraints']
    assert result['working_after']==19 and result['added']==[63770.] and not result['removed']
    for name in ('runtime_before.json','active_inputs_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items()),name
    assert len(read(OUT/'runtime_before.json'))==191
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    question=read(OUT/'questions.json')
    assert question['pending_count']==1
    qid=question['questions'][0]['id']
    write(OUT/'result/legacy_author_evaluation.json',read(OUT/'result/author_evaluation.json')['legacy_evaluation'])
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить с reaction_credit_scope_20261023/README.md. Активный исследовательский '
        'кандидат reaction_credit_scope_20261023/candidate, результат result; предпочтения v32 '
        'из author_mar2_noise_20261023 без изменений. Реакционный вес продолжающейся цепочки '
        'отделён от обычных касаний и групп. Контроль598 и полный публичный расчёт701 закрытого '
        'D1 совпали; группы/контакты сохранены, все v32 проходят. Aug19 лишний вес у64137,1/64136 '
        'снят; группа62389,4 и её балл прежние. 18→19 линий: добавлена только63770 с прежними '
        'доказательствами и баллом, без авторской метки. Три увеличения итоговых баллов — эффект '
        'прежнего порядка понижения ×0,75, не новый вес реакции. Это ограниченный механизм, '
        'не общий детектор накопления и не доказательство earliest availability. Старые wick/chain '
        'варианты не активировать. По принятой области71805 source_review нашёл foreign chop '
        '74567,3 у Low4Feb2026 до raw admission. Автовосстановление не выполнено: отдельный '
        'PN/held-limit путь не подходит, поздние контакты зеркальные. Вопрос '+qid+' отправлен: '
        'связь Low4Feb71805,2 / High10Mar71762,8 / High23Mar71788 с L19; в старом разборе '
        'даты рядом с84288 и pending. Принятие области не спрашивать заново и авторскую БСУ '
        'не назначать до ответа. Далее проверить самостоятельное зеркальное основание и его '
        'время, сохраняя чужой LP/chop контекст; затем роли97963,2 и остальные уровни/монеты. '
        'Непрерывное удержание не возвращено. Торговая модель/191runtime-файл прежние, '
        'доходность не пересчитана, общая цель не завершена.')
    marker='BTC, 23 октября 2026: reaction_credit_scope_20261023 — продолжение движения отделено от веса реакции на уровень.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf8')
    progress=dict(id=OUT.name,updated_utc=now,status='verified_bounded_research_candidate_active',
        report=OUT.name+'/README.md',preferences=rel(PREFS).split('/training/',1)[1],
        candidate=OUT.name+'/candidate',working_selection=OUT.name+'/result/working_selection.json',
        snapshot=OUT.name+'/result/snapshot.json',verification=OUT.name+'/public_result/verification.json',
        independent_review=OUT.name+'/final_public_review.json',questions=OUT.name+'/questions.json',
        pending_questions=1,working_count=19,raw_count=598,ordinary_contacts_and_groups_preserved=True,
        new_author_labels=0,production_promoted=False,profits_evaluated=False,overall_goal_complete=False)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name);assert state['current_level_research_candidate']==BASE.name+'/candidate_monotonic'
        state.update(updated_utc=now,current_next_action=next_action,
            previous_level_research_candidate=state['current_level_research_candidate'],
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_research_candidate=progress['candidate'],current_level_experimental_candidate=progress['candidate'],
            current_level_working_selection=progress['working_selection'],current_level_research_snapshot=progress['snapshot'],
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/result/legacy_author_evaluation.json',
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=qid,
            current_level_selection_hypothesis_status='continuation_reaction_credit_scope_verified_research_active',
            latest_reaction_credit_scope_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_pending_author_level_review'].update(status='awaiting_bar_association',
            questions=progress['questions'],pending_ids=[qid],independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        write(T/name,state)
    files=list(OUT.rglob('*.py'))
    for p in files:ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(all_current_source_bindings_verified=True,all_v32_constraints_pass=True,
        full_public_and_replay598_equal=True,ordinary_contacts_and_groups_preserved=True,
        only63770_added_without_new_author_label=True,
        runtime191_and_previous_candidates_unchanged=all(sha(ROOT/p)==h for name in ('runtime_before.json','active_inputs_before.json') for p,h in read(OUT/name).items()),
        state_consistent=all(read(T/n)['current_level_research_candidate']==progress['candidate'] and read(T/n)['current_level_preference_source']==progress['preferences'] and read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md') and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,parsed_python_files=len(files),
        active_working_count=19,pending_questions=1,research_candidate_updated=True,production_promoted=False,overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths += [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,research_active=True,working=19,pending_questions=1,runtime_files_unchanged=191))

if __name__=='__main__':main()
