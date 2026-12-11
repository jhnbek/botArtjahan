"""Checkpoint the tested context correction before the new global PN revision."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def read(path): return json.loads(path.read_text(encoding='utf8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def encoded(data): return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf8')
def save(name, data): (OUT/name).write_bytes(encoded(data))


def main():
    baseline = read(OUT/'source_checkpoint/TRAINING_STATE.json')
    tasks = read(OUT/'source_checkpoint/NEXT_MODEL_TASKS.json')
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json', 'ACTIVE_SCENARIO_MODEL.json', 'TRAINING_HANDOFF.md', 'AGENTS.md'):
        path = T/name if name.endswith('.json') else ROOT/name
        assert sha(path) == sha(OUT/'source_checkpoint'/name), ('concurrent_state_change', name)
    for name, value in baseline['artifacts_sha256'].items():
        path = OUT/'source_checkpoint'/name if name == 'NEXT_MODEL_TASKS.json' else T/name
        assert sha(path) == value, name
    changed_code = {}
    for name, value in baseline['latest_continuation_code_sha256'].items():
        if sha(ROOT/name) != value:
            archived = OUT/'source_checkpoint'/Path(name).name
            assert archived.is_file() and sha(archived) == value, ('unarchived_code', name)
            changed_code[name] = archived.relative_to(ROOT).as_posix()
    tests = read(OUT/'integration_tests_verification.json')
    boundary = read(OUT/'rounding_verification.json')
    minutes = read(OUT/'minute_38_author_context_verification.json')
    independent = read(OUT/'independent_rounding_integration_review.json')
    assert tests['exit_code'] == 0 and tests['tests'] == 499 and not tests['source_changed_during_tests']
    assert boundary['all_checks_passed'] and (boundary['cases'], boundary['states']) == (404, 2433)
    assert minutes['all_checks_passed'] and minutes['current_full_public_calls'] == 1803
    assert independent['all_checks_passed']
    assert read(OUT/'independent_minute_check.json')['all_checks_passed']
    for report in (tests, boundary, minutes, independent):
        for group in ('source_sha256', 'code_sha256'):
            for name, value in report.get(group, {}).items():
                assert sha(ROOT/name) == value, ('current_verification_source_changed', name)
    assert sha(ROOT/tests['log_path']) == tests['log_sha256']
    summary = dict(status='case38_context_corrected_global_PN_migration_next',
        updated_utc=datetime.now(timezone.utc).isoformat(), report=f'{OUT.name}/README.md',
        source_resolution=f'{OUT.name}/author_accumulation38_resolution.json',
        source_scope=f'{OUT.name}/accumulation38_source_scope.json',
        baseline_minute_cases=[37,38,201,250,376,387], baseline_M1_observations=10800,
        corrected38_M1_observations=1800, corrected38_public_calls=1803,
        corrected38_first_signal=dict(direction='long',utc='2025-07-10T18:00:00+00:00',price=2829.21),
        model_weights_or_labels_changed=False, old_PN_numeric_classifier_unchanged_this_stage=True,
        global_PN_range18_migration_completed=False, tests=499,
        boundary_report=f'{OUT.name}/rounding_boundary_report.json',
        boundary_scores=read(OUT/'rounding_boundary_report.json')['scores'],
        minute_report=f'{OUT.name}/minute_38_author_context_report.json',
        source_bound_rounding_and_accumulation=True, universal_pattern_detectors_added=False,
        autonomous_level_candidate_promoted=False,
        overall_goal_complete=False, pending_author_questions=[],
        next_focus='Apply the latest global author PN definition High-Low >=1.8 authorATR in all active calculations; audit features, refit and replay. Preserve this stage as the pre-global-PN checkpoint. Continue independent level regressions after the scale migration.')
    save('summary.json', summary)
    state = deepcopy(baseline)
    for doc in (state, tasks):
        doc.update(updated_utc=summary['updated_utc'], overall_goal_complete=False,
            latest_general_chop_minute_audit=deepcopy(summary),
            author_rule_questions_open=False, pending_author_rule_questions=[])
        doc['current_context_review_inputs'].update(
            direction_prerequisite_review=f'{OUT.name}/direction_review_inputs.json',
            intraday_accumulation_review=f'{OUT.name}/accumulation_review_inputs.json')
        doc['candidate_progress'].update(directory=OUT.name, status=summary['status'],
            report=summary['report'], verification=f'{OUT.name}/rounding_verification.json',
            latest_general_chop_minute_audit=deepcopy(summary),
            latest_scoped_minute_replay=summary['minute_report'],
            latest_scoped_minute_count=1800, latest_scoped_minute_scenario_ids=[38],
            current_context_review_inputs=deepcopy(doc['current_context_review_inputs']),
            latest_entry_repair_report=summary['report'], model_weights_changed_this_revision=False,
            weights_retrained=False, profitability_recomputed_for_this_revision=False)
        doc['current_work_focus'].update(next_focus=summary['next_focus'], pending_author_question=None,
            latest_general_chop_minute_audit=deepcopy(summary),
            current_context_review_inputs=deepcopy(doc['current_context_review_inputs']),
            remaining_entries=summary['boundary_report'])
        doc['latest_revision_focused_tests'] = dict(report=f'{OUT.name}/integration_tests_verification.json',
            test_count=499, exit_code=0, full_suite_rerun=False)
    state['previous_state_archive_before_general_chop_minute_audit'] = f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['primary_pipeline']['evaluation'] = summary['boundary_report']
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task.update(status=summary['status'], next_focus=summary['next_focus'],
                        pending_author_question=None, latest_general_chop_minute_audit=deepcopy(summary))
        if task['id'] == 'connect_autonomous_levels':
            task['latest_isolated_author_ATR_candidate'] = dict(path=f'{OUT.name}/autonomous_candidate/verification.json',
                promoted=False, must_update_PN_to_latest_global_range18_rule=True,
                next_diagnostics=['58042.6 structural reaction', '94000 competing candidate', '107432.6 older absence'])
    intro = '''Текущая точка: training/general_chop_minute_audit_20261008/.
№38 сверён с исходником и новым ответом автора: накопление внутри D1 исключает
предпосылку отката после ПН. Учтены отдельно поджатие/закругление;2:1 в LONG.
Единственная минутная ТВХ10июля2025 — LONG18:00UTC по2829,21. SHORT03:00
и ранний LONG07:09 устранены без исправления исторических меток.
499 тестов,404 примера/2433 состояния:33 положительных совпадения без изменения,
0 противоположных,0 сигналов на120WAIT вместо2. Остальные403 случая неизменны.
Сохранены полный шестисценарный минутный аудит, источники и независимые проверки.
Отдельный прототип уровней с authorATR/0.03% не активирован из-за регрессий.

НОВОЕ ОБЩЕЕ УКАЗАНИЕ после этого промежуточного этапа: определять ПН по базе
во всех вычислениях проекта, High–Low>=1.8 authorATR вместо body>=1.6.
Следующее: training/paranormal_range18_20261008/. Требуются миграция всех
действующих PN-путей, проверка признаков, переобучение/повтор. Текущий отчёт V
ещё НЕ проверка этой глобальной миграции. Старый вопросPN38 закрыт накоплением,
а не отзывом авторской подписиPN. Общая задача не завершена.

---

Ниже предыдущая точка и история.

'''
    standing = '''

Новое глобальное указание после general_chop_minute_audit_20261008: для всех
действующих вычислений ПН использовать определение базы — полный High–Low
от1.8 авторскогоATR включительно. Прежнее body>=1.6 заменяется, старые отчёты
сохраняются историческими. Миграция — paranormal_range18_20261008; не считать
её выполненной по промежуточной проверкеV. Подтверждённое H1-накопление внутри
ПН исключает предпосылку ожидаемого отката, но не отменяет ПН-класс и не обходит
самостоятельное правило верхнего/нижнего хвоста<=10%тела для закрытия на экстремуме.
В38 это подтверждено автором; закругление — отдельный исходный пункт подписи.
'''
    pending = {
        T/'NEXT_MODEL_TASKS.json': encoded(tasks),
        ROOT/'TRAINING_HANDOFF.md': (intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8')).encode('utf8'),
        ROOT/'AGENTS.md': ((OUT/'source_checkpoint/AGENTS.md').read_text(encoding='utf8')+standing).encode('utf8')}
    save('publication_checks.json', dict(all_checks_passed=True, archived_changed_code=changed_code,
        baseline_artifacts_verified=len(baseline['artifacts_sha256']),
        baseline_code_verified=len(baseline['latest_continuation_code_sha256']),
        global_PN_migration_not_completed_here=True, model_weights_unchanged=True))
    artifacts = dict(baseline['artifacts_sha256'])
    code = dict(baseline['latest_continuation_code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py' and 'source_checkpoint' not in path.parts:
                code[path.relative_to(ROOT).as_posix()] = sha(path)
    code.update(tests['code_sha256'])
    code = {name: sha(ROOT/name) for name in code}
    artifacts['NEXT_MODEL_TASKS.json'] = hashlib.sha256(pending[T/'NEXT_MODEL_TASKS.json']).hexdigest()
    state.update(artifacts_sha256=artifacts, latest_continuation_code_sha256=code,
        current_standing_instructions_sha256=hashlib.sha256(pending[ROOT/'AGENTS.md']).hexdigest())
    pending[T/'TRAINING_STATE.json'] = encoded(state)
    for path, data in pending.items():
        temporary = path.with_name(path.name+'.minute_audit_pending')
        temporary.write_bytes(data)
        os.replace(temporary, path)
    for name, value in artifacts.items(): assert sha(T/name) == value, name
    for name, value in code.items(): assert sha(ROOT/name) == value, name
    print(json.dumps(dict(published=True, artifacts=len(artifacts), code_paths=len(code), tests=499)))


if __name__ == '__main__': main()
