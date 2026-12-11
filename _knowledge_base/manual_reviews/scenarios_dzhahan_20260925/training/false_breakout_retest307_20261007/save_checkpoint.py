"""Save the author-reviewed307 correction and close its clarification."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
RUNTIME = 'knowledge_bot.scenario_reviewed_h1_lp_veto.predict_with_reviewed_h1_lp_veto'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    state, tasks = read(checkpoint / 'TRAINING_STATE.json'), read(checkpoint / 'NEXT_MODEL_TASKS.json')
    for name, expected in state['artifacts_sha256'].items():
        path = checkpoint / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == expected, name
    for name, expected in state['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == expected, name
    verification = read(OUT / 'verification.json')
    for name, expected in verification['artifacts_sha256'].items():
        assert sha(OUT / name) == expected, name
    for key in ('source_sha256', 'code_sha256'):
        for name, expected in verification[key].items():
            assert sha(ROOT / name) == expected, name
    independent = read(OUT / 'independent_review.json')
    assert independent['blocking_findings'] == []
    for key in ('source_sha256', 'code_sha256'):
        for name, expected in independent.get(key, {}).items():
            assert sha(ROOT / name) == expected, name
    tests = read(OUT / 'focused_tests_verification.json')
    assert tests['exit_code'] == 0 and tests['result'] == 'OK'
    assert sha(OUT / tests['log_path']) == tests['log_sha256']
    for name, expected in tests['code_sha256'].items():
        assert sha(ROOT / name) == expected, name
    report = read(OUT / 'boundary_report.json')
    assert report['regression_acceptance_passed'] and report['state_count'] == 2433
    assert verification['all_assertions_passed']
    minutes = {row['scenario_id']: row for row in read(OUT / 'minute_replay.json')['cases']}
    events307 = minutes[307]['per_side_consumed_events_candidate']
    assert len(events307) == 1
    assert events307[0]['candidate']['action'] == 'long'
    assert events307[0]['utc'] == '2025-04-20T06:01:00+00:00' and events307[0]['price'] == 305.42
    assert all(row['candidate']['action'] != 'short' for row in minutes[307]['observations_replay'])
    assert not minutes[260]['changed_observations'] and not minutes[185]['changed_observations']
    review_inputs = read(OUT / 'review_inputs.json')
    for source in review_inputs.values():
        assert sha(ROOT / source['source_ref']) == source['source_sha256']
    resolution = dict(scenario_id=307, status='author_rejected_SHORT_confirmation_veto_implemented_and_replayed',
        author_source='early_entry260_and_chart307_20261007/author_307_rejection.json',
        knowledge_evidence=OUT.name + '/knowledge_evidence.json',
        review_inputs=OUT.name + '/review_inputs.json',
        rejected_H1_utc=['2025-04-20T02:00:00+00:00','2025-04-20T03:00:00+00:00'],
        rejected_SHORT_utc='2025-04-20T03:30:00+00:00', rejected_SHORT_price=297.87,
        reviewed_LONG_observation_utc='2025-04-20T06:01:00+00:00', reviewed_LONG_price=305.42,
        additional_author_question_pending=False,
        source_bound_review_not_universal_wick_detector=True,
        universal_numeric_wick_threshold_invented=False,
        exact_tick_or_order_fill_claimed=False,
        minute_replay=OUT.name + '/minute_replay.json')
    candidate = dict(directory=OUT.name, readme=OUT.name + '/README.md',
        report=OUT.name + '/boundary_report.json', verification=OUT.name + '/verification.json',
        independent_review=OUT.name + '/independent_review.json',
        minute_replay=OUT.name + '/minute_replay.json',
        focused_checks=OUT.name + '/focused_checks.json',
        runtime_entry_function=RUNTIME, model='unified_setup_candidate/model.json',
        frozen_model_sha256=sha(T / 'unified_setup_candidate/model.json'),
        reviewed_307_resolution=resolution, approved_260_early_entry_preserved=True,
        boundary_states=2433, scenario_count=404, correct_boundary_actions_preserved=34,
        changed_boundary_actions=0, replayed_M1_observations=2880,
        rejected_SHORT_quote_observations=len(minutes[307]['changed_observations']),
        source_bound_author_review=True, general_pattern_detector_implemented=False,
        reviewed_test307_is_not_blind_validation=True,
        daily_votes_changed=False, original_30h_clock_preserved=True,
        weights_retrained=False, labels_rewritten=False, baseline_model_replaced=False,
        candidate_promoted=False, profitability_replayed=False,
        automatic_order_execution_allowed=False, full_strategy_goal_complete=False)
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        document['latest_reviewed_H1_LP_veto_candidate'] = candidate
        document['latest_author_307_rejection_resolution'] = resolution
        document['latest_focused_tests'] = tests
        document['current_revision_validation'] = tests
        document['current_revision_full_suite_rerun'] = False
        document['overall_goal_complete'] = False
        work = document['current_work_focus']
        work['pending_author_question'] = None
        work['latest_author_resolution'] = resolution
        work['latest_author_307_rejection'] = resolution
        work['unresolved_entry_ids'] = []
        work['unresolved_direction_ids'] = []
        work['already_fixed_ids'] = sorted(set(work.get('already_fixed_ids', []) + [260,307]))
        work['runtime_entry_function'] = RUNTIME
        work['latest_entry_repair'] = candidate
        work['remaining_entries'] = OUT.name + '/minute_replay.json'
        work['next_focus'] = 'Reviewed260/307 corrections complete; advance causal automatic direction/context recognition and entry-policy selection without treating source-bound labels as a general detector. Do not resume separate adhesion research.'
        document['previous_candidate_progress_before_reviewed_307_veto'] = deepcopy(document['candidate_progress'])
        progress = document['candidate_progress']
        progress['runtime_entry_function'] = RUNTIME
        progress['latest_entry_revision'] = candidate
        progress['current_revision_validation'] = tests
        progress['current_revision_full_suite_rerun'] = False
        progress['unresolved'] = [
            'Generalize author-reviewed no-reaction and nearby-retest context without future information or scenario identity lookup.',
            'Complete the partial D1 prerequisite registry and automatic entry-policy selection.',
            'Validate continuous first-signal execution, out-of-sample quality and trade outcomes.',
            'Re-evaluate final portfolio after strategy revisions are settled.'
        ]
    tasks.setdefault('resolved_author_clarifications', {})['case307_nearby_retest_LP_SHORT_rejection'] = resolution
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['pending_author_question'] = None
            task['latest_author_resolution'] = resolution
            task['latest_remaining_entry_check'] = candidate['minute_replay']
            task['latest_experiment_report'] = candidate['report']
            task['next_focus'] = state['current_work_focus']['next_focus']
            task['status'] = 'reviewed260_and307_corrected_general_context_detection_remaining'
        elif task['id'] == 'verify_exact_execution':
            task['latest307_reviewed_entry_resolution'] = resolution
    handoff = """# Точка продолжения: №260 и №307 исправлены в подтверждённых контекстах

