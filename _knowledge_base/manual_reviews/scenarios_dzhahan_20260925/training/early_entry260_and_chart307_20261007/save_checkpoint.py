"""Record the approved early260 entry; retain the unresolved307 question."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
RUNTIME = 'knowledge_bot.scenario_full_h1_zone_tie.predict_with_full_h1_zone_tie'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    archive = OUT / 'source_checkpoint'
    state, tasks = read(archive / 'TRAINING_STATE.json'), read(archive / 'NEXT_MODEL_TASKS.json')
    for name, expected in state['artifacts_sha256'].items():
        path = archive / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == expected, name
    for name, expected in state['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == expected, name
    verification = read(OUT / 'revision_verification.json')
    assert verification['all_assertions_passed']
    for name, expected in verification['artifacts_sha256'].items():
        assert sha(OUT / name) == expected, name
    for key in ('source_sha256', 'code_sha256'):
        for name, expected in verification[key].items():
            assert sha(ROOT / name) == expected, name
    review = read(OUT / 'independent_review.json')
    assert review['blocking_findings'] == []
    for key in ('source_sha256', 'code_sha256'):
        for name, expected in review.get(key, {}).items():
            assert sha(ROOT / name) == expected, name
    tests = read(OUT / 'tests_verification.json')
    assert tests['exit_code'] == 0 and tests['result'] == 'OK'
    assert sha(ROOT / 'knowledge_bot/scenario_full_h1_zone_tie.py') == tests['new_module_sha256']
    assert sha(ROOT / 'tests/test_full_h1_zone_tie.py') == tests['new_test_sha256']
    report = read(OUT / 'boundary_report.json')
    assert report['regression_acceptance_passed'] and report['state_count'] == 2433
    minute = read(OUT / 'case260_minute_revision.json')
    first = minute['first_event_in_observed_window']
    assert first['candidate_action'] == 'long' and first['utc'] == '2025-04-20T06:01:00+00:00'
    assert len(minute['per_side_consume_once_events']) == 1
    author = read(OUT / 'author_instruction.json')
    assert author['scenario260']['early_long_permitted']
    chart = read(OUT / 'case307_chart_sources.json')
    assert sha(OUT / 'case307_disputed_short_bars.png') == chart['image_sha256']
    for name, expected in chart['source_sha256'].items():
        assert sha(ROOT / name) == expected, name
    resolution = dict(scenario_id=260, status='author_approved_early_full_H1_zone_entry_implemented',
        source=OUT.name + '/author_instruction.json', source_sha256=sha(OUT / 'author_instruction.json'),
        direction='long', full_H1_known_at_utc='2025-04-20T06:00:00+00:00',
        observed_M1_signal=first, observed_window_utc=[minute['coverage_start_utc'], minute['coverage_end_utc']],
        exact_tick_or_order_fill_claimed=False, additional_260_question_pending=False)
    previous_questions = deepcopy(state['current_work_focus']['pending_author_question'])
    q307 = next(q for q in previous_questions['questions'] if q['scenario_id'] == 307)
    q307.update(chart_requested=True, chart_provided=OUT.name + '/case307_disputed_short_bars.png',
        chart_sources=OUT.name + '/case307_chart_sources.json',
        status='author_rejected_SHORT_implementation_pending', answer_received=True,
        author_answer_source=OUT.name + '/author_307_rejection.json')
    pending = dict(status='author_replies_received_307_implementation_pending', questions=[],
        resolved=[resolution, q307])
    write(OUT / 'pending_author_questions.json', pending)
    candidate = dict(directory=OUT.name, readme=OUT.name + '/README.md',
        report=OUT.name + '/boundary_report.json', verification=OUT.name + '/revision_verification.json',
        independent_review=OUT.name + '/independent_review.json',
        minute_replay=OUT.name + '/case260_minute_revision.json',
        runtime_entry_function=RUNTIME, model='unified_setup_candidate/model.json',
        frozen_model_sha256=sha(T / 'unified_setup_candidate/model.json'),
        approved_early_entry260=resolution, pending307=OUT.name + '/pending_author_questions.json',
        boundary_states=2433, scenario_count=404, correct_boundary_actions_preserved=34,
        changed_boundary_actions=0, public_parity_checks=verification['public_parity_checks'],
        old_307_short_and_long_preserved=True, daily_votes_changed=False,
        original_30h_clock_preserved=True, weights_retrained=False, labels_rewritten=False,
        baseline_model_replaced=False, candidate_promoted=False,
        profitability_replayed=False, automatic_order_execution_allowed=False,
        full_strategy_goal_complete=False)
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        document['latest_full_H1_zone_tie_candidate'] = candidate
        document['latest_author_260_early_entry_resolution'] = resolution
        document['latest_focused_tests'] = tests
        document['current_revision_validation'] = tests
        document['current_revision_full_suite_rerun'] = False
        document['overall_goal_complete'] = False
        work = document['current_work_focus']
        work['previous_pending_author_question'] = previous_questions
        work['pending_author_question'] = None
        work['latest_author_307_rejection'] = q307
        work['unresolved_entry_ids'] = [307]
        work['unresolved_direction_ids'] = [307]
        work['already_fixed_ids'] = sorted(set(work.get('already_fixed_ids', []) + [260]))
        work['latest_author_resolution'] = resolution
        work['runtime_entry_function'] = RUNTIME
        work['latest_entry_repair'] = candidate
        work['remaining_entries'] = OUT.name + '/pending_author_questions.json'
        work['next_focus'] = 'Author rejected307 SHORT03:30: nearby retest through LP and large wick. Implement a causal source-bound veto for this H1 confirmation and preserve LONG06:01. Approved260 LONG06:01 implemented. Do not resume separate adhesion research.'
        document['previous_candidate_progress_before_260_early_zone'] = deepcopy(document['candidate_progress'])
        progress = document['candidate_progress']
        progress['runtime_entry_function'] = RUNTIME
        progress['latest_entry_revision'] = candidate
        progress['current_revision_validation'] = tests
        progress['current_revision_full_suite_rerun'] = False
        progress['unresolved'] = [
            'Implement author rejection307 SHORT03:30 after nearby retest through LP/large wick; preserve LONG06:01.',
            'Generalize source-bound no-reaction/direction reviews without future labels or fitting held-out examples.',
            'Complete direction premise registry, automatic entry-policy selection and continuous first-signal execution.',
            'Re-evaluate final portfolio after strategy revisions are settled.'
        ]
    tasks.setdefault('resolved_author_clarifications', {})['case260_early_full_H1_zone_entry'] = resolution
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['previous_pending_author_question'] = deepcopy(task.get('pending_author_question'))
            task['pending_author_question'] = deepcopy(state['current_work_focus']['pending_author_question'])
            task['latest_author_resolution'] = resolution
            task['latest_experiment_report'] = candidate['report']
            task['latest_remaining_entry_check'] = candidate['minute_replay']
            task['next_focus'] = state['current_work_focus']['next_focus']
            task['status'] = '260_early_entry_fixed_307_SHORT_rejected_implementation_pending'
        elif task['id'] == 'verify_exact_execution':
            task['latest260_observed_zone_entry'] = resolution
    introduction = """# Точка продолжения: ранний вход №260 разрешён и подключён; рисунок №307 показан

