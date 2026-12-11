from copy import deepcopy
import json
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_retained_chop_breakout import (
    apply_retained_chop_breakout, predict_with_retained_chop_breakout)


PERMISSION = 20 * DAY


def bar(at, interval, prices):
    return dict(open_time_ms=at, close_time_ms=at + interval,
                **dict(zip(("open", "high", "low", "close"), prices)))


def histories():
    daily = [bar(PERMISSION - (20-i)*DAY, DAY, (102, 103, 101, 102)) for i in range(20)]
    daily[-1].update(open=102, high=103, low=98, close=99)
    hourly = [bar(PERMISSION - (40-i)*HOUR, HOUR, (101, 101.4, 100.6, 101)) for i in range(40)]
    hourly[-1].update(open=99, high=99.4, low=98.6, close=99)
    hourly += [bar(PERMISSION+i*HOUR, HOUR, (100.2, 100.7, 99.7, 100.2)) for i in range(31)]
    return daily, hourly


def mirror(bars):
    return [{**b, "open": 200-b["open"], "high": 200-b["low"],
             "low": 200-b["high"], "close": 200-b["close"]} for b in bars]


def base(side="short", at=PERMISSION+10*HOUR, level=100, permission=PERMISSION):
    opposite = "long" if side == "short" else "short"
    assessment = count_prerequisites([dict(prerequisite_id="D1.close_beyond_level",
        direction=side, confirmed=True, known_at_ms=permission)], permission)
    return dict(schema=SCHEMA, action="wait", predicts_entry=False, execution_signal=False,
                selected_setup="learned_rejection_or_continuation_readiness",
                predicted_direction=opposite, chosen_direction=side,
                prerequisite_majority=assessment,
                daily_breakout_continuation={"status": "D1_breakout_side_lost"},
                execution_condition=None, reason="joint_model_entry_readiness",
                decision_time_ms=at, observed_at_ms=at,
                setup_cycle=f"{permission-DAY}:{float(level).hex()}:{opposite}",
                automatic_order_execution_allowed=False)


def apply(*, side="short", quote=99, at=PERMISSION+10*HOUR+1000, decision=None,
          daily=None, hourly=None, policy="at_confirmation"):
    d, h = histories()
    if side == "long":
        d, h = mirror(d), mirror(h)
    daily = d if daily is None else daily
    hourly = h if hourly is None else hourly
    cutoff = at//HOUR*HOUR
    decision = base(side, cutoff) if decision is None else deepcopy(decision)
    # The apply helper accepts the base decision for exactly this event.
    decision["observed_at_ms"] = cutoff if quote is None else at
    return apply_retained_chop_breakout(
        decision, daily, hourly, 100,
        cutoff, PERMISSION-DAY, entry_policy=policy,
        price_event=None if quote is None else dict(price=quote, observed_at_ms=at))


