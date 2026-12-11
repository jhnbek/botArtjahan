"""Save validated research and its failed selection guard without promotion."""
from datetime import datetime, timezone
import json

from prepare import OUT, T, ROOT, BASE, read, sha, write


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2,
                               allow_nan=False)+'\n', encoding='utf-8')


def main():
    checks = {}

    def check(name, condition):
        checks[name] = bool(condition)
        if not condition:
            raise AssertionError(name)

    independent = read(OUT/'independent_history_review.json')
    check('bounded_independent_checks_passed', independent['all_checks_passed'])
    check('selection_failure_preserved',
          independent['acceptance']['candidate_selection_acceptable'] is False)
    check('no_production_promotion',
          independent['acceptance']['production_promotion_allowed'] is False)
    for name in ['runtime_before.json', 'source_bindings.json']:
        check(name+'_unchanged', all(sha(ROOT/p) == digest
              for p, digest in read(OUT/name).items()))
    check('independent_review_hashes_current', all(sha(ROOT/p) == digest
          for p, digest in independent['checked_hashes'].items()))
    facts = read(OUT/'comparison_108955/chart_facts.json')
    check('comparison_sources_unchanged', all(sha(ROOT/s['path']) == s['sha256']
          for s in facts['sources'].values()))
    check('generic_reason_already_found', facts['generic_why_question_needed'] is False)
    score_review = read(OUT/'comparison_108955/score_scope_review.json')
    check('score_diagnosis_bound_without_algorithm_change',
          score_review['algorithm_changed'] is False and all(sha(ROOT/p) == digest
          for p, digest in score_review['source_bindings'].items()))
    question = read(OUT/'pending_author_question.json')
    check('only_scope_question_pending', question['status'] == 'sent_awaiting_author_answer'
          and question['new_author_pair_confirmed'] is False)
    check('real_prefix_checks_passed', all(c['passed'] for c in
          read(OUT/'late_conflict_review/real_prefix_verification.json')['checks']))
    for directory in ['result', 'mirror_result']:
        result = read(OUT/directory/'summary.json')
        check(directory+'_full_run', result['before_candidates'] == 546
              and result['after_candidates'] == 597 and result['selected_after'] == 26)
        check(directory+'_lost_Aug29_reported', result['unresolved_preferred'] == ['P107_MAY19']
              and result['protected_origin_and_type_preserved']['107432.6'] is False)
        check(directory+'_rejected_neighbors_not_returned',
              all(result['rejected_neighbors_stay_rejected'].values()))
        check(directory+'_roles_incomplete', result['Jan14_all_reviewed_roles_match'] is False)
        check(directory+'_runtime_unchanged', result['runtime_unchanged'] is True
              and result['production_promoted'] is False and result['model_retrained'] is False)
    check('Jan14_own_inflection_recognized_only_in_mirror_variant',
          read(OUT/'mirror_result/summary.json')['focus']['97963.2']['confirmed_inflection'] is True
          and read(OUT/'result/summary.json')['focus']['97963.2']['confirmed_inflection'] is False)

    active = read(T/'ACTIVE_SCENARIO_MODEL.json')
    check('active_model_manifest_matches_file', sha(ROOT/active['model_path']) == active['model_sha256'])
    active_relative = (ROOT/active['model_path']).relative_to(T).as_posix()
    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить с PN_history_resume_20261016/README.md. Исторический PN-решатель '
        'пересматривает основания хронологически, полные прогоны 597 кандидатов / 26 линий '
        'сохранены. Новые candidate и mirror_candidate не принимать: они теряют '
        '107432.6 / 29 августа 2025 в пользу 108955.5 / 16 июня. Точный старый отказ '
        'от июньской опоры найден в user_level_feedback.jsonl:50 (inflection; запилен, '
        'внутри канала); не путать со строкой200 / 108988 / 27 сентября. Ожидается '
        'только уточнение, остаётся ли июньская линия слабее августовской с учётом '
        'позднего зеркала; не повторять общую причину отказа и не считать выбранную '
        'по умолчанию опцию ответом. Проверить структурную силу, затем весь отбор '
        'и точные авторские пары без ручного ценового исключения. Jan14 в mirror_candidate '
        'получает зеркало и собственный излом, но Nov13 подтверждение ещё не учтено; '
        'March16/74900 имеет правильную БСУ, но собственный излом остаётся задачей. '
        'Далее чужой chop-запрет59081.4 и остальные уровни. Проверенный кандидат '
        'author_97963_roles_20261015/candidate и preferences_v12 остаются текущими. '
        'Активная торговая модель не заменена; независимая работа может продолжаться.'
    )
    headline = 'Продолжение BTC, 16 октября 2026: исторические основания и проверка полного отбора.'
    note = (headline+'\n'
            'Этап training/PN_history_resume_20261016: хронология ПН проверена на реальных '
            'закрытых префиксах, 23 теста и 45 проверок переноса прошли. Полная история '
            'возвращает январскую и мартовскую опоры, но новый отбор теряет августовский '
            'уровень. Поэтому исследовательские варианты этого этапа не продвинуты.\n'
            +next_action+'\n\n')
    handoff = ROOT/'TRAINING_HANDOFF.md'
    old = handoff.read_text(encoding='utf-8-sig')
    if not old.startswith(headline):
        handoff.write_text(note+old, encoding='utf-8')
    instructions = ROOT/'AGENTS.md'
    marker = 'Актуальное продолжение BTC, 16 октября 2026: PN_history_resume_20261016.'
    standing = (marker+'\n'
                'Последняя диагностика — training/PN_history_resume_20261016/README.md. '
                'Новый PN-решатель сохраняет временные интервалы допуска и пересматривает '
                'зависимости при поздних фактах. Не обходить решатель proposed_retained. '
                'Экспериментальные candidate/mirror_candidate дали597/26 и потеряли '
                '107432.6: не продвигать их, несмотря на технически успешные проверки. '
                'Текущий проверенный кандидат остаётся author_97963_roles_20261015/candidate.\n'
                'Точный отказ 108955.5/High16Jun2025 найден в user_level_feedback.jsonl:50 '
                '(inflection, запилен/внутри канала). Не путать с108988/Low27Sep и не '
                'превращать scoped отказ в универсальный ценовой blacklist. Общую причину '
                'повторно не спрашивать. Единственный новый вопрос касается влияния '
                'позднего зеркального подтверждения на сравнительную силу с Aug29; '
                'состояние — pending_author_question.json нового этапа.\n'
                'Jan14 собственный излом распознан в mirror_candidate, Nov13 автоматическое '
                'подтверждение всё ещё отсутствует. March16 правильная БСУ не равна '
                'доказанному собственному излому. Ответ Nov13 уже получен; не спрашивать '
                'его снова. Старые shadow-удаления остаются диагностикой.\n\n')
    old = instructions.read_text(encoding='utf-8-sig')
    if marker not in old:
        title, rest = old.split('\n', 1)
        instructions.write_text(title+'\n\n'+standing+rest.lstrip('\n'), encoding='utf-8')
    progress = dict(
        id='BTC_historical_PN_and_mirror_origin_research',
        status='mechanism_verified_full_selection_regression_not_promoted', updated_utc=now,
        report=f'{OUT.name}/README.md', experimental_candidate=f'{OUT.name}/mirror_candidate',
        current_candidate=f'{BASE.name}/candidate', candidates=597, selected=26,
        protected_origins_preserved=6, protected_origins_required=7, exact_author_pairs=9,
        lost_protected_origin=107432.6, occupying_neighbor=108955.5,
        mechanism_tests_passed=23, actual_projection_checks=45, real_prefix_checks=20,
        Jan14_both_origin_types_recognized=True, Nov13_confirmation_recognized=False,
        March16_origin_restored=True, March16_own_inflection_recognized=False,
        pending_scope_question=f'{OUT.name}/pending_author_question.json',
        independent_review=f'{OUT.name}/independent_history_review.json',
        model_retrained=False, active_model_changed=False, production_promoted=False,
        overall_goal_complete=False)
    prior_publication = OUT/'publication_verification.json'
    pointer_reconciliation = (read(prior_publication).get('metadata_pointer_reconciliation', [])
                              if prior_publication.exists() else [])
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T/name
        state = read(path)
        check(name+'_accepted_candidate_unchanged_before_publish',
              state['current_level_research_candidate'] == f'{BASE.name}/candidate')
        if state.get('current_model') != active_relative:
            pointer_reconciliation.append(dict(file=name, before=state.get('current_model'),
                after=active_relative, authority='ACTIVE_SCENARIO_MODEL.json',
                metadata_only=True, runtime_or_model_changed=False))
            state['current_model'] = active_relative
        state.update(updated_utc=now, current_next_action=next_action,
            current_level_origin_diagnostics=f'{OUT.name}/independent_history_review.json',
            current_level_experimental_candidate=f'{OUT.name}/mirror_candidate',
            latest_BTC_historical_PN_research=progress,
            previous_state_archive_before_PN_history_resume=f'{OUT.name}/source_checkpoint/{name}',
            current_pending_author_level_review=dict(status='awaiting_scope_clarification',
                questions=[question['question_id']], source=f'{OUT.name}/pending_author_question.json',
                independent_work_can_continue=True),
            current_standing_instructions_sha256=sha(instructions), current_handoff_sha256=sha(handoff))
        state['current_next_actions'] = [progress]+[
            x for x in state.get('current_next_actions', []) if x.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        save(path, state)
    write('publication_verification.json', dict(published_utc=now, checks=checks,
        all_checks_passed=all(checks.values()), metadata_pointer_reconciliation=pointer_reconciliation,
        accepted_level_candidate_changed=False, runtime_and_model_changed=False,
        new_candidate_selection_acceptable=False, overall_goal_complete=False))
    artifacts = {p.relative_to(ROOT).as_posix(): sha(p) for p in OUT.rglob('*')
                 if p.is_file() and p.name != 'artifact_manifest.json' and '__pycache__' not in p.parts}
    for p in [instructions, handoff, ROOT/'.gitignore', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        artifacts[p.relative_to(ROOT).as_posix()] = sha(p)
    write('artifact_manifest.json', artifacts)
    print(dict(checks_passed=len(checks), artifact_bindings=len(artifacts),
               accepted_candidate_changed=False, active_model_changed=False), flush=True)


if __name__ == '__main__':
    main()
