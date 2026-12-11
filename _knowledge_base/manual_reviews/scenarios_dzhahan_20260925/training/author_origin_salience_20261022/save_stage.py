"""Save the answer and checked experiments; preserve active code until group review."""
from register_reply import *


def main():
    reports={}
    for name in ('registration.json','source_review/review.json','mechanism_review/review.json',
        'mechanism_review/helper_review.json','mechanism_review/monotonic_review.json',
        'result/verification.json','result_monotonic/verification.json','collateral_review/review.json'):
        r=reports[name]=read(OUT/name);assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    mono=reports['result_monotonic/verification.json']
    assert mono['counts']==dict(raw=598,working_before=22,working_after=18,changed_audits=4)
    assert mono['removed']==[64137.1,67307.3,83774.3,88539.9] and not mono['added']
    assert mono['passes_all_author_constraints'] and mono['full_public_pipeline_verified']
    assert reports['result/verification.json']['failed_author_constraints']
    questions=read(OUT/'questions.json');assert questions['pending_count']==0
    runtime,active=(read(OUT/n) for n in ('runtime_before.json','active_inputs_before.json'))
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items())
    names=('TRAINING_STATE.json','NEXT_MODEL_TASKS.json');states={n:read(T/n) for n in names}
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*(T/n for n in names)):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    assert all(s['current_level_research_candidate']==BASE.name+'/candidate' for s in states.values())
    next_action=(
        'Продолжить с author_origin_salience_20261022/README.md, предпочтения v29. Ответ по '
        '88 539,9 / High 20 декабря 2025 получен: слабый обычный бар не выделяет уровень '
        'и не является опорным. Значимое основание может выделять один бар или группа '
        'лимитных баров на разных днях; ПН и лимитная группа — примеры, не закрытый список. '
        'Не запрещать все зеркала или малые бары, не вводить новый порог тела/ATR/количества. '
        'Ответ сохранён дословно, один точный рабочий отказ добавлен, прежние v28 сохранены. '
        'Оба новых фильтра проверены на всех 598 опорах и полным публичным расчётом из OHLC. '
        'Вариант candidate/result перед конкуренцией отклонён: 22→23, теряет 117896,7 и '
        'возвращает хвост Dec1/83755,3. Вариант candidate_monotonic/result_monotonic после '
        'прежнего отбора даёт 22→18: удалены 88539,9, 83774,3, 67307,3, 64137,1; добавлений '
        'нет, 594 остальных аудита полностью сохранены, все баллы прежние и точные проверки '
        'v29 проходят. Но этот вариант ТОЖЕ НЕ АКТИВИРОВАН: сверка старых авторских разборов '
        'выявила потерю представителя принятой ручной области около 67276/67293. В J104 '
        'названы подтверждения Feb7/16, Mar4/22/28, Jun15; P67293_67679 предпочитает ручную '
        'область линии робота 67679, а не наоборот. Точный BSU ручной области не назначен; '
        'не объявлять 67307,3 явной авторской положительной или отрицательной ценой. Часть '
        'собственных подтверждений сейчас скрывается чужими LP/CHOP; сначала проверить '
        'область этих запретов и формирование лимитной группы на разных днях, затем '
        'дополнить контроль покрытия ручных областей и повторить общий отбор. '
        'collateral_review/review.json имеет приоритет над предварительным ограниченным '
        'разрешением mechanism_review/monotonic_review.json. Текущий кандидат остаётся '
        'native_breakout_attribution_20261021/candidate, 22 линии, текущие точные ошибки '
        'по v29: 83774,3 и 88539,9. Нет нового вопроса автору; не повторять объяснения '
        'Dec20 и принятой ручной области. Старые общие recovery-опыты также отклонены. '
        'Далее остаются роли 97963,2 и другие уровни/монеты. Минимум BTC 3,5% отменён, '
        '100688 остаётся локальным. Модель и 191 торговый файл не менялись; прибыль '
        'не пересчитывалась, общая задача не завершена.')
    marker='Уточнение BTC, 22 октября 2026: author_origin_salience_20261022 (v29, опыты не активированы).'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id='BTC_author_origin_salience_v29',updated_utc=datetime.now(timezone.utc).isoformat(),
        status='author_answer_registered_experiments_checked_manual_region_coverage_blocks_promotion',
        report=OUT.name+'/README.md',preferences=OUT.name+'/source_preferences_v29.json',questions=OUT.name+'/questions.json',
        pending_questions=0,active_working_count=22,monotonic_experimental_working_count=18,
        experiment=OUT.name+'/result_monotonic/verification.json',collateral_review=OUT.name+'/collateral_review/review.json',
        passes_current_exact_author_evaluation=True,broader_author_region_coverage_satisfied=False,
        active_research_candidate_changed=False,active_known_working_failures=[83774.3,88539.9],
        full_public_OHLC_experiment_verified=True,production_promoted=False,model_retrained=False,
        profit_evaluated=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=progress['updated_utc'],current_next_action=next_action,
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_preference_source=progress['preferences'],
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=None,
            current_level_combined_author_evaluation=OUT.name+'/baseline_author_evaluation.json',
            current_level_origin_salience_experiment=progress['experiment'],
            current_level_additional_context_review=progress['collateral_review'],
            current_level_experimental_candidate=OUT.name+'/candidate_monotonic',
            current_level_selection_hypothesis_status='own_origin_filter_pending_historical_limit_group_and_manual_region_coverage',
            latest_BTC_author_origin_salience_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        pending=state['current_pending_author_level_review']
        pending.update(status='all_current_questions_resolved',questions=progress['questions'],pending_ids=[],
            resolved_ids=list(dict.fromkeys(pending.get('resolved_ids',[])+[questions['questions'][0]['id']])),
            independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for item in state['current_next_actions']:
            if item.get('id')=='BTC_general_recovery_20261022':
                item.update(pending_questions=0,author_answer_source=progress['report'])
        if state.get('latest_BTC_general_recovery_progress'):
            state['latest_BTC_general_recovery_progress'].update(pending_questions=0,author_answer_source=progress['report'])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        write(T/name,state)
    checks=dict(all_reports_sources_verified=True,author_question_closed=True,old_labels_preserved=True,
        exact_PASS_not_used_as_complete_quality_claim=True,additional_manual_context_blocks_promotion=True,
        active_candidate_and_working_set_preserved=all(read(T/n)['current_level_research_candidate']==BASE.name+'/candidate'
            and read(T/n)['current_level_working_selection']==BASE.name+'/result/working_selection.json' for n in names),
        runtime191_and_previous_candidate_unchanged=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        state_root_hashes_consistent=all(read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
            and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in names))
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        active_working_count=22,experiments_activated=False,pending_questions=0,production_promoted=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths.extend([ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*(T/n for n in names)])
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,preferences='v29',active_working_count=22,experiments_activated=False,pending_questions=0))

if __name__=='__main__':main()
