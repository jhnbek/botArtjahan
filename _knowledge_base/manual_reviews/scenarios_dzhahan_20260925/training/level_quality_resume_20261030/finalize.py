"""Save this bounded research checkpoint without promoting the proposal."""
from datetime import datetime, timezone
from pathlib import Path
from checkpoint import OUT, T, ROOT, read, sha, save

STAGE = OUT.name


def check_bindings(bindings):
    for name, digest in bindings.items():
        assert sha(ROOT / name) == digest, name


def main():
    assert not (OUT / 'verification.json').exists(), 'Checkpoint already finalized'
    runtime = read(OUT / 'runtime_before.json')
    protected = read(OUT / 'protected_inputs.json')
    check_bindings(runtime)
    check_bindings(protected)
    source = read(OUT / 'source_review/report.json')
    strength = read(OUT / 'strength_review/report.json')
    gate = read(OUT / 'strength_review/causality_gate/report.json')
    causal = read(OUT / 'causal_credit_acceptance.json')
    prefixes = read(OUT / 'prefix_replay/report.json')
    prototype = read(OUT / 'source_review/temporal85211/prototype_review.json')
    temporal = read(OUT / 'source_review/temporal85211/report.json')
    independent = read(OUT / 'strength_review/temporal_prototype_review.json')
    reports = [source, strength, gate, causal, prefixes, prototype, temporal, independent]
    for report in reports:
        check_bindings(report.get('source_hashes', {}))
    check_bindings(read(OUT / 'source_review/temporal85211/source_bindings.json'))
    assert source['all_checks_passed'] and strength['all_checks_passed']
    assert prefixes['all_execution_checks_passed']
    assert prototype['all_checks_passed'] and independent['all_checks_passed']
    assert temporal['all_checks_passed']
    assert gate['evaluator_controls_passed']
    assert not gate['all_checks_passed'] and not causal['causal_credit_passed']
    assert causal['selection_passed'] and causal['identity_and_closed_clock_passed']
    assert len(runtime) == 194
    cert = read(OUT / 'source_review/temporal85211/certificate.json')['certificate']
    assert cert['formation_group']['indices'] == [398, 420, 421]
    assert cert['known_at_ms'] == 1766016000000
    assert not cert['working_selection_authorized'] and not cert['strength_change_authorized']
    assert not cert['automatic_orders_allowed']
    now = datetime.now(timezone.utc).isoformat()
    verification = dict(
        schema='level_quality_checkpoint_verification_v1', updated_utc=now,
        research_checks_passed=True, algorithm_semantic_acceptance_passed=False,
        checks=dict(source_inventory_verified=True, working_pair_audit_verified=True,
                    two_closed_prefix_replays_completed=True,
                    temporal_prototype_checks_passed=True,
                    independent_prototype_review_passed=True,
                    causal_gate_detects_real_unfixed_error=True,
                    frozen_sources_unchanged=True, runtime_194_unchanged=True),
        source_check_count=len(source['checks']), strength_check_count=len(strength['checks']),
        prototype_check_count=len(prototype['checks']),
        temporal_diagnostic_check_count=len(temporal['checks']),
        independent_check_count=len(independent['checks']),
        runtime_count=len(runtime), protected_file_count=len(protected),
        remaining_semantic_failures=['Apr20 reaction credit on rejected83774.3',
                                     'Dec17 own group absent in native discovery/catalog'],
        active_candidate_changed=False, prototype_wired=False,
        working_count=19, model_retrained=False, profitability_recalculated=False,
        overall_goal_complete=False)
    save(OUT / 'verification.json', verification)
    save(OUT / 'runtime_after.json', runtime)
    save(OUT / 'questions.json', dict(pending=[], newly_asked=[],
         reason='Existing author explanations and primary KB resolve these cases; no repeated question needed.'))
    progress = dict(id=STAGE, updated_utc=now,
        status='source_audit_and_temporal_prototype_verified_two_semantic_gaps_remaining',
        report=f'{STAGE}/README.md', verification=f'{STAGE}/verification.json',
        source_review=f'{STAGE}/source_review/report.json',
        strength_review=f'{STAGE}/strength_review/report.json',
        causal_credit_evaluation=f'{STAGE}/causal_credit_acceptance.json',
        causal_credit_passed=False,
        temporal_prototype=f'{STAGE}/source_review/temporal85211/prototype.py',
        temporal_prototype_review=f'{STAGE}/source_review/temporal85211/prototype_review.json',
        temporal_prototype_independent_review=f'{STAGE}/strength_review/temporal_prototype_review.json',
        temporal_group_known_at_ms=1766016000000, temporal_prototype_wired=False,
        active_candidate_changed=False, working_count=19, pending_questions=[],
        all_385_semantically_reviewed=False, model_retrained=False,
        profitability_recalculated=False, overall_goal_complete=False)
    save(OUT / 'completion_report.json', progress)
    next_actions = [
        dict(id='integrate_native_PN_chop_held_group_catalog', status='verified_prototype_unwired',
             task='Подключить общий поиск собственной лимитной группы под чужим PN-распилом к исследовательскому каталогу. Проверить декабрьский и текущий срезы, все v38/роли/покрытие; сохранить чужие события и даты закрытия. Наличие группы не даёт балл или ТВХ.',
             prototype=progress['temporal_prototype']),
        dict(id='correct_Apr20_reaction_credit', status='source_bound_acceptance_failed',
             task='Исправить присвоение роста 21–22 апреля 2025 нижнему касанию 83 774 общим причинным правилом; сохранить обычное касание. Учитывать только доступные тогда границы, не ноябрьскую опору. Новый evaluate_causal_credit.py обязан пройти после исправления.',
             evaluation=progress['causal_credit_evaluation']),
        dict(id='continue_full_source_level_quality_review', status='in_progress',
             task='Продолжить смысловую сверку 385 записей, силы и переноса на другие истории. Для 26 ранних записей причина известна лишь по категории, точная БСУ/область отказа не восстановлена; не делать ценовое совпадение точной отрицательной меткой.')]
    save(OUT / 'next_actions.json', next_actions)
    note = (
        'BTC, 30 октября 2026: раннее распознавание группы и причинная оценка силы.\n'
        f'Продолжение {STAGE}/README.md. Проверены 24 предпочтения и 40 авторских уточнений v38: '
        '10 сопоставимых строгих пар и 21 числовая метка отбора выполняются. '
        '26 ранних записей остаются без точной БСУ/области отказа; семь совпавших цен уже отвергнуты, '
        'нового авторского вопроса не нужно. Свежие прогоны на закрытиях 18 апреля и 17 декабря 2025 '
        'выявили ранний пропуск 85211.1: чужой PN-распил 86055.5 подавляет собственную группу '
        '24 ноября, 16–17 декабря. Отдельный общий прототип доказал группу по закрытым данным '
        'после 17 декабря; каждый чужой владелец воспроизведён native PN-производителем. '
        'Прототип проверен, но не подключён к discovery/каталогу/силе/ТВХ. '
        'Вторая ошибка: исключённая 83774.3 всё ещё получает вклад роста 21–22 апреля; '
        'evaluate_causal_credit.py сейчас обязан завершаться FAIL. Правильный отбор не равен '
        'правильному причинному объяснению. Не переносить ноябрьскую цену в апрель и не подбирать веса. '
        'Следующее: общая интеграция доказательства группы с регрессией, затем исправление причинного '
        'вклада и продолжение полной сверки. Active formation_catalog_20261029, 19 рабочих линий, '
        'v38, каталог и 194 runtime-файла неизменны; 88560.1 сохранён. Модель/доходность не пересчитаны, '
        'общая работа не завершена. Источники, две ошибки и точные дальнейшие задачи сохранены в новом этапе.\n'
    )
    agents = ROOT / 'AGENTS.md'
    text = agents.read_text(encoding='utf-8')
    first, rest = text.split('\n', 1)
    agents.write_text(first + '\n\n' + note + '\n' + rest.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    handoff.write_text(note + '\n' + handoff.read_text(encoding='utf-8'), encoding='utf-8')
    for filename in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T / filename
        state = read(path)
        state.update(updated_utc=now, overall_goal_complete=False,
            latest_level_quality_resume_progress=progress,
            current_next_action=next_actions[0]['task'],
            current_level_author_bar_review=f'{STAGE}/README.md',
            current_level_author_bar_questions=f'{STAGE}/questions.json',
            current_level_pending_author_question=None,
            current_level_pending_author_questions=[],
            current_level_pending_held_PN_group_prototype=progress['temporal_prototype'],
            current_level_pending_held_PN_group_prototype_wired=False,
            current_level_causal_credit_evaluation=progress['causal_credit_evaluation'],
            current_level_causal_credit_expected_failure=True,
            current_level_native_satisfies_all_current_constraints=False,
            current_level_v38_constraints_pass=True,
            current_level_native_constraints_scope='v38 labels and catalog area coverage pass; added Apr20 causal-credit and Dec17 temporal-formation requirements remain unresolved',
            current_standing_instructions_sha256=sha(agents), current_handoff_sha256=sha(handoff))
        evaluator = f'{STAGE}/evaluate_causal_credit.py'
        required = state.setdefault('current_level_required_evaluators', [])
        if evaluator not in required:
            required.append(evaluator)
        state['current_level_causal_credit_evaluator_arguments'] = {
            '--snapshot':'formation_catalog_20261029/result/snapshot.json',
            '--raw':'formation_catalog_20261029/result/preselection.json',
            '--output':'<new-stage>/causal_credit_acceptance.json'}
        ids = {a['id'] for a in next_actions}
        state['current_next_actions'] = next_actions + [a for a in state.get('current_next_actions', []) if a.get('id') not in ids]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task['status'] = 'in_progress_temporal_formation_and_causal_strength_gaps'
                task['latest_progress'] = progress
        save(path, state)
    save(OUT / 'state_after_hashes.json', {p.relative_to(ROOT).as_posix():sha(p) for p in
         [agents, handoff, T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json', ROOT/'.gitignore']})
    check_bindings(runtime)
    check_bindings(protected)
    manifest = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(OUT.rglob('*'))
                if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'}
    save(OUT / 'manifest.json', manifest)
    print(f'Saved verified research checkpoint ({len(manifest)} files). Two semantic gaps remain; runtime194 unchanged.')


if __name__ == '__main__':
    main()
