from copy import deepcopy
import json
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_daily_direction_guard import apply_daily_direction_guard
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_hourly_direction_guard import (
    AUTHOR_SCALE, PREREQUISITE_IDS, REVIEW_SCHEMA, apply_hourly_direction_guard,
)
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_setup_expiry import apply_setup_expiry


PERMISSION = 20 * DAY
SIGNAL = PERMISSION - DAY
KNOWN = PERMISSION + 4 * HOUR


def bar(start, interval, o, high, low, close):
    return dict(open_time_ms=start, close_time_ms=start + interval,
                open=o, high=high, low=low, close=close)


def fixture(direction="long", *, cutoff=KNOWN, counts=(2, 2), event=None,
            action=None):
    daily = [bar(i * DAY, DAY, 99., 99.5, 98.5, 99.) for i in range(20)]
    hourly = [bar(PERMISSION + i * HOUR, HOUR, 99., 99.5, 98.5, 99.)
              for i in range(-40, 32)]
    # First opposite LP known at+2h, one separated incoming H1, then tip
    # equality on the later bar known at+4h. The LP's own high is not retouch.
    hourly[41] = bar(PERMISSION + HOUR, HOUR, 99., 101., 98.7, 99.2)
    hourly[42] = bar(PERMISSION + 2 * HOUR, HOUR, 99.2, 99.7, 98.8, 99.1)
    hourly[43] = bar(PERMISSION + 3 * HOUR, HOUR, 99.1, 101., 99., 100.5)
    if direction == "short":
        daily, hourly = [[{**b, "open": 200 - b["open"], "high": 200 - b["low"],
                           "low": 200 - b["high"], "close": 200 - b["close"]}
                          for b in rows] for rows in (daily, hourly)]
    review = dict(schema=REVIEW_SCHEMA, scope="source_reviewed_original_D1_H1_episode",
        explicit_author_supervision=True, direction=direction, source_ref="test/author.json",
        source_sha256="a" * 64, source_quote="Reviewed qualitative hourly context",
        market_symbol="TESTUSDT", market_category="linear", level=100.,
        level_bounds=[100., 100.], signal_daily_bar=deepcopy(daily[-1]),
        daily_known_at_ms=PERMISSION,
        confirmed_prerequisites=[dict(prerequisite_id=code, name=code)
                                 for code in sorted(PREREQUISITE_IDS)])
    facts = [dict(prerequisite_id=f"D1.{side}.{i}", direction=side, confirmed=True,
                  known_at_ms=PERMISSION, timeframe="D1")
             for side, n in zip(("long", "short"), counts) for i in range(n)]
    side = action or ("short" if direction == "long" else "long")
    predicts = side != "wait"
    at = cutoff if event is None else event["observed_at_ms"]
    base = dict(schema=SCHEMA, action=side, predicts_entry=predicts, execution_signal=predicts,
        setup_ready=predicts, predicted_direction="short" if direction == "long" else "long",
        chosen_direction=side if predicts else None, reason="old_decision",
        selected_setup="automatic_tied_D1_chop_ATR",
        execution_condition=dict(execution_signal=predicts, trigger="observed_one_H1_ATR_after_chop",
                                 trigger_met=predicts),
        setup_cycle=f"{SIGNAL}:{float(100).hex()}:{'short' if direction == 'long' else 'long'}",
        decision_time_ms=cutoff, observed_at_ms=at, research_only=True,
        automatic_order_execution_allowed=False, model_readiness={"probabilities": [0.2, 0.8]},
        daily_prerequisite_ledger=dict(facts=facts, cutoff_ms=cutoff,
            context_known_at_ms=PERMISSION, signal_daily_open_time_ms=SIGNAL,
            context_bar_open_times=[b["open_time_ms"] for b in daily[-4:]],
            daily_scale_method=AUTHOR_SCALE),
        prerequisite_majority=count_prerequisites(facts, PERMISSION))
    return daily, hourly, apply_setup_expiry(base, setup_known_at_ms=PERMISSION,
                                            observed_at_ms=at), review


