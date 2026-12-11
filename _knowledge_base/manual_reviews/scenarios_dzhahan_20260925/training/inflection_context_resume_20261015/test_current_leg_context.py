"""Bounded tests of the additional context witness; no discovery or promotion."""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from datetime import datetime, timezone


OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot/author_bar_progression.py").is_file())
T = OUT.parent
sys.path.insert(0, str(ROOT))
SOURCE = OUT / "candidate/engine/current_leg_context.py"
DISCOVERY = OUT / "candidate/engine/level_discovery.py"
SPEC = importlib.util.spec_from_file_location("_tested_current_leg_context", SOURCE)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
current_leg_context = MODULE.current_leg_context
from knowledge_bot.author_bar_progression import updates_lows


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


RAW_PATH = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
PRE_PATH = T / "local_chop_neighbor_20261015/preselection.json"
RAW = read(RAW_PATH)["bars"]
OFFSET = 152
DAILY = RAW[OFFSET:]
BARS = [SimpleNamespace(**row) for row in DAILY]
PARENT_LEVEL = next(x for x in read(PRE_PATH) if x["price"] == 123742.2)
PARENT = copy.deepcopy(PARENT_LEVEL["inflection_check"])
PARENT_KEY = (PARENT_LEVEL["bsu_index"], "H")
ORIGIN = next(i for i, r in enumerate(DAILY) if r["open_time"].startswith("2025-08-29"))


def anchors():
    return {PARENT_KEY: copy.deepcopy(PARENT)}


def prefix():
    return copy.deepcopy(BARS[:ORIGIN + 2])


def utc_close(index):
    return datetime.fromtimestamp((DAILY[index]["open_time_ms"] + 86400000) / 1000,
                                  timezone.utc).isoformat()


