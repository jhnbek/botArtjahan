"""Publish the verified chop timing revision; model and labels remain frozen."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
MODEL_SHA = 'f25776cc4013b8bda642b6c601bf712f889c175c7a4725654c1fea1ee4662bd5'


def read(path): return json.loads(path.read_text(encoding='utf8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def encoded(value): return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf8')
def save(name, value): (OUT / name).write_bytes(encoded(value))


def main():
    baseline = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    tests = read(OUT / 'integration_tests_verification.json')
    replay = read(OUT / 'chop_verification.json')
    review = read(OUT / 'independent_chop_rule_review.json')
    assert tests['exit_code'] == 0 and tests['tests'] == 455
    assert not tests['source_changed_during_tests']
    assert replay['all_checks_passed'] and review['all_checks_passed']
    assert (replay['states'], replay['diagnostic_cases']) == (2433, 404)
    assert replay['outside_reviewed185_307_actions_unchanged']
    assert not replay['minute_changed_signal_ids'] and not replay['continuous_changed_signal_ids']
    assert replay['case195_zone_preserved'] and replay['case307_SHORT_forbidden']
    assert replay['model_sha256'] == MODEL_SHA
    assert sha(T / baseline['current_model']) == MODEL_SHA
    historical = {}
    for name, expected in baseline['artifacts_sha256'].items():
        source = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(source) == expected, ('prior_artifact_changed', name)
    for name, expected in baseline['latest_continuation_code_sha256'].items():
        source = ROOT / name
        if sha(source) != expected:
            source = OUT / 'source_checkpoint' / Path(name).name
            assert source.is_file() and sha(source) == expected, ('missing_exact_prior_code', name)
            historical[name] = source.relative_to(ROOT).as_posix()
    for report in (tests, replay, review):
        for group in ('code_sha256', 'source_sha256'):
            for name, expected in report.get(group, {}).items():
                assert sha(ROOT / name) == expected, ('verification_source_changed', name)
    assert sha(ROOT / tests['log_path']) == tests['log_sha256']
    for name, expected in replay['outputs_sha256'].items():
        assert sha(OUT / name) == expected, name
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json', 'ACTIVE_SCENARIO_MODEL.json',
                 'TRAINING_HANDOFF.md', 'AGENTS.md'):
        current = T / name if name.endswith('.json') else ROOT / name
        assert sha(current) == sha(OUT / 'source_checkpoint' / name), ('concurrent_checkpoint_change', name)

    now = datetime.now(timezone.utc).isoformat()
    next_focus = ('Продолжить оставшиеся ошибки входа и автоматический выбор семейства реакции/ближнего ретеста '
        'по полному контексту базы, используя сохранённые причинные измерения. Затем автономные уровни. '
        'Вопрос о повторном закрытии №185/307 закрыт; №260 и прилипание не возобновлять.')
    summary = dict(status='reviewed_chop_timing_uses_closed_market_bars_and_observed_author_ATR',
        updated_utc=now, report=f'{OUT.name}/README.md',
        author_instruction=f'{OUT.name}/author_chop_ATR_instruction.json',
        reviewed_family_inputs=f'{OUT.name}/review_inputs.json', reviewed_family_ids=[185, 307],
        manual_H1_arming_times_removed=True, additional_repeated_close_required=False,
        first_observable_chop_UTC={'185': '2026-03-16T02:00:00+00:00', '307': '2025-04-20T04:00:00+00:00'},
        entry_requires_observed_one_closed_H1_ATR=True,
        family_selection_still_source_reviewed=True, general_no_reaction_classifier_implemented=False,
        response_trace_is_measurement_not_entry_permission=True, new_D1_votes_added=False,
        active_model_manifest='ACTIVE_SCENARIO_MODEL.json', current_model=baseline['current_model'],
        model_sha256=MODEL_SHA, model_weights_or_labels_changed=False, legacy_ATR_active=False,
        tests=tests['tests'], tests_report=f'{OUT.name}/integration_tests_verification.json',
        replay_report=f'{OUT.name}/chop_verification.json', independent_review=f'{OUT.name}/independent_chop_rule_review.json',
        diagnostic_cases=404, states=2433, continuous_H1_observations=replay['continuous_H1_observations'],
        minute_observations=replay['minute_observations'],
        boundary_action_or_emission_changes=replay['boundary_action_or_emission_changes'],
        boundary_diagnostic_only_changes=replay['boundary_diagnostic_only_changes'],
        existing_continuous_and_minute_signals_preserved=True,
        verified_minute_entries_UTC={'185': '2026-03-16T03:22:00+00:00', '307': '2025-04-20T06:01:00+00:00'},
        prior195_zone_obligation_preserved=True, explicit307_D1_LONG_preserved=True,
        original30h_lifetime_preserved=True, supervision_excluded_ids=[260],
        corpus_metrics_not_trade_winrate=True, profitability_recomputed=False,
        overall_goal_complete=False, pending_author_questions=[], next_focus=next_focus)
    save('summary.json', summary)
    report = f'''# Распил №185/307: ожидание наблюдаемого 1 H1 ATR

Автор уточнил: «у нас там начался распил, поэтому ждём прохождения 1 атр и заходим в сделку».
Первичные источники базы и контекст исправлений сохранены в `source185_review.json`,
`source307_review.json` и `source185_chop_application_review.json`. Вопрос из первого
отчёта закрыт последующим ответом в `author_chop_ATR_instruction.json`.

В активном исполнителе удалены заданные нами часы подтверждения 03:00/06:00.
Существующий детектор по закрытым барам обнаруживает распил №185 в 02:00 UTC,
№307 в 04:00 UTC. После этого требуется реальная наблюдаемая цена, прошедшая
1 H1 ATR от уровня. ATR считается по последнему закрытому часу присланной формулой.
Повторное закрытие над уровнем не является дополнительным условием.
Номер примера или час входа не зашиты в код. Принадлежность к этому семейству
пока задаётся проверенным авторским контекстом двух примеров; общий автоматический
классификатор отсутствия реакции и ближнего ретеста ещё не завершён.

Добавлены причинные измерения реакции после дневного ЛП: закрытия, возвраты,
касания и движение от явно названного дневного экстремума. Они не добавляют
голосов направления и не разрешают вход. Общего нового порога близости или
отсутствия реакции из отдельных примеров не выводилось.

Прошло {tests['tests']} тестов и независимое ревью. Весь публичный исполнитель проверен
на 404 сценариях / 2433 состояниях, {replay['continuous_H1_observations']} наблюдениях H1
и {replay['minute_observations']} наблюдениях M1. Изменений действий в контрольных
состояниях: {replay['boundary_action_or_emission_changes']}; различий только в диагностике:
{replay['boundary_diagnostic_only_changes']}. За пределами №185/307 действия не изменились.
Первые сигналы в сохранённых последовательностях H1 и окнах M1 не изменились.
В №185 минутный вход остаётся 16 марта 2026, 03:22 UTC по 0,09922;
в №307 — 20 апреля 2025, 06:01 UTC по 305,42. Более раннее обнаружение распила
само по себе не создаёт более раннюю историческую сделку.

Зона №195, дневной LONG №307, срок 30 часов и исключение №260 сохранены.
Разрешённый вход по более приоритетной зоне или ретесту не подавляется новой веткой;
обычное полное закрепление H1 не обходит ожидание 1 ATR в выбранном семействе.
Активная модель {MODEL_SHA[:12]} уже обучена с ATR автора; веса, признаки и метки
в этом изменении сохранены. Прибыль и процент успешных сделок не пересчитывались.
Проверка на авторских разборах не является независимым тестом доходности.

Следующее: {next_focus}
'''
    (OUT / 'README.md').write_text(report, encoding='utf8')
    state = deepcopy(baseline)
    tasks = read(OUT / 'source_checkpoint/NEXT_MODEL_TASKS.json')
    for doc in (state, tasks):
        doc.update(updated_utc=now, overall_goal_complete=False,
            latest_reviewed_chop_ATR_revision=deepcopy(summary),
            author_rule_questions_open=False, pending_author_rule_questions=[])
        doc['current_context_review_inputs']['reverse_lp_atr_review'] = f'{OUT.name}/review_inputs.json'
        doc['candidate_progress'].update(directory=OUT.name, status=summary['status'],
            report=summary['report'], verification=summary['replay_report'],
            weights_retrained=False, model_weights_changed_this_revision=False,
            latest_entry_repair_report=summary['report'],
            latest_author_context_override=summary['author_instruction'],
            latest_scoped_minute_replay=f'{OUT.name}/chop_minute_replay.json',
            minute_evidence_scope='Fresh public active-model replay of five saved M1 windows; 260 diagnostic only.',
            latest_reviewed_chop_ATR_revision=deepcopy(summary))
        doc['current_work_focus'].update(next_focus=next_focus, pending_author_question=None,
            remaining_entries=f'{OUT.name}/chop_minute_replay.json', latest_reviewed_chop_ATR_revision=deepcopy(summary))
        doc['latest_revision_focused_tests'] = dict(report=summary['tests_report'], test_count=tests['tests'],
                                                   exit_code=0, full_suite_rerun=False)
    state['previous_state_archive_before_reviewed_chop_revision'] = f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['primary_pipeline']['evaluation'] = f'{OUT.name}/chop_boundary_report.json'
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task.update(status=summary['status'], next_focus=next_focus, pending_author_question=None,
                        latest_reviewed_chop_ATR_revision=deepcopy(summary))
            task['requirements'].append('185/307 latest author: observed chop then actual one closed-H1 author ATR; '
                'no assistant-chosen03:00/06:00 arming or additional repeated close. Family context remains source-reviewed; '
                'preserve original30h, prior195 zone and resolvedD1 direction; measurements alone do not authorize entry.')
    intro = f'''# Точка продолжения: уточнение распила №185/307 подключено

После распила ждём фактического прохождения 1 H1 ATR. Дополнительное повторное
закрытие над уровнем и заданные нами часы 03:00/06:00 больше не используются.
Распил распознаётся по закрытым барам; выбор данного семейства пока опирается
на авторскую проверку №185/307. Общий детектор отсутствия реакции не объявлен готовым.

Проверено {tests['tests']} тестов, 404 сценария / 2433 состояния,
{replay['continuous_H1_observations']} H1 и {replay['minute_observations']} M1-наблюдений.
Сигналы в последовательностях сохранены: №185 — 03:22 UTC, №307 — 06:01 UTC.
Сохранены зона №195, дневной LONG №307, срок 30ч и исключение №260.
Работает прежняя активная переобученная модель с ATR автора; её веса не менялись.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{OUT.name}/README.md`.
Текущий `reverse_lp_atr_review` берётся из `{OUT.name}/review_inputs.json`.
Вопрос об ожидании повторного закрытия закрыт. Доходность не пересчитывалась.

Следующее: {next_focus}

---

Ниже сохранена предыдущая точка продолжения и история.

'''
    standing = f'''\n\nПоследующее уточнение №185/307: «у нас там начался распил, поэтому ждём прохождения
1 атр и заходим в сделку». Реализация и источник — training/{OUT.name}/.
В подтверждённых контекстах распил определяется по закрытым барам, вход требует
наблюдаемой цены за 1 H1 ATR. Не возвращать прежние ручные часы 03:00/06:00 или
дополнительное повторное закрытие. Выбор семейства остаётся авторской оценкой;
измерения реакции сами по себе не являются предпосылкой или разрешением входа.
Сохранять приоритет правил №195 и выбранного D1, исходный срок 30ч и исключение №260.
'''
    pending = {
        T / 'NEXT_MODEL_TASKS.json': encoded(tasks),
        ROOT / 'TRAINING_HANDOFF.md': (intro + (OUT / 'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8')).encode('utf8'),
        ROOT / 'AGENTS.md': ((OUT / 'source_checkpoint/AGENTS.md').read_text(encoding='utf8') + standing).encode('utf8'),
    }
    save('publication_checks.json', dict(all_checks_passed=True,
        baseline_artifacts_verified=len(baseline['artifacts_sha256']),
        baseline_code_paths_verified=len(baseline['latest_continuation_code_sha256']),
        historical_code_resolutions=historical, active_model_unchanged=True,
        historical_source_resolutions={
            (T / name if name.endswith('.json') else ROOT / name).relative_to(ROOT).as_posix():
                dict(path=(OUT / 'source_checkpoint' / name).relative_to(ROOT).as_posix(),
                     sha256=sha(OUT / 'source_checkpoint' / name))
            for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json', 'TRAINING_HANDOFF.md', 'AGENTS.md')},
        model_sha256=MODEL_SHA, tests=tests['tests'], pending_author_questions=[]))
    artifacts = dict(baseline['artifacts_sha256'])
    code = dict(baseline['latest_continuation_code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py' and 'source_checkpoint' not in path.parts:
                code[path.relative_to(ROOT).as_posix()] = sha(path)
    code.update(tests['code_sha256'])
    code = {name: sha(ROOT / name) for name in code}
    artifacts['NEXT_MODEL_TASKS.json'] = hashlib.sha256(pending[T / 'NEXT_MODEL_TASKS.json']).hexdigest()
    state.update(artifacts_sha256=artifacts, latest_continuation_code_sha256=code,
        current_standing_instructions_sha256=hashlib.sha256(pending[ROOT / 'AGENTS.md']).hexdigest())
    pending[T / 'TRAINING_STATE.json'] = encoded(state)
    for path, data in pending.items():
        temporary = path.with_name(path.name + '.chop_pending')
        temporary.write_bytes(data)
        os.replace(temporary, path)
    for name, expected in state['artifacts_sha256'].items(): assert sha(T / name) == expected, name
    for name, expected in state['latest_continuation_code_sha256'].items(): assert sha(ROOT / name) == expected, name
    assert sha(T / 'ACTIVE_SCENARIO_MODEL.json') == sha(OUT / 'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
    print(json.dumps(dict(published=True, tests=tests['tests'], artifacts=len(artifacts), code_paths=len(code),
                         model_unchanged=True), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