Автор: «насчёт260 — ранний вход разрешен; в307 не понял где шорт, покажи картинку».
Точный текст сохранён в `early_entry260_and_chart307_20261007/author_instruction.json`.

Новый исследовательский исполнитель:
`knowledge_bot.scenario_full_h1_zone_tie.predict_with_full_h1_zone_tie`.
Исправлена блокировка уже готового входа после свежего полного H1 и текущей
цены в зоне0.2–0.3% при положительном равенстве D1. №260 даёт LONG06:01UTC
20.04.2025 по13.035 после H1, закрытого06:00. Это первый сигнал в проверенном
окне M1 05:00–15:00; более ранние минуты этим replay не проверены. Дневные
голоса, исходные30ч и цикл не менялись. Переобучения/замены весов не было.

68 профильных тестов passed. На2433 состояниях404 сценариев сохранены все34
прежних верных граничных сигнала; 121 public parity проверка совпала. На1200
наблюдениях M1 №260 только один новый LONG06:01. Веса519fe364… остаются рабочими,
отклонённые77d3f742… не подключать. Старые модули/метки сохранены.

По №307 после рисунка автор ОТКЛОНИЛ SHORT03:30: на рисунке ближний ретест
через ЛП, и у отмеченного бара большой хвост, такой ЛП опасно брать в SHORT.
Ответ сохранён в `author_307_rejection.json`; повторно этот вопрос не задавать.
Показаны реальные H1
00–03UTC и незакрытый H1 03–03:30 по M1. Спорный бар02–03: high298.70 при
уровне298.5215 (прокол0.0598%), close295.61. Это трактуется старым алгоритмом
как H1 ЛП, дающий SHORT03:30 по297.87. Это подтверждение направления необходимо
заблокировать; данной версией исправлен только №260. Дальше реализовать причинный
запрет использовать этот H1 как SHORT-подтверждение и сохранить LONG06:01.
Численный универсальный порог хвоста автор не задавал. Вопрос по №260 закрыт.

[Отчёт и рисунок](_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/early_entry260_and_chart307_20261007/README.md).
Продолжение — исправление №307 по полученному ответу и базе знаний. Прилипание отдельно не
возобновлять. Доходность не пересчитана, общий алгоритм ещё не завершён.

# Предыдущая точка продолжения
"""
    (ROOT / 'TRAINING_HANDOFF.md').write_text(introduction + (archive / 'TRAINING_HANDOFF.md').read_text(encoding='utf-8'), encoding='utf-8')
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    state['previous_state_archive_before_260_early_zone'] = OUT.name + '/source_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(verification['code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = sha(path)
    for name in ('knowledge_bot/scenario_full_h1_zone_tie.py', 'tests/test_full_h1_zone_tie.py'):
        state['latest_continuation_code_sha256'][name] = sha(ROOT / name)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == expected for name, expected in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == expected for name, expected in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        code_files_verified=len(state['latest_continuation_code_sha256']), resolved260=True, pending307=True)))


if __name__ == '__main__':
    main()
