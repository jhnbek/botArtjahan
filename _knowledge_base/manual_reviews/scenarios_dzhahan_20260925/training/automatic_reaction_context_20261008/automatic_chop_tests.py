"""Focused verification of the general automatic tied-D1 chop/ATR route."""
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
    paths = ['knowledge_bot/scenario_automatic_chop_atr.py', 'tests/test_automatic_chop_atr.py',
        'knowledge_bot/scenario_lp_chop_context.py', 'tests/test_lp_chop_context.py',
        'knowledge_bot/scenario_author_atr.py', 'knowledge_bot/scenario_author_daily_geometry.py',
        'knowledge_bot/scenario_breakout_state.py', 'knowledge_bot/scenario_prior_atr_chop.py',
        'knowledge_bot/scenario_hourly_atr.py', 'knowledge_bot/scenario_entry_execution.py',
        'knowledge_bot/scenario_setup_expiry.py', 'knowledge_bot/scenario_prerequisite_majority.py',
        'knowledge_bot/scenario_daily_direction_guard.py', 'knowledge_bot/prepare_market_training.py',
        'knowledge_bot/scenario_daily_prerequisite_ledger.py']
    hashes = {name: sha(ROOT/name) for name in paths}
    for name in ('author_general_chop_rule.json', 'general_scope_application.json'):
        source = OUT/name
        hashes[source.relative_to(ROOT).as_posix()] = sha(source)
    stream = io.StringIO()
    from tests import test_automatic_chop_atr as tests
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromModule(tests))
    log = OUT/'automatic_chop_tests.log'
    log.write_text(stream.getvalue(), encoding='utf-8')
    hashes.update(tests.REAL_SOURCE_SHA256)
    changes = [name for name, value in hashes.items() if sha(ROOT/name) != value]
    report = dict(schema='automatic_positive_D1_tie_chop_ATR_verification_v2',
        created_utc=datetime.now(timezone.utc).isoformat(), tests=result.testsRun,
        failures=len(result.failures), errors=len(result.errors),
        all_checks_passed=result.wasSuccessful() and not changes,
        source_sha256=hashes, source_changes_during_tests=changes,
        log_sha256=sha(log), script_sha256=sha(Path(__file__)),
        checks=['Mirrored positive original-D1 tie plus observed post-D1 chop and a current quote one author H1ATR from the level.',
                'NoLP and LP-without-return-loss contexts can execute; current price can choose originalLP side, not forced opposite.',
                'Zero evidence and either strict majority abstain; causal distinctD1 recount; H1/future votes cannot manufacture tie.',
                'Existing executable fullH1, zone, retest and other families retain action/trigger/name even belowATR.',
                'Pending explicit/automatic/reviewedzone, retest and prior195 preserved, including released-but-applies prior episode.',
                'Current quote .999/1/1.001ATR, strict band equality, no quote/no inferred H1high fill.',
                'Original30h and unchanged consume_once; alternate reviewed no-reaction cycle is preserved, not converted into a new dedupcycle.',
                'Final confirmed daily-direction guard blocks an opposite automatically selected H1 route symmetrically.',
                'Future OHLC poison parity, no mutation, market metadata cannot select family, original authorATR ledger/context validation.',
                'Real185/307 derive readiness at02/04 using hypothetical exact1ATR quotes, without family review or manualH1 clocks.'],
        production_scope='General author-confirmed positiveD1tie/chop/ATR rule; no originalLP, return-loss or response classifier required. Current observed price selects direction.',
        supersedes_initial_LP_only_application='general_scope_application.json; initial focused artifacts preserved in superseded_initial_LP_scope/',
        per_case_family_review_required=False, second_or_third_attempt_policy_implemented=False,
        model_or_label_changes=False, source_selection_and_model_accuracy_not_claimed=True,
        full_corpus_and_public_wrapper_integration='Root-owned separate verification; not claimed by focused helper tests.',
        existing_runtime_files_modified_by_this_agent=False,
        automatic_order_execution_allowed=False)
    target = OUT/'automatic_chop_tests_verification.json'
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(report=target.relative_to(ROOT).as_posix(), sha256=sha(target),
                         tests=result.testsRun, passed=report['all_checks_passed'],
                         helper_sha256=hashes['knowledge_bot/scenario_automatic_chop_atr.py'],
                         tests_sha256=hashes['tests/test_automatic_chop_atr.py'])))
    if not report['all_checks_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
