"""Save the explicit rule revision and the verified typed research candidate."""
from prepare import *
from datetime import datetime,timezone
import ast

def main():
    names=('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')
    report_names=('source_review/review.json','mechanism_review/review.json',
        'mechanism_review/typed_review.json','result/verification.json',
        'result_typed/verification.json','collateral_review.json')
    reports={n:read(OUT/n) for n in report_names}
    for name,r in reports.items():
        assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    broad=reports['result/verification.json'];typed=reports['result_typed/verification.json']
    assert not broad['passes_all_author_constraints']
    assert typed['passes_all_author_constraints'] and typed['full_public_pipeline_verified']
    assert typed['counts']==dict(raw=598,working_before=19,working_after=19,changed_audits=150)
    assert typed['removed']==[71393.8] and typed['added']==[70066.0]
    collateral=reports['collateral_review.json']
    assert collateral['checks']['exact_target_labels_absent_in_declared_sources']
    assert collateral['working_coverage']['new_regression_from_manual_region_claimed'] is False
    runtime,active=(read(OUT/n) for n in ('runtime_before.json','active_inputs_before.json'))
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items())
    prefs,parent=read(PREFS),read(PARENT)
    assert all(prefs[k]==v for k,v in parent.items() if k not in ('sources','parent_binding','version_note'))
    states={n:read(T/n) for n in names}
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*(T/n for n in names)):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    assert all(s['current_level_research_candidate']==BASE.name+'/candidate' for s in states.values())
    questions=read(OUT/'questions.json')
    assert questions['pending_count']==1
    for q in questions['questions']:
        q['chart']='../'+BASE.name+'/next_bar_review/BTC_64137_Aug6_Aug19.png'
        q['source_review']='../'+BASE.name+'/next_bar_review/review.json'
    questions['new_question_asked_this_stage']=False
    write(OUT/'questions.json',questions)
    next_action=(
        'Продолжить с separated_holding_rule_20261022/README.md и предпочтений v30. Прямое указание '
        'автора: обязательное непрерывное удержание отменено; учитывать удержание на разных днях '
        'с промежутками и отскоками, по первичной базе. В candidate_typed отдельная ветка '
        'separated_stopping_group допускает собственную опору и известное основание для позднего '
        'ретеста без требования смежности/непрерывной стороны между подтверждениями. LP/chop '
        'не дают положительного подтверждения. Фактический короткий clean_hold и бонус компактной '
        'серии остаются необязательными отдельными наблюдениями; разнесённые контакты не получают '
        'их реакционные послабления или бонусы автоматически. Первый candidate/result отклонён: '
        'вернул 120 321 из-за неверного переноса бонуса. Активен candidate_typed/result_typed: '
        'все 598 опор и полный публичный OHLC/PN-расчёт проверены, все точные v30 проходят. '
        'Рабочих линий 19; 71 393,8 заменяется на 70 066. Это не новые авторские метки. '
        'collateral_review.json проверил 385 записей реестра и 246 записей журнала: точных '
        'ответов по этим БСУ нет; рядом имеется принятая область ~71 805, но её точная БСУ '
        'не назначена и прежний 71 393,8 не доказан как её представитель. Покрытие этой '
        'области остаётся открытым, не объявлять ни потерей, ни восстановлением. Вопрос '
        'по 64 137,1 / Low 6 и 19 августа 2026 остаётся прежним, это уточнение его не отвечает. '
        'Далее продолжить смысловой выбор оставшихся баров, включая сравнение 70 066 и области '
        '71 805, затем роли 97 963,2 и другие уровни/монеты. Полнота всех разборов не заявлена. '
        'Торговая модель и 191 runtime-файл прежние, прибыль не пересчитана; общая задача не завершена.')
    marker='BTC, 22 октября 2026: separated_holding_rule_20261022 — обязательное непрерывное удержание отменено.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id='BTC_separated_holding_author_rule_20261022',updated_utc=datetime.now(timezone.utc).isoformat(),
        status='explicit_rule_applied_verified_typed_research_candidate_active',
        report=OUT.name+'/README.md',preferences=OUT.name+'/source_preferences_v30.json',
        candidate=OUT.name+'/candidate_typed',working_selection=OUT.name+'/result_typed/working_selection.json',
        verification=OUT.name+'/result_typed/verification.json',
        interpretation_source=OUT.name+'/author_reply.json',collateral_review=OUT.name+'/collateral_review.json',
        questions=OUT.name+'/questions.json',pending_questions=1,new_questions_asked=0,
        raw_count=598,active_working_count=19,removed=[71393.8],added=[70066.0],
        exact_author_labels_changed=False,mandatory_uninterrupted_holding_removed=True,
        all_known_exact_constraints_pass=True,all_author_areas_complete=False,
        preexisting_manual71805_mapping_unresolved=True,foreign_LP_scope_changed=False,
        production_promoted=False,model_retrained=False,profit_evaluated=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=progress['updated_utc'],current_next_action=next_action,
            previous_level_research_candidate=state['current_level_research_candidate'],
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_research_candidate=progress['candidate'],
            current_level_working_selection=progress['working_selection'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/result_typed/author_evaluation.json',
            current_level_additional_context_review=progress['collateral_review'],
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=questions['questions'][0]['id'],
            current_level_separated_holding_rule=deepcopy(progress),
            current_level_selection_hypothesis_status='separated_confirmation_active_comparative_bar_review_remaining',
            latest_BTC_separated_holding_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_pending_author_level_review'].update(
            questions=progress['questions'],pending_ids=[questions['questions'][0]['id']],
            status='previous_bar_question_still_pending_no_new_question',independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        write(T/name,state)
    python_files=list(OUT.rglob('*.py'))
    for p in python_files:ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(author_direct_rule_saved=True,all_v29_labels_preserved=True,
        full598_and_public_pipeline_verified=True,typed_candidate_activated=True,
        broad_scoring_variant_not_activated=True,unreviewed_swap_not_used_as_label=True,
        runtime191_and_previous_candidates_unchanged=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        current_pointers_consistent=all(read(T/n)['current_level_research_candidate']==progress['candidate']
            and read(T/n)['current_level_preference_source']==progress['preferences'] for n in names),
        state_root_hashes_consistent=all(read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
            and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in names),
        all_stage_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        active_working_count=19,research_activated=True,production_promoted=False,
        parsed_python_count=len(python_files),pending_questions=1,new_questions=0))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths.extend([ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*(T/n for n in names)])
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,preferences='v30',research_working_count=19,mandatory_continuity=False))
if __name__=='__main__':main()
