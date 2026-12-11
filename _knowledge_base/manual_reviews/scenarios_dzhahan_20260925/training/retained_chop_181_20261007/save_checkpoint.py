"""Save the reviewed original-D1 chop repair and resolve the author question."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
RUNTIME = 'knowledge_bot.scenario_retained_chop_breakout.predict_with_retained_chop_breakout'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2,
        allow_nan=False) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    state = read(checkpoint / 'TRAINING_STATE.json')
    tasks = read(checkpoint / 'NEXT_MODEL_TASKS.json')
    for name, digest in state['artifacts_sha256'].items():
        path = checkpoint / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == digest, name
    for name, digest in state['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == digest, name
    report = read(OUT / 'report.json')
    focused = read(OUT / 'focused_checks.json')
    tests = read(OUT / 'tests_verification.json')
    verification = read(OUT / 'verification.json')
    independent = read(OUT / 'independent_code_review.json')
    assert independent['blocking_findings'] == []
    assert report['regression_acceptance_passed']
    assert all(focused['checks'].values())
    assert tests['exit_code'] == 0 and tests['result'] == 'OK'
    assert sha(OUT / 'tests.log') == tests['log_sha256']
    assert sha(OUT / 'run_checks.py') == tests['runner_sha256']
    assert sha(OUT / 'focused_checks.json') == tests['focused_checks_sha256']
    assert report['frozen_model_sha256'] == sha(T / 'unified_setup_candidate/model.json')
    for name, digest in verification['artifacts_sha256'].items():
        assert sha(OUT / name) == digest, name
    for document, base in ((report, T), (focused, ROOT), (independent, ROOT)):
        for name, digest in document['source_sha256'].items():
            assert sha(base / name) == digest, name
        for name, digest in document['code_sha256'].items():
            path = (ROOT / name).resolve()
            assert sha(path) == digest, name
            state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = digest

    resolution = dict(source=OUT.name + '/author_instruction.json', scenario_id=181,
        status='resolved_and_original_D1_ATR_route_implemented',
        opposite_H1_is_continuing_chop=True, direction='short',
        trigger='observed_one_closed_H1_ATR_from_level',
        expiry_hours=30, expiry_anchor='original_signal_D1_close',
        real_minute_entry_time_verified=False, actual_fill_verified=False,
        additional_questions_pending=False)
    validation = {**tests, 'log': OUT.name + '/tests.log', 'failures': 0, 'errors': 0}
    candidate = dict(directory=OUT.name, report=OUT.name + '/report.json',
        verification=OUT.name + '/verification.json', focused_checks=OUT.name + '/focused_checks.json',
        independent_review=OUT.name + '/independent_code_review.json',
        author_instruction=resolution['source'], runtime_entry_function=RUNTIME,
        model='unified_setup_candidate/model.json', frozen_model_sha256=report['frozen_model_sha256'],
        scenario_count=report['scenario_count'], boundary_states=report['state_count'],
        changed_scenario_ids=report['changed_scenario_ids'],
        boundary_regression_acceptance_passed=True,
        real_minute_entry_time_for181_verified=False, exact_fill_assumed=False,
        matching_partial_D1_majority_required=True, universal_chop_detector_claimed=False,
        weights_retrained=False, baseline_models_replaced=False,
        candidate_promoted=False, automatic_order_execution_allowed=False,
        full_strategy_goal_complete=False)
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        document['latest_retained_chop_breakout_candidate'] = candidate
        document['latest_author_181_chop_resolution'] = resolution
        document['latest_focused_tests'] = validation
        document['current_revision_validation'] = validation
        document['current_revision_full_suite_rerun'] = False
        document['overall_goal_complete'] = False
        work = document['current_work_focus']
        work['previous_pending_author_question'] = deepcopy(work.get('pending_author_question'))
        work['pending_author_question'] = None
        work['latest_author_resolution'] = resolution
        work['unresolved_entry_ids'] = [307]
        work['already_fixed_ids'] = [143, 181, 311]
        work['remaining_entries'] = OUT.name + '/focused_checks.json'
        work['runtime_entry_function'] = RUNTIME
        work['latest_entry_repair'] = candidate
        work['next_focus'] = 'Direction/family routing for260; independent fitting-source support for reverse ATR family before307. Adhesion remains closed for current scope.'
        progress = document['candidate_progress']
        document['previous_candidate_progress_before_retained_chop_181'] = deepcopy(progress)
        progress['runtime_entry_function'] = RUNTIME
        progress['latest_entry_revision'] = candidate
        progress['current_revision_validation'] = validation
        progress['current_revision_full_suite_rerun'] = False
        progress['unresolved'] = [
            'Complete direction premise registry and correct-side family routing, including rejected-refit260 regression.',
            'Establish independent fitting-source support for reverse ATR execution before applying it to test307.',
            'Validate automatic entry-policy selection, continuous execution and fills.',
            'Verify181 exact historical minute entry using independent observed quotes; current ATR probes are synthetic.',
            'Re-evaluate portfolio after strategy revisions are settled.'
        ]
        progress['latest_entry_question181_resolved'] = True
    tasks['resolved_author_clarifications']['retained_D1_chop_181'] = resolution
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['previous_pending_author_question'] = deepcopy(task.get('pending_author_question'))
            task['pending_author_question'] = None
            task['latest_author_resolution'] = resolution
            task['latest_remaining_entry_check'] = OUT.name + '/focused_checks.json'
            task['latest_experiment_report'] = OUT.name + '/report.json'
            task['next_focus'] = state['current_work_focus']['next_focus']
            task['status'] = '181_original_D1_chop_ATR_route_restored_direction_family_work_remaining'
        elif task['id'] == 'verify_exact_execution':
            task['retained_chop181_exact_minute_status'] = 'observed_price_route_tested_no_local_M1_cache_exact_hit_not_claimed'
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    state['previous_state_archive_before_retained_chop_181'] = OUT.name + '/source_checkpoint/TRAINING_STATE.json'
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = sha(path)
    test_path = ROOT / 'tests/test_retained_chop_breakout.py'
    state['latest_continuation_code_sha256'][test_path.relative_to(ROOT).as_posix()] = sha(test_path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == digest for name, digest in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == digest for name, digest in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        code_files_verified=len(state['latest_continuation_code_sha256']),
        tests=tests['run'], author_question181_resolved=True, runtime=RUNTIME)))


if __name__ == '__main__':
    main()
