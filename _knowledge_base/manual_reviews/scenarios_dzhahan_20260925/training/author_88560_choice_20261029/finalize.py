"""Make the new author choice the current continuation point."""
from save_choice import OUT, T, ROOT, OLD, SOURCE, POS, NEG, read, save, sha, rel
from datetime import datetime, timezone


def main():
    assert not (OUT / 'completion_report.json').exists()
    evaluation = read(OUT / 'native_author_evaluation_v38.json')
    legacy = evaluation['legacy_evaluation']
    assert legacy['failed_manual_target_ids'] == ['A20261029_88560_EXACT_PRICE_COMPONENT']
    assert legacy['failed_scoped_selection_ids'] == [POS]
    assert not legacy['failed_unary_ids']
    assert not evaluation['selection_overrides_evaluation']['failed_selection_override_ids']
    save(OUT / 'legacy_author_evaluation.json', legacy)
    checks = read(OUT / 'role_evaluation/report.json')['checks']
    assert all(value for key, value in checks.items() if key != 'existing_author_working_constraints_pass')
    prefs = read(OUT / 'source_preferences_v38.json')
    scoped = prefs['author_scoped_origin_selection_reviews']
    assert [(r['id'], r['working_selection']) for r in scoped if r['price'] == 88560.1] == [(POS, True)]
    assert [(r['id'], r['working_selection']) for r in scoped if r['price'] == 89828.0] == [(NEG, False)]
    view = read(OUT / 'author_reviewed_working_targets.json')
    assert len(view['targets']) == 18
    assert 88560.1 in [r['price'] for r in view['targets']]
    assert 89828.0 not in [r['price'] for r in view['targets']]
    save(OUT / 'selection_coverage.json', dict(native_selected_count=18,
        author_reviewed_target_count=18, withdrawn_author_target=89828.0,
        selected_existing_robot_target=88560.1, native_target_missing=88560.1,
        new_choice_saved=True, candidate_changed=False, no_new_price_verification=True,
        other_previous_constraints_pass=True, all_current_native_constraints_pass=False))
    now = datetime.now(timezone.utc).isoformat()
    message = ('Автор изменил решение: удалить текущий авторский уровень 89 828 и оставить ранее '
        'предложенный уровень робота 88 560 (сохранённая идентичность 88 560,1 / High 2 апреля 2025). '
        'Повторная сверка цены не нужна и не запрашивается. Текущая разметка — '
        'author_88560_choice_20261029/source_preferences_v38.json; в текущем авторском наборе '
        '89 828 заменён на 88 560,1. Прежний отказ от 88 560,1 и обязательное восстановление '
        '89 828 отменены; старые ответы сохранены только как история. Не переносить подтверждения '
        '89 828/90 025 на выбранную линию. Обязательная цель 90 025 не восстановлена. '
        'Вопросов автору по этому выбору нет. Исследовательский алгоритм пока прежний: '
        'neighbor_structure_20261029/candidate. Сравнение сохранённого результата с новой разметкой '
        'показывает, что автоматический отбор ещё не оставляет 88 560,1. Это оставшаяся задача '
        'отбора, а не вопрос цены и не основание повторять вопрос автору. Остальные прежние '
        'ограничения и роли сохранены. Торговая модель не переобучалась; общая работа продолжается.')
    marker = 'BTC, 29 октября 2026: последнее решение — оставить робота 88 560, убрать авторский 89 828.'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        path = ROOT / name
        body = path.read_text(encoding='utf-8-sig')
        assert marker not in body
        notice = marker + '\n' + message + '\n\n'
        if name == 'AGENTS.md':
            title, rest = body.split('\n', 1)
            body = title + '\n\n' + notice + rest.lstrip('\n')
        else:
            body = notice + body
        path.write_text(body, encoding='utf-8')
    progress = dict(id=OUT.name, updated_utc=now, status='author_choice_reversed_saved_native_selection_remaining',
        report=OUT.name + '/README.md', preferences=OUT.name + '/source_preferences_v38.json',
        keep_robot_price=88560.1, withdraw_author_price=89828.0, candidate_changed=False,
        native_matches_new_choice=False, new_price_verification_required=False,
        pending_questions=[], model_retrained=False, overall_goal_complete=False)
    cancelled = dict(status='cancelled_for_withdrawn_author89828_target', author_source_id=SOURCE,
        cancelled_target='A20261029_89828_NOV11_EXACT_WORKING_ORIGIN',
        general_historical_origin_research_not_cancelled=True, immediate_target_recovery_required=False)
    task_ids = ['reanalyze_all_author_levels_ultra_with_primary_KB',
        'audit_independent_or_combined_level_foundations', 'causal_channel_accumulation_reaction_attribution']
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T / name
        state = read(path)
        state.update(updated_utc=now, current_next_action=message,
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name + '/native_author_evaluation_v38.json',
            current_level_author_evaluation=OUT.name + '/legacy_author_evaluation.json',
            current_level_native_satisfies_all_current_constraints=False,
            current_level_all_working_author_approved=False,
            current_author_reviewed_level_view=OUT.name + '/author_reviewed_working_targets.json',
            current_author_reviewed_level_view_source='explicit_author_changed_choice_not_native_output',
            current_level_selected_author_coverage=OUT.name + '/selection_coverage.json',
            current_level_source_typed_role_evaluation=OUT.name + '/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name + '/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name + '/role_evaluation/71805_source_group.json',
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name + '/questions.json',
            current_level_pending_author_question=None, current_level_pending_author_questions=[],
            current_pending_author_level_review=dict(status='explicit_choice_no_questions',
                questions=OUT.name + '/questions.json', pending_ids=[], independent_work_can_continue=True),
            current_level_neighbor88560_priority_reason_resolved=True,
            current_level_neighbor88560_priority_status='previous_rejection_revoked_keep_existing_robot_level',
            current_level_neighbor88560_automatic_priority_resolved=False,
            current_level_neighbor_relation_supervision=OUT.name + '/author_reply.json',
            current_level_neighbor_relation_sources=[OUT.name + '/author_reply.json'],
            current_level_historical_origin_recovery=cancelled,
            current_level_selection_hypothesis_status=progress['status'],
            latest_author88560_choice=progress,
            current_standing_instructions_sha256=sha(ROOT / 'AGENTS.md'),
            current_handoff_sha256=sha(ROOT / 'TRAINING_HANDOFF.md'), overall_goal_complete=False)
        args = state.get('current_level_role_evaluator_arguments', {})
        args.update({'--working-evaluation': OUT.name + '/native_author_evaluation_v38.json',
            '--output-dir': OUT.name + '/role_evaluation'})
        state['current_level_role_evaluator_arguments'] = args
        for old in state.get('current_next_actions', []):
            if old.get('id') == OLD.name:
                old.update(status='superseded_by_author_choice_reversal', superseded_by=OUT.name,
                    historical_record_only=True, pending_questions=[])
            if old.get('id') == 'neighbor_structure_20261029':
                old.update(pending_questions=[], previous_priority_question_resolved_by=SOURCE)
        state['current_next_actions'] = [progress] + state.get('current_next_actions', [])
        if 'latest_author89828_revision' in state:
            state['latest_author89828_revision'].update(status='superseded_author_withdrew_target',
                superseded_by=OUT.name, historical_record_only=True)
        if 'latest_neighbor_structure_progress' in state:
            state['latest_neighbor_structure_progress'].update(pending_questions=[], previous_priority_question_resolved_by=SOURCE)
        for task in state.get('tasks', []):
            if task.get('id') in task_ids or task.get('latest_report') == OLD.name + '/README.md':
                task.update(current_next_action=message, latest_report=progress['report'],
                    latest_research_progress=progress, pending_author_questions=[], historical_origin_recovery=cancelled)
        save(path, state)
    rules = ROOT / '.gitignore'
    body = rules.read_text(encoding='utf-8')
    rule = '!/' + rel(OUT) + '/**/*.py'
    if rule not in body:
        rules.write_text(body.rstrip() + '\n' + rule + '\n', encoding='utf-8')
    for label in ['protected_inputs.json', 'runtime_before.json']:
        for path, digest in read(OUT / label).items():
            assert sha(ROOT / path) == digest, path
    save(OUT / 'completion_report.json', dict(choice_saved=True, supersession_consistent=True,
        author_target_replaced=True, protected_inputs_unchanged=True, runtime_unchanged=True,
        native_new_choice_not_yet_implemented=True, previous_constraints_preserved=True,
        no_new_price_verification=True, progress=progress,
        current_state_hashes={rel(p): sha(p) for p in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md',
            T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']}))
    save(OUT / 'manifest.json', {rel(p): sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name != 'manifest.json' and '__pycache__' not in p.parts})
    print('Choice saved in preferences, author working set, handoff and tasks. Native selection remains explicit follow-up.')


if __name__ == '__main__':
    main()