class CurrentLegContextTests(unittest.TestCase):
    def test_actual_aug29_has_source_bound_parent_and_known_close(self):
        witness = current_leg_context(prefix(), ORIGIN, "L", anchors())
        self.assertIsNotNone(witness)
        self.assertEqual(PARENT_KEY, (143, "H"))
        self.assertEqual(PARENT["confirmation_index"], 148)
        self.assertEqual(PARENT["price"], DAILY[143]["high"])
        self.assertEqual(ORIGIN, 159)
        self.assertEqual(witness["parent_index"], 143)
        self.assertEqual(witness["parent_kind"], "H")
        self.assertEqual(witness["parent_price"], 123742.2)
        self.assertEqual(witness["parent_confirmation_index"], 148)
        self.assertEqual(witness["known_index"], 160)
        self.assertLess(witness["parent_confirmation_index"], ORIGIN)
        self.assertEqual(utc_close(witness["parent_confirmation_index"]), "2025-08-19T00:00:00+00:00")
        self.assertEqual(utc_close(witness["known_index"]), "2025-08-31T00:00:00+00:00")
        self.assertEqual(witness["origin_close"], 108355.3)
        self.assertEqual(witness["next_close"], 108780.7)
        self.assertFalse(witness["next_close_extends_leg"])
        self.assertFalse(witness["high_side_reflection_is_engineering"])

    def test_no_next_closed_bar_no_witness(self):
        self.assertIsNone(current_leg_context(BARS[:ORIGIN + 1], ORIGIN, "L", anchors()))

    def test_future_bars_do_not_change_known_witness(self):
        self.assertEqual(current_leg_context(prefix(), ORIGIN, "L", anchors()),
                         current_leg_context(BARS, ORIGIN, "L", anchors()))

    def test_future_confirmation_ignored_without_older_parent(self):
        for confirmation in (ORIGIN, ORIGIN + 1, len(BARS) + 10):
            with self.subTest(confirmation=confirmation):
                a = anchors()
                a[PARENT_KEY]["confirmation_index"] = confirmation
                self.assertIsNone(current_leg_context(prefix(), ORIGIN, "L", a))

    def test_newer_future_parent_ignored_and_ready_parent_kept(self):
        a = anchors()
        a[(ORIGIN - 2, "L")] = {
            "confirmation_index": ORIGIN + 1, "status": "confirmed", "price": 107000.0}
        a[(ORIGIN + 1, "H")] = {
            "confirmation_index": ORIGIN + 2, "status": "confirmed", "price": 110000.0}
        self.assertEqual(current_leg_context(prefix(), ORIGIN, "L", a),
                         current_leg_context(prefix(), ORIGIN, "L", anchors()))

    def test_unconfirmed_or_superseded_parent_is_not_a_ready_parent(self):
        for status in ("pending", "superseded", "", None):
            with self.subTest(status=status):
                a = anchors()
                a[PARENT_KEY]["status"] = status
                self.assertIsNone(current_leg_context(prefix(), ORIGIN, "L", a))
                a[PARENT_KEY] = copy.deepcopy(PARENT)
                a[(ORIGIN - 2, "L")] = {
                    "confirmation_index": ORIGIN - 1, "status": status, "price": 107000.0}
                self.assertEqual(current_leg_context(prefix(), ORIGIN, "L", a),
                                 current_leg_context(prefix(), ORIGIN, "L", anchors()))

    def test_parent_confirmation_before_own_origin_is_ignored(self):
        a = anchors()
        a[PARENT_KEY]["confirmation_index"] = PARENT_KEY[0] - 1
        self.assertIsNone(current_leg_context(prefix(), ORIGIN, "L", a))

    def test_latest_ready_same_side_blocks_older_opposite_fallback(self):
        a = anchors()
        a[(ORIGIN - 2, "L")] = {
            "confirmation_index": ORIGIN - 1, "status": "confirmed", "price": 107000.0}
        self.assertIsNone(current_leg_context(prefix(), ORIGIN, "L", a))
        self.assertEqual(len(a), 2)

    def test_ambiguous_two_sided_latest_parent_blocks(self):
        a = anchors()
        for kind in ("H", "L"):
            a[(ORIGIN - 2, kind)] = {
                "confirmation_index": ORIGIN - 1, "status": "confirmed", "price": 110000.0}
        self.assertIsNone(current_leg_context(prefix(), ORIGIN, "L", a))

    def test_equal_next_close_is_not_update_and_preserves_route(self):
        bars = prefix()
        bars[-1].close = bars[ORIGIN].close
        self.assertFalse(updates_lows(bars[ORIGIN].close, bars[-1].close))
        witness = current_leg_context(bars, ORIGIN, "L", anchors())
        self.assertIsNotNone(witness)
        self.assertEqual(witness["next_close"], witness["origin_close"])

    def test_real_lower_wick_higher_close_preserves_original_origin(self):
        bars = prefix()
        self.assertLess(bars[-1].low, bars[ORIGIN].low)
        self.assertGreater(bars[-1].close, bars[ORIGIN].close)
        self.assertFalse(updates_lows(bars[ORIGIN].close, bars[-1].close))
        witness = current_leg_context(bars, ORIGIN, "L", anchors())
        self.assertIsNotNone(witness)
        self.assertEqual(bars[ORIGIN].low, 107432.6)
        self.assertEqual(bars[-1].low, 107300.0)
        self.assertNotIn("price", witness)  # No proposed replacement-wick price.

    def test_next_lower_close_denies_only_additional_context(self):
        bars = prefix()
        bars[-1].close = bars[ORIGIN].close - 1.0
        self.assertGreater(bars[-1].close, bars[ORIGIN].low)
        self.assertTrue(updates_lows(bars[ORIGIN].close, bars[-1].close))
        self.assertIsNone(current_leg_context(bars, ORIGIN, "L", anchors()))
        # Integration-level guard, read-only: old eligible context bypasses this helper.
        tree = ast.parse(DISCOVERY.read_text(encoding="utf-8"))
        fn = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "inflection_anchors")
        calls = [x for x in ast.walk(fn) if isinstance(x, ast.Call)
                 and isinstance(x.func, ast.Name) and x.func.id == "current_leg_context"]
        self.assertEqual(len(calls), 1)
        guarded = [x for x in ast.walk(fn) if isinstance(x, ast.If)
                   and ast.unparse(x.test) == "not context['eligible']"
                   and any(y is calls[0] for y in ast.walk(x))]
        self.assertEqual(len(guarded), 1)

    def test_origin_must_be_strict_close_extreme_of_named_leg(self):
        bars = prefix()
        bars[ORIGIN - 1].close = bars[ORIGIN].close
        self.assertIsNone(current_leg_context(bars, ORIGIN, "L", anchors()))

    def test_parent_close_cross_invalidates_current_leg_context(self):
        bars = prefix()
        bars[PARENT_KEY[0] + 1].close = PARENT["price"] + 1.0
        self.assertIsNone(current_leg_context(bars, ORIGIN, "L", anchors()))

    def test_exact_parent_price_hold_is_not_a_cross(self):
        bars = prefix()
        bars[PARENT_KEY[0] + 1].close = PARENT["price"]
        self.assertIsNotNone(current_leg_context(bars, ORIGIN, "L", anchors()))

    def test_no_mutation_of_bars_anchors_or_parent_metadata(self):
        bars, a = prefix(), anchors()
        before = copy.deepcopy((bars, a))
        witness = current_leg_context(bars, ORIGIN, "L", a)
        self.assertEqual((bars, a), before)
        witness["parent_price"] = 1.0
        self.assertEqual((bars, a), before)

    def test_high_reflection_is_explicitly_engineering_only(self):
        bars = prefix()
        a = anchors()
        reflection_price = 300000.0
        reflected = [SimpleNamespace(**{
            **vars(b), "open": reflection_price - b.open,
            "high": reflection_price - b.low,
            "low": reflection_price - b.high,
            "close": reflection_price - b.close,
        }) for b in bars]
        evidence = copy.deepcopy(PARENT)
        evidence["price"] = reflection_price - PARENT["price"]
        witness = current_leg_context(reflected, ORIGIN, "H", {(PARENT_KEY[0], "L"): evidence})
        self.assertIsNotNone(witness)
        self.assertTrue(witness["high_side_reflection_is_engineering"])
        self.assertEqual(witness["parent_kind"], "L")
        self.assertEqual(witness["known_index"], ORIGIN + 1)
        reflected[-1].close = reflected[ORIGIN].close + 1.0
        self.assertIsNone(current_leg_context(reflected, ORIGIN, "H", {(PARENT_KEY[0], "L"): evidence}))

    def test_invalid_scope_returns_no_context(self):
        for index, kind in ((0, "L"), (-1, "L"), (len(BARS), "L"), (ORIGIN, "invalid")):
            with self.subTest(index=index, kind=kind):
                self.assertIsNone(current_leg_context(BARS, index, kind, anchors()))
        self.assertIsNone(current_leg_context(prefix(), ORIGIN, "L", {}))


