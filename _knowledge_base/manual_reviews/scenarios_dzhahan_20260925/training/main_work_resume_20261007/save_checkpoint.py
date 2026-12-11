"""Save main-work scope, rejected latest-label refit, and remaining-entry audit."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent
REFIT = T / 'main_action_refit_20261007'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2,
                                allow_nan=False) + '\n').encode('utf-8'))


def run():
    before = read(OUT / 'previous_checkpoint/TRAINING_STATE.json')
    for name, checksum in before['artifacts_sha256'].items():
        path = (OUT / 'previous_checkpoint/NEXT_MODEL_TASKS.json'
                if name == 'NEXT_MODEL_TASKS.json' else T / name)
        assert sha(path) == checksum, name
    for name, checksum in before['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == checksum, name
    report = read(REFIT / 'report.json')
    refit_verification = read(REFIT / 'verification.json')
    audit = read(OUT / 'remaining_entry_check.json')
    independent = read(OUT / 'refit_independent_review.json')
    assert independent['blocking_findings'] == []
    sources, code = {}, {}
    for document, source_base in ((report, T), (audit, ROOT), (independent, ROOT)):
        for key, target, base in (('source_sha256', sources, source_base),
                                  ('code_sha256', code, ROOT)):
            for name, checksum in document.get(key, {}).items():
                path = (base / name).resolve()
                relative = path.relative_to(ROOT).as_posix()
                assert sha(path) == checksum, relative
                assert relative not in target or target[relative] == checksum
                target[relative] = checksum
    code[Path(__file__).resolve().relative_to(ROOT).as_posix()] = sha(Path(__file__))
    for name, checksum in refit_verification['artifacts_sha256'].items():
        assert sha(REFIT / name) == checksum, name
    tests = read(REFIT / 'tests_verification.json')
    assert tests['exit_code'] == 0 and tests['run'] == 88 and tests['result'] == 'OK'
    assert sha(REFIT / 'tests.log') == tests['log_sha256']
    assert sha(REFIT / 'verification.json') == tests['verification_sha256']
    assert sha(REFIT / 'verify_run.py') == tests['runner_sha256']
    code[(REFIT / 'verify_run.py').relative_to(ROOT).as_posix()] = tests['runner_sha256']
    assert all(audit['checks'].values()) and audit['row_count'] == 13 and audit['check_count'] == 17
    assert report['corrected_states'] == 17 and report['state_count'] == 2433
    assert report['scenario_count'] == 404 and report['candidate_promoted'] is False
    assert report['regression_acceptance_passed'] is False
    assert not report['blocked_correct_boundary_actions']
    assert not report['recovered_correct_boundary_actions']
    assert len(report['wrong_direction_positive_boundary_actions']) == 1
    error = report['wrong_direction_positive_boundary_actions'][0]
    assert (error['scenario_id'], error['label'], error['refitted']['action']) == (260, 'long', 'short')
    assert len(report['action_changes']) == 1
    assert sum(part['frozen_correct_boundary_actions'] for part in report['current_executor_boundary_metrics'].values()) == 34
    assert sum(part['refitted_correct_boundary_actions'] for part in report['current_executor_boundary_metrics'].values()) == 34
    assert sha(REFIT / 'model.json') == report['model_sha256']
    frozen = T / 'unified_setup_candidate/model.json'
    assert sha(frozen) == report['frozen_model_sha256'] == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    promotion = dict(status='rejected_no_replacement', candidate_model_sha256=report['model_sha256'],
        frozen_model_sha256=sha(frozen), reason='wrong_SHORT260_and_no_additional_correct_boundary_entries',
        all34_correct_boundary_entries_preserved=True, new_correct_boundary_entries=0,
        regression_scenario_ids=[260], reviewed_minute_entries_195_264_283_unchanged=True,
        boundary_error_does_not_prove_new_filled_trade_or_loss=True,
        model_promoted=False, full_strategy_goal_complete=False)
    write(OUT / 'refit_promotion_decision.json', promotion)
    verification = dict(source_sha256=sources, code_sha256=code,
        previous_artifacts_verified=len(before['artifacts_sha256']),
        previous_code_files_verified=len(before['latest_continuation_code_sha256']),
        current_refit_model_sha256=report['model_sha256'], frozen_model_sha256=sha(frozen),
        tests_passed=88, public_executor_parity_checks=146,
        remaining_entry_observations=13, remaining_entry_checks=17,
        independent_review='refit_independent_review.json',
        artifacts_sha256={p.name: sha(p) for p in OUT.iterdir()
                          if p.is_file() and p.name != 'verification.json'})
    write(OUT / 'verification.json', verification)

    scope = read(OUT / 'user_scope.json')
    state, tasks = read(T / 'TRAINING_STATE.json'), read(T / 'NEXT_MODEL_TASKS.json')
    refit = dict(directory=REFIT.name, report=REFIT.name + '/report.json',
        verification=REFIT.name + '/verification.json', model=REFIT.name + '/model.json',
        promotion_decision=OUT.name + '/refit_promotion_decision.json',
        status='evaluated_and_rejected_no_replacement', weights_retrained=True,
        corrected_labels_used=17, latest129195_corrections_included=True,
        fitted_label_view='confirmation_distance_20261002/training_states.jsonl',
        baseline_model_replaced=False, test_used_to_fit=False, test_scenarios_excluded=75,
        raw_action_regression_ids=[260], wrong_direction_positive_boundary_signal_ids=[260],
        preserved_correct_boundary_actions=34, new_correct_boundary_actions=0,
        new_consumed_trade_proven=False, minute_emissions_changed=False,
        needs_new_fitting_after_latest_author_labels=False,
        next_issue='direction_and_entry_family_routing_not_missing_latest_label_fit')
    validation = dict(tests, log=REFIT.name + '/tests.log', failures=0, errors=0)
    work = dict(source=OUT.name + '/user_scope.json', active_focus=scope['active_focus'],
        adhesion_stage_status=scope['adhesion_research_stage'],
        adhesion_artifacts_preserved=True, further_adhesion_annotation_requests_planned=False,
        main_refit=REFIT.name + '/report.json', remaining_entries=OUT.name + '/remaining_entry_check.json',
        already_fixed_ids=[143, 311], boundary_WAIT_not_a_miss=[312],
        unresolved_entry_ids=[181, 307], rejected_refit_direction_error_ids=[260],
        pending_author_question=scope['next_author_question'])
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        document['current_work_focus'] = work
        if 'previous_corrected_action_refit_before_main_resumption' not in document:
            document['previous_corrected_action_refit_before_main_resumption'] = deepcopy(document.get('latest_corrected_action_refit'))
        document['latest_corrected_action_refit'] = refit
        document['latest_focused_tests'] = validation
        document['current_revision_validation'] = validation
        document['current_revision_full_suite_rerun'] = False
        document['latest_remaining_entry_audit'] = OUT.name + '/README.md'
        document['overall_goal_complete'] = False
        pending = document['pending_author_examples']
        pending.setdefault('previous_status_before_main_resumption', pending['status'])
        pending.update(status='inactive_after_user_closed_adhesion_work', active=False)
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['next_focus'] = (
                'User closed current adhesion work. Continue main entry/direction tasks: clarify181 '
                'original D1 branch cancellation after opposite H1, fix permitted correct-side entry; '
                'analyze260 direction/family routing regression from latest17 refit; establish fitting-source '
                'basis for reverse ATR family before307.143/311 are already fixed;312 WAIT at01:00 is correct. '
                'Do not request more adhesion labels or resume adhesion research as the next priority.')
            task['pending_author_question'] = scope['next_author_question']
            task['latest_experiment_report'] = REFIT.name + '/report.json'
            task['latest_remaining_entry_check'] = OUT.name + '/remaining_entry_check.json'
            task['adhesion_followup_is_active'] = False
        elif task['id'] == 'retrain_and_evaluate':
            task['status'] = 'latest17_refit_evaluated_rejected_for_260_wrong_direction_signal'
            task.setdefault('previous_refit_before_main_resumption', deepcopy(task['latest_refit']))
            task['latest_refit'] = refit
            task['current_training_view'].update(weights_fitted_on_this_view=True,
                latest_fit=REFIT.name + '/model.json', latest_fit_accepted=False)
            task['next_focus'] = 'Resolve direction/family routing before another weights-only refit.'
    state['previous_state_archive_before_main_work_resume'] = OUT.name + '/previous_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(code)
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    for directory in (OUT, REFIT):
        for path in directory.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == checksum for name, checksum in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == checksum for name, checksum in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        code_files_verified=len(state['latest_continuation_code_sha256']), tests=88,
        main_work_resumed=True, refit_rejected=True), indent=2))


if __name__ == '__main__':
    run()