class RetainedChopBreakoutTests(unittest.TestCase):
    def test_symmetric_original_side_ATR_and_canonical_consume_once(self):
        for side, quote in (("short", 99), ("long", 101)):
            r = apply(side=side, quote=quote)
            self.assertEqual(r["action"], side)
            self.assertTrue(r["retained_chop_breakout"]["cycle_changed_from_model_side"])
            self.assertTrue(r["setup_cycle"].endswith(":"+side))
            self.assertEqual(r["setup_expiry"]["setup_known_at_ms"], PERMISSION)
            first, memory = consume_once(r)
            again, _ = consume_once(apply(side=side, quote=quote, at=PERMISSION+11*HOUR+1000), memory)
            self.assertTrue(first["execution_signal"])
            self.assertFalse(again["execution_signal"])

    def test_threshold_is_closed_ATR_and_requires_an_actual_quote(self):
        for side, sign in (("short", -1), ("long", 1)):
            for distance, wanted in ((.999, "wait"), (1, side), (1.001, side), (-1, "wait")):
                self.assertEqual(apply(side=side, quote=100+sign*distance)["action"], wanted)
        self.assertEqual(apply(quote=None)["action"], "wait")

    def test_current_and_future_high_low_cannot_create_quote_or_change_ATR(self):
        d, h = histories()
        at = PERMISSION+10*HOUR+1000
        original = apply(daily=d, hourly=h, at=at)
        for b in h:
            if b["close_time_ms"] > at//HOUR*HOUR:
                b.update(open=float("nan"), high=-1, low=1000, close=float("nan"))
        self.assertEqual(original, apply(daily=d, hourly=h, at=at))
        self.assertEqual(apply(daily=d, hourly=h, at=at, quote=99.5)["action"], "wait")
        h[-22]["low"] = 500
        with self.assertRaises(ValueError):
            apply(daily=d, hourly=h, at=at)

    def test_no_strict_matching_causal_majority_cannot_restore(self):
        for direction, known, confirmed in (("long", PERMISSION, True),
                                           ("short", PERMISSION+HOUR, True),
                                           ("short", PERMISSION, None)):
            b = base()
            b["prerequisite_majority"] = count_prerequisites([dict(
                prerequisite_id="fact", direction=direction, known_at_ms=known,
                confirmed=confirmed)], PERMISSION)
            b["chosen_direction"] = b["prerequisite_majority"]["chosen_direction"]
            self.assertEqual(apply(decision=b)["action"], "wait")
        b = base()
        b["prerequisite_majority"]["counts"] = dict(long=0, short=20)
        self.assertEqual(apply(decision=b)["action"], "wait")

    def test_closed_false_breakout_and_fake_cancel_status_do_not_restore(self):
        d, h = histories()
        d[-1].update(open=99, high=103, low=98, close=99)
        self.assertEqual(apply(daily=d, hourly=h)["action"], "wait")
        b = base()
        b["daily_breakout_continuation"]["status"] = "no_closed_D1_body_crossing"
        self.assertEqual(apply(decision=b)["action"], "wait")

    def test_explicit_zone_and_retest_and_prior_ATR_obligations_stay(self):
        self.assertEqual(apply(policy="after_full_H1_zone")["action"], "wait")
        for extra in (
                {"confirmation_zone_policy": {"entry_policy": "after_full_H1_zone"}},
                {"prior_atr_chop": {"block_ATR_entry": True}},
                {"execution_condition": {"one_ATR_entry_permitted": False}},
                {"execution_condition": {"full_H1_or_ATR_alone_sufficient": False}},
                {"duplicate_signal_suppressed": True}):
            self.assertEqual(apply(decision={**base(), **extra})["action"], "wait")

    def test_learned_full_bar_preference_alone_does_not_block_ATR(self):
        self.assertEqual(apply(decision={**base(), "selected_setup": "full_bar_confirmation"})["action"], "short")

    def test_existing_execution_family_preserved(self):
        b = {**base(), "action": "short", "execution_signal": True,
             "selected_setup": "post_chop_full_bar_confirmation"}
        r = apply(decision=b)
        for key in ("action", "execution_signal", "selected_setup", "setup_cycle"):
            self.assertEqual(r[key], b[key])

    def test_original_deadline_no_extension_and_no_reentry_after_consume(self):
        self.assertEqual(apply(at=PERMISSION+30*HOUR-1)["action"], "short")
        r = apply(at=PERMISSION+30*HOUR)
        self.assertEqual(r["action"], "wait")
        self.assertEqual(r["setup_expiry"]["deadline_ms"], PERMISSION+30*HOUR)
        self.assertTrue(r["setup_expiry"]["expired"])

    def test_invalid_price_policy_time_and_history_fail(self):
        for p in (0, -1, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                apply(quote=p)
        with self.assertRaises(ValueError):
            apply(policy="guess")
        with self.assertRaises(ValueError):
            apply(at=PERMISSION-HOUR)

    def test_helper_rejects_mismatched_quote_time_and_original_D1_lifetime(self):
        d, h = histories()
        cutoff = PERMISSION+10*HOUR
        for b, quote in ((base(), dict(price=99, observed_at_ms=cutoff+1000)),
                         ({**base(), "observed_at_ms": cutoff+1000}, None)):
            with self.assertRaisesRegex(ValueError, "match_cutoff_and_observation"):
                apply_retained_chop_breakout(b, d, h, 100, cutoff, PERMISSION-DAY, price_event=quote)
        for extra in (
                {"setup_expiry": dict(setup_known_at_ms=PERMISSION-HOUR,
                    deadline_ms=PERMISSION+30*HOUR, lifetime_ms=30*HOUR)},
                {"daily_breakout_continuation": dict(status="D1_breakout_side_lost",
                    daily_close_time_ms=PERMISSION-DAY)}):
            with self.assertRaisesRegex(ValueError, "match_original_D1"):
                apply_retained_chop_breakout({**base(), **extra}, d, h, 100, cutoff,
                    PERMISSION-DAY, price_event=dict(price=99, observed_at_ms=cutoff))


class RealRetainedChopBreakoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION, digest
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from tests.corpus_fixture import load_prepared_cases
        t = COLLECTION/"training"
        cls.cases = {c["scenario_id"]: c for c in load_prepared_cases(COLLECTION)[0]
                     if c["scenario_id"] in (128, 143, 173, 181, 195, 307, 311, 312)}
        cls.histories = {sid: {tf: load_case_history(COLLECTION, c, tf) for tf in ("daily", "hourly")}
                         for sid, c in cls.cases.items()}
        path = t/"unified_setup_candidate/model.json"
        if digest(path) != "519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd":
            raise ValueError("frozen_model_changed")
        cls.model = json.loads(path.read_text(encoding="utf-8"))
        cls.bounds = {}
        for line in (t/"confirmation_distance_20261002/training_states.jsonl").read_text(encoding="utf-8").splitlines():
            state = json.loads(line)
            if state["scenario_id"] in cls.cases:
                cls.bounds[state["scenario_id"]] = state["snapshot"]["sides"]["long"]["confirmation"]["level_bounds"]

    def predict(self, sid, hour, probe=False, policy="at_confirmation", trim=False):
        case = self.cases[sid]
        hist = deepcopy(self.histories[sid])
        at = case["signal_d1_open_time_ms"]+DAY+hour*HOUR
        price = next(b["close"] for b in hist["hourly"] if b["close_time_ms"] == at)
        if probe:
            price = case["level"]-closed_hourly_atr(hist["hourly"], at)["value"]
        if trim:
            hist = {tf: [b for b in bars if b["close_time_ms"] <= at] for tf, bars in hist.items()}
        return predict_with_retained_chop_breakout(
            hist["daily"], hist["hourly"], case["level"], at,
            case["signal_d1_open_time_ms"], self.model, entry_policy=policy,
            level_bounds=self.bounds[sid],
            price_event=dict(price=price, observed_at_ms=at+1000 if probe else at),
            market_symbol=case["market_symbol"], market_category=case["market_category"])

    def test_181_threshold_probes_restore_short_but_actual_closes_do_not(self):
        for hour in (10, 11):
            self.assertEqual(self.predict(181, hour)["action"], "wait")
            r = self.predict(181, hour, probe=True)
            self.assertEqual(r["action"], "short")
            self.assertEqual(r, self.predict(181, hour, probe=True, trim=True))
        r = self.predict(181, 3)
        self.assertEqual(r["action"], "wait")

    def test_181_same_original_cycle_suppresses_later_full_H1(self):
        first, memory = consume_once(self.predict(181, 10, probe=True))
        later = self.predict(181, 14)
        self.assertEqual(later["selected_setup"], "post_chop_full_bar_confirmation")
        self.assertEqual(first["setup_cycle"], later["setup_cycle"])
        self.assertFalse(consume_once(later, memory)[0]["execution_signal"])

    def test_181_explicit_zone_policy_cannot_be_bypassed(self):
        self.assertEqual(self.predict(181, 10, probe=True, policy="after_full_H1_zone")["action"], "wait")

    def test_143_311_312_existing_paths_and_307_unresolved_family_stay(self):
        for sid, hour, wanted in ((143, 0, "long"), (311, 6, "short"),
                                  (312, 1, "wait"), (307, 6, "wait"), (307, 7, "long")):
            self.assertEqual(self.predict(sid, hour)["action"], wanted)
        self.assertEqual(self.predict(312, 1, probe=True)["action"], "short")

    def test_prior_ATR_guard_is_recomputed_after_old_executor_cancellation(self):
        # Keep the known unresolved prior-ATR episode, append an opposite
        # close that still spans the band, and verify the cancelled executor
        # cannot make its previously applicable ATR restriction disappear.
        c = self.cases[195]
        permission = c["signal_d1_open_time_ms"]+DAY
        h = deepcopy(self.histories[195]["hourly"])
        first = next(b for b in h if b["open_time_ms"] == permission)
        first.update(open=.2681, high=.2684, low=.2678, close=.2679)
        at = permission+HOUR
        b = base("long", at, c["level"], permission)
        b["observed_at_ms"] = at+1000
        quote = c["level"]+closed_hourly_atr(h, at)["value"]
        r = apply_retained_chop_breakout(b, self.histories[195]["daily"], h,
            c["level"], at, c["signal_d1_open_time_ms"], level_bounds=self.bounds[195],
            price_event=dict(price=quote, observed_at_ms=at+1000))
        self.assertEqual(r["action"], "wait")
        self.assertTrue(r["retained_chop_breakout"]["prior_atr_chop"]["block_ATR_entry"])

    def test_128_cancelled_original_LP_does_not_become_retained_body_breakout(self):
        r = self.predict(128, 13)
        self.assertEqual(r["daily_false_breakout"]["status"], "daily_false_breakout_return_side_lost")
        self.assertEqual(r["daily_false_breakout"]["former_direction"], "short")
        self.assertEqual(r["action"], "wait")
        self.assertEqual(r["retained_chop_breakout"]["status"], "original_D1_false_breakout_family_preserved")

    def test_helper_rejects_future_181_full_H1_signal_reused_at_earlier_cutoff(self):
        future = self.predict(181, 14)
        self.assertEqual(future["action"], "short")
        c = self.cases[181]
        h = self.histories[181]
        cutoff = c["signal_d1_open_time_ms"]+DAY+HOUR
        with self.assertRaisesRegex(ValueError, "match_cutoff_and_observation"):
            apply_retained_chop_breakout(future, h["daily"], h["hourly"], c["level"],
                cutoff, c["signal_d1_open_time_ms"], level_bounds=self.bounds[181],
                price_event=dict(price=.0791, observed_at_ms=cutoff))


if __name__ == "__main__":
    unittest.main()