class RecordedResult(unittest.TextTestResult):
    def startTest(self, test):
        super().startTest(test)
        self.executed.append(test.id())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.executed = []


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CurrentLegContextTests)
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordedResult).run(suite)
    paths = [SOURCE, DISCOVERY, Path(__file__), RAW_PATH, PRE_PATH,
             ROOT / "knowledge_bot/author_bar_progression.py"]
    bindings = [{"path": p.relative_to(ROOT).as_posix(),
                 "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths]
    report = {
        "schema": "bounded_current_leg_context_tests_v1",
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "tests_run": result.testsRun, "passed": result.wasSuccessful(),
        "test_ids": result.executed,
        "failures": [{"test": t.id(), "traceback": msg} for t, msg in result.failures],
        "errors": [{"test": t.id(), "traceback": msg} for t, msg in result.errors],
        "actual_Aug29_witness": current_leg_context(prefix(), ORIGIN, "L", anchors()),
        "parent_source": {"price": 123742.2, "origin_local_index": 143,
                          "origin_global_index": 295, "confirmation_local_index": 148,
                          "confirmation_available_UTC": utc_close(148)},
        "witness_available_UTC": utc_close(160),
        "scope": "Only the additional context helper, raw-OHLC/source provenance and a static fallback guard. No full discovery or lineage execution.",
        "caller_contract": "Bars supplied to the helper must already be closed. The helper has no cutoff parameter; index+1 existence alone is not a timestamp closure check.",
        "parent_provenance_contract": "The helper trusts the caller's anchor keys, prices and status. Real parent bound to frozen own wick and confirmation; independent final LP/lineage admissibility is not validated by this helper.",
        "high_side_reflection": "Engineering symmetry test only, not a newly confirmed global author definition of updating highs.",
        "no_new_route_veto_on_old_context": "Verified syntactically: helper is called only under not context['eligible']; no full integration outcome claimed.",
        "implementation_changed": False, "runtime_changed": False,
        "full_discovery_run": False, "production_promoted": False,
        "source_bindings": bindings,
    }
    (OUT / "context_tests.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
