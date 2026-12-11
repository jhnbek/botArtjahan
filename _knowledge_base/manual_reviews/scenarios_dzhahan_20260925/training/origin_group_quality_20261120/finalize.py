"""Record the complete experiment without promoting an unresolved selector."""
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT / 'completion_report.json').exists()
    required = ['origin_review/report.json', 'group_quality_review/report.json',
                'integration_review/report_corrected.json', 'integration_review/fallback_report.json']
    for name in required:
        value = read(OUT / name)
        assert value['all_checks_passed'], name
        assert_bindings(value.get('source_hashes', {}))
    full = read(OUT / 'public_result/verification.json')
    review = read(OUT / 'full_review/report.json')
    assert_bindings(full['source_hashes'])
    assert_bindings(review.get('source_hashes', {}))
    assert review['technical_checks_passed'], 'Independent technical review requires investigation'
    evaluation = read(OUT / 'public_result/author_evaluation_v42.json')
    group = read(OUT / 'public_result/group_evaluation.json')
    assert_bindings(evaluation['source_hashes'])
    assert_bindings(group['source_hashes'])
    assert group['all_input_checks_passed']
    runtime = read(OUT / 'runtime_before.json')
    protected = read(OUT / 'protected_inputs.json')
    assert_bindings(runtime)
    assert_bindings(protected)
    active = read(ACTIVE / 'confirmations_result/snapshot.json')
    parent = read(TRIAL / 'public_result/snapshot.json')
    snapshot = read(OUT / 'public_result/snapshot.json')
    kept = lambda s: {r['price'] for r in s['selection_audit'] if r['decision'] == 'kept'}
    selected, previous = kept(snapshot), kept(parent)
    subject = next(r for r in snapshot['selection_audit'] if r['price'] == 90597.)
    failed = evaluation['selection_overrides_evaluation']['failed_selection_override_ids']
    conflicts = [r['price'] for r in group['selected_historical_group_conflicts']]
    stage = OUT.name
    now = datetime.now(timezone.utc).isoformat()
    progress = dict(id=stage, updated_utc=now, status='origin_route_tested_group_quality_remaining',
        report=f'{stage}/README.md', preferences=rel(PREFS),
        active_research_candidate=f'{ACTIVE.name}/candidate_confirmations',
        experiment=f'{stage}/candidate', experiment_promoted=False,
        closed_daily_bars=snapshot['closed_D1_count'], candidate_count=len(snapshot['selection_audit']),
        active_working_count=len(kept(active)), parent_trial_working_count=len(previous),
        trial_working_count=len(selected), parent_trial_added=sorted(selected-previous),
        parent_trial_removed=sorted(previous-selected),
        technical_checks_passed=review['technical_checks_passed'],
        technical_check_count=len(review['technical_checks']),
        semantic_checks_passed=review['semantic_checks_passed'],
        changed_parent_audit_rows=len(review['all_native_changes_against_parent']),
        full_pipeline_seconds=full['seconds'],
        author_constraints_pass=evaluation['passes_all_author_constraints'],
        failed_author_ids=failed, historical_group_gate_pass=group['passes_current_review_gate'],
        historical_group_conflict_prices=conflicts,
        level90597_decision=subject['decision'],
        level90597_native_best_contacts=[x['best']['index'] for x in subject['reaction_episodes']],
        independent_strength_unchanged=full['checks']['independent_strength_all687_exact'],
        own_scores_unchanged=full['checks']['independent_scores_all687_exact'],
        experimental_origin_route_implemented=True, selection_engine_active_changed=False,
        model_retrained=False, profitability_recalculated=False,
        runtime_changed=[], runtime_file_count=len(runtime), pending_author_questions=[],
        all385_semantically_reviewed=False, overall_goal_complete=False)
    save(OUT / 'completion_report.json', progress)
    actions = [
        dict(id='resolve_historical_reaction_fallback', status='in_progress',
             task='90 597: новый origin-route проверен, но удаление реакции 28 января переносит лучший '
                  'эпизод на контакт 21 января. Читать integration_review/fallback_report.json; '
                  'разобрать переход через доказанную границу внутри реакции, не удалять старые '
                  'подтверждения и не вводить отсечение по дате БСУ. Сохранить собственную силу и '
                  'принятые автором контрольные группы. Авторский отказ уже известен.'),
        dict(id='resolve_later_boundary_transition_quality', status='in_progress',
             task='115 750/J0242: group_quality_review/report.json и causal_observer фиксируют '
                  'пробой 117 896,7 внутри реакции 8–13 августа, после первого следующего бара. '
                  'Доказать структурную принадлежность движения с корректным временем допуска '
                  'ПН-границы; одного расширения окна и численного приоритета недостаточно. '
                  'Проверить также августовский и октябрьский эпизоды и качество ТВХ против '
                  'условного 114 710. Обязательный strong-BSU фильтр отвергнут контрольными примерами.'),
        dict(id='expand_group_source_coverage_and_finish_levels', status='remaining',
             task='Расширить проверки исторических групп на весь корпус авторских разборов; '
                  '687 обработанных кандидатов не равны 385 проверенным объяснениям. '
                  'Затем остальные уровни/монеты, сценарии, переобучение и доходность.')]
    save(OUT / 'next_actions.json', actions)
    save(OUT / 'questions.json', dict(pending=[], new_author_clarification_required=False,
                                    prior_answers_preserved=True))
    summary = (f'BTC, 20 ноября 2026: проверен origin-route с раздельными часами основания и сравнения.\n'
        f'Продолжение {stage}/README.md; предпочтения v42 прежние. Новый исследовательский candidate '
        f'пересчитан на {snapshot["closed_D1_count"]} D1/{len(snapshot["selection_audit"])} опорах, '
        f'{len(selected)} рабочих линий; не принят. 90 597: {subject["decision"]}, '
        f'лучшие native-контакты {progress["level90597_native_best_contacts"]}; '
        f'origin28Jan больше не даёт прежнего вклада, но более ранний21Jan возвращает часть того же '
        f'спада. У 115 750 отдельно доказан пробел next-close при позднем пересечении границы '
        f'10Aug; не отменять приоритет/допуск без нового структурного доказательства. '
        f'v42 FAIL={failed}; group conflicts={conflicts}. Собственные признаки/баллы, raw/PN '
        f'и каталог проверяются отдельно от native допуска. Активный candidate_confirmations '
        f'не заменён. Не повторять причины отказов90 597/J0242/116123/114061.7, не добавлять '
        f'универсальный минимум касаний/обязательную сильнуюБСУ/ценовые запреты. '
        f'Новых вопросов нет; 194 торговых файла прежние, обучение и доходность не пересчитывались.\n\n')
    agents = ROOT / 'AGENTS.md'
    content = agents.read_text(encoding='utf-8')
    first, rest = content.split('\n', 1)
    agents.write_text(first + '\n\n' + summary + rest.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    handoff.write_text(summary + handoff.read_text(encoding='utf-8'), encoding='utf-8')
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        path = T / name
        state = read(path)
        assert state['current_level_research_candidate'] == f'{ACTIVE.name}/candidate_confirmations'
        state.update(updated_utc=now, overall_goal_complete=False,
            latest_BTC_origin_group_quality_progress=progress,
            current_next_action=actions[0]['task'], current_next_actions=actions,
            current_level_unaccepted_candidate=f'{stage}/candidate',
            current_level_unaccepted_working_selection=f'{stage}/public_result/working_selection.json',
            current_level_unaccepted_evaluation=f'{stage}/public_result/author_evaluation_v42.json',
            current_level_unaccepted_candidate_review=f'{stage}/full_review/report.json',
            current_level_unaccepted_group_evaluation=f'{stage}/public_result/group_evaluation.json',
            current_level_origin_contact_review=f'{stage}/integration_review/report_corrected.json',
            current_level_local_group_quality_review=f'{stage}/group_quality_review/report.json',
            current_standing_instructions_sha256=sha(agents),
            current_handoff_sha256=sha(handoff),
            current_level_pending_author_question=None,
            current_pending_author_level_review=dict(status='no_pending_questions',
                questions=f'{stage}/questions.json', pending_ids=[], independent_work_can_continue=True))
        for task in state.get('tasks', []):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                    'causal_channel_accumulation_reaction_attribution',
                    'audit_independent_or_combined_level_foundations'):
                task.update(status='in_progress_origin_fallback_and_group_quality', latest_progress=progress,
                            latest_report=f'{stage}/README.md', current_next_action=actions[0]['task'],
                            current_remaining_work=actions, pending_author_questions=[])
        save(path, state)
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT / 'runtime_after.json', {p: sha(ROOT/p) for p in runtime})
    save(OUT / 'state_after_hashes.json', {rel(p): sha(p) for p in (
        ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', T/'TRAINING_STATE.json',
        T/'NEXT_MODEL_TASKS.json', ROOT/'.gitignore')})
    save(OUT / 'manifest.json', {rel(p): sha(p) for p in OUT.rglob('*')
        if p.is_file() and p.name != 'manifest.json' and '__pycache__' not in p.parts})
    print(json.dumps(progress, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
