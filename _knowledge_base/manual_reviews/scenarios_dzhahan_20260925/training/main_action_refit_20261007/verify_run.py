"""Capture actual test exit status and verify the separate refit artifacts."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_confirmation_zone_policy import write


def main():
    out = COLLECTION / 'training/main_action_refit_20261007'
    command = [sys.executable, '-m', 'unittest',
        'tests.test_corrected_action_training', 'tests.test_unified_setup_training',
        'tests.test_unified_setup_pipeline', 'tests.test_daily_prerequisite_ledger',
        'tests.test_daily_tie_confirmation', 'tests.test_no_reaction_review',
        'tests.test_no_reaction_breakout', 'tests.test_confirmation_zone_policy']
    with (out / 'tests.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    if result.returncode:
        raise SystemExit(result.returncode)
    log = (out / 'tests.log').read_text(encoding='utf-8')
    if 'Ran 88 tests' not in log or not log.rstrip().endswith('OK'):
        raise ValueError('unexpected_test_summary')
    verified = json.loads((out / 'verification.json').read_text(encoding='utf-8'))
    for name, sha in verified['artifacts_sha256'].items():
        if digest(out / name) != sha:
            raise ValueError('refit_artifact_changed:' + name)
    for name, sha in verified['source_sha256'].items():
        if digest(COLLECTION / 'training' / name) != sha:
            raise ValueError('refit_source_changed:' + name)
    for name, sha in verified['code_sha256'].items():
        if digest(Path(name)) != sha:
            raise ValueError('refit_code_changed:' + name)
    write(out / 'tests_verification.json', dict(created_utc=datetime.now(timezone.utc).isoformat(),
        command=command, exit_code=result.returncode, run=88, result='OK',
        full_suite_rerun=False, log_sha256=digest(out / 'tests.log'),
        verification_sha256=digest(out / 'verification.json'),
        runner_sha256=digest(Path(__file__)), artifact_and_source_hashes_verified=True))
    print('88 tests passed; model, evaluation and all source/code hashes verified.', flush=True)


if __name__ == '__main__':
    main()
