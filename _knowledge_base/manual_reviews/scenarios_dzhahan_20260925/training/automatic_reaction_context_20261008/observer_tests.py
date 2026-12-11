"""Reproducible focused verification of the observational LP/chop module."""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    paths = ['knowledge_bot/scenario_lp_chop_context.py', 'tests/test_lp_chop_context.py',
        'knowledge_bot/scenario_author_atr.py', 'knowledge_bot/scenario_author_daily_geometry.py',
        'knowledge_bot/scenario_breakout_state.py', 'knowledge_bot/scenario_prior_atr_chop.py',
        'knowledge_bot/scenario_reviewed_chop_atr.py', 'knowledge_bot/scenario_hourly_atr.py',
        'knowledge_bot/scenario_entry_execution.py', 'knowledge_bot/scenario_setup_expiry.py',
        'knowledge_bot/prepare_market_training.py']
    hashes = {name: sha(ROOT/name) for name in paths}
    stream = io.StringIO()
    from tests import test_lp_chop_context as tests
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromModule(tests))
    log = OUT/'observer_tests.log'
    log.write_text(stream.getvalue(), encoding='utf-8')
    hashes.update(tests.REAL_SOURCE_SHA256)
    changes = [name for name, value in hashes.items() if sha(ROOT/name) != value]
    report = dict(schema='closed_market_LP_chop_observer_verification_v1',
        created_utc=datetime.now(timezone.utc).isoformat(), tests=result.testsRun,
        failures=len(result.failures), errors=len(result.errors),
        all_checks_passed=result.wasSuccessful() and not changes,
        source_sha256=hashes, source_changes_during_tests=changes,
        log_sha256=sha(log), script_sha256=sha(Path(__file__)),
        checks=['Unique LP SIDE, not unique event; no/ambiguous LP remains unclassified.',
                'Mirrored first-contact versus first later range-contact; latch survives full-H1 chop ending.',
                'Real18502:00/30704:00 parity with prior repeated closed-prefix replay, before/at/after first chop.',
                'Equality is existing LP-side loss but not strict close beyond line or band.',
                'Observed quote .999/1/1.001 ATR, strict band boundary, missing quote without inferred fill.',
                'Author ATR on last closed H1; D1 geometry frozen at original D1 using prior-closed D1 ATR.',
                'Original30h: numerical measurements retained after expiry; late first chop never latches within lifetime.',
                'Future OHLC and scenario/teacher/review metadata ignored; closed gaps/OHLC/cutoff rejected.',
                'Input/context immutable; no action, votes, family selection or entry authorization.'],
        runtime_integration=False, existing_runtime_or_documents_modified=False,
        family_selection_authorization='Separate latest author rule and separate integration task; this module remains observational.',
        all_corpus_replay='Root-owned separate evaluation, not claimed by these focused tests.')
    target = OUT/'observer_tests_verification.json'
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(report=target.relative_to(ROOT).as_posix(), sha256=sha(target),
                         tests=result.testsRun, passed=report['all_checks_passed'])))
    if not report['all_checks_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
