"""Save the reviewed ATR repair without declaring either direction task finished."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
RUNTIME = 'knowledge_bot.scenario_reviewed_reverse_lp_atr.predict_with_reviewed_reverse_lp_atr'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    source = OUT / 'source_checkpoint'
    state, tasks = read(source / 'TRAINING_STATE.json'), read(source / 'NEXT_MODEL_TASKS.json')
    for name, expected in state['artifacts_sha256'].items():
        path = source / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == expected, name
    for name, expected in state['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == expected, name
    tests = read(OUT / 'tests_verification.json')
    assert tests['exit_code'] == 0 and tests['result'] == 'OK'
    assert sha(ROOT / 'knowledge_bot/scenario_reviewed_reverse_lp_atr.py') == tests['new_runtime_sha256']
    assert sha(ROOT / 'tests/test_reviewed_reverse_lp_atr.py') == tests['new_tests_sha256']
    boundary = read(OUT / 'boundary_report.json')
    assert boundary['regression_acceptance_passed']
    assert boundary['state_count'] == 2433 and boundary['scenario_count'] == 404
    verification = read(OUT / 'verification.json')
    for name, expected in verification['artifacts_sha256'].items():
        assert sha(OUT / name) == expected, name
    for key in ('source_sha256', 'code_sha256'):
        for name, expected in verification[key].items():
            assert sha(ROOT / name) == expected, name
    for name in ('independent_code_review.json', 'independent_data_review.json'):
        review = read(OUT / name)
        assert review['blocking_findings'] == [], name
        for path, expected in review.get('source_sha256', {}).items():
            assert sha(ROOT / path) == expected, path
        for path, expected in review.get('code_sha256', {}).items():
            assert sha(ROOT / path) == expected, path
    minutes = read(OUT / 'minute_replay.json')['cases']
    by_id = {r['scenario_id']: r for r in minutes}
    new185 = by_id[185]['events']['candidate']
    new307 = by_id[307]['events']['candidate']
    assert new185[0]['utc'] == '2026-03-16T03:22:00+00:00' and new185[0]['action'] == 'long'
    assert [(e['action'], e['utc']) for e in new307] == [
        ('short', '2025-04-20T03:30:00+00:00'), ('long', '2025-04-20T06:01:00+00:00')]
    pending = read(OUT / 'pending_author_questions.json')
    assert all(not q['answer_received'] for q in pending['questions'])
    candidate = dict(directory=OUT.name, readme=OUT.name + '/README.md',
        report=OUT.name + '/boundary_report.json', verification=OUT.name + '/verification.json',
        focused_checks=OUT.name + '/focused_checks.json', minute_replay=OUT.name + '/minute_replay.json',
        knowledge_evidence=OUT.name + '/knowledge_evidence.json',
        source_bound_review_inputs=OUT.name + '/review_inputs.json',
        independent_code_review=OUT.name + '/independent_code_review.json',
        independent_data_review=OUT.name + '/independent_data_review.json',
        runtime_entry_function=RUNTIME, model='unified_setup_candidate/model.json',
        frozen_model_sha256=boundary['frozen_model_sha256'],
        independent_training_basis=185, source_reviewed_test_case=307,
        source_reviewed_test_is_not_blind_validation=True,
        automatic_no_reaction_detector_implemented=False,
        boundary_states=2433, scenario_count=404, correct_boundary_actions_preserved=34,
        changed_boundary_actions=0, boundary_regression_acceptance_passed=True,
        new_long_observations=[new185[0], new307[1]], early_short307_preserved=new307[0],
        first_trade307_fully_corrected=False, case260_fully_corrected=False,
        pending_author_questions=OUT.name + '/pending_author_questions.json',
        prior_runtime_sources_changed=False, weights_retrained=False,
        candidate_promoted=False, baseline_model_replaced=False,
        exact_order_fills_verified=False, profitability_replayed=False,
        automatic_order_execution_allowed=False, full_strategy_goal_complete=False)
    test_validation = {**tests, 'source': OUT.name + '/tests_verification.json'}
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        document['latest_reviewed_reverse_lp_atr_candidate'] = candidate
        document['latest_direction_260_307_diagnostic'] = OUT.name + '/README.md'
        document['latest_focused_tests'] = test_validation
        document['current_revision_validation'] = test_validation
        document['current_revision_full_suite_rerun'] = False
        document['overall_goal_complete'] = False
        work = document['current_work_focus']
        work['remaining_entries'] = OUT.name + '/minute_replay.json'
        work['unresolved_entry_ids'] = [307]
        work['unresolved_direction_ids'] = [260, 307]
        work['pending_author_question'] = dict(status='awaiting_author_replies',
            source=OUT.name + '/pending_author_questions.json', questions=pending['questions'])
        work['runtime_entry_function'] = RUNTIME
        work['latest_entry_repair'] = candidate
        work['next_focus'] = 'Resolve260 early-H1 LONG vs marked retouch and307 earlier SHORT03:30; preserve restored reviewed LONG06:01. Do not resume separate adhesion research.'
        document['previous_candidate_progress_before_reverse_lp_atr'] = deepcopy(document['candidate_progress'])
        progress = document['candidate_progress']
        progress['runtime_entry_function'] = RUNTIME
        progress['latest_entry_revision'] = candidate
        progress['current_revision_validation'] = test_validation
        progress['current_revision_full_suite_rerun'] = False
        progress['unresolved'] = [
            'Await260 author choice between early zone06:01 and marked retouch14:07; do not invent an extra D1 vote.',
            'Await307 earlier SHORT03:30 adjudication; restored LONG06:01 does not correct the first trade.',
            'Generalize source-bound no-reaction and direction review without test fitting or future labels.',
            'Complete direction premise registry, entry-policy selection and continuous first-signal execution.',
            'Re-evaluate final portfolio only after strategy revisions are settled.'
        ]
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['pending_author_question'] = deepcopy(state['current_work_focus']['pending_author_question'])
            task['latest_remaining_entry_check'] = OUT.name + '/minute_replay.json'
            task['latest_experiment_report'] = OUT.name + '/boundary_report.json'
            task['next_focus'] = state['current_work_focus']['next_focus']
            task['status'] = 'reviewed_reverse_LP_ATR_restored_260_and_307_first_direction_questions_pending'
        elif task['id'] == 'verify_exact_execution':
            task['latest_reviewed_reverse_lp_atr'] = candidate
    handoff = """# Точка продолжения: №260 и №307, вопросы о первом направлении

