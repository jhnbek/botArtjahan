"""Save verified experiments and the next pending author comparison, without activation."""
from prepare import *
from datetime import datetime,timezone
import ast
def main():
    report_names=('source_review.json','result/verification.json','result_chain/verification.json',
        'public_result/verification.json','next_bar_review/chart.json','chain_review.json')
    reports={name:read(OUT/name) for name in report_names}
    for name,r in reports.items():
        assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    assert reports['result_chain/verification.json']['passes_all_author_constraints']
    assert reports['result/verification.json']['passes_all_author_constraints']
    for name in ('active_inputs_before.json','runtime_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items())
    question=dict(id='BTC_70066_MAR2_AUG19_VS_71805',status='asked_waiting_for_author',
        question='BTC, 2026 год: робот выделяет 70 066 по максимуму 2 марта; близкий максимум 19 августа — 70 052,6. Основной отскок в его оценке взят от 25 февраля, хотя этот бар около 69 989,8 автор раньше назвал внутриканальным. Поздние касания делают 70 066 самостоятельным рабочим уровнем или он остаётся слабым внутри канала? Что решающее?',
        chart=rel(OUT/'next_bar_review/chart.png'),source_review=rel(OUT/'next_bar_review/chart.json'),
        accepted_71805_region_not_reasked=True,author_selection_label=None,no_answer_is_not_rejection=True,
        independent_work_can_continue=True)
    write(OUT/'questions.json',dict(pending_count=1,questions=[question],
        previous_answered_question_source=rel(PARENT/'questions.json')))
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    stamp=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить с continuation_reaction_review_20261022/README.md, предпочтения v31 без изменений. '
        'Проверены два изолированных опыта для лишнего веса роста Aug19 у 64137,1/64136. '
        'Wick-only candidate/result не принят. Более узкий candidate_chain/result_chain требует '
        'прежний body-cross, продолжающиеся closes/wicks и own LP/LP2 guard всей цепочки. '
        'Контроль598 точный, все v31 проходят, публичный расчёт из 701 закрытого OHLC совпадает '
        'со всеми598 записями; 491 наблюдаемая цепочка прошла prefix-проверку, зеркальность/LP-clock '
        'guards проверены. Спорный Aug19 credit снят в опыте. Но опыт НЕ АКТИВИРОВАН: меняются20 '
        'аудитов/14баллов, 19→20 линий (добавлен63770), у62389,4 теряется собственная разнесённая '
        'группа из-за изменения остановочного контекста, три итоговыхscore растут при пропуске '
        'старого0,75понижения. 63770 не получил нового доказательства/авторской метки, он освобождён '
        'после ослабления соседа. Независимый chain_review требует отделить реакционный вес от '
        'самостоятельного основания/группы, сохраняя их только при отдельном доказательстве. '
        'Активный кандидат и19линий остаются separated_holding_rule_20261022/candidate_typed и '
        'result_typed. Вопрос BTC_70066_MAR2_AUG19_VS_71805 отправлен с реальными барами: почему '
        'линия High2Mar70066, позднийHigh19Aug70052,6 и реакция от отвергнутогоHigh25Feb69989,8 '
        'могут/не могут быть самостоятельным уровнем. Принятую область~71805 не спрашивать '
        'повторно, её точнуюБСУ не выдумывать. Ответа пока нет, это не блокирует техническую '
        'работу. Aug6 накопление62240–65770 уже объяснено, не повторять старый вопрос. '
        'Затем прочие роли97963,2 и остальные уровни/монеты. Общая атрибуция, полное обучение '
        'и доходность не объявляются завершёнными. Торговая модель/191runtime-файл прежние.')
    marker='BTC, 22 октября 2026: continuation_reaction_review_20261022 — проверка цепочки продолжения, без активации.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf8')
    progress=dict(id='continuation_reaction_review_20261022',updated_utc=stamp,
        status='experiments_verified_not_activated_pending_author_bar_review',
        report=OUT.name+'/README.md',candidate=OUT.name+'/candidate_chain',
        result=OUT.name+'/public_result/snapshot.json',verification=OUT.name+'/public_result/verification.json',
        independent_review=OUT.name+'/chain_review.json',preferences=rel(PREFS),
        active_candidate_changed=False,production_promoted=False,overall_goal_complete=False,
        pending_question=question['id'],questions=OUT.name+'/questions.json')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name)
        assert state['current_level_research_candidate']==BASE.name+'/candidate_typed'
        state.update(updated_utc=stamp,current_next_action=next_action,
            latest_BTC_continuation_reaction_progress=deepcopy(progress),
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=question['id'],
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        pending=state['current_pending_author_level_review']
        pending.update(status='asked_waiting_for_author',questions=progress['questions'],
            pending_ids=[question['id']],independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for item in state.get('tasks',[]):
            if item.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                item.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
            if item.get('id')=='causal_channel_accumulation_reaction_attribution':
                item.update(status='remaining',latest_experiment=deepcopy(progress),
                    next_step='Separate ordinary reaction credit from independently proved origin/group admission; no blanket continuation ban.')
        write(T/name,state)
    files=list(OUT.rglob('*.py'))
    for p in files:ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(all_report_checks_and_hashes_verified=True,all_v31_constraints_pass=True,
        full_public598_verified=True,active_runtime191_unchanged=all(sha(ROOT/p)==h for n in ('active_inputs_before.json','runtime_before.json') for p,h in read(OUT/n).items()),
        active_baseline_preserved=all(read(T/n)['current_level_research_candidate']==BASE.name+'/candidate_typed' for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        state_document_hashes_consistent=all(read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md') and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        no_new_author_labels=True,all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        parsed_python_files=len(files),pending_questions=1,research_candidate_updated=False,
        algorithm_attribution_fix_complete=False,overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths += [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,active_working_lines=19,experimental_working_lines=20,pending_questions=1,all_checks_passed=True))
if __name__=='__main__':main()
