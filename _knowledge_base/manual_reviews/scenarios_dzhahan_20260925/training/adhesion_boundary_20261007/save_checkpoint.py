"""Verify and save the conditional adhesion-boundary research checkpoint."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json
import re

from knowledge_bot.scenario_adhesion_boundary import (
    describe_boundary_extension, score_boundary_extension)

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
    frozen = T / 'unified_setup_candidate/model.json'
    assert sha(frozen) == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'

    report = read(OUT / 'report.json')
    source_review = read(OUT / 'remaining_source_windows.json')
    author_review = read(OUT / 'review_windows.json')
    independent = read(OUT / 'independent_review.json')
    assert independent['blocking_findings'] == []
    sources, code = {}, {}
    for document in (report, source_review, independent, author_review):
        for key, target in (('source_sha256', sources), ('code_sha256', code)):
            for name, checksum in document.get(key, {}).items():
                assert sha(ROOT / name) == checksum, name
                assert name not in target or target[name] == checksum, name
                target[name] = checksum
    proposed = []
    for row in source_review['scenarios']:
        assert row['split'] == 'train' and row['adhesion_window_label'] is None
        assert sha(ROOT / row['image_path']) == row['image_sha256']
        sources[row['image_path']] = row['image_sha256']
        window = row.get('proposed_window')
        if window:
            assert window['label'] is None and window['fit_eligible'] is False
            proposed.append(window)
    assert len(source_review['scenarios']) == 10 and len(proposed) == 5
    assert sha(OUT / 'review_windows_OHLC.png') == author_review['chart_sha256']
    assert author_review['label_count'] == 0 and author_review['fit_eligible'] is False
    assert author_review['future_bars_displayed'] is False
    assert len(author_review['windows']) == 2
    for window in author_review['windows']:
        assert window['label'] is None and window['fit_eligible'] is False
        assert len(window['prior12_bars']) == 12 and len(window['selected_bars']) == 4
        assert all(bar['close_time_ms'] <= window['known_at_ms']
                   for bar in window['prior12_bars'] + window['selected_bars'])
    for path in (ROOT / 'tests/test_adhesion_boundary.py', Path(__file__).resolve()):
        code[path.relative_to(ROOT).as_posix()] = sha(path)
    log = (OUT / 'tests.log').read_text(encoding='utf-8')
    matched = re.search(r'Ran (\d+) tests', log)
    assert matched and log.rstrip().endswith('OK')
    test_count = int(matched.group(1))
    assert test_count >= 52

    samples = read(OUT / 'boundary_training_samples.json')
    model = read(OUT / 'model.json')
    transformations = []
    for sample in samples:
        desc = sample['description']
        assert sample['split'] == 'train'
        baseline = score_boundary_extension(desc, model)['boundary_decision']
        assert baseline == sample['label']
        for factor, mirror in ((.001, False), (.01, False), (1000, False), (1, True)):
            bars = deepcopy(desc['prior24_bars'] + desc['prefix_bars'] + [desc['next_bar']])
            for bar in bars:
                values = {key: bar[key] for key in ('open', 'high', 'low', 'close')}
                if mirror:
                    bar.update(open=2 * desc['level'] - values['open'],
                               close=2 * desc['level'] - values['close'],
                               high=2 * desc['level'] - values['low'],
                               low=2 * desc['level'] - values['high'])
                else:
                    bar.update({key: value * factor for key, value in values.items()})
            transformed = describe_boundary_extension(bars, desc['level'] * factor,
                desc['start_ms'], desc['prefix_end_ms'], cutoff=desc['known_at_ms'])
            decision = score_boundary_extension(transformed, model)['boundary_decision']
            assert decision == baseline, (sample['id'], factor, mirror, decision)
            transformations.append(dict(sample_id=sample['id'], scale=factor,
                mirror_about_level=mirror, decision=decision, unchanged=True))
    assert len(samples) == 13 and len(transformations) == 52
    counts, case_ids = Counter(), set()
    with gzip.open(OUT / 'window_boundary_diagnostics.jsonl.gz', 'rt', encoding='utf-8') as stream:
        for line in stream:
            row = json.loads(line)
            assert row['split'] == 'train'
            assert row['label'] is None and row['adhesion_confirmed'] is None and row['entry'] is None
            assert len(row['extensions']) == row['bar_count'] - 1
            assert row['known_at_ms'] == row['start_ms'] + row['bar_count'] * HOUR
            for index, extension in enumerate(row['extensions'], start=2):
                assert extension['known_at_ms'] == row['start_ms'] + index * HOUR
            decisions = [extension['boundary_decision'] for extension in row['extensions']]
            status = ('contains_stop_boundary' if 'stop' in decisions else
                      'unresolved_boundary' if 'unknown' in decisions else
                      'within_observed_continuation_support')
            assert status == row['boundary_status']
            counts[status] += 1
            case_ids.add(row['scenario_id'])
    assert dict(counts) == report['window_boundary_counts']
    assert sum(counts.values()) == report['train_windows'] == 28294
    assert len(case_ids) == report['train_cases'] == 267
    verification = dict(source_sha256=sources, code_sha256=code,
        previous_artifacts_verified=len(before['artifacts_sha256']),
        previous_code_files_verified=len(before['latest_continuation_code_sha256']),
        compressed_rows_verified=sum(counts.values()), tests_passed=test_count,
        test_log_sha256=sha(OUT / 'tests.log'),
        decision_invariance_checks=transformations,
        reviewed_images_verified=10, unverified_proposals_not_fitted=5,
        author_review_chart_sha256=author_review['chart_sha256'],
        author_review_windows_unlabelled=2,
        independent_review='independent_review.json',
        frozen_entry_model_sha256=sha(frozen),
        artifacts_sha256={p.name: sha(p) for p in OUT.iterdir()
                          if p.is_file() and p.name != 'verification.json'})
    write(OUT / 'verification.json', verification)

    progress = dict(directory=OUT.name, report=OUT.name + '/report.json',
        verification=OUT.name + '/verification.json', model=OUT.name + '/model.json',
        boundary_module='knowledge_bot/scenario_adhesion_boundary.py',
        training_groups=6, training_samples=13, continuation_labels=12,
        stop_boundary_labels=1, training_matches=13,
        learned_continue_bound=model['positive_max'], learned_stop_bound=model['negative_min'],
        between_bounds='unknown', numeric_tolerance_not_trading_margin=True,
        development_group_fold_summary=report['development_group_fold_summary'],
        independent_validation=False, sole_stop_label_source='ETH_20260725',
        train_windows=28294, train_cases=267,
        window_boundary_counts=report['window_boundary_counts'],
        window_statuses_are_not_adhesion_labels_or_trades=True,
        remaining_sources_visually_reviewed=10, new_exact_source_windows=0,
        unverified_proposals=5, unverified_proposals_fitted=False,
        pending_author_review=OUT.name + '/review_windows.json',
        pending_author_chart=OUT.name + '/review_windows_OHLC.png',
        decision_scale_and_mirror_checks=52,
        boundary_model_fitted=True, automatic_adhesion_classifier_validated=False,
        automatic_adhesion_start_detector=False, trading_runtime_changed=False,
        entry_or_direction_model_changed=False, profit_replayed=False)
    validation = dict(command='.venv/Scripts/python.exe -m unittest '
        'tests.test_adhesion_boundary tests.test_adhesion_retrieval '
        'tests.test_adhesion_full_range tests.test_scenario_adhesion_features -v',
        run=test_count, failures=0, errors=0, exit_code=0, result='OK',
        log=OUT.name + '/tests.log', log_sha256=sha(OUT / 'tests.log'), full_suite_rerun=False)
    state, tasks = read(T / 'TRAINING_STATE.json'), read(T / 'NEXT_MODEL_TASKS.json')
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        document['latest_adhesion_boundary_model'] = progress
        document['latest_focused_tests'] = validation
        document['current_revision_validation'] = validation
        document['current_revision_full_suite_rerun'] = False
        document['overall_goal_complete'] = False
        document['pending_author_boundary_review'] = dict(
            status='awaiting_author_labels', source=OUT.name + '/review_windows.json',
            chart=OUT.name + '/review_windows_OHLC.png',
            windows=[dict(panel=window['panel'], scenario_id=window['scenario_id'],
                symbol=window['symbol'], start_utc=window['start_utc'],
                end_exclusive_utc=window['end_exclusive_utc'], label=None,
                fit_eligible=False) for window in author_review['windows']],
            author_response_received=False, previous_A_B_C_labels_still_unknown=True)
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['next_focus'] = (
                'Conditional full-range extension boundary is fitted on 12 continuations and one ETH exclusion; '
                'it does not detect adhesion start or prove generalization. Next: start/full-context detection '
                'and additional explicit boundary labels, then independent assessment and premise/entry routing. '
                'Ten remaining train images reviewed; no additional exact windows. Five assistant proposals '
                'and A/B/C stay unlabelled and excluded from fitting. PN264 disagreement, accumulation and '
                'general entry-family routing remain open.')
            task['latest_adhesion_boundary_report'] = OUT.name + '/report.json'
            task['remaining_source_boundary_review'] = OUT.name + '/remaining_source_windows.json'
            task['pending_author_boundary_review'] = tasks['pending_author_boundary_review']
    state['previous_state_archive_before_adhesion_boundary'] = OUT.name + '/previous_checkpoint/TRAINING_STATE.json'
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
        tests=test_count, decision_invariance_checks=len(transformations)), indent=2))


if __name__ == '__main__':
    run()