Автор разрешил ранний LONG №260 после полного H1 и возврата в зону: наблюдение
20.04.2025 06:01UTC по13.035. Исправление сохранено в
`early_entry260_and_chart307_20261007`; вопрос по №260 закрыт.

После показа картинки автор ОТКЛОНИЛ SHORT №307 в03:30: на исходном рисунке
ближний ретест через ЛП и большой хвост, такой ЛП опасно шортить. Это явно
уточнение по №307. Ответ находится в `early_entry260_and_chart307_20261007/author_307_rejection.json`.
Повторно эти вопросы не задавать.

Новый исследовательский исполнитель:
`knowledge_bot.scenario_reviewed_h1_lp_veto.predict_with_reviewed_h1_lp_veto`.
Параметр `h1_false_breakout_review` принимает источник, рынок, уровень, D1 и
точные закрытые H1 до03:00. Он запрещает использовать именно H1 ЛП02–03 как
SHORT-подтверждение дневного равенства. Это не постоянный запрет любой будущей
сделки и не создание LONG из запрета. SHORT03:30 заблокирован; LONG06:01 по305.42
сохранён через ранее подтверждённую ATR-ветку. Срок30ч и дневные голоса сохранены.

База знаний проверена:10 блоков/43 точных цитаты и SHA, в том числе запрет
шортить локальный ЛП против общей лонговой картины. Численного универсального
порога хвоста автор не задавал. Поправка использует явную авторскую разметку;
не представлять её готовым общим детектором или слепой проверкой test307.

87 профильных тестов прошли. Полный корпус2433/404, минутные проверки №307/260/185,
прежние наблюдения и независимый аудит сохранены в отчёте ниже. Времена сигналов
взяты из M1 open/close; исполнение ордеров не заявлено. Старые модули/метки/веса
519fe364… сохранены. Отклонённые веса77d3f742… не подключать.

[Отчёт](_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/false_breakout_retest307_20261007/README.md).
Дополнительных вопросов автору сейчас нет. Продолжать общую автоматизацию
предпосылок/контекстов и выбора условий входа, затем независимые проверки
качества. Прилипание отдельно не возобновлять. Доходность после этой правки
не пересчитана. Общая цель ещё не завершена.

# Предыдущая точка продолжения
"""
    (ROOT / 'TRAINING_HANDOFF.md').write_text(handoff + (checkpoint / 'TRAINING_HANDOFF.md').read_text(encoding='utf-8'), encoding='utf-8')
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    state['previous_state_archive_before_reviewed_307_veto'] = OUT.name + '/source_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(verification['code_sha256'])
    state['latest_continuation_code_sha256'].update(tests['code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == expected for name, expected in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == expected for name, expected in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        code_files_verified=len(state['latest_continuation_code_sha256']),
        reviewed_cases260_and307_resolved=True, overall_goal_complete=False)))


if __name__ == '__main__':
    main()
