"""Verify and publish the local author-boundary research checkpoint."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json
import re

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent
HOUR = 3_600_000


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
    report = read(OUT / 'report.json')
    review = read(OUT / 'independent_review.json')
    assert review['blocking_findings'] == []
    sources, code = {}, {}
    for document in (report, review):
        for key, target in (('source_sha256', sources), ('code_sha256', code)):
            for name, checksum in document.get(key, {}).items():
                assert sha(ROOT / name) == checksum, name
                assert name not in target or target[name] == checksum
                target[name] = checksum
    for path in (ROOT / 'tests/test_adhesion_boundary_context.py', Path(__file__).resolve()):
        code[path.relative_to(ROOT).as_posix()] = sha(path)
    log = (OUT / 'tests.log').read_text(encoding='utf-8')
    count_match = re.search(r'Ran (\d+) tests', log)
    assert count_match and log.rstrip().endswith('OK')
    tests = int(count_match.group(1))
    assert tests >= 75
    samples = read(OUT / 'boundary_training_samples.json')
    assert Counter(s['label'] for s in samples) == {'continue': 17, 'stop': 2}
    assert len({s['group_id'] for s in samples}) == 8
    assert all(s['split'] == 'train' for s in samples)
    model = read(OUT / 'model.json')
    for head in model['heads'].values():
        assert head['training_counts'] == {'continue': 17, 'stop': 1}
        assert head['skipped_other_stop_reason'] == 1
    transforms = read(OUT / 'invariance_checks.json')
    assert len(transforms) == 19
    assert all(check['future_poison_invariance'] for check in transforms)
    assert sum(len(check['decision_transformations']) for check in transforms) == 76
    labels = read(OUT / 'training_label_view.json')
    assert len(labels['positive_windows']) == 8
    assert sum(window['H1_count'] for window in labels['positive_windows']) == 25
    assert labels['negative_windows'] == []
    for window in labels['positive_windows']:
        assert (OUT / window['evidence']).is_file()
    counts, cases = Counter(), set()
    with gzip.open(OUT / 'window_boundary_diagnostics.jsonl.gz', 'rt', encoding='utf-8') as stream:
        for line in stream:
            row = json.loads(line)
            assert row['split'] == 'train'
            assert row['label'] is None and row['adhesion_confirmed'] is None and row['entry'] is None
            assert row['known_at_ms'] == row['start_ms'] + row['bar_count'] * HOUR
            assert len(row['extensions']) == row['bar_count'] - 1
            for index, extension in enumerate(row['extensions'], start=2):
                assert extension['known_at_ms'] == row['start_ms'] + index * HOUR
            decisions = [extension['boundary_decision'] for extension in row['extensions']]
            status = ('contains_stop_boundary' if 'stop' in decisions else
                      'unresolved_boundary' if 'unknown' in decisions else
                      'within_observed_continuation_support')
            assert status == row['boundary_status']
            counts[status] += 1
            cases.add(row['scenario_id'])
    assert dict(counts) == report['window_boundary_counts']
    assert sum(counts.values()) == 28294 and len(cases) == 267
    frozen_sha = sha(T / 'unified_setup_candidate/model.json')
    assert frozen_sha == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    verification = dict(source_sha256=sources, code_sha256=code,
        previous_artifacts_verified=len(before['artifacts_sha256']),
        previous_code_files_verified=len(before['latest_continuation_code_sha256']),
        compressed_rows_verified=sum(counts.values()), tests_passed=tests,
        test_log_sha256=sha(OUT / 'tests.log'), decision_transformations_verified=76,
        future_poison_checks=19, source_groups=8, positive_H1_bars=25,
        independent_review='independent_review.json', frozen_entry_model_sha256=frozen_sha,
        artifacts_sha256={path.name: sha(path) for path in OUT.iterdir()
                          if path.is_file() and path.name != 'verification.json'})
    write(OUT / 'verification.json', verification)
    progress = dict(directory=OUT.name, report=OUT.name + '/report.json',
        verification=OUT.name + '/verification.json', model=OUT.name + '/model.json',
        label_view=OUT.name + '/training_label_view.json',
        boundary_module='knowledge_bot/scenario_adhesion_boundary_context.py',
        training_groups=8, positive_group_H1=25, training_samples=19,
        continuation_labels=17, stop_boundary_labels=2,
        stop_labels_per_reason=report['stop_labels_per_reason'],
        previous_model_new_label_errors=2, training_matches=19,
        development_group_fold_summary=report['development_group_fold_summary'],
        independent_validation=False, feature_design_used_these_train_examples=True,
        prior3_context_is_research_convention=True, learned_limits_are_not_author_rules=True,
        head_observed_support={cause: {key: head[key] for key in ('feature', 'positive_max', 'negative_min')}
                               for cause, head in model['heads'].items()},
        between_bounds='unknown', train_windows=28294, train_cases=267,
        window_boundary_counts=report['window_boundary_counts'],
        changed_window_statuses=report['changed_window_statuses'],
        window_statuses_are_not_adhesion_labels_or_trades=True,
        remaining_train_source_boundaries_unknown=8, unverified_source_proposals=3,
        boundary_model_fitted=True, automatic_adhesion_classifier_validated=False,
        automatic_adhesion_start_detector=False, trading_runtime_changed=False,
        entry_or_direction_model_changed=False, profit_replayed=False)
    validation = dict(command='.venv/Scripts/python.exe -m unittest '
        'tests.test_adhesion_boundary_context tests.test_adhesion_boundary '
        'tests.test_adhesion_retrieval tests.test_adhesion_full_range '
        'tests.test_scenario_adhesion_features -v', run=tests, failures=0, errors=0,
        exit_code=0, result='OK', log=OUT.name + '/tests.log',
        log_sha256=sha(OUT / 'tests.log'), full_suite_rerun=False)
    author = read(OUT / 'author_labels.json')
    state, tasks = read(T / 'TRAINING_STATE.json'), read(T / 'NEXT_MODEL_TASKS.json')
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        if 'previous_adhesion_boundary_before_150_197' not in document:
            document['previous_adhesion_boundary_before_150_197'] = deepcopy(document['latest_adhesion_boundary_model'])
        document['previous_adhesion_boundary_before_150_197']['compatible_with_latest_author_labels'] = False
        document['latest_adhesion_boundary_model'] = progress
        document['latest_adhesion_author_boundary_revision'] = OUT.name + '/author_labels.json'
        document['latest_focused_tests'] = validation
        document['current_revision_validation'] = validation
        document['current_revision_full_suite_rerun'] = False
        document['overall_goal_complete'] = False
        document['pending_author_boundary_review'] = dict(status='resolved_by_author',
            original_review='adhesion_boundary_20261007/review_windows.json',
            author_response=OUT.name + '/author_labels.json', windows=author['windows'],
            author_response_received=True, previous_A_B_C_labels_still_unknown=True)
        document['pending_author_examples']['additional_confirmed_source_groups'] = [150, 197]
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['next_focus'] = (
                'Author150/197 labels reconciled:150 first3 H1 plus excluded breakout extension,197 all4. '
                'Context-size and level-departure boundary heads now reproduce19 training labels; each stop '
                'cause has only one example. Validate unseen boundary causes and adhesion start/full context '
                'before premise/entry routing. Eight remaining train source boundaries and old A/B/C labels '
                'remain unknown. PN264 disagreement, accumulation and general entry-family routing remain open.')
            task['latest_adhesion_boundary_report'] = OUT.name + '/report.json'
            task['latest_adhesion_label_view'] = OUT.name + '/training_label_view.json'
            task['pending_author_boundary_review'] = tasks['pending_author_boundary_review']
    state['previous_state_archive_before_adhesion_150_197'] = OUT.name + '/previous_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(code)
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == checksum for name, checksum in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == checksum for name, checksum in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        continuation_files_verified=len(state['latest_continuation_code_sha256']),
        tests=tests, author_150_197_resolved=True), indent=2))


if __name__ == '__main__':
    run()
