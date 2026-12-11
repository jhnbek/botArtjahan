"""Persist the rejected generalization and precise next work, never activate it."""
from common import *
from datetime import datetime,timezone


def main():
    reports={}
    for name in ('catalog_verification.json','proposal/foundation_certificates_review.json',
                 'proposal/worker_batch_review.json','proposal/general_attribution_controls.json',
                 'source_scope/review.json','next_bar_review/review.json',
                 'experiment/report.json','experiment_conservative/report.json','regression_analysis.json'):
        r=reports[name]=read(OUT/name);assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    nearest=reports['experiment/report.json'];conservative=reports['experiment_conservative/report.json']
    assert nearest['failed_author_constraints'] and nearest['failed_author_constraints']==conservative['failed_author_constraints']
    assert nearest['counts']['raw']==598 and nearest['counts']['fresh_prefixes']==57
    assert not read(OUT/'experiment/author_evaluation.json')['passes_all_author_constraints']
    assert not nearest['general_promotion_allowed'] and not conservative['general_promotion_allowed']
    active,runtime=(read(OUT/n) for n in ('active_inputs_before.json','runtime_before.json'))
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items())
    names=('TRAINING_STATE.json','NEXT_MODEL_TASKS.json');states={n:read(T/n) for n in names}
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*(T/n for n in names)):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    assert all(s['current_level_research_candidate']==BASE.name+'/candidate' for s in states.values())
    questions=read(OUT/'questions.json');assert questions['pending_count']==1
    next_action=(
        'Продолжить с general_recovery_20261022/README.md. Общая проверка прежнего опыта на '
        'всех 598 опорах BTC охватила 57 автоматически найденных дат реакций (4549 записей '
        'об основаниях, 54 новых публичных расчёта и 3 проверенных повторно использованных среза). '
        'Пропущенных квалифицирующих контекстов нет. Оба варианта распределения движения '
        '(ближайшая граница и минимальное вычитание) технически проверены, но ОТКЛОНЕНЫ: '
        'рабочих линий остаётся 22, состав меняется на 6 удалений/6 добавлений, нарушены '
        '4 явных требования v28. Теряются 107432,6 и 90025, возвращается отвергнутый101333. '
        'Другая политика выбора родителя не устраняет регрессии. Текущий кандидат и его '
        'результат остаются native_breakout_attribution_20261021, 22 линии; ошибка83774,3 '
        'в активном варианте пока остаётся. Выявлены разные причины: собственная подтверждённая '
        'роль Aug29/107432 (knownSep11, обычное движение1,833ATR после исключенияLP) не '
        'допускается из-за предварительного no_fast_strong_reaction после удаления июльского '
        'эпизода; у90025 собственная удержанная группаNov27/29 известна доJan12, но этот '
        'класс не экспортируется в каталог защиты. Сначала исправлять независимый допуск '
        'собственной роли и область причинного экспорта удержанных групп, без безусловного '
        'освобождения всех изломов/плотных касаний от проверки силы. Не переносить августовскую '
        'роль назад к июлю. Затем снова общий598отбор/всеv28/конкуренция соседей и только '
        'после этого нативная интеграция. Вопрос по новой опоре88539,9/High20Dec2025 отправлен '
        'автору (questions.json и график next_bar_review); ответа пока нет, метки не менялись. '
        'Это не блокирует техническую работу. Известные ответы поApr6/Apr20/Dec1/Sep18/Aug29/90025 '
        'повторно не спрашивать. МинимумBTC3,5% отменён,100688 остаётся локальным. '
        'Далее роли97963,2 и другие уровни/монеты. Модель и191торговый файл не менялись, '
        'доходность не пересчитывалась, общая задача не завершена.')
    marker='Продолжение BTC, 22 октября 2026: general_recovery_20261022 (общий опыт отклонён).'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id='BTC_general_recovery_20261022',updated_utc=datetime.now(timezone.utc).isoformat(),
        status='general_prefix_replays_rejected_known_author_regressions',report=OUT.name+'/README.md',
        experiment=OUT.name+'/experiment/report.json',conservative_experiment=OUT.name+'/experiment_conservative/report.json',
        evaluation=OUT.name+'/experiment/author_evaluation.json',regression_analysis=OUT.name+'/regression_analysis.json',
        active_working_count=22,experimental_working_count=22,raw_count=598,fresh_prefix_count=57,
        removed=nearest['removed'],added=nearest['added'],failed_author_constraints=nearest['failed_author_constraints'],
        known_working_constraints_pass_in_experiment=False,all_current_qualifying_reaction_dates_covered=True,
        full_public_pipeline_with_new_partition_verified=False,active_research_candidate_changed=False,
        pending_questions=1,questions=OUT.name+'/questions.json',production_promoted=False,
        model_retrained=False,profit_evaluated=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=progress['updated_utc'],current_next_action=next_action,
            current_level_author_bar_review=progress['report'],
            current_level_attribution_experiment=progress['experiment'],
            current_level_selection_hypothesis_status='general_recovery_rejected_requires_independent_own_basis_admission',
            current_level_pending_author_question=dict(id=questions['questions'][0]['id'],file=progress['questions']),
            current_level_author_bar_questions=progress['questions'],latest_BTC_general_recovery_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        write(T/name,state)
    checks=dict(all_technical_reports_verified=True,
        known_author_regressions_not_promoted=not progress['known_working_constraints_pass_in_experiment']
            and not progress['active_research_candidate_changed'],
        active_candidate_and_result_preserved=all(read(T/n)['current_level_research_candidate']==BASE.name+'/candidate'
            and read(T/n)['current_level_working_selection']==BASE.name+'/result/working_selection.json' for n in names),
        previous_artifacts_and_runtime191_preserved=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        state_root_hashes_consistent=all(read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
            and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in names),
        unresolved_question_not_converted_to_label=not questions['questions'][0]['label_changed'])
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        report_check_counts={n:len(r.get('checks',{})) for n,r in reports.items()},
        active_working_count=22,experiments_accepted=False,pending_questions=1,production_promoted=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths.extend([ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*(T/n for n in names)])
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,active=22,general_experiments_rejected=True,pending_questions=1))

if __name__=='__main__':main()
