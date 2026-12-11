"""Independent integrity/causality audit; never edits the reviewed module."""
from copy import deepcopy
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

REPO = next(p for p in Path(__file__).resolve().parents if (p / "knowledge_bot").is_dir())
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

from knowledge_bot.align_scenario_market import digest
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.scenario_reviewed_reverse_lp_atr import apply_reviewed_reverse_lp_atr
from tests.test_reviewed_reverse_lp_atr import fixture, PERMISSION, RealTrain185ReverseLPTests


def run():
    stage = Path(__file__).resolve().parent
    module = REPO / "knowledge_bot/scenario_reviewed_reverse_lp_atr.py"
    tests = REPO / "tests/test_reviewed_reverse_lp_atr.py"
    expected = {
        "knowledge_bot/scenario_reviewed_reverse_lp_atr.py": "faf780f2af56ca499932a9aa5edbecb0749a48e417d70711658c0cb51d1e0689",
        "tests/test_reviewed_reverse_lp_atr.py": "f08f2f7f72b5495ad80d7371bc2437e82afe1af87cb46cbec39fea5747fab2bf"}
    assert all(digest(REPO / path) == value for path, value in expected.items())
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromName("tests.test_reviewed_reverse_lp_atr"))
    (stage / "independent_reverse_lp_tests.log").write_text(log.getvalue(), encoding="utf-8")
    assert result.wasSuccessful() and result.testsRun == 17
    checks = {}

    def call(d, h, review, base, cutoff, event):
        return apply_reviewed_reverse_lp_atr(base, d, h, 100, cutoff, PERMISSION-DAY,
            reverse_lp_atr_review=review, price_event=event,
            market_symbol="UNITUSDT", market_category="linear")

    # Different causal boundaries must be rejected even when the supplied
    # base already contains an executable signal and would otherwise win.
    cutoff = PERMISSION + 3 * HOUR
    d, h, review, base = fixture(cutoff=cutoff, observed_at=cutoff+1000)
    base.update(action="short", execution_signal=True, predicts_entry=True)
    for name, alteration in (
        ("future_existing_execution_base_rejected", {"decision_time_ms": cutoff+HOUR}),
        ("different_observation_existing_execution_rejected", {"observed_at_ms": cutoff+2000}),
        ("different_original_D1_existing_execution_rejected", {"daily_false_breakout": {"daily_close_time_ms": PERMISSION-DAY}})):
        candidate = {**base, **alteration}
        try:
            call(d, h, review, candidate, cutoff, dict(price=101, observed_at_ms=cutoff+1000))
        except ValueError as error:
            checks[name] = str(error)
        else:
            raise AssertionError(name)

    # A preknown review may be logged as pending metadata but cannot inspect
    # its future bars, choose its direction, or suppress another valid signal.
    early = PERMISSION + HOUR
    d, h, review, base = fixture(cutoff=early, observed_at=early)
    for b in h:
        if b["close_time_ms"] > early:
            b.update(open=float("nan"), high=-1, low=999, close=float("nan"))
    reference = deepcopy(base)
    pending = call(d, h, review, base, early, dict(price=102, observed_at_ms=early))
    assert pending["action"] == reference["action"] == "wait"
    assert pending["predicted_direction"] == reference["predicted_direction"] == "short"
    assert not pending["execution_signal"] and not pending["reviewed_reverse_lp_atr"]["review"]["hourly_bars_verified"]
    checks["future_review_metadata_cannot_activate_reviewed_LONG"] = True
    base.update(action="short", execution_signal=True, predicts_entry=True)
    kept = call(d, h, review, base, early, dict(price=98, observed_at_ms=early))
    assert kept["action"] == "short" and kept["execution_signal"]
    assert kept["reviewed_reverse_lp_atr"]["status"] == "existing_execution_family_preserved"
    checks["preknown_review_preserves_other_existing_family_without_future_OHLC_access"] = True

    expired_at = PERMISSION + 30*HOUR
    d, h, review, base = fixture(cutoff=expired_at, observed_at=expired_at)
    base.update(action="long", execution_signal=True, predicts_entry=True)
    expired = call(d, h, review, base, expired_at, dict(price=102, observed_at_ms=expired_at))
    assert expired["action"] == "wait" and not expired["execution_signal"]
    assert expired["setup_expiry"]["deadline_ms"] == expired_at
    checks["supplied_review_cannot_preserve_executable_signal_at_30h_expiry"] = True

    # Use real train185 and its caller-verified explicit source. Full and
    # closed-prefix calls must agree; no diagnostic307 fitting input is used.
    RealTrain185ReverseLPTests.setUpClass()
    test = RealTrain185ReverseLPTests()
    real = test.predict()
    assert real == test.predict(trim=True)
    assert real["action"] == "long" and test.predict(distance=.999)["action"] == "wait"
    first, memory = consume_once(real)
    assert first["execution_signal"]
    later = test.predict(hour=4)
    assert later["setup_cycle"] == real["setup_cycle"]
    assert not consume_once(later, memory)[0]["execution_signal"]
    checks["real_train185_causal_prefix_and_threshold"] = True
    checks["real_train185_same_original_D1_side_cycle_deduplicates_later_route"] = True
    text = module.read_text(encoding="utf-8")
    assert "scenario_id" not in text and "307" not in text and "185" not in text
    checks["runtime_has_no_case_identifiers_or_per_ID_routing"] = True
    assert all(digest(REPO / path) == value for path, value in expected.items())
    checks["reviewed_module_and_tests_unchanged_during_audit"] = True
    sources = dict(expected)
    for relative in ("review_inputs.json", "source_review_185.json", "source_review_307.json", "case307_early_short.json"):
        path = stage / relative
        sources[path.relative_to(REPO).as_posix()] = digest(path)
    source = REPO / RealTrain185ReverseLPTests.review["source_ref"]
    assert digest(source) == RealTrain185ReverseLPTests.review["source_sha256"]
    sources[Path(__file__).resolve().relative_to(REPO).as_posix()] = digest(Path(__file__))
    report = dict(schema="independent_reviewed_reverse_LP_code_audit_v1", reviewer="entry_remaining_audit",
        scope="code, tests, causal binding, source-review contract, expiry, side-specific prior ATR and cycle identity",
        blocking_findings=[], code_or_model_changes_made=False,
        unit_tests=dict(command=".\\.venv\\Scripts\\python.exe -B -m unittest tests.test_reviewed_reverse_lp_atr -v",
                        run=result.testsRun, passed=result.wasSuccessful(), log="independent_reverse_lp_tests.log"),
        additional_checks=checks, source_sha256=sources,
        reviewed_design={
            "source_integrity": "The caller must verify source_ref bytes and bind the supplied review to explicit author evidence. Runtime validates source-reference/SHA format, market, line bounds, D1 OHLC, complete closed H1 sequence and known time; it does not authenticate source bytes or discover no reaction automatically.",
            "base_integrity": "Helper is for a validated public-chain base. It checks exact cutoff, observation time and original D1 lifetime before preserving existing execution, then recounts the causal D1 ledger when considering a new route.",
            "direction": "A reviewed direction needs a nonzero matching D1 vote and a tie or matching majority; an opposite D1 false-breakout premise and failed return side are recomputed. Review adds no daily vote.",
            "prior_ATR": "The new direction is recomputed with assess_prior_atr_chop. Same-side/unspecified inherited ATR blocks and explicit full-H1/zone/retest obligations remain restrictions.",
            "lifecycle": "Observed quote and closed-H1 ATR only; canonical original D1/level/side cycle, 30h expiry and consume_once are preserved. Caller still owns persistent memory and first-signal portfolio policy.",
            "preknown_review": "Future review direction/source may appear only inside pending review metadata. Base action/direction remain unchanged and future H1 OHLC is not read.",
            "promotion_limit": "This is an explicitly reviewed route, not a general selector or a learned model improvement. Corpus/M1 replay and source caption verification are performed separately by the parent/data reviewer."},
        case307_not_fully_resolved=dict(
            preserved_earlier_SHORT_utc="2025-04-20T03:30:00+00:00", preserved_earlier_SHORT_price=297.87,
            reviewed_later_LONG_utc="2025-04-20T06:01:00+00:00",
            status="Parent's actual M1 replay found an earlier existing SHORT family. Its validity versus no-reaction context awaits the author. This audit validates the later reviewed ATR route and preserved precedence, not the correctness of the first trade or full scenario resolution.",
            existing_family_priority_changed=False),
        automatic_order_execution_allowed=False)
    out = stage / "independent_code_review.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(output=out.name, sha256=digest(out), unit_tests=result.testsRun,
        additional_checks=len(checks), blocking_findings=0)))


if __name__ == "__main__":
    run()
