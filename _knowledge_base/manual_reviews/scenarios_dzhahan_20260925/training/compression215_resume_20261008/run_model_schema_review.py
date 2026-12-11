"""Reproduce bounded schema integration checks without changing model artifacts."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys


STAGE = Path(__file__).resolve().parent
ROOT = next(path for path in STAGE.parents if (path / 'knowledge_bot').is_dir())
TEST = ROOT / 'tests/test_author_model_schema.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    # Include the whole shared runtime, because the public execution test
    # reaches dependencies outside the three changed schema wrappers.
    paths = list((ROOT / 'knowledge_bot').glob('*.py'))
    paths += [TEST, Path(__file__)]
    paths += list((STAGE / 'source_checkpoint').glob('*.py'))
    paths += [ROOT / 'tests' / name for name in (
        'test_unified_setup_pipeline.py', 'test_scenario_breakout_state.py',
        'test_scenario_full_bar_confirmation.py', 'test_whole_approach_pipeline.py')]
    return {str(path.relative_to(ROOT)).replace('\\', '/'): sha(path) for path in sorted(set(paths))}


def run():
    before = sources()
    command = [sys.executable, '-X', 'utf8', '-B', '-m', 'unittest',
               'tests.test_author_model_schema', '-v']
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    log = completed.stdout + completed.stderr
    log_path = STAGE / 'model_schema_integration_tests.log'
    log_path.write_text(log, encoding='utf-8')
    after = sources()
    changes = sorted(name for name in set(before) | set(after) if before.get(name) != after.get(name))
    report = dict(
        created_utc=datetime.now(timezone.utc).isoformat(),
        scope='bounded versioned model schema integration; no runtime edits by reviewer',
        status='passed' if completed.returncode == 0 and not changes else 'failed_or_sources_changed',
        command=command, exit_code=completed.returncode,
        tests='tests.test_author_model_schema.AuthorModelSchemaTests',
        expected_test_methods=8,
        checks=[
            'legacy and author models accept only their own exact feature-name set',
            'legacy build, predict, public observed execution, fit and train equal saved checkpoint',
            'both LONG and SHORT historical confirmation snapshots preserve requested schema and original known time',
            'future OHLC poisoning cannot change current or historical confirmation features',
            'public predict_observed_entry forwards model schema and uses matching features in real execution',
            'fit rejects cross-schema and held-out test rows',
            'three-class training and validation selection never read test or unlabelled feature payloads',
            'train instrument groups cannot cross split boundaries',
        ],
        findings=[],
        limitations=[
            'Checks validate integration and causality on controlled OHLC; they do not estimate profitability.',
            'Historical checkpoints import unchanged shared dependencies; exact comparison concerns the migrated schema wrappers.',
            'A poisoned held-out split proves no fitting/selection dependence; it is not an independent out-of-sample quality result.',
            'Author ATR numerical formula and feature semantics have separate focused tests and review.',
        ],
        source_sha256=after, sources_changed_during_test=changes,
        log_path=str(log_path.relative_to(ROOT)).replace('\\', '/'), log_sha256=sha(log_path),
    )
    target = STAGE / 'model_schema_integration_review.json'
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(status=report['status'], exit_code=completed.returncode,
                          source_count=len(after), source_changes=changes,
                          report_path=str(target), report_sha256=sha(target)), ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(run())
