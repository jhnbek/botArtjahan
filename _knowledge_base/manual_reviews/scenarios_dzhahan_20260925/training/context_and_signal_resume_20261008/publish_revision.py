"""Save the verified source review and journal progress; retain the frozen baseline."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PREFIX = OUT.name


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    baseline = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    for name, digest in baseline['artifacts_sha256'].items():
        path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == digest, name
    for name, digest in baseline['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == digest, name
    tests, replay = read(OUT/'tests_verification.json'), read(OUT/'verification.json')
    atr, independent = read(OUT/'atr_verification.json'), read(OUT/'atr_independent_review.json')
    assert tests['exit_code'] == 0 and tests['tests'] == 56
    assert sha(ROOT/tests['test_output']['path']) == tests['test_output']['sha256']
    assert replay['all_checks_passed'] and replay['observations'] == 1080
    assert atr['closed_H1_parity_checks'] == 4040 and atr['cases'] == 404
    assert independent['on_28May']['atr'] == '14.64'
    for report in (tests, replay, atr, independent):
        for name, digest in report['source_sha256'].items():
            # The review read the archived standing instructions; the current
            # file now adds receipt of the author's complete ATR source.
            path = OUT/'source_checkpoint/AGENTS.md' if name == 'AGENTS.md' else ROOT/name
            assert sha(path) == digest, name
    assert sha(ROOT/'knowledge_bot/scenario_signal_journal.py') == replay['journal_sha256']
    assert sha(T/'unified_setup_candidate/model.json') == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    now = datetime.now(timezone.utc).isoformat()
    instruction = dict(schema='author_ATR_script_and_262_clarification_v1', received=True,
        author_262_verbatim='я считаю три последовательных красных бара. Я сомневаюсь что там 1.55 АТР.  Я тебе сейас отправлю скрипт для опредедения АТР. Посмотри',
        author_script_description_verbatim='Скрипт для Tradingview. Показывает ATR актива, также 10% ATR для стопа и показывает сколько уже пройдено ATR сейчас от вчерашнего закрытия.\n\nВот глянь отсюда как считается АТР',
        original_path='C:/Users/User/Downloads/ATR_Tradingview.txt',
        preserved_source='author_ATR_Tradingview.txt', preserved_sha256=sha(OUT/'author_ATR_Tradingview.txt'),
        confirmed_three_red_D1_dates=['2026-05-26','2026-05-27','2026-05-28'],
        source_defaults_used=True, actual_chart_setting_overrides_provided=False,
        PN264_withdrawal_still_authoritative=True,
        author_defined_new_universal_three_red_bar_threshold=False)
    write(OUT/'author_ATR_instruction.json', instruction)
    pending = read(OUT/'pending_author_questions.json')
    pending['status'] = 'answered_three_red_bars_script_received_and_reproduced'
    pending['awaiting_user_response'] = False
    for q in pending['questions']:
        q.update(ATR_script_received=True,
            status='author_answer_and_source_received_numeric_comparison_completed',
            script_source='author_ATR_Tradingview.txt', script_sha256=instruction['preserved_sha256'],
            verification='atr_verification.json',
            general_rule_scope_not_inferred_from_case=True)
    write(OUT/'pending_author_questions.json', pending)
    write(OUT/'journal_review.json', dict(review_kind='root_code_review_plus_fresh_public_executor_replay',
        module_sha256=replay['journal_sha256'], original_finding='corruption of an older event after opening must block a new cycle',
        finding_resolved='process transaction validates version, schema and full current stream before mutation',
        regression_test='tests/test_scenario_signal_journal.py', test_result=tests['test_output'],
        fresh_replay='verification.json', signal_observations=1080, repeat_observations=1080,
        old_runtime_code_files_verified_unchanged=len(baseline['latest_continuation_code_sha256']),
        old_artifacts_verified_unchanged=len(baseline['artifacts_sha256']),
        historical_source_resolution={'AGENTS.md':'source_checkpoint/AGENTS.md'},
        limitations=['At-most-once research emission, not guaranteed caller delivery or broker fill.',
                    'Linear validation of complete stream history; high-throughput live ingestion not tested.',
                    'Hashes detect accidental corruption, not malicious authenticated modification.']))
    summary = dict(status='author_ATR_reproduced_and_durable_signal_memory_verified', updated_utc=now,
        report=f'{PREFIX}/README.md', source=f'{PREFIX}/author_ATR_instruction.json',
        atr_verification=f'{PREFIX}/atr_verification.json', atr_independent_review=f'{PREFIX}/atr_independent_review.json',
        atr_scale_comparison=f'{PREFIX}/atr_corpus_comparison.json',
        journal_verification=f'{PREFIX}/verification.json', journal_tests=f'{PREFIX}/tests_verification.json',
        journal_review=f'{PREFIX}/journal_review.json', anchor_and_tail_review=f'{PREFIX}/anchor_and_tail_options.json',
        cases=404, H1_ATR_parity_checks=4040, D1_future_ignored_checks=404,
        changed_D1_scale_count=404, illustrative_PN_threshold_changes=16,
        illustrative_PN_change_is_not_a_signal_change=True,
        scenario262=dict(supplied_ATR_on_May28=14.64, first_red_open=662.8,
            level=atr['focus']['262']['level'], approach_ATR=atr['focus']['262']['distance_ATR_on_May28'],
            old_ratio=atr['focus']['262']['distance_ATR_old_at_first_red_open'],
            three_red_D1_confirmed=True, strict_ge_2=False, source_received=True),
        journal_module='knowledge_bot/scenario_signal_journal.py', durable_research_signal_memory_implemented=True,
        journal_integration_scope='offline public-predictor replay, not a live execution service',
        focused_tests=56, fresh_public_predictions=1080, repeated_prefix_events=1080,
        repeated_signal_emissions=0, original_four_LONG_signals_preserved=True,
        old_trading_rule_modules_changed=False, current_model_changed=False, features_changed=False,
        runtime_entry_function=baseline['candidate_progress']['runtime_entry_function'],
        current_context_review_inputs=baseline['current_context_review_inputs'],
        D1_ATR_migration_implemented=False, universal_D1_approach_detector_implemented=False,
        PN264_withdrawal_preserved=True, lifetime_hours=30, profitability_recomputed=False,
        overall_goal_complete=False,
        next_focus='Version the D1 prerequisite scale against the supplied ATR, distinguish current versus last-closed bar, test all scenarios before replacement; then automate author-confirmed262 approach and185/307 reaction/retest context. Preserve withdrawn PN264 and do not reopen adhesion research.')
    write(OUT/'summary.json', summary)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        assert sha(T/name) == sha(OUT/'source_checkpoint'/name), 'Checkpoint changed concurrently: '+name
    state, tasks = read(T/'TRAINING_STATE.json'), read(T/'NEXT_MODEL_TASKS.json')
    for doc in (state, tasks):
        doc['updated_utc'] = now
        doc['overall_goal_complete'] = False
        doc['latest_ATR_source_and_signal_memory'] = deepcopy(summary)
        focus = doc['current_work_focus']
        focus['pending_author_question'] = None
        focus['latest_ATR_source_and_signal_memory'] = deepcopy(summary)
        focus['next_focus'] = summary['next_focus']
        doc['candidate_progress']['latest_ATR_source_and_signal_memory'] = deepcopy(summary)
        doc['latest_revision_focused_tests'] = dict(report=summary['journal_tests'], test_count=56,
            exit_code=0, full_suite_rerun=False, source_log_available=True)
        doc['pending_author_rule_questions'] = [q for q in doc.get('pending_author_rule_questions',[])
            if q.get('id') != 'D1_approach_origin_and_threshold_262']
        doc['author_rule_questions_open'] = bool(doc['pending_author_rule_questions'])
    state['previous_state_archive_before_ATR_and_signal_memory'] = f'{PREFIX}/source_checkpoint/TRAINING_STATE.json'
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['latest_ATR_source_review'] = deepcopy(summary)
            task['next_focus'] = summary['next_focus']
            task['pending_author_question'] = None
        elif task['id'] == 'verify_exact_execution':
            task['status'] = 'durable_research_signal_memory_verified_order_fill_lifecycle_pending'
            task['durable_signal_memory'] = deepcopy(summary)
            task['next_focus'] = 'Persisted research memory is complete for the new adapter; broker orders, delivery acknowledgement, fills and continuous-service integration remain separate work.'
    write(T/'NEXT_MODEL_TASKS.json', tasks)
    intro = '''# Точка продолжения: проверен полный ATR автора, 8 октября 2026

Автор считает в №262 три красных D1 26–28 мая и прислал ATR_Tradingview.txt.
Файл получен, точная копия и отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/context_and_signal_resume_20261008/README.md`.
Повторно запрашивать скрипт не нужно. Его значения по умолчанию: High−Low,
5 баров, фильтр50–150%, с повторением подходящих диапазонов в слотах.
На баре28мая ATR14.64; путь open26=662.8 до уровня633.5731554090391 равен
1.996369… ATR, приблизительно2. Прежние1.55 были по другой шкале priorTR14=18.8.
Строго >=2 без округления не выполнено; произвольный допуск не добавлять.
На новом баре29мая индикатор16.22 — не использовать его задним числом.
SL по умолчанию0.2 в файле —20%; пользователь и лекция задают ориентир10%.
Это отдельная настройка, не изменение ATR или структурного стопа.

Проверены404 D1-префикса и4040 H1-срезов: действующая закрытая H1-формула
совпала со скриптом. Дневная шкала отличается; её миграция пока не внедрена.
Старые веса и признаки сохранены. Далее — отдельная версия дневной шкалы,
явный момент фиксации и проверка предпосылок на всём корпусе; затем распознавание
подтверждённого подхода262 и контекста реакции/ближнего ретеста185/307.
Три бара автора не объявлять новым достаточным условием для всех сценариев.
ПН264 остаётся снятым; current_context_review_inputs не изменён.

Независимо реализован SQLite-журнал consume_once:56 тестов прошли,1080 свежих
наблюдений публичного исполнителя для185/260/264/307 и повтор всех1080 после
перезапуска сохранили четыре LONG без дублей. Это исследовательский адаптер,
не биржевое исполнение. Запись до возврата исключает повтор, но сбой между ними
может потерять уведомление; ордера, fills и непрерывный сервис ещё не реализованы.
Исполнитель прежний: scenario_automatic_confirmation_zone.predict_with_automatic_confirmation_zone.
Модель519fe364… сохранена, доходность не пересчитана, срок30ч не изменён.
Отдельную тему прилипания не возобновлять. Общая цель остаётся незавершённой.

---

Ниже — история. Старое утверждение об отсутствии полного ATR-скрипта устарело.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro + (OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf-8'), encoding='utf-8')
    artifacts, code = dict(state['artifacts_sha256']), dict(state['latest_continuation_code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                code[path.relative_to(ROOT).as_posix()] = sha(path)
    for name in ('knowledge_bot/scenario_signal_journal.py','tests/test_scenario_signal_journal.py'):
        code[name] = sha(ROOT/name)
    artifacts['NEXT_MODEL_TASKS.json'] = sha(T/'NEXT_MODEL_TASKS.json')
    state['artifacts_sha256'], state['latest_continuation_code_sha256'] = artifacts, code
    state['current_standing_instructions_sha256'] = sha(ROOT/'AGENTS.md')
    write(T/'TRAINING_STATE.json', state)
    print(json.dumps(dict(published=True, artifacts=len(artifacts), code_files=len(code),
                         ATR_source_received=True, journal_verified=True)))


if __name__ == '__main__':
    main()
