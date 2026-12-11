"""Focused current-rule verification, independently of the pending model refit."""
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
sys.stdout.reconfigure(encoding='utf-8')
MODULES = ('tests.test_scenario_close_at_extreme', 'tests.test_daily_false_breakout_pipeline',
    'tests.test_intraday_accumulation_reviews', 'tests.test_no_reaction_review',
    'tests.test_no_reaction_without_pn', 'tests.test_author_direction_tie',
    'tests.test_paranormal_range_daily_context')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sources = [ROOT/'knowledge_bot'/name for name in ('daily_false_breakout_pipeline.py',
        'scenario_close_at_extreme.py', 'scenario_no_reaction_review.py',
        'scenario_author_direction_review.py', 'scenario_author_atr.py',
        'detector_prototype.py', 'paranormal_scale.py', 'scenario_daily_prerequisite_ledger.py')]
    sources += [ROOT/Path(name.replace('.', '/')+'.py') for name in MODULES]
    sources += [ROOT/'tests/corpus_fixture.py', Path(__file__), OUT/'author_instruction.json']
    primary = ROOT/'knowledge/catalog/lectures/1627fea7259a92d6d338819aa97614453c9225eaab35c1762e19db2d34472b69/transcript_segment-0001.md'
    assert sha(primary) == '6ba3582aa216a73bcc3640cb52ba0121179d13041df38867b070e5c017d3db52'
    assert sha(OUT/'author_instruction.json') == 'a9d3212f0ca176e4a8e9ec18d65ec9c2f2e3bbc3cbdde3f675d947db150ebb48'
    sources.append(primary)
    before = {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES)
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    changes = [p for p, value in before.items() if sha(ROOT/p) != value]
    log = OUT/'daily_pn_tests.log'
    with log.open('x', encoding='utf-8') as f:
        f.write(stream.getvalue())
    report = dict(schema='PN_range_1_8_daily_context_focused_verification_v1',
        created_utc=datetime.now(timezone.utc).isoformat(), command=[sys.executable, str(Path(__file__))],
        modules=list(MODULES), tests_run=result.testsRun,
        failures=len(result.failures), errors=len(result.errors),
        failure_names=[str(t) for t, _ in result.failures], error_names=[str(t) for t, _ in result.errors],
        exit_code=0 if result.wasSuccessful() and not changes else 1,
        all_checks_passed=result.wasSuccessful() and not changes,
        source_sha256=before, source_changes_during_tests=changes, log_sha256=sha(log),
        checks=['Full High-Low range inclusive1.8; body descriptor stays separate; mirrored boundary.',
            'Daily and hourly PN use prior closed authorATR even optional legacy geometry.',
            'Subject/future OHLC cannot enter prior authorATR or known PN classification.',
            '10%-body wick remains necessary; accumulation true/false/unknown stay distinct.',
            'Real145 without accumulation,273 with accumulation,38 with accumulation but wick failure.',
            '264 explicit PN withdrawal keeps both dependent PN votes removed, independently of numeric disagreement.',
            '307 explicit D1LONG still blocks an opposite H1 trigger without creatingLONG.'],
        model_or_labels_refitted_by_this_script=False,
        corpus_accuracy_or_profitability_claimed=False,
        historical_feature_vectors_validated_against_explicit_archive=True,
        complete_W_migration_validation='Separate root-owned full corpus and refit verification required.')
    with (OUT/'daily_pn_tests_verification.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False); f.write('\n')
    print(stream.getvalue())
    print(json.dumps({k:report[k] for k in ('tests_run', 'failures', 'errors', 'source_changes_during_tests', 'all_checks_passed')}))
    raise SystemExit(report['exit_code'])


if __name__ == '__main__':
    main()
