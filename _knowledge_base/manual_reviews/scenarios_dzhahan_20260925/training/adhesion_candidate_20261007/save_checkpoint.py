"""Save the reviewed research checkpoint without changing trading decisions."""
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))


def run():
    prior = read(OUT / 'previous_checkpoint/TRAINING_STATE.json')
    for path, checksum in prior['artifacts_sha256'].items():
        file = OUT / 'previous_checkpoint/NEXT_MODEL_TASKS.json' if path == 'NEXT_MODEL_TASKS.json' else T / path
        assert sha(file) == checksum, path
    for path, checksum in prior['latest_continuation_code_sha256'].items():
        assert sha(ROOT / path) == checksum, path
    report = read(OUT / 'report.json')
    for path, checksum in {**report['source_sha256'], **report['code_sha256']}.items():
        assert sha(ROOT / path) == checksum, path
    with gzip.open(OUT / 'ranked_windows.jsonl.gz', 'rt', encoding='utf-8') as stream:
        count = 0
        for line in stream:
            row = json.loads(line)
            assert row['split'] == 'train' and row['label'] is None and row['adhesion_confirmed'] is None
            count += 1
        assert count == report['ranked_window_count'] == 28294
    assert 'Ran 39 tests' in (OUT / 'tests.log').read_text(encoding='utf-8')
    assert (OUT / 'tests.log').read_text(encoding='utf-8').rstrip().endswith('OK')
    code = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in (
        ROOT / 'knowledge_bot/scenario_adhesion_features.py',
        ROOT / 'tests/test_scenario_adhesion_features.py', OUT / 'run_research.py', Path(__file__).resolve())}
    verification = read(OUT / 'verification.json')
    verification['code_sha256'].update(code)
    verification['focused_tests'] = dict(run=39, failures=0, errors=0, log='tests.log', log_sha256=sha(OUT / 'tests.log'))
    verification['compressed_rows_verified'] = count
    verification['independent_readonly_review'] = dict(blocking_findings=0,
        source_examples_overlap_other_train_windows=False, reviewed_264_overlap_excluded=True)
    pn = read(OUT / 'pn264_method_audit.json')
    for path, checksum in pn['source_sha256'].items():
        assert sha(ROOT / path) == checksum, path
    verification['PN_method_sources_verified'] = True
    verification['artifacts_sha256'] = {p.name: sha(p) for p in OUT.iterdir()
        if p.is_file() and p.name != 'verification.json'}
    write(OUT / 'verification.json', verification)

    state, tasks = read(T / 'TRAINING_STATE.json'), read(T / 'NEXT_MODEL_TASKS.json')
    now = datetime.now(timezone.utc).isoformat()
    stage = OUT.name
    progress = dict(directory=stage, report=stage + '/report.json', verification=stage + '/verification.json',
        feature_module='knowledge_bot/scenario_adhesion_features.py',
        reference_count=5, positive_reference_H1_count=14, negative_labelled_windows=0,
        ETH_selected_bars=2, ETH_withdrawn_bar_not_reintroduced=True,
        train_cases=267, ranked_windows=count, ranked_windows_file=stage + '/ranked_windows.jsonl.gz',
        observation_window_sizes_H1=[2,3,4,5], thresholds_approved_by_author=False,
        ranking_is_not_adhesion_probability=True, unknown_labels_preserved=True,
        validation_and_test_windows_ranked=0, model_weights_fitted=False,
        automatic_adhesion_classifier_validated=False, execution_runtime_changed=False,
        future_poison_and_prefix_checks_passed=5, full_suite_rerun=False,
        pending_review=stage + '/contrast_review.json', pending_chart=stage + '/contrast_review_OHLC.png',
        PN_method_audit=stage + '/pn264_method_audit.json', PN_disagreement_unresolved=True,
        PN_accumulation_labels_changed=False, profitability_replayed=False)
    pending = dict(topic='contrast_without_H1_adhesion', status='specific_A_B_C_question_sent_awaiting_author',
        positive_examples_received=['BTC_20260703','ETH_20260725','ZEC_20260819','XRP_20260721','scenario264'],
        contrast_review=stage + '/contrast_review.json', chart=stage + '/contrast_review_OHLC.png',
        candidates=['A_ETH_20260724_0000_0300','B_ZEC_20260817_0800_1000','C_ZEC_20260818_1900_2200'],
        timezone='UTC', labels_received=False, bar_exclusion_not_general_negative_window=True)
    validation = dict(command='.venv/Scripts/python.exe -m unittest tests.test_scenario_adhesion_features tests.test_no_reaction_review tests.test_no_reaction_breakout -v',
        run=39, exit_code=0, result='OK', failures=0, errors=0, log=stage + '/tests.log',
        log_sha256=sha(OUT / 'tests.log'), full_suite_rerun=False,
        reason='New research-only relative feature module; no imports added to execution runtime; previous continuation code hashes unchanged.')
    for value in (state, tasks):
        value['updated_utc'] = now
        value['latest_adhesion_structure_research'] = progress
        value['pending_author_examples'] = pending
        value['latest_focused_tests'] = validation
        value['current_revision_validation'] = validation
        value['current_revision_full_suite_rerun'] = False
        value['overall_goal_complete'] = False
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['next_focus'] = ('Save author labels for contrast A/B/C, validate relative adhesion detector; '
                'preserve ETH two-bar correction and five source-bound references; reconcile PN264 author/numeric disagreement; '
                'complete general prerequisites, accumulation and entry-family routing.')
            task['latest_adhesion_structure_report'] = stage + '/report.json'
            task['pending_author_question'] = pending
    state['previous_state_archive_before_adhesion_structure'] = stage + '/previous_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(code)
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / path) == checksum for path, checksum in state['artifacts_sha256'].items())
    assert all(sha(ROOT / path) == checksum for path, checksum in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        continuation_files_verified=len(state['latest_continuation_code_sha256']),
        ranked_rows_verified=count, tests=39, model_unchanged=True), indent=2))


if __name__ == '__main__':
    run()
