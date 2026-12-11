"""Publish the bounded research selection after independent and author-source checks."""
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, PREVIOUS, read, write, sha


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    checks = {}

    def check(name, condition):
        checks[name] = bool(condition)
        if not condition:
            raise AssertionError(name)

    independent = read(OUT/'independent_review.json')
    summary = read(OUT/'result/summary.json')
    changed = read(OUT/'changed_origins_review.json')
    check('independent_checks_passed', independent['all_checks_passed'])
    check('research_only_allowed', independent['research_selection_promotion_allowed'] is True
          and independent['production_promotion_allowed'] is False)
    check('independent_hashes_current', all(sha(ROOT/p) == h for p, h in independent['checked_hashes'].items()))
    check('delta_no_known_author_contradiction', changed['known_author_contradictions'] == [])
    check('delta_source_hashes_current', all(sha(ROOT/p) == h for p, h in changed['checked_hashes'].items()))
    check('runtime_and_active_model_unchanged', all(sha(ROOT/p) == h for p, h in read(OUT/'runtime_before.json').items()))
    check('prior_sources_unchanged', all(sha(ROOT/p) == h for p, h in read(OUT/'source_bindings.json').items()))
    preferences = read(OUT/'source_preferences_v13.json')
    old = read(BASE/'source_preferences_v12.json')
    check('all_23_previous_pairs_unchanged', preferences['preferences'][:-1] == old['preferences'])
    check('one_exact_pair_added', preferences['preferences'][-1]['id'] == 'P107_JUN16'
          and preferences['summary']['exact_origin_learning_eligible'] == 10)
    check('preference_sources_unchanged', all(sha(ROOT/s['path']) == s['sha256'] for s in preferences['sources'].values()))
    check('author_question_resolved', read(OUT/'question_resolution.json')['status'] == 'resolved_by_author')
    check('all_geometry_and_historical_context_preserved', summary['full_preselection_geometry_unchanged']
          and summary['historical_PN_context_unchanged'] and summary['current_candidates'] == 597)
    check('research_selection_guard_passed', summary['eligible_for_bounded_research_selection'])
    check('protected_origins_preserved', len(summary['protected_origins_preserved']) == 7
          and all(summary['protected_origins_preserved'].values()))
    check('rejected_neighbors_remain_excluded', all(summary['rejected_neighbors_stay_rejected'].values()))
    check('all_10_selection_constraints_checked', summary['pair_count'] == 10
          and summary['all_exact_author_selection_constraints_pass']
          and not summary['selection_violations'] and not summary['unresolved_preferred'])
    check('exact_selection_change_recorded', summary['selected_current'] == 25
          and summary['added_vs_previous'] == [107432.6]
          and summary['removed_vs_previous'] == [105952.9, 108955.5])
    check('remaining_roles_not_claimed_complete', summary['Jan14_all_reviewed_roles_match'] is False)
    test = read(OUT/'score_analysis/test_result.json')
    check('six_meaningful_tests_passed', test['tests_run'] == 6 and test['successful'])
    active = read(T/'ACTIVE_SCENARIO_MODEL.json')
    check('active_model_still_original', sha(ROOT/active['model_path']) == active['model_sha256'])
    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить BTC с author_reaction_priority_20261016/README.md. Новый ответ по June16 '
        'и Aug29 сохранён, вопрос закрыт: сильное собственное движение29августа предпочтительнее '
        'двух совпадений без сильного начала16июня. Исправлен пропущенный вклад собственного бара '
        'после подтверждения роли излома; старый допуск и канальные условия сохранены. '
        'Текущий исследовательский кандидат author_reaction_priority_20261016/candidate: '
        '597 опор / 25 линий, 7 контрольных опор сохранены, 10 точных ограничений выполнены '
        '(6 пар с обоими участниками, 4 с отсутствующим вторым). Предпочтения v13. '
        'Не превращать пример в общий порог3ATR, число касаний2, абсолютный приоритет изломов '
        'или ценовой blacklist. Продолжить автоматическое Nov13 подтверждение97963.2, '
        'собственный мартовский излом74900, чужой chop-запрет59081.4, оставшиеся уровни '
        'и обучение общей силы движения. Неизвестные автору новые линии не считать '
        'одобренными или отрицательными метками. Повторных вопросов по June16/Aug29/Nov13 нет. '
        'Торговая модель и runtime не заменены, общая цель не завершена.'
    )
    headline = 'Продолжение BTC, 16 октября 2026: исправлен выбор 29 августа вместо 16 июня.'
    note = (headline+'\n'
        'Этап training/author_reaction_priority_20261016/README.md. Авторский ответ сохранён '
        'дословно; прежний вопрос закрыт. Отбор больше не теряет107432.6;108955.5 уступает '
        'ему без ручного запрета цены. Исправление касается последовательности учёта '
        'уже подтверждённого собственного излома, а не подбора численного порога реакции.\n'
        +next_action+'\n\n')
    handoff = ROOT/'TRAINING_HANDOFF.md'
    prior = handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(headline):
        handoff.write_text(note+prior, encoding='utf-8')
    instructions = ROOT/'AGENTS.md'
    marker = 'Актуальное уточнение BTC, 16 октября 2026: author_reaction_priority_20261016.'
    standing = (marker+'\n'
        'Автор разрешил сравнениеJune16/Aug29: у16июня нет сильной реакции/начала, '
        'видны два совпадающих бара;29августа дал сильное движение. Источник '
        'training/author_reaction_priority_20261016/author_instruction.json. Ожидание '
        'вопроса из PN_history_resume ниже отменено; не спрашивать заново.\n'
        'Текущий исследовательский кандидат — author_reaction_priority_20261016/candidate, '
        'source_preferences_v13.json. Он учитывает собственный обычный бар после '
        'подтверждения роли, сохраняя pre-role admission. Полные597кандидатов/25линий; '
        '7контрольных опор сохранены;10ограничений без нарушения, лишь6пар полностью '
        'представлены обеими опорами. Прежние PN_history candidate/mirror_candidate '
        'не активировать сами по себе: исправленный отбор только в новом этапе.\n'
        'Совпадение двух баров не является само по себе сильным началом движения. '
        'Не вводить отсюда универсальный максимум2касания, порог3ATR или абсолютный '
        'inflection-first. Позднее зеркало и сила исходного основного движения '
        'разделяются. Численные веса прежние; ручных ценовых исключений нет.\n'
        'Nov13 подтверждение97963.2, собственныйMarch16/74900 и чужойchop59081.4 '
        'остаются задачами. Пять других изменений от старого24набора не имеют '
        'найденной прямой авторской метки: unknown не превращать в approval/negative. '
        'Рабочая торговая модель не изменена; общая сила движения не считается '
        'полностью обученной по исправлению одной асимметрии.\n\n')
    prior = instructions.read_text(encoding='utf-8-sig')
    if marker not in prior:
        title, rest = prior.split('\n', 1)
        instructions.write_text(title+'\n\n'+standing+rest.lstrip('\n'), encoding='utf-8')
    progress = dict(id='BTC_own_role_strength_and_June16_comparison',
        status='bounded_research_selection_verified', updated_utc=now,
        report=f'{OUT.name}/README.md', candidate=f'{OUT.name}/candidate',
        source_preferences=f'{OUT.name}/source_preferences_v13.json',
        selected_before=26, selected_after=25, candidates=597,
        protected_origins=7, exact_constraints=10, fully_represented_pairs=6,
        absent_disfavored_pairs=4, unresolved_preferred=[], selection_violations=[],
        tests_passed=6, independent_review=f'{OUT.name}/independent_review.json',
        changed_origins_review=f'{OUT.name}/changed_origins_review.json',
        author_question_resolved=True, all_author_roles_complete=False,
        all_selected_origins_author_approved=False, model_retrained=False,
        production_promoted=False, overall_goal_complete=False)
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T/name
        state = read(path)
        check(name+'_active_model_matches_manifest',
              (T/state['current_model']).resolve() == (ROOT/active['model_path']).resolve())
        state.update(updated_utc=now, current_next_action=next_action,
            current_level_preference_source=f'{OUT.name}/source_preferences_v13.json',
            current_level_research_candidate=f'{OUT.name}/candidate',
            current_level_experimental_candidate=f'{OUT.name}/candidate',
            current_level_working_selection=f'{OUT.name}/result/working_selection.json',
            current_level_origin_diagnostics=f'{OUT.name}/result/summary.json',
            current_level_required_evaluators=[f'{OUT.name}/evaluate_preferences.py',
                                               f'{BASE.name}/evaluate_roles.py'],
            current_level_role_supervision=f'{BASE.name}/role_supervision.json',
            latest_BTC_own_role_strength_progress=progress,
            previous_state_archive_before_author_reaction=f'{OUT.name}/source_checkpoint/{name}',
            current_pending_author_level_review=dict(status='resolved', questions=[],
                resolution=f'{OUT.name}/question_resolution.json', independent_work_can_continue=True),
            current_standing_instructions_sha256=sha(instructions), current_handoff_sha256=sha(handoff))
        state['current_next_actions'] = [progress]+[
            r for r in state.get('current_next_actions', []) if r.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action,
                            latest_author_rule_resolution=f'{OUT.name}/question_resolution.json')
        save(path, state)
    write('publication_verification.json', dict(published_utc=now, checks=checks,
        all_checks_passed=all(checks.values()), promoted_as_current_research_candidate=True,
        production_promoted=False, active_model_changed=False, overall_goal_complete=False))
    artifacts = {p.relative_to(ROOT).as_posix(): sha(p) for p in OUT.rglob('*')
                 if p.is_file() and p.name != 'artifact_manifest.json' and '__pycache__' not in p.parts}
    for p in [instructions, handoff, ROOT/'.gitignore', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        artifacts[p.relative_to(ROOT).as_posix()] = sha(p)
    write('artifact_manifest.json', artifacts)
    print(dict(checks_passed=len(checks), artifact_bindings=len(artifacts),
               research_candidate_updated=True, active_model_changed=False), flush=True)


if __name__ == '__main__':
    main()
