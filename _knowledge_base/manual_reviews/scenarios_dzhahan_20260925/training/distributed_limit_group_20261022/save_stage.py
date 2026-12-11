"""Activate the verified research candidate; retain explicit unknown labels."""
from prepare import *
from copy import deepcopy
from datetime import datetime,timezone
import ast

def main():
    report_paths=['result/verification.json','coverage_review.json','source_review/review.json',
        'mechanism_review/review.json','mechanism_review/implementation_review.json',
        'mechanism_review/activation_review.json']
    reports={name:read(OUT/name) for name in report_paths}
    for name,r in reports.items():
        assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    activation=reports['mechanism_review/activation_review.json']
    assert activation['research_candidate_update_allowed'] is True
    result=reports['result/verification.json']
    assert result['counts']==dict(raw=598,working_before=22,working_after=19,changed_audits=4)
    assert result['removed']==[64137.1,83774.3,88539.9] and not result['added']
    questions=read(OUT/'questions.json')
    assert questions['pending_count']==1
    runtime,active=(read(OUT/n) for n in ('runtime_before.json','active_inputs_before.json'))
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items())
    states={name:read(T/name) for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')}
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*(T/n for n in states)):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    assert all(s['current_level_research_candidate']==BASE.name+'/candidate' for s in states.values())
    next_action=(
        'Продолжить с distributed_limit_group_20261022/README.md; предпочтения v29. Автор не требовал '
        'непрерывного удержания: первичная база допускает разнесённые лимитные касания; зеркало '
        'учитывается отдельно. Сам тип limit_level уже это допускал; исправлена неполнота '
        'экспериментального фильтра силы. Собственная обычная остановка плюс поздняя обычная '
        'реакция с противоположной стороны сохраняют подтверждённое зеркало без новых порогов '
        'и без переноса доказательства назад во времени. Новый исследовательский кандидат '
        'distributed_limit_group_20261022/candidate проверен на всех598 опорах и полным публичным '
        'OHLC-расчётом: 22→19. Удалены 83 774,3 / 88 539,9 по ранее данным решениям; 64 137,1 требует '
        'авторского разбора и НЕ получает отрицательную обучающую метку. Прежний представитель '
        'области 67,3 тыс. / 67 307,3 сохранён; точная авторская БСУ области 67 276–67 293 не назначена. '
        'Подтверждение Feb7→mirrorFeb19→oppositeJun15 известно Jun25, не раньше. 594 аудита полностью '
        'прежние, все 598 баллов прежние, 18 других выбранных линий сохранены целиком; все точные v29 '
        'проходят. Вопрос по Low 6 Aug 2026 / 64 137,1 и повтору Low 19 Aug / 64 136 в questions.json; '
        'не смешивать его с отказом 68 839 / Aug20. Собственный chop Feb16 не восстановлен, foreign '
        'LP/CHOP Mar22/23 не отменены; эти роли остаются отдельной технической задачей. Далее '
        'прочие основания 97 963,2 и остальные уровни/монеты. Не заявлять полноту 385 разборов '
        'или всех ручных областей. Торговая модель и 191 runtime-файл прежние, доходность не пересчитана, '
        'общая задача не завершена. Минимум BTC 3,5% отменён; 100 688 остаётся локальным.')
    marker='BTC, 22 октября 2026: distributed_limit_group_20261022 — подтверждённое зеркало, исследовательский набор 19 линий.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id='BTC_separated_contacts_and_reinforced_mirror_20261022',
        updated_utc=datetime.now(timezone.utc).isoformat(),status='verified_research_candidate_active_one_bar_review_pending',
        report=OUT.name+'/README.md',candidate=OUT.name+'/candidate',
        preferences=PREV.name+'/source_preferences_v29.json',
        working_selection=OUT.name+'/result/working_selection.json',
        verification=OUT.name+'/result/verification.json',coverage=OUT.name+'/coverage_review.json',
        independent_activation_review=OUT.name+'/mechanism_review/activation_review.json',
        author_clarification=OUT.name+'/author_clarification.json',questions=OUT.name+'/questions.json',
        pending_questions=1,raw_count=598,active_working_count=19,previous_working_count=22,
        confirmed_errors_removed=[83774.3,88539.9],unreviewed_removed_origin=64137.1,
        unknown_author_label_is_not_negative=True,manual_region_existing_representative_preserved=True,
        exact_manual_BSU_assigned=False,passes_current_exact_author_evaluation=True,
        all_author_areas_complete=False,full_public_OHLC_verified=True,research_candidate_changed=True,
        production_promoted=False,model_retrained=False,profit_evaluated=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=progress['updated_utc'],current_next_action=next_action,
            previous_level_research_candidate=state['current_level_research_candidate'],
            current_level_research_candidate=progress['candidate'],
            current_level_working_selection=progress['working_selection'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_combined_author_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_origin_salience_experiment=progress['verification'],
            current_level_additional_context_review=progress['coverage'],
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=questions['questions'][0]['id'],
            current_level_selection_hypothesis_status='verified_research_active_unreviewed64137_separate_from_author_labels',
            latest_BTC_separated_confirmation_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        pending=state['current_pending_author_level_review']
        pending.update(status='one_new_bar_comparison_pending',questions=progress['questions'],
            pending_ids=[questions['questions'][0]['id']],independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        write(T/name,state)
    python_files=list(OUT.rglob('*.py'))
    for p in python_files:ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(all_reports_and_bindings_verified=True,research_activation_independently_allowed=True,
        current_research_and_selection_updated=all(read(T/n)['current_level_research_candidate']==progress['candidate']
            and read(T/n)['current_level_working_selection']==progress['working_selection'] for n in states),
        original_v29_and_runtime191_preserved=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        new_unknown_not_used_as_negative_label=True,root_clarification_saved=True,
        all_stage_python_parsed=True,state_root_hashes_consistent=all(
            read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
            and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in states))
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        active_working_count=19,research_activated=True,pending_questions=1,
        parsed_python_count=len(python_files),production_promoted=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths.extend([ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*(T/n for n in states)])
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,research_working_count=19,pending_questions=1,production_promoted=False))

if __name__=='__main__':main()