def apply(data, *, cutoff=KNOWN, event=None, **kwargs):
    d, h, base, review = data
    return apply_hourly_direction_guard(base, d, h, 100., cutoff, SIGNAL,
        hourly_direction_review=review, level_bounds=[100., 100.], price_event=event,
        market_symbol="TESTUSDT", market_category="linear", **kwargs)


class HourlyDirectionGuardTests(unittest.TestCase):
    def test_opposite_all_families_are_filtered_symmetrically_without_mutation(self):
        families = ("automatic_tied_D1_chop_ATR", "daily_false_breakout", "full_bar_confirmation",
                    "retained_D1_chop_breakout", "closed_H1_body_breakout", "other_new_H1_family")
        for direction in ("long", "short"):
            for family in families:
                with self.subTest(direction=direction, family=family):
                    data = fixture(direction)
                    data[2]["selected_setup"] = family
                    saved = deepcopy(data)
                    result = apply(data)
                    self.assertEqual(result["action"], "wait")
                    self.assertFalse(result["execution_signal"])
                    self.assertFalse(result["predicts_entry"])
                    self.assertIsNone(result["execution_condition"]["trigger"])
                    self.assertFalse(result["execution_condition"]["trigger_met"])
                    self.assertEqual(result["chosen_direction"], direction)
                    for key in ("predicted_direction", "model_readiness", "daily_prerequisite_ledger",
                                "prerequisite_majority", "setup_cycle", "setup_expiry"):
                        self.assertEqual(result[key], data[2][key])
                    self.assertEqual(data, saved)
                    guard = result["hourly_direction_guard"]
                    self.assertEqual(guard["confirmed_hourly_direction"], direction)
                    self.assertEqual(guard["hourly_assessment"]["counts"][direction], 3)
                    self.assertFalse(guard["registry_completeness_established"])

    def test_first_fresh_LP_does_not_self_retouch_and_only_later_close_activates(self):
        for offset in (0, 1, 2, 3, 4):
            cutoff = PERMISSION + offset * HOUR
            data = fixture(cutoff=cutoff)
            result = apply(data, cutoff=cutoff)
            observation = result["hourly_direction_guard"]["observation"]
            self.assertEqual(result["action"], "wait" if offset >= 4 else "short")
            if offset >= 2:
                self.assertEqual(observation["first_opposite_H1_LP"]["known_at_ms"], PERMISSION + 2 * HOUR)
                self.assertEqual(observation["LP_extreme"], 101.)
            self.assertEqual(observation["known_at_ms"], KNOWN if offset == 4 else None)

    def test_tip_equality_and_just_missed_tip_mirror(self):
        for direction in ("long", "short"):
            data = fixture(direction)
            self.assertEqual(apply(data)["action"], "wait")
            key = "high" if direction == "long" else "low"
            data[1][43][key] += -0.000001 if direction == "long" else 0.000001
            result = apply(data)
            self.assertEqual(result["action"], data[2]["action"])
            self.assertIsNone(result["hourly_direction_guard"]["observation"]["known_at_ms"])

    def test_earlier_first_event_persists_after_later_LPs_and_opposing_quote(self):
        event = dict(price=90., observed_at_ms=PERMISSION + 7 * HOUR + 480000)
        cutoff = PERMISSION + 7 * HOUR
        data = fixture(cutoff=cutoff, event=event)
        data[1][45] = bar(PERMISSION + 5 * HOUR, HOUR, 99., 103., 98., 99.)
        result = apply(data, cutoff=cutoff, event=event)
        obs = result["hourly_direction_guard"]["observation"]
        self.assertEqual(obs["first_opposite_H1_LP"]["known_at_ms"], PERMISSION + 2 * HOUR)
        self.assertEqual(obs["known_at_ms"], KNOWN)
        self.assertEqual(obs["LP_extreme"], 101.)
        self.assertEqual(result["action"], "wait")

    def test_two_bar_LP_uses_both_extremes_and_return_close_then_later_retouch(self):
        cutoff = PERMISSION + 5 * HOUR
        data = fixture(cutoff=cutoff)
        data[1][41] = bar(PERMISSION + HOUR, HOUR, 99., 101.5, 98.8, 101.)
        data[1][42] = bar(PERMISSION + 2 * HOUR, HOUR, 101., 101.2, 98.8, 99.)
        data[1][43] = bar(PERMISSION + 3 * HOUR, HOUR, 99., 99.5, 98.7, 99.1)
        data[1][44] = bar(PERMISSION + 4 * HOUR, HOUR, 99.1, 101.5, 99., 100.6)
        result = apply(data, cutoff=cutoff)
        obs = result["hourly_direction_guard"]["observation"]
        self.assertEqual(obs["first_opposite_H1_LP"]["kind"], "false_breakout_two_bar")
        self.assertEqual(obs["first_opposite_H1_LP"]["known_at_ms"], PERMISSION + 3 * HOUR)
        self.assertEqual(obs["LP_extreme"], 101.5)
        self.assertEqual(obs["known_at_ms"], cutoff)

    def test_sub_003_percent_luft_does_not_create_opposite_LP_context(self):
        data = fixture()
        data[1][41]["high"] = 100.02
        data[1][43].update(high=100.02, close=99.9)
        result = apply(data)
        self.assertIsNone(result["hourly_direction_guard"]["observation"]["first_opposite_H1_LP"])
        self.assertEqual(result["action"], "short")

    def test_matching_entry_keeps_trigger_and_wait_does_not_become_entry(self):
        for action in ("long", "wait"):
            data = fixture(action=action)
            result = apply(data)
            self.assertEqual(result["action"], action)
            self.assertEqual(result["execution_condition"], data[2]["execution_condition"])
            self.assertEqual(result["execution_signal"], data[2]["execution_signal"])
            self.assertEqual(result["chosen_direction"], "long")
        data = fixture(action="wait")
        data[2]["reason"] = "wait_observed_zone_after_reviewed_full_H1"
        data[2]["reviewed_confirmation_zone"] = {"applies": True}
        result = apply(data)
        self.assertEqual(result["reason"], data[2]["reason"])
        self.assertFalse(result["execution_signal"])

    def test_public_learned_WAIT_without_execution_condition_is_preserved(self):
        data = fixture(action="wait")
        data[2].update(execution_condition=None, reason="learned_wait")
        result = apply(data)
        self.assertEqual(result["reason"], "learned_wait")
        self.assertIsNone(result["execution_condition"])
        self.assertFalse(result["execution_signal"])
        self.assertEqual(result["chosen_direction"], "long")

    def test_no_review_is_exact_parity_even_without_input_market_data(self):
        base = {"action": "wait", "diagnostic": [1, 2]}
        self.assertEqual(apply_hourly_direction_guard(base, None, None, None, None, None), base)

    def test_strict_D1_majority_and_zero_zero_never_apply_H1_guard(self):
        for counts in ((0, 0), (2, 1), (1, 2)):
            data = fixture(counts=counts)
            self.assertEqual(apply(data), data[2])

    def test_explicit_D1_context_has_priority_before_and_after_filter(self):
        data = fixture("short", counts=(1, 1), action="long")
        source = dict(schema="reviewed_D1_direction_guard_v1", explicit_author_supervision=True,
            scope="exact_reviewed_original_D1_episode", confirmed_direction="long",
            market_symbol="TESTUSDT", market_category="linear", level=100., known_at_ms=PERMISSION,
            signal_daily_bar=deepcopy(data[0][-1]), source_ref="test/day.json",
            source_sha256="b" * 64, source_quote="Explicit chosen D1LONG")
        result = apply(data, daily_direction_review=source)
        self.assertEqual(result, data[2])
        self.assertEqual(apply_daily_direction_guard(result, data[0], 100., KNOWN, SIGNAL,
            daily_direction_review=source, market_symbol="TESTUSDT", market_category="linear")["action"], "long")
        data[2].update(action="short", predicted_direction="short")
        result = apply(data, daily_direction_review=source)
        self.assertEqual(apply_daily_direction_guard(result, data[0], 100., KNOWN, SIGNAL,
            daily_direction_review=source, market_symbol="TESTUSDT", market_category="linear")["action"], "wait")
        source["source_sha256"] = "invalid"
        with self.assertRaises(ValueError):
            apply(data, daily_direction_review=source)

    def test_causal_prefix_and_future_poison_do_not_change_outputs(self):
        data = fixture()
        expected = apply(data)
        prefix = (data[0], [b for b in data[1] if b["close_time_ms"] <= KNOWN], data[2], data[3])
        self.assertEqual(apply(prefix), expected)
        for b in data[1]:
            if b["close_time_ms"] > KNOWN:
                b.update(open="FUTURE", high=None, low=float("nan"), close={})
        data[0].append(dict(open_time_ms=PERMISSION, close_time_ms=PERMISSION + DAY, future_payload=True))
        self.assertEqual(apply(data), expected)
        before = fixture(cutoff=KNOWN - HOUR)
        before[1][43].update(open=None, low={}, high="not closed", close=float("nan"))
        self.assertFalse(apply(before, cutoff=KNOWN - HOUR)["hourly_direction_guard"]["applied"])

    def test_observed_gap_or_invalid_OHLC_fails(self):
        for change in (lambda d: d[1].pop(41), lambda d: d[1][42].update(high=90.),
                       lambda d: d[1][42].update(open=float("nan")),
                       lambda d: d[1][42].update(open_time_ms=True)):
            data = fixture()
            change(data)
            with self.assertRaises(ValueError):
                apply(data)

    def test_source_market_geometry_strict_schema_and_premises(self):
        changes = (
            lambda r: r.update(schema="other"), lambda r: r.update(scope="forever"),
            lambda r: r.update(explicit_author_supervision=1), lambda r: r.update(direction="both"),
            lambda r: r.update(market_symbol="OTHER"), lambda r: r.update(market_category="spot"),
            lambda r: r.update(level=101.), lambda r: r.update(level_bounds=[99., 100.]),
            lambda r: r.update(daily_known_at_ms=PERMISSION + HOUR),
            lambda r: r.update(source_sha256="bad"), lambda r: r.update(source_quote=""),
            lambda r: r.update(source_ref=""), lambda r: r.update(known_at_ms=KNOWN),
            lambda r: r["signal_daily_bar"].update(close=99.1),
            lambda r: r.update(confirmed_prerequisites=[]),
            lambda r: r["confirmed_prerequisites"][0].update(prerequisite_id="D1.false_breakout"),
            lambda r: r["confirmed_prerequisites"][0].update(prerequisite_id=[]),
            lambda r: r["confirmed_prerequisites"][0].update(name=""),
            lambda r: r["confirmed_prerequisites"].append(deepcopy(r["confirmed_prerequisites"][0])),
        )
        for change in changes:
            data = fixture()
            change(data[3])
            with self.subTest(change=change), self.assertRaises(ValueError):
                apply(data)

    def test_single_confirmed_fact_allowed_and_no_duplicate_inflation(self):
        data = fixture()
        data[3]["confirmed_prerequisites"] = data[3]["confirmed_prerequisites"][:1]
        result = apply(data)
        self.assertEqual(result["hourly_direction_guard"]["hourly_assessment"]["counts"], {"long": 1, "short": 0})
        self.assertEqual(result["prerequisite_majority"]["counts"], {"long": 2, "short": 2})

    def test_via_LP_retest_is_descriptively_stronger_but_remains_one_vote_mirrored(self):
        for side in ("long", "short"):
            data = fixture(side)
            result = apply(data)
            guard = result["hourly_direction_guard"]
            facts = guard["hourly_prerequisites"]
            special = next(f for f in facts if f["prerequisite_id"] == "H1.nearby_retest_after_false_breakout")
            self.assertEqual(special["evidence"]["variant"], "nearby_retest_via_false_breakout")
            self.assertEqual(special["evidence"]["relative_strength"], "stronger_than_plain_nearby_retest")
            self.assertTrue(special["evidence"]["numeric_weight_not_specified"])
            self.assertEqual(guard["hourly_assessment"]["counts"][side], 3)
            self.assertTrue(guard["hourly_assessment"]["all_prerequisites_equal_weight"])
            for other in facts:
                if other is not special:
                    self.assertNotIn("variant", other["evidence"])
                    self.assertNotIn("relative_strength", other["evidence"])
            self.assertNotIn("H1.nearby_retest", {f["prerequisite_id"] for f in facts})

    def test_D1_fact_timestamp_precedes_payload_and_duplicate_has_no_extra_vote(self):
        data = fixture()
        facts = data[2]["daily_prerequisite_ledger"]["facts"]
        facts.extend([deepcopy(facts[0]), dict(known_at_ms=PERMISSION + HOUR, future_payload=None)])
        # The engine's assessment may carry duplicate/future counters, but its
        # actual votes, cutoff, counts and chosen direction must still match.
        data[2]["prerequisite_majority"] = count_prerequisites(facts, PERMISSION)
        result = apply(data)
        self.assertEqual(result["action"], "wait")
        self.assertEqual(result["prerequisite_majority"]["counts"], {"long": 2, "short": 2})

    def test_invalid_base_times_cycle_or_ledger_do_not_bypass_guard(self):
        changes = (
            lambda b: b.update(observed_at_ms=KNOWN + 1),
            lambda b: b.update(decision_time_ms=KNOWN + HOUR),
            lambda b: b.update(setup_cycle="new_cycle"), lambda b: b.update(setup_cycle=[]),
            lambda b: b["setup_expiry"].update(deadline_ms=KNOWN + 30 * HOUR),
            lambda b: b["daily_prerequisite_ledger"].update(daily_scale_method="legacy_prior_TR14"),
            lambda b: b["daily_prerequisite_ledger"].update(context_known_at_ms=KNOWN),
            lambda b: b["prerequisite_majority"]["counts"].update(long=3),
            lambda b: b["daily_prerequisite_ledger"]["facts"][0].update(timeframe="H1"),
        )
        for change in changes:
            data = fixture()
            change(data[2])
            with self.subTest(change=change), self.assertRaises(ValueError):
                apply(data)
        for cutoff in (True, KNOWN + 1, PERMISSION - HOUR):
            with self.assertRaises(ValueError):
                apply(fixture(), cutoff=cutoff)
        with self.assertRaises(ValueError):
            apply(fixture(), event=dict(price=100., observed_at_ms=KNOWN + HOUR))

    def test_source_cycle_and_expiry_never_restart_and_filter_does_not_consume(self):
        data = fixture()
        result = apply(data)
        consumed, memory = consume_once(result)
        self.assertFalse(consumed["execution_signal"])
        self.assertEqual(memory["emitted_cycles"], [])
        for offset in (29, 30, 31):
            cutoff = PERMISSION + offset * HOUR
            result = apply(fixture(cutoff=cutoff), cutoff=cutoff)
            self.assertFalse(result["execution_signal"])
            self.assertEqual(result["setup_expiry"]["deadline_ms"], PERMISSION + 30 * HOUR)
            if offset >= 30:
                self.assertEqual(result["reason"], "scenario_expired_after_30h")


