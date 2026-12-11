"""Author compression examples, counterexamples, and causal invariants."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "knowledge_bot"))
from scenario_author_compression import analyze_author_compression


def bar(low, close, *, high=100.0, open_=None):
    return {"open": close if open_ is None else open_, "high": high,
            "low": low, "close": close}


def reflect(rows, pivot=100.0):
    return [{"open": 2 * pivot - row["open"],
             "high": 2 * pivot - row["low"],
             "low": 2 * pivot - row["high"],
             "close": 2 * pivot - row["close"]} for row in rows]


class AuthorCompressionTests(unittest.TestCase):
    def test_actual_260_four_closed_daily_bars_exclude_entry_day(self):
        source = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/corrected_action_candidate_20261002/regression_260_audit.json"
        audit = json.loads(source.read_text(encoding="utf-8"))
        evidence = audit["closed_market_evidence"]
        rows = evidence["latest_closed_daily_bars"]
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[-1]["close_time_ms"], evidence["D1_permission_ms"])
        before = analyze_author_compression(rows, evidence["level"])
        result = before["sides"]["long"]
        self.assertTrue(result["confirmed"])
        self.assertEqual(result["bar_indices"], [0, 1, 2, 3])
        self.assertEqual([pair["previous_extreme"] for pair in result["pairs"]],
                         [11.892, 12.195, 12.396])
        self.assertEqual(result["pairs"][-1]["current_extreme"], 12.534)
        self.assertGreater(rows[-1]["high"], evidence["level"])
        self.assertFalse(before["sides"]["short"]["confirmed"])
        poisoned_entry_day = {"open": math.nan, "high": "future", "low": -1000, "close": 9000}
        self.assertEqual(before, analyze_author_compression(
            rows + [poisoned_entry_day], evidence["level"], decision_index=3))

    def test_lower_low_preserved_by_higher_close_without_exception_limit(self):
        rows = [bar(94, 96), bar(93, 97), bar(92, 98), bar(91, 99)]
        result = analyze_author_compression(rows, 100)["sides"]["long"]
        self.assertTrue(result["confirmed"])
        self.assertEqual(result["allowed_adverse_extreme_pairs"], 3)

    def test_rising_lows_do_not_also_require_rising_closes(self):
        rows = [bar(90, 99), bar(91, 98), bar(92, 97), bar(93, 96)]
        result = analyze_author_compression(rows, 100)["sides"]["long"]
        self.assertTrue(result["confirmed"])
        self.assertTrue(all(pair["directional_close_progress"] < 0
                            for pair in result["pairs"]))

    def test_lower_low_with_equal_or_lower_close_breaks_sequence(self):
        before = [bar(90, 95), bar(91, 96), bar(92, 97)]
        for close in (97, 96):
            with self.subTest(close=close):
                result = analyze_author_compression(before + [bar(91, close)], 100)["sides"]["long"]
                self.assertEqual(result["status"], "not_confirmed")
                self.assertEqual(result["pairs"][-1]["reason"], "adverse_extreme_without_close_progress")

    def test_short_is_exact_authorized_mirror(self):
        rows = [bar(90, 95, high=99), bar(91, 96, high=99),
                bar(90, 97, high=99), bar(92, 98, high=99)]
        original = analyze_author_compression(rows, 100)
        reflected = analyze_author_compression(reflect(rows), 100)
        for side, mirror in (("long", "short"), ("short", "long")):
            a, b = original["sides"][side], reflected["sides"][mirror]
            for key in ("status", "reason", "sequence_status", "confirmed",
                        "allowed_adverse_extreme_pairs", "all_closes_on_approach_side"):
                self.assertEqual(a[key], b[key], msg=key)
            for first, second in zip(a["pairs"], b["pairs"]):
                for key in ("directional_extreme_progress", "directional_close_progress", "status", "reason"):
                    self.assertEqual(first[key], second[key], msg=key)
        self.assertTrue(reflected["sides"]["short"]["confirmed"])

    def test_equal_extreme_remains_unknown_even_if_close_progresses(self):
        rows = [bar(90, 95), bar(91, 96), bar(91, 97), bar(92, 98)]
        result = analyze_author_compression(rows, 100)["sides"]["long"]
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["supports_direction"])

    def test_window_is_configurable_observation_not_universal_minimum(self):
        rows = [bar(90, 95), bar(91, 96), bar(92, 97)]
        default = analyze_author_compression(rows, 100)
        self.assertEqual(default["sides"]["long"]["status"], "unknown")
        self.assertEqual(default["sides"]["long"]["reason"], "insufficient_observation_history")
        shorter = analyze_author_compression(rows, 100, observation_window=3)
        self.assertTrue(shorter["sides"]["long"]["confirmed"])
        self.assertFalse(shorter["window_is_universal_minimum"])

    def test_approach_context_separate_from_sequence_and_wicks_may_cross(self):
        rows = [bar(90, 95, high=101), bar(91, 96, high=102),
                bar(92, 97, high=103), bar(93, 98, high=104)]
        self.assertTrue(analyze_author_compression(rows, 100)["sides"]["long"]["confirmed"])
        result = analyze_author_compression(rows, 94)["sides"]["long"]
        self.assertEqual(result["sequence_status"], "confirmed")
        self.assertEqual(result["reason"], "closes_not_all_on_approach_side")
        self.assertFalse(result["confirmed"])

    def test_future_invalid_bars_and_metadata_do_not_change_closed_observation(self):
        rows = [bar(90, 95), bar(91, 96), bar(90, 97), bar(92, 98)]
        baseline = analyze_author_compression(rows, 100)
        labeled = [dict(row, direction="short", scenario_id=1, outcome="loss") for row in rows]
        self.assertEqual(baseline, analyze_author_compression(
            labeled + [{"open": math.nan}], 100, decision_index=3))

    def test_invalid_closed_ohlc_or_parameters_fail_closed(self):
        rows = [bar(90, 95), bar(91, 96), bar(92, 97), bar(93, 98)]
        for index in (-1, 4, True, 1.5):
            with self.subTest(index=index), self.assertRaises(ValueError):
                analyze_author_compression(rows, 100, decision_index=index)
        for window in (1, True, 2.5):
            with self.subTest(window=window), self.assertRaises(ValueError):
                analyze_author_compression(rows, 100, observation_window=window)
        for broken in ({"open": math.nan}, bar(99, 98), bar(90, 101)):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                analyze_author_compression(rows[:-1] + [broken], 100)


if __name__ == "__main__":
    unittest.main()
