"""Publish new author labels and diagnostics; retain the unresolved engine mismatch."""
from datetime import datetime, timezone
import json
from prepare_history import OUT, ROOT, T, read, write, sha


def main():
    checks = {}
    def check(name, value):
        checks[name] = bool(value)
        if not value:
            raise AssertionError(name)

    reports = {
        'author_alignment.json': 'source_bindings',
        'prior_questions_audit.json': 'checked_hashes',
        'strength_candidate_diagnosis.json': 'source_hashes',
        'history_feature_review.json': 'checked_hashes',
    }
    for name, bindings_key in reports.items():
        report = read(OUT / name)
        check(name + '_checks', report['all_checks_passed'])
        check(name + '_sources', all(sha(ROOT / p) == h for p, h in report[bindings_key].items()))
    runtime = read(OUT / 'runtime_before.json')
    check('runtime_unchanged', all(sha(ROOT / p) == h for p, h in runtime.items()))
    evaluation = read(OUT / 'baseline_author_evaluation.json')
    check('baseline_eval_inputs', all(sha(ROOT / p) == h for p, h in evaluation['source_bindings'].items()))
    check('old_exact_pairs_pass', evaluation['exact_pairs_pass'])
    check('new_author_constraint_explicitly_unresolved',
          not evaluation['passes_all_author_constraints'] and evaluation['baseline_unresolved_observed'])
    check('existence_cannot_be_silently_removed', evaluation['negative_control']['negative_control_passed'])
    features = read(OUT / 'history_features_summary.json')
    check('all_598_features_checked', features['raw_candidate_count'] == 598 and all(features['checks'].values()))
    questions = read(OUT / 'questions.json')
    check('Apr6_answered', questions['resolved'][0]['status'] == 'answered')
    check('other_questions_pending', len(questions['pending']) == 2 and
          all(q['answer'] is None and q['status'] == 'asked_awaiting_author_reply' for q in questions['pending']))
    states = {}
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        check(name + '_preflight', sha(T / name) == sha(OUT / 'source_checkpoint' / name))
        state = read(T / name)
        check(name + '_candidate', state['current_level_research_candidate'] == 'mirror_availability_20261016/candidate')
        check(name + '_model', state['current_model'] == 'LP_runtime_guard_20261014/model.json')
        states[name] = state
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        check(name + '_preflight', sha(ROOT / name) == sha(OUT / 'source_checkpoint' / name))

    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить BTC с author_local_strength_20261019/README.md. Автор ответил по '
        '6 апреля 2025, 83 774,3: уровень существует, но слабый локальный и не должен '
        'входить в рабочий набор. Причина — нет сильной реакции в истории примерно '
        '25 февраля — 21 марта 2025. Авторская 85 211 выбрана за выраженную границу '
        'канала примерно с 24 ноября до конца 2025 года. Точная цитата в author_reply.json, '
        'актуальная разметка source_preferences_v14.json, прежние данные v13 сохранены. '
        'Не удалять сам исходный уровень и не приписывать автору точный новый БСУ '
        '85 211,1 или ценовой blacklist. Новая проверка подтверждает: прежние 10 пар '
        'выполнены, существование Apr6 выполнено, его отсутствие в рабочем наборе '
        'пока НЕ выполнено. Общая коррекция отбора ещё нужна; не выдавать v14 за '
        'исправленную модель. Добавлен наблюдательный full_history_strength_context '
        'для всех 598 опор: 401 имеет прежние геометрические пересечения цены до '
        'локального окна, включая 17 выбранных. Это не число ошибок. Авторский '
        'февральско-мартовский период целиком до окна с 23 марта. Контекст до бара '
        'условен на уже найденной цене; High/Low исходного бара не объявлены известными '
        'при открытии. Рабочий кандидат остаётся mirror_availability_20261016/candidate; '
        'баллы, 25 рабочих линий и торговая модель прежние. Проверить общее различение '
        'локальной реакции и границы канала с раздельными собственными и поздними '
        'подтверждениями, сохранив известные авторские основания и причинность. '
        'Вопросы из прежних разборов сверены по 44 файлам; durations не установлены. '
        'Apr6 закрыт. Apr13/86 099 остаётся прежним открытым вопросом. Вопрос по '
        'Dec13/90 589,8 и Jan4/90 599,9 отправлен сейчас; ответ пока отсутствует. '
        'Ранее исправленная ручная линия для зимнего контекста — 90 025 (J150/L11). '
        'Apr5/84 244 отложен; ответ Apr6 на него не переносить. Старые разрешённые '
        'вопросы по Aug29/May19/Jun16/Nov13/Aug23/Jul28 не повторять. Актуальные '
        'вопросы в questions.json; старые pending-файлы являются историческими. '
        'Общая задача не завершена.'
    )
    marker = 'Актуальное продолжение BTC, 19 октября 2026: author_local_strength_20261019.'
    instructions = ROOT / 'AGENTS.md'
    text = instructions.read_text(encoding='utf-8-sig')
    title, rest = text.split('\n', 1)
    instructions.write_text(title + '\n\n' + marker + '\n' + next_action + '\n\n' + rest.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    text = handoff.read_text(encoding='utf-8-sig')
    handoff.write_text(marker + '\n' + next_action + '\n\n' + text, encoding='utf-8')
    progress = dict(
        id='BTC_weak_local_author_target_20261019', status='label_integrated_selection_correction_pending',
        updated_utc=now, report=OUT.name + '/README.md', preferences=OUT.name + '/source_preferences_v14.json',
        evaluation=OUT.name + '/baseline_author_evaluation.json',
        feature_review=OUT.name + '/history_feature_review.json', questions=OUT.name + '/questions.json',
        foundation_exists=True, target_working_selection=False, actual_working_selection=True,
        new_author_constraint_met=False, old_exact_pair_constraints_pass=True,
        author_labels_changed=True, candidate_changed=False, model_retrained=False, overall_goal_complete=False,
    )
    for name, state in states.items():
        state.update(
            updated_utc=now, current_next_action=next_action,
            previous_level_preference_source=state['current_level_preference_source'],
            current_level_preference_source=OUT.name + '/source_preferences_v14.json',
            current_level_author_evaluation=OUT.name + '/baseline_author_evaluation.json',
            current_level_author_bar_review=OUT.name + '/README.md',
            current_level_author_bar_questions=OUT.name + '/questions.json',
            latest_BTC_local_strength_progress=progress,
            current_pending_author_level_review=dict(status='two_questions_pending',
                questions=OUT.name + '/questions.json',
                resolved_ids=['BTC_83774_April6_vs_author85211_origin_quality'],
                pending_ids=[q['id'] for q in questions['pending']], independent_work_can_continue=True),
            previous_state_archive_before_local_strength=OUT.name + '/source_checkpoint/' + name,
            current_standing_instructions_sha256=sha(instructions), current_handoff_sha256=sha(handoff),
        )
        state['current_next_actions'] = [progress] + [x for x in state.get('current_next_actions', [])
                                                      if x.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        (T / name).write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    write('verification.json', dict(saved_utc=now, checks=checks,
        publication_integrity_passed=all(checks.values()),
        new_author_selection_target_passed=False, general_selection_correction_complete=False,
        candidate_changed=False, model_changed=False, overall_goal_complete=False))
    paths = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json'
             and '__pycache__' not in p.parts]
    paths += [instructions, handoff, ROOT / '.gitignore', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']
    write('artifact_manifest.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in paths})
    print({'integrity_checks': len(checks), 'artifact_bindings': len(paths),
           'author_preferences': 'v14', 'selection_target_met': False, 'model_changed': False})


if __name__ == '__main__':
    main()
