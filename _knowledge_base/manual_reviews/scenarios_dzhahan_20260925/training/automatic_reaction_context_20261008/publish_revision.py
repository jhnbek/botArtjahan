"""Publish only after rule replay, focused tests and attempt research finish.

Historical reports, model weights and labels are immutable. The author answer
closes the old pending question; attempts remain an explicitly separate study.
"""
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
def encoded(value): return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf8')
def save(name, value): (OUT/name).write_bytes(encoded(value))


def main():
    baseline = read(OUT/'source_checkpoint/TRAINING_STATE.json')
    tests = read(OUT/'integration_tests_verification.json')
    replay = read(OUT/'automatic_chop_verification.json')
    assessment = read(OUT/'publication_assessment.json')
    retry = read(OUT/'retry_study_verification.json')
    independent = read(OUT/'independent_attempt_review.json')
    assert tests['exit_code'] == 0 and tests['tests'] >= 482
    assert not tests['source_changed_during_tests']
    assert replay['all_checks_passed'] and assessment['all_checks_passed']
    assert retry['all_checks_passed'] and independent['all_checks_passed']
    assert (retry['episodes'], retry['episode_variant_records']) == (13, 520)
    assert (replay['states'], replay['diagnostic_cases']) == (2433, 404)
    assert replay['model_sha256'] == MODEL_SHA
    assert sha(T/baseline['current_model']) == MODEL_SHA
    assert read(OUT/'review_inputs.json') == {}
    historical = {}
    for name, expected in baseline['artifacts_sha256'].items():
        source = OUT/'source_checkpoint'/name if name == 'NEXT_MODEL_TASKS.json' else T/name
        assert sha(source) == expected, ('prior_artifact_changed', name)
    for name, expected in baseline['latest_continuation_code_sha256'].items():
        source = ROOT/name
        if sha(source) != expected:
            source = OUT/'source_checkpoint'/Path(name).name
            assert source.is_file() and sha(source) == expected, ('missing_exact_prior_code', name)
            historical[name] = source.relative_to(ROOT).as_posix()
    for report in (tests, replay, assessment, retry, independent):
        for group in ('code_sha256', 'source_sha256'):
            for name, expected in report.get(group, {}).items():
                if sha(ROOT/name) != expected:
                    # These two historical equality tests were updated after
                    # replay solely to check the new diagnostic separately.
                    # Current tests prove complete base-result equality; the
                    # executor bytes used by replay must still be identical.
                    assert name in ('tests/test_reviewed_confirmation_zone.py',
                                    'tests/test_daily_direction_guard.py'), ('verification_source_changed', name)
                    archived = OUT/'source_checkpoint'/Path(name).name
                    assert sha(archived) == expected, ('historical_test_SHA_mismatch', name)
                    historical[name] = archived.relative_to(ROOT).as_posix()
    assert sha(ROOT/tests['log_path']) == tests['log_sha256']
    for name, expected in replay['outputs_sha256'].items():
        assert sha(OUT/name) == expected, name
    for name, expected in retry['artifacts_sha256'].items():
        assert sha(OUT/name) == expected, name
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json', 'ACTIVE_SCENARIO_MODEL.json',
                 'TRAINING_HANDOFF.md', 'AGENTS.md'):
        current = T/name if name.endswith('.json') else ROOT/name
        assert sha(current) == sha(OUT/'source_checkpoint'/name), ('concurrent_checkpoint_change', name)

    now = datetime.now(timezone.utc).isoformat()
    next_focus = assessment['next_focus']
    summary = dict(status='general_tied_D1_chop_ATR_integrated_attempts_compared',
        updated_utc=now, report=f'{OUT.name}/README.md',
        author_instruction=f'{OUT.name}/author_general_chop_rule.json',
        application_scope=f'{OUT.name}/general_scope_application.json',
        general_rule_requires_separate_LP_or_no_reaction_classifier=False,
        automatic_family_selection=True, per_case_family_review_required=False,
        historical_family_interface_retained=True, new_D1_votes_added=False,
        active_model_manifest='ACTIVE_SCENARIO_MODEL.json', current_model=baseline['current_model'],
        model_sha256=MODEL_SHA, model_weights_or_labels_changed=False, legacy_ATR_active=False,
        tests=tests['tests'], tests_report=f'{OUT.name}/integration_tests_verification.json',
        replay_report=f'{OUT.name}/automatic_chop_verification.json',
        diagnostic_cases=404, states=2433,
        replay_summary=assessment['replay_summary'], retry_research=assessment['retry_research'],
        repeat_entries_automatically_enabled=False,
        prior195_zone_obligation_preserved=True, explicit307_D1_LONG_preserved=True,
        original30h_lifetime_preserved=True, supervision_excluded_ids=[260],
        corpus_metrics_not_trade_winrate=True, full_strategy_profitability_recomputed=False,
        overall_goal_complete=False, pending_author_questions=[], next_focus=next_focus)
    save('summary.json', summary)
    assert (OUT/'README.md').is_file()
    state = deepcopy(baseline)
    tasks = read(OUT/'source_checkpoint/NEXT_MODEL_TASKS.json')
    for doc in (state, tasks):
        doc.update(updated_utc=now, overall_goal_complete=False,
            latest_automatic_chop_ATR_revision=deepcopy(summary),
            author_rule_questions_open=False, pending_author_rule_questions=[])
        doc['current_context_review_inputs']['reverse_lp_atr_review'] = f'{OUT.name}/review_inputs.json'
        doc['candidate_progress'].update(directory=OUT.name, status=summary['status'],
            report=summary['report'], verification=summary['replay_report'],
            weights_retrained=False, model_weights_changed_this_revision=False,
            latest_entry_repair_report=summary['report'],
            latest_author_context_override=summary['author_instruction'],
            latest_scoped_minute_replay=f'{OUT.name}/automatic_chop_minute_replay.json',
            minute_evidence_scope='Public active-model replay plus separately labelled 13-episode attempt study; 260 diagnostic only.',
            latest_automatic_chop_ATR_revision=deepcopy(summary))
        doc['current_work_focus'].update(next_focus=next_focus, pending_author_question=None,
            remaining_entries=f'{OUT.name}/automatic_chop_boundary_report.json',
            latest_automatic_chop_ATR_revision=deepcopy(summary))
        doc['latest_revision_focused_tests'] = dict(report=summary['tests_report'], test_count=tests['tests'],
            exit_code=0, full_suite_rerun=False)
    state['previous_state_archive_before_automatic_chop_revision'] = f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['primary_pipeline']['evaluation'] = f'{OUT.name}/automatic_chop_boundary_report.json'
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task.update(status=summary['status'], next_focus=next_focus, pending_author_question=None,
                        latest_automatic_chop_ATR_revision=deepcopy(summary))
            task['requirements'].append('Latest general author answer: positive D1 tie, observed post-D1 chop and actual one closed-H1 author ATR suffice; no mandatory LP/no-reaction classifier. Preserve existing valid entries, original30h, prior195zone and finalD1guard. Repeat-attempt research is separate from consume-once execution.')
        if task['id'] == 'verify_risk_and_outcomes':
            task['latest_chop_attempt_comparison'] = deepcopy(assessment['retry_research'])
    intro = assessment['handoff_intro'] + '\n\n---\n\nНиже сохранена предыдущая точка продолжения и история.\n\n'
    standing = '''

Последнее общее уточнение автора: при равенстве дневных предпосылок достаточно
наблюдаемого распила H1 и фактического прохождения 1 H1 ATR в сторону движения.
Отдельное доказательство отсутствия реакции/ближнего ретеста и наличие D1 ЛП
не обязательны для этого пути. Источник и область — training/automatic_reaction_context_20261008/.
Это заменяет прежнее ограничение выбора семейства проверкой №185/307 и промежуточную
узкую LP-интерпретацию в author_general_chop_rule.json; точные слова автора сохранены.
Нулевые счётчики не считаются положительным равенством предпосылок; дневные голоса
не добавляются. Сохранять уже разрешённые входы, приоритет №195/зоны/ретеста,
выбранный D1, авторский ATR, исходные30ч и исключение №260 из обучения входам.
Автор также попросил исследовать вторую/третью попытку. Это отдельное сравнение:
пропуск ранних попыток отличается от перезахода после оплаченного стопа.
Новая попытка требует нового наблюдаемого сигнала; один сигнал в соседних котировках
не нумеровать как разные попытки. Исследовательские условия повторного взведения
не объявлять словами автора или готовой политикой повторных ордеров.
'''
    pending = {
        T/'NEXT_MODEL_TASKS.json': encoded(tasks),
        ROOT/'TRAINING_HANDOFF.md': (intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8')).encode('utf8'),
        ROOT/'AGENTS.md': ((OUT/'source_checkpoint/AGENTS.md').read_text(encoding='utf8')+standing).encode('utf8'),
    }
    save('publication_checks.json', dict(all_checks_passed=True,
        baseline_artifacts_verified=len(baseline['artifacts_sha256']),
        baseline_code_paths_verified=len(baseline['latest_continuation_code_sha256']),
        historical_code_resolutions=historical, active_model_unchanged=True,
        model_sha256=MODEL_SHA, tests=tests['tests'], pending_author_questions=[],
        historical_source_resolutions={
            (T/name if name.endswith('.json') else ROOT/name).relative_to(ROOT).as_posix():
                dict(path=(OUT/'source_checkpoint'/name).relative_to(ROOT).as_posix(),
                     sha256=sha(OUT/'source_checkpoint'/name))
            for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json', 'TRAINING_HANDOFF.md', 'AGENTS.md')}))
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
        temporary = path.with_name(path.name+'.automatic_chop_pending')
        temporary.write_bytes(data)
        os.replace(temporary, path)
    for name, expected in state['artifacts_sha256'].items(): assert sha(T/name) == expected, name
    for name, expected in state['latest_continuation_code_sha256'].items(): assert sha(ROOT/name) == expected, name
    assert sha(T/'ACTIVE_SCENARIO_MODEL.json') == sha(OUT/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
    print(json.dumps(dict(published=True, tests=tests['tests'], artifacts=len(artifacts),
        code_paths=len(code), model_unchanged=True), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
