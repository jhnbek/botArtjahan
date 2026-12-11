"""Publish the reviewed BTC research correction, keeping unresolved targets explicit."""
from datetime import datetime, timezone
import argparse
import json
from prepare_review import OUT, ROOT, T, read, write, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        manifest = read(OUT / 'artifact_manifest.json')
        failed = [p for p, h in manifest.items() if sha(ROOT / p) != h]
        runtime = read(OUT / 'runtime_before.json')
        failed += [p for p, h in runtime.items() if sha(ROOT / p) != h]
        if failed:
            raise AssertionError(failed)
        print({'artifact_bindings': len(manifest), 'runtime_bindings': len(runtime), 'verified': True})
        return

    checks = {}
    def check(name, value):
        checks[name] = bool(value)
        if not value:
            raise AssertionError(name)

    def check_bindings(name, report, key):
        bindings = report[key]
        check(name, bool(bindings) and all(sha(ROOT / p) == h for p, h in bindings.items()))

    alignment = read(OUT / 'author_alignment.json')
    check('author_alignment', alignment['all_checks_passed'])
    check_bindings('author_alignment_sources', alignment, 'source_bindings')
    trace = read(OUT / 'selection_trace.json')
    check('selection_trace_verified', trace['all_checks_passed'])
    check_bindings('selection_trace_sources', trace, 'source_hashes')
    integration = read(OUT / 'integrated_retest_report.json')
    review = read(OUT / 'independent_review.json')
    check('integration_verified', integration['all_checks_passed'])
    check_bindings('integration_sources', integration, 'source_hashes')
    check('independent_review_verified', review['all_checks_passed'])
    check('independent_review_no_required_corrections', not review['required_corrections'])
    check_bindings('independent_review_sources', review, 'source_hashes')
    evaluation = read(OUT / 'candidate_author_evaluation.json')
    check_bindings('evaluation_sources', evaluation, 'source_bindings')
    check('ten_previous_pairs', evaluation['exact_pairs_pass'])
    check('manual_working_target', evaluation['manual_working_targets_pass'])
    check('Apr6_remains_explicitly_unresolved', not evaluation['unary_passes'] and
          not evaluation['passes_all_author_constraints'] and len(evaluation['failed_unary_ids']) == 1)
    check('evaluation_negative_controls', all(v['negative_control_passed'] for v in
                                              evaluation['negative_controls'].values()))
    working = read(OUT / 'result/working_selection.json')
    prices = {r['price'] for r in working['selection']}
    check('working_selection_25_and_manual_price', len(prices) == 25 and 90025. in prices
          and 90599.9 not in prices and 83774.3 in prices)
    runtime = read(OUT / 'runtime_before.json')
    check('runtime_unchanged', len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items()))
    questions = read(OUT / 'questions.json')
    check('winter_answer_saved', any(q['id'] == 'BTC_winter_90599_90589_working_level_and_origin'
          and q['status'] == 'answered_working_price_and_witnesses' for q in questions['resolved']))
    check('only_previous_Apr13_question_pending', [q['id'] for q in questions['pending']] ==
          ['BTC_86099_April13_origin_quality'])
    states = {}
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        check(name + '_unchanged_during_review', sha(T / name) == sha(OUT / 'source_checkpoint' / name))
        state = read(T / name)
        check(name + '_prior_candidate', state['current_level_research_candidate'] ==
              'mirror_availability_20261016/candidate')
        check(name + '_active_model', state['current_model'] == 'LP_runtime_guard_20261014/model.json')
        states[name] = state
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        check(name + '_unchanged_during_review', sha(ROOT / name) == sha(OUT / 'source_checkpoint' / name))

    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить BTC с author_90025_review_20261019/README.md. Автор подтвердил рабочую линию '
        '90 025 по барам 27–29 ноября 2025 и 12 января 2026; зимний вопрос закрыт. '
        'Единственный новый БСУ не назначен, существование соседних линий этим ответом не отрицается. '
        'Предпочтения v15 сохраняют прежние 10 точных пар и отрицательную рабочую метку Apr6. '
        'В исследовательском candidate исправлено повторное обычное подтверждение уже существующего '
        'уровня после распила и полностью отделившегося бара. Основание известно до нового контакта; '
        'старый распил и роли ЛП сохранены, новые допуски и ручные цены в формулы не вводились. '
        'Ограниченный повторный отбор сохранённых 598 кандидатов: 25 рабочих линий, '
        '90 025 заменяет 90 599,9; прежние 10 пар сохранены. Это повторный отбор, '
        'не полный новый поиск опор или доказательство самой ранней доступности. '
        'Кандидат: author_90025_review_20261019/candidate; результат: result/working_selection.json. '
        'Рабочая торговая модель LP_runtime_guard_20261014/model.json не заменена и не переобучена. '
        'Требование убрать слабый 83 774,3 от 6 апреля из рабочего набора пока НЕ выполнено; '
        'его существование должно сохраняться. Продолжить общее различение слабой локальной реакции '
        'и авторской границы канала 85 211 с полной доступной историей и базой знаний. '
        'Авторское объяснение Apr6 не спрашивать повторно. Прежний вопрос по 86 099/13 апреля '
        'остаётся открытым, 84 244/5 апреля отложен. Актуальные вопросы в questions.json; '
        'старые pending-файлы и результаты — история, а не новые запросы. Общая задача не завершена.'
    )
    marker = 'Актуальное продолжение BTC, 19 октября 2026: author_90025_review_20261019.'
    instructions = ROOT / 'AGENTS.md'
    text = instructions.read_text(encoding='utf-8-sig')
    title, rest = text.split('\n', 1)
    instructions.write_text(title + '\n\n' + marker + '\n' + next_action + '\n\n' + rest.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    handoff.write_text(marker + '\n' + next_action + '\n\n' + handoff.read_text(encoding='utf-8-sig'), encoding='utf-8')
    progress = dict(
        id='BTC_author90025_fresh_confirmation_20261019', status='bounded_research_selection_verified',
        updated_utc=now, report=OUT.name + '/README.md', candidate=OUT.name + '/candidate',
        preferences=OUT.name + '/source_preferences_v15.json',
        evaluation=OUT.name + '/candidate_author_evaluation.json',
        integration=OUT.name + '/integrated_retest_report.json',
        independent_review=OUT.name + '/independent_review.json',
        questions=OUT.name + '/questions.json', raw_candidates=598, selected_before=25, selected_after=25,
        selected_added=[90025.], selected_removed=[90599.9], manual90025_target_passed=True,
        Apr6_negative_working_target_passed=False, old_exact_pair_constraints_pass=True,
        candidate_changed=True, full_discovery_rerun=False, model_retrained=False,
        production_promoted=False, overall_goal_complete=False,
    )
    for name, state in states.items():
        state.update(
            updated_utc=now, current_next_action=next_action,
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_preference_source=OUT.name + '/source_preferences_v15.json',
            previous_level_research_candidate=state['current_level_research_candidate'],
            current_level_research_candidate=OUT.name + '/candidate',
            current_level_experimental_candidate=OUT.name + '/candidate',
            current_level_working_selection=OUT.name + '/result/working_selection.json',
            current_level_origin_diagnostics=OUT.name + '/integrated_retest_report.json',
            current_level_author_evaluation=OUT.name + '/candidate_author_evaluation.json',
            current_level_author_bar_review=OUT.name + '/README.md',
            current_level_author_bar_questions=OUT.name + '/questions.json',
            latest_BTC_author90025_progress=progress,
            current_pending_author_level_review=dict(status='one_previous_question_pending',
                questions=OUT.name + '/questions.json',
                resolved_ids=[q['id'] for q in questions['resolved']],
                pending_ids=[q['id'] for q in questions['pending']], independent_work_can_continue=True),
            previous_state_archive_before_author90025=OUT.name + '/source_checkpoint/' + name,
            current_standing_instructions_sha256=sha(instructions), current_handoff_sha256=sha(handoff),
        )
        evaluators = state.setdefault('current_level_required_evaluators', [])
        if OUT.name + '/evaluate_working_targets.py' not in evaluators:
            evaluators.append(OUT.name + '/evaluate_working_targets.py')
        state['current_next_actions'] = [progress] + [x for x in state.get('current_next_actions', [])
                                                      if x.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        (T / name).write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    write('verification.json', dict(saved_utc=now, checks=checks,
        publication_integrity_passed=all(checks.values()), manual90025_target_passed=True,
        all_author_targets_passed=False, general_selection_correction_complete=False,
        candidate_changed=True, model_changed=False, overall_goal_complete=False))
    paths = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json'
             and '__pycache__' not in p.parts]
    paths += [instructions, handoff, ROOT / '.gitignore', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']
    write('artifact_manifest.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in paths})
    print({'integrity_checks': len(checks), 'artifact_bindings': len(paths),
           'manual90025_target_met': True, 'Apr6_target_met': False, 'model_changed': False})


if __name__ == '__main__':
    main()
