"""Save verified coverage/proof work while retaining the active research engine."""
from datetime import datetime, timezone
from common import OUT, T, ROOT, BASE, PREFERENCES, read, save, sha, rel, assert_bindings


def main():
    assert not (OUT/'completion_report.json').exists()
    reports = [OUT/'verification.json', OUT/'source_review/report.json',
               OUT/'mechanism_review/report.json', OUT/'independent_review/report.json',
               OUT/'consumer_review/report.json']
    for path in reports:
        report = read(path)
        assert report['all_checks_passed'], path
        assert_bindings(report['source_hashes'])
    assert_bindings(read(OUT/'protected_inputs.json'))
    assert_bindings(read(OUT/'runtime_before.json'))
    now = datetime.now(timezone.utc).isoformat()
    message = ('Продолжение author_area_79423_20261029. Полная сверка19 положительных '
        'исторических авторских областей выявила пропускM08/L08 около79423:15 областей '
        'представлены сверенными группами,3 требования сняты автором,1 не покрыта. '
        'Старый успехv38 и18 производных ориентиров не доказывает полного покрытия. '
        'Обязателен новый evaluate_historical_coverage.py; сейчас ожидаемоM08=false. '
        'Сохранены J132, прямое предпочтениеJ231/P79423_77847 и первичная база. '
        'Не спрашивать повторно об одобрении79423 и не назначать единственной авторской '
        'БСУ22апреля:79423.5 — уже известная техническая цена. Изолированный модуль '
        'delayed_limit_group.py воспроизводит чужой распил78332.6 исходным производителем '
        'и доказывает собственную обычную группу1–2февраля,22апреля,3мая; доступность '
        'после закрытия3мая. Он не подключён к discovery/силе/отбору. Следующее: '
        'проверенная интеграция с корректными clocks и полным регрессионным прогоном; '
        'отдельно разделить существование уровня и вход при распиле по первичной базе. '
        'Текущий unresolved_chop всё ещё отвергает область, восстановления рабочего '
        'уровня пока нет. Не снимать этот фильтр всем линиям, не возвращать слабые '
        'отвергнутые уровни и не присваивать чужие реакции. Активный candidate/result '
        'остаётся own_group_representative_20261029:19 линий,88560.1 сохранён,89828 снят; '
        'v38/роли проходят, новый общий source-coverage не проходит поM08. Устаревшие '
        'пункты о переносеLP, потере107432.6/117896.7 и восстановлении120321 сверены '
        'с актуальными результатами. Все385 записей/отказы/обобщение ещё не объявлены '
        'завершёнными. Вопросов автору сейчас нет. Runtime191файлов/модель прежние; '
        'новый поиск всего рынка, переобучение и доходность на этом этапе не выполнялись.')
    marker = 'BTC, 29 октября 2026: полная сверка старых авторских областей выявила пропуск 79 423.'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        path = ROOT/name
        body = path.read_text(encoding='utf-8-sig')
        assert marker not in body
        notice = marker+'\n'+message+'\n\n'
        if name == 'AGENTS.md':
            title, rest = body.split('\n', 1)
            body = title+'\n\n'+notice+rest.lstrip('\n')
        else:
            body = notice+body
        path.write_text(body, encoding='utf-8')
    progress = dict(id=OUT.name, updated_utc=now,
        status='full_historical_coverage_gap_found_bounded_group_proof_verified_unwired',
        report=OUT.name+'/README.md', verification=OUT.name+'/verification.json',
        source_review=OUT.name+'/source_review/report.json',
        mechanism_review=OUT.name+'/mechanism_review/report.json',
        consumer_review=OUT.name+'/consumer_review/report.json',
        historical_coverage=OUT.name+'/historical_coverage.json',
        active_candidate=BASE.name+'/candidate', active_result=BASE.name+'/result',
        prototype=OUT.name+'/candidate/engine/delayed_limit_group.py',
        current_preferences=PREFERENCES.relative_to(T).as_posix(),
        historical_count=19, represented_historical_count=15, superseded_count=3,
        uncovered_area_ids=['M08'], v38_constraints_pass=True,
        all_current_source_requirements_pass=False, prototype_wired=False,
        working_count=19, automatically_added=[], pending_questions=[],
        research_candidate_activated=False, production_promoted=False,
        model_retrained=False, profitability_recalculated=False, overall_goal_complete=False)
    reconciliation = read(OUT/'task_reconciliation.json')
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T/name
        state = read(path)
        assert state['current_level_research_candidate'] == BASE.name+'/candidate'
        assert state['current_level_working_selection'] == BASE.name+'/result/working_selection.json'
        state.update(updated_utc=now, current_next_action=message,
            current_level_combined_author_evaluation=OUT.name+'/combined_author_evaluation.json',
            current_level_v38_constraints_pass=True,
            current_level_native_satisfies_all_current_constraints=False,
            current_level_all_historical_manual_areas_covered=False,
            current_level_historical_area_coverage=progress['historical_coverage'],
            current_level_historical_coverage_evaluator=OUT.name+'/evaluate_historical_coverage.py',
            current_level_historical_coverage_evaluator_arguments={
                '--snapshot':BASE.name+'/result/snapshot.json',
                '--output':OUT.name+'/historical_coverage.json'},
            current_level_historical_coverage_expected_failure=['M08'],
            current_level_unresolved_author_area_ids=['M08'],
            current_level_pending_formation_prototype=progress['prototype'],
            current_level_pending_formation_prototype_wired=False,
            current_level_formation_vs_entry_review=progress['consumer_review'],
            current_level_all_working_author_approved=False,
            current_author_reviewed_level_view=OUT.name+'/author_reviewed_working_targets.json',
            current_author_reviewed_level_view_source='selected_context_plus_separate_unresolved_historical_manual_areas',
            current_level_selected_author_coverage=progress['historical_coverage'],
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None, current_level_pending_author_questions=[],
            current_pending_author_level_review=dict(status='no_pending_questions',
                questions=OUT.name+'/questions.json', pending_ids=[], independent_work_can_continue=True),
            current_level_task_reconciliation=OUT.name+'/task_reconciliation.json',
            current_level_selection_hypothesis_status=progress['status'],
            latest_author_historical_coverage_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'), overall_goal_complete=False)
        # The old files remain historical evidence; current validation must use
        # the current v38 evaluator AND the complete manual-area coverage gate.
        state['current_level_required_evaluators'] = [
            'remaining_strength_review_20261020/evaluate_working_targets.py',
            'foundation_roles_resume_20261023/evaluate_known_roles.py',
            OUT.name+'/evaluate_historical_coverage.py']
        state['current_next_actions'] = [progress]+state.get('current_next_actions', [])
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(status='in_progress_historical_area_M08_gap_integration_remaining',
                    current_remaining_work=reconciliation['current_remaining_work'],
                    prior_remaining_work_archive=OUT.name+'/source_checkpoint/NEXT_MODEL_TASKS.json',
                    current_remaining_work_reconciliation=OUT.name+'/task_reconciliation.json')
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                    'audit_independent_or_combined_level_foundations', 'causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message, latest_report=progress['report'],
                    latest_research_progress=progress, pending_author_questions=[])
        save(path, state)
    path = ROOT/'.gitignore'
    body = path.read_text(encoding='utf-8')
    rule = '!/'+rel(OUT)+'/**/*.py'
    if rule not in body:
        path.write_text(body.rstrip()+'\n'+rule+'\n', encoding='utf-8')
    assert_bindings(read(OUT/'protected_inputs.json'))
    assert_bindings(read(OUT/'runtime_before.json'))
    state_paths = [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']
    save(OUT/'completion_report.json', dict(audit_and_prototype_checks_passed=True,
        all_author_requirements_complete=False, prototype_activated=False, progress=progress,
        runtime_unchanged_file_count=len(read(OUT/'runtime_before.json')),
        verified_report_hashes={rel(p):sha(p) for p in reports},
        current_state_hashes={rel(p):sha(p) for p in state_paths}))
    save(OUT/'manifest.json', {rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Audit/proof continuation saved; M08 visible; active selector/model unchanged.')


if __name__ == '__main__':
    main()