База знаний проверена по исходным лекциям: после распила направление задают
дневные предпосылки; отсутствие реакции на D1 ЛП может разрешать обратный пробой.
Доказательства с цитатами и SHA сохранены в `direction_entry_260_307_20261007`.

Добавлена исследовательская ветка
`knowledge_bot.scenario_reviewed_reverse_lp_atr.predict_with_reviewed_reverse_lp_atr`.
Её параметр `reverse_lp_atr_review` требует привязанной к источнику ручной разметки;
общий детектор отсутствия реакции не объявлен готовым. Независимое обучающее
основание — №185. Test №307 размечен автором и не является слепой проверкой.
На реальных M1 восстановлены LONG №185 в03:22UTC16.03.2026 и №307 в06:01UTC20.04.2025.

**Не объявлять №260/307 завершёнными. Два вопроса уже отправлены автору:**

1. №260: разрешён ли ранний LONG06:01 по13.035 после полного H1 над уровнем,
   или ждать отмеченного повторного пробоя14:07? Почему полные H1 снизу08:00/14:00
   остаются распилом? D1 сейчас1:1, близкое закрытие при ЛП не отдельный голос.
2. №307: допустим ли прежний SHORT03:30 по297.87 на основании малого H1 ЛП02–03,
   или этот бар уже относится к отсутствию реакции на D1 ЛП? Новый LONG06:01
   восстановлен, но ранний SHORT сохранён. Это пока не исправление первой сделки.

87 профильных тестов пройдены; на2433 состояниях404 сценариев все34 прежних
верных граничных сигнала сохранены. Новые входы внутри часа проверены M1.
Два независимых аудита сохранены. Срок30ч и обязательные подтверждения сохранены.
Рабочие веса519fe364… не заменять отклонёнными77d3f742…; старые модули/метки не менялись.
Доходность после этой правки не пересчитывалась. Прилипание отдельно не возобновлять.

[Отчёт](_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/direction_entry_260_307_20261007/README.md).
Продолжить после ответов автора; общий алгоритм и цель ещё не завершены.

# Предыдущая точка продолжения
"""
    (ROOT / 'TRAINING_HANDOFF.md').write_text(handoff + (source / 'TRAINING_HANDOFF.md').read_text(encoding='utf-8'), encoding='utf-8')
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    state['previous_state_archive_before_reviewed_reverse_lp_atr'] = OUT.name + '/source_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(verification['code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = sha(path)
    for name in ('knowledge_bot/scenario_reviewed_reverse_lp_atr.py', 'tests/test_reviewed_reverse_lp_atr.py'):
        state['latest_continuation_code_sha256'][name] = sha(ROOT / name)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == expected for name, expected in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == expected for name, expected in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        code_files_verified=len(state['latest_continuation_code_sha256']),
        pending_scenarios=[260,307], overall_goal_complete=False)))


if __name__ == '__main__':
    main()
