"""Audit the clarified full-range descriptors and save their continuation state."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

from knowledge_bot.scenario_adhesion_full_range import describe_adhesion_full_range

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent
PREVIOUS = T / 'adhesion_candidate_20261007'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))


def run():
    before = read(OUT / 'previous_checkpoint/TRAINING_STATE.json')
    for name, checksum in before['artifacts_sha256'].items():
        path = OUT / 'previous_checkpoint/NEXT_MODEL_TASKS.json' if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == checksum, name
    for name, checksum in before['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == checksum, name
    author = read(OUT / 'author_rule.json')
    paths = [OUT / 'author_rule.json', PREVIOUS / 'reference_features.json',
             PREVIOUS / 'contrast_review.json', PREVIOUS / 'ETH_boundary_comparison.json']
    paths += [ROOT / s['path'] for s in author['primary_source_references']]
    sources = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}
    references = read(PREVIOUS / 'reference_features.json')
    windows = [(a['id'], a['description'], a['label']) for a in references]
    windows += [(a['id'], a['description'], None) for a in read(PREVIOUS / 'contrast_review.json')['panels'] if a['id'] != 'reference']
    eth = next(a for a in read(PREVIOUS / 'ETH_boundary_comparison.json') if a['id'] == 'withdrawn_three_bar_window')
    windows.append((eth['id'], eth['description'], None))
    rows = []
    for name, previous, label in windows:
        bars = previous['prior24_bars'] + previous['selected_bars']
        d = describe_adhesion_full_range(bars, previous['level'], previous['start_ms'], previous['known_at_ms'])
        assert d['adhesion_confirmed'] is None
        assert d['required_author_conditions']['level_touch_required'] is False
        prior = previous['prior24_bars']
        prior_range = prior[-1]['high'] - prior[-1]['low']
        rows.append(dict(id=name, author_label=label, description=d,
            actual_prior24_ranges=[dict(open_time_ms=b['open_time_ms'], full_range=b['high'] - b['low']) for b in prior],
            previous_bar_full_range=prior_range,
            each_range_over_previous_bar=[b['full_range'] / prior_range if prior_range else None for b in d['core']['selected_bars']]))
    zec = next(r for r in rows if r['id'] == 'ZEC_20260819')
    assert all(r['minimum_level_gap'] > 0 for r in zec['description']['core']['selected_bars'])
    assert zec['author_label'] is True
    write(OUT / 'full_range_examples.json', rows)
    command = [sys.executable, '-m', 'unittest', 'tests.test_adhesion_full_range', 'tests.test_scenario_adhesion_features', '-v']
    result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    log = result.stdout + result.stderr
    (OUT / 'tests.log').write_text(log, encoding='utf-8')
    assert result.returncode == 0 and log.rstrip().endswith('OK'), log
    test_count = int(re.search(r'Ran (\d+) tests', log).group(1))
    code_paths = [ROOT / 'knowledge_bot/scenario_adhesion_full_range.py',
                  ROOT / 'tests/test_adhesion_full_range.py', Path(__file__).resolve()]
    code = {p.relative_to(ROOT).as_posix(): sha(p) for p in code_paths}
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(), source_sha256=sources, code_sha256=code,
        audited_windows=len(rows), explicit_positive_windows=5, unknown_windows=4,
        ZEC_without_contacts_preserved=True, close_and_body_only_features_excluded_from_core=True,
        every_full_bar_range_retained=True, numeric_thresholds=None, tests_passed=test_count,
        old_ranking_superseded_as_current_definition=True, previous_28294_ranking_recomputed=False,
        labels_A_B_C_inferred=False, automatic_adhesion_classifier_validated=False,
        trading_execution_changed=False, weights_changed=False, overall_goal_complete=False)
    write(OUT / 'report.json', report)
    write(OUT / 'verification.json', dict(source_sha256=sources, code_sha256=code,
        previous_artifacts_verified=len(before['artifacts_sha256']),
        previous_continuation_code_verified=len(before['latest_continuation_code_sha256']),
        tests_passed=test_count, tests_sha256=sha(OUT / 'tests.log'),
        artifacts_sha256={p.name: sha(p) for p in OUT.iterdir() if p.is_file() and p.name != 'verification.json'}))
    for name, checksum in sources.items():
        assert sha(ROOT / name) == checksum, name
    state, tasks = read(T / 'TRAINING_STATE.json'), read(T / 'NEXT_MODEL_TASKS.json')
    stage = OUT.name
    progress = dict(author_rule=stage + '/author_rule.json', sources_recovered=True,
        report=stage + '/report.json', examples=stage + '/full_range_examples.json',
        code_module='knowledge_bot/scenario_adhesion_full_range.py',
        primary_size='high_minus_low_body_plus_wicks', primary_proximity='whole_bar_interval',
        level_touch_required=False, previous_body_close_similarity_is_historical=True,
        fixed_numeric_thresholds_defined=False, tests_passed=test_count,
        automatic_classifier_validated=False, trading_runtime_changed=False)
    validation = dict(command=' '.join(command[1:]), run=test_count, result='OK', exit_code=0,
        failures=0, errors=0, log=stage + '/tests.log', log_sha256=sha(OUT / 'tests.log'), full_suite_rerun=False)
    for value in (state, tasks):
        value['updated_utc'] = report['created_utc']
        value['latest_adhesion_full_range_clarification'] = progress
        value['latest_focused_tests'] = validation
        value['current_revision_validation'] = validation
        value['current_revision_full_suite_rerun'] = False
        value['overall_goal_complete'] = False
        value['pending_author_examples'].update(status='general_full_range_rule_clarified_individual_A_B_C_labels_not_provided',
            general_author_rule=stage + '/author_rule.json', labels_received=False)
        value['latest_adhesion_structure_research'].update(
            similarity_definition_superseded_by=stage + '/author_rule.json',
            historical_ranking_retained=True, new_core_geometry=progress['code_module'])
    for task in tasks['tasks']:
        if task['id'] == 'resolve_model_errors':
            task['next_focus'] = ('Use author full H-L size plus whole-bar proximity and preceding structural context; '
                'do not require touches, replace body/close-only similarity; validate detector without invented numeric thresholds. '
                'Preserve ETH two-bar reference and unknown A/B/C labels; PN264 disagreement and remaining routing stay open.')
            task['latest_adhesion_full_range_report'] = stage + '/report.json'
            task['pending_author_question'] = value['pending_author_examples']
    state['latest_continuation_code_sha256'].update(code)
    state['previous_state_archive_before_full_range_adhesion'] = stage + '/previous_checkpoint/TRAINING_STATE.json'
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == checksum for name, checksum in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == checksum for name, checksum in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(windows=len(rows), tests=test_count, artifacts_verified=len(state['artifacts_sha256']),
        source_files_verified=len(sources), ZEC_contact_not_required=True), indent=2))


if __name__ == '__main__':
    run()