class RealHourlyDirectionGuardGeometryTests(unittest.TestCase):
    def test_real_closed_LP_and_tip_retouch_known_times_without_teacher_clock(self):
        from knowledge_bot.align_scenario_market import COLLECTION
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.scenario_hourly_direction_guard import _first_lp_and_retouch
        case = next(c for c in load_prepared_cases(COLLECTION)[0] if c["scenario_id"] == 38)
        hourly = load_case_history(COLLECTION, case, "hourly")
        permission = case["signal_d1_open_time_ms"] + DAY
        inputs = COLLECTION / "training/h1_direction38_resume_20261009/hourly_direction_review_inputs.json"
        bounds = json.loads(inputs.read_text(encoding="utf-8"))["38"]["level_bounds"]
        for offset in (2, 3, 6, 7, 10, 29):
            result = _first_lp_and_retouch(hourly, case["level"], bounds,
                permission + offset * HOUR, permission, "long")
            if offset >= 3:
                self.assertEqual(result["first_opposite_H1_LP"]["known_at_ms"], permission + 3 * HOUR)
                self.assertAlmostEqual(result["LP_extreme"], 2797.94)
            self.assertEqual(result["known_at_ms"], permission + 7 * HOUR if offset >= 7 else None)
            if offset >= 7:
                self.assertAlmostEqual(result["retouch_bar"]["high"], 2799.98)


if __name__ == "__main__":
    unittest.main()
