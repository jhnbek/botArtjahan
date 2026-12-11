from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_reviewed_reverse_lp_atr import (
    REVIEW_SCHEMA, apply_reviewed_reverse_lp_atr, predict_with_reviewed_reverse_lp_atr)
from knowledge_bot.scenario_retained_chop_breakout import predict_with_retained_chop_breakout


PERMISSION = 20 * DAY


def bar(at, interval, prices):
    return dict(open_time_ms=at, close_time_ms=at+interval,
                **dict(zip(("open", "high", "low", "close"), prices)))


def mirror(bars):
    return [{**b, "open": 200-b["open"], "high": 200-b["low"],
             "low": 200-b["high"], "close": 200-b["close"]} for b in bars]


def fixture(side="long", cutoff=PERMISSION+3*HOUR, observed_at=None):
    d = [bar(PERMISSION-(20-i)*DAY, DAY, (97.5, 98.2, 97, 97.8)) for i in range(20)]
    d[-1].update(open=99, high=100.2, low=98.4, close=99.5)
    h = [bar(PERMISSION-(40-i)*HOUR, HOUR, (99, 99.4, 98.6, 99)) for i in range(40)]
    h[-1].update(open=99, high=99.7, low=98.9, close=99.5)
    h += [bar(PERMISSION+i*HOUR, HOUR, prices) for i, prices in enumerate((
        (99.5, 100.3, 99.3, 100.1), (100.1, 100.2, 99.2, 99.6),
        (99.6, 100.6, 99.4, 100.3)))]
    h += [bar(PERMISSION+i*HOUR, HOUR, (100.3, 100.8, 99.8, 100.3)) for i in range(3, 31)]
    if side == "short":
        d, h = mirror(d), mirror(h)
    opposite = "short" if side == "long" else "long"
    facts = [dict(prerequisite_id=code, direction=direction, confirmed=True,
                  known_at_ms=PERMISSION, timeframe="D1") for code, direction in (
                      ("D1.compression", side), ("D1.false_breakout", opposite))]
    assessment = count_prerequisites(facts, PERMISSION)
    ledger = dict(facts=facts, cutoff_ms=cutoff, context_known_at_ms=PERMISSION,
        signal_daily_open_time_ms=PERMISSION-DAY,
        context_bar_open_times=[b["open_time_ms"] for b in d[-4:]])
    review = dict(schema=REVIEW_SCHEMA, explicit_author_supervision=True,
        no_false_breakout_reaction_confirmed=True, entry_trigger="observed_one_H1_ATR",
        source_ref="synthetic_unit_test_review", source_sha256="a"*64,
        market_symbol="UNITUSDT", market_category="linear", level=100,
        level_bounds=[100, 100], direction=side, signal_daily_bar=deepcopy(d[-1]),
        daily_known_at_ms=PERMISSION, known_at_ms=PERMISSION+3*HOUR,
        hourly_bars=deepcopy(h[40:43]))
    b = dict(schema=SCHEMA, action="wait", execution_signal=False, predicts_entry=False,
        predicted_direction=opposite, selected_setup="learned_rejection_or_continuation_readiness",
        reason="joint_model_entry_readiness", decision_time_ms=cutoff,
        observed_at_ms=cutoff if observed_at is None else observed_at,
        setup_cycle=f"{PERMISSION-DAY}:{float(100).hex()}:{opposite}",
        prerequisite_majority=assessment, daily_prerequisite_ledger=ledger,
        daily_false_breakout=dict(daily_close_time_ms=PERMISSION),
        daily_breakout_continuation=dict(daily_close_time_ms=PERMISSION),
        execution_condition=None, automatic_order_execution_allowed=False)
    return d, h, review, b


def apply(side="long", distance=1, cutoff=PERMISSION+3*HOUR, elapsed=1000,
          change=None, with_quote=True, policy="at_confirmation"):
    at = cutoff+elapsed if with_quote else cutoff
    d, h, review, base = fixture(side, cutoff, at)
    if change:
        change(d, h, review, base)
    atr = closed_hourly_atr(h, cutoff)["value"]
    event = dict(price=100+(1 if side == "long" else -1)*atr*distance,
                 observed_at_ms=at) if with_quote else None
    return apply_reviewed_reverse_lp_atr(base, d, h, 100, cutoff, PERMISSION-DAY,
        reverse_lp_atr_review=review, entry_policy=policy, price_event=event,
        market_symbol="UNITUSDT", market_category="linear")


class ReviewedReverseLPATRTests(unittest.TestCase):
    def test_mirrored_observed_threshold_and_no_quote(self):
        for side in ("long", "short"):
            for distance, expected in ((.999, "wait"), (1, side), (1.001, side), (-1, "wait")):
                self.assertEqual(apply(side, distance)["action"], expected)
            self.assertEqual(apply(side, with_quote=False)["action"], "wait")
            r = apply(side)
            self.assertFalse(r["reviewed_reverse_lp_atr"]["original_LP_trigger_reused"])
            self.assertEqual(r["prerequisite_majority"]["counts"], dict(long=1, short=1))
            self.assertEqual(r["chosen_direction"], side)

    def test_no_review_exactly_preserves_base(self):
        d, h, review, base = fixture()
        self.assertEqual(base, apply_reviewed_reverse_lp_atr(base, d, h, 100,
            PERMISSION+3*HOUR, PERMISSION-DAY))

    def test_review_waits_for_closed_evidence_without_overriding_other_signal(self):
        self.assertEqual(apply(cutoff=PERMISSION+2*HOUR)["action"], "wait")
        def valid_existing(d, h, review, base):
            base.update(action="short", execution_signal=True, selected_setup="other_valid_family")
            for b in h:
                if b["close_time_ms"] > PERMISSION+2*HOUR:
                    b.update(open=float("nan"), high=-10, low=1000, close=float("nan"))
        r = apply(cutoff=PERMISSION+2*HOUR, change=valid_existing)
        self.assertEqual(r["action"], "short")
        self.assertEqual(r["selected_setup"], "other_valid_family")
        self.assertEqual(r["reviewed_reverse_lp_atr"]["status"], "existing_execution_family_preserved")

    def test_current_future_OHLC_poison_cannot_change_entry(self):
        def future(d, h, review, base):
            for b in h:
                if b["close_time_ms"] > PERMISSION+3*HOUR:
                    b.update(open=float("nan"), high=-10, low=1000, close=float("nan"))
            d.append(bar(PERMISSION, DAY, (500, 600, 400, 550)))
        self.assertEqual(apply(), apply(change=future))
        self.assertEqual(apply(distance=.5, change=future)["action"], "wait")

    def test_review_immutable_and_closed_bar_mismatch_rejected(self):
        for part in ("daily", "hourly"):
            def change(d, h, review, base):
                if part == "daily":
                    review["signal_daily_bar"]["close"] += .01
                else:
                    review["hourly_bars"][1]["close"] += .01
            with self.assertRaisesRegex(ValueError, "mismatch"):
                apply(change=change)
        d, h, review, base = fixture(observed_at=PERMISSION+3*HOUR+1000)
        before = deepcopy((d, h, review, base))
        apply_reviewed_reverse_lp_atr(base, d, h, 100, PERMISSION+3*HOUR,
            PERMISSION-DAY, reverse_lp_atr_review=review,
            price_event=dict(price=102, observed_at_ms=PERMISSION+3*HOUR+1000),
            market_symbol="UNITUSDT", market_category="linear")
        self.assertEqual((d, h, review, base), before)

    def test_invalid_review_metadata_is_rejected(self):
        for key, value in (("schema", "guess"), ("explicit_author_supervision", 1),
                ("no_false_breakout_reaction_confirmed", 1), ("source_sha256", "x"*64),
                ("source_ref", " "), ("market_symbol", "OTHER"), ("market_category", "spot"),
                ("level", True), ("level", float("nan")), ("level_bounds", [99, 101]),
                ("direction", "wait"), ("daily_known_at_ms", PERMISSION-HOUR),
                ("known_at_ms", PERMISSION+30*HOUR), ("known_at_ms", True),
                ("entry_trigger", "guess")):
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    apply(change=lambda d,h,r,b: r.update({key:value}))

    def test_complete_reviewed_hourly_sequence_and_finite_OHLC_required(self):
        for mutate in (
                lambda r: r["hourly_bars"].pop(),
                lambda r: r["hourly_bars"][1].update(open_time_ms=PERMISSION),
                lambda r: r["hourly_bars"][1].update(close_time_ms=True),
                lambda r: r["hourly_bars"][1].update(high=float("inf")),
                lambda r: r["hourly_bars"][1].update(low=True),
                lambda r: r["hourly_bars"][1].update(high=90)):
            with self.assertRaises(ValueError):
                apply(change=lambda d,h,r,b: mutate(r))

    def test_ledger_context_and_recount_must_match(self):
        for mutate in (
                lambda b: b["daily_prerequisite_ledger"].update(cutoff_ms=PERMISSION),
                lambda b: b["daily_prerequisite_ledger"].update(context_known_at_ms=PERMISSION+HOUR),
                lambda b: b["daily_prerequisite_ledger"].update(context_bar_open_times=[]),
                lambda b: b["prerequisite_majority"]["counts"].update(long=5),
                lambda b: b["prerequisite_majority"]["counts"].update(long=True),
                lambda b: b["prerequisite_majority"].update(votes=[])):
            with self.assertRaises(ValueError):
                apply(change=lambda d,h,r,b: mutate(b))

    def test_tie_or_reviewed_direction_majority_only(self):
        def more(direction):
            def change(d, h, review, base):
                facts=base["daily_prerequisite_ledger"]["facts"]
                facts.append(dict(prerequisite_id="another", direction=direction,
                    confirmed=True, known_at_ms=PERMISSION))
                base["prerequisite_majority"]=count_prerequisites(facts, PERMISSION)
            return change
        self.assertEqual(apply(change=more("long"))["action"], "long")
        self.assertEqual(apply(change=more("short"))["action"], "wait")
        def no_causal_long(d,h,r,b):
            b["daily_prerequisite_ledger"]["facts"][0]["known_at_ms"] += HOUR
            b["prerequisite_majority"]=count_prerequisites(b["daily_prerequisite_ledger"]["facts"],PERMISSION)
        self.assertEqual(apply(change=no_causal_long)["action"], "wait")

    def test_original_opposite_LP_is_reconstructed_not_trusted_from_base(self):
        def no_lp(d,h,r,b):
            d[-1].update(high=99.8);r["signal_daily_bar"]=deepcopy(d[-1])
            b["daily_false_breakout"].update(status="daily_false_breakout_return_side_lost",former_direction="short")
        self.assertEqual(apply(change=no_lp)["action"], "wait")
        self.assertEqual(apply(change=lambda d,h,r,b: r.update(direction="short"))["action"], "wait")

    def test_explicit_zone_retest_prior_ATR_and_consumed_obligations_preserved(self):
        self.assertEqual(apply(policy="after_full_H1_zone")["action"], "wait")
        for extra in ({"confirmation_zone_policy":{"entry_policy":"after_full_H1_zone"}},
                {"execution_condition":{"one_ATR_entry_permitted":False}},
                {"execution_condition":{"full_H1_or_ATR_alone_sufficient":False}},
                {"prior_atr_chop":{"block_ATR_entry":True}},
                {"duplicate_signal_suppressed":True}):
            self.assertEqual(apply(change=lambda d,h,r,b: b.update(extra))["action"], "wait")
        with patch("knowledge_bot.scenario_reviewed_reverse_lp_atr.assess_prior_atr_chop",
                   return_value={"block_ATR_entry":True}) as recompute:
            r=apply()
            self.assertEqual(r["action"],"wait")
            self.assertEqual(recompute.call_args.args[4],"long")

    def test_opposite_side_prior_ATR_flag_does_not_replace_new_side_recomputation(self):
        r=apply(change=lambda d,h,r,b: b.update(prior_atr_chop={
            "direction":"short", "block_ATR_entry":True}))
        self.assertEqual(r["action"],"long")
        self.assertEqual(r["reviewed_reverse_lp_atr"]["prior_atr_chop"]["direction"],"long")

    def test_new_route_canonical_cycle_deduplicates_later_full_H1(self):
        r=apply();first,memory=consume_once(r)
        self.assertTrue(first["execution_signal"])
        later=apply(cutoff=PERMISSION+4*HOUR)
        self.assertEqual(later["setup_cycle"],r["setup_cycle"])
        self.assertFalse(consume_once(later,memory)[0]["execution_signal"])
        later.update(selected_setup="post_chop_full_bar_confirmation")
        self.assertFalse(consume_once(later,memory)[0]["execution_signal"])

    def test_original30h_expiry_is_never_reset(self):
        self.assertEqual(apply(cutoff=PERMISSION+29*HOUR,elapsed=HOUR-1)["action"],"long")
        r=apply(cutoff=PERMISSION+30*HOUR,elapsed=0)
        self.assertEqual(r["action"],"wait")
        self.assertEqual(r["setup_expiry"]["deadline_ms"],PERMISSION+30*HOUR)

    def test_future_base_observation_and_original_D1_binding(self):
        for extra in ({"decision_time_ms":PERMISSION+4*HOUR},
                {"observed_at_ms":PERMISSION+4*HOUR},
                {"daily_false_breakout":{"daily_close_time_ms":PERMISSION-DAY}},
                {"setup_expiry":{"setup_known_at_ms":PERMISSION-HOUR}},
                {"execution_signal":1}, {"automatic_order_execution_allowed":True}):
            with self.assertRaises(ValueError):
                apply(change=lambda d,h,r,b: b.update(extra))


class RealTrain185ReverseLPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from tests.corpus_fixture import load_prepared_cases
        cls.root=Path(__file__).resolve().parents[1]
        t=COLLECTION/"training"
        cls.case=next(c for c in load_prepared_cases(COLLECTION)[0] if c["scenario_id"]==185)
        assert cls.case["split"]=="train"
        cls.d=load_case_history(COLLECTION,cls.case,"daily")
        cls.h=load_case_history(COLLECTION,cls.case,"hourly")
        p=t/"unified_setup_candidate/model.json"
        assert hashlib.sha256(p.read_bytes()).hexdigest()=="519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd"
        cls.model=json.loads(p.read_text(encoding="utf-8"))
        cls.review=json.loads((t/"direction_entry_260_307_20261007/review_inputs.json").read_text(encoding="utf-8"))["185"]
        source=cls.root/cls.review["source_ref"]
        assert hashlib.sha256(source.read_bytes()).hexdigest()==cls.review["source_sha256"]

    def predict(self, hour=3, distance=1, reviewed=True, policy="at_confirmation", trim=False):
        c=self.case;at=c["signal_d1_open_time_ms"]+DAY+hour*HOUR
        price=c["level"]+distance*closed_hourly_atr(self.h,at)["value"]
        d=[b for b in self.d if b["close_time_ms"]<=at] if trim else self.d
        h=[b for b in self.h if b["close_time_ms"]<=at] if trim else self.h
        return predict_with_reviewed_reverse_lp_atr(d,h,c["level"],at,
            c["signal_d1_open_time_ms"],self.model,
            reverse_lp_atr_review=self.review if reviewed else None,
            level_bounds=self.review["level_bounds"],entry_policy=policy,
            price_event=dict(price=price,observed_at_ms=at+1000),
            market_symbol=c["market_symbol"],market_category=c["market_category"])

    def test_source_bound_train185_recovers_ATR_without_retraining(self):
        self.assertEqual(self.predict(reviewed=False)["action"],"wait")
        self.assertEqual(self.predict(distance=.99)["action"],"wait")
        r=self.predict()
        self.assertEqual(r["action"],"long")
        self.assertEqual(r["selected_setup"],"reviewed_reverse_LP_ATR")
        self.assertEqual(r,self.predict(trim=True))
        self.assertEqual(self.predict(policy="after_full_H1_zone")["action"],"wait")

    def test_without_review_public_wrapper_parity_and_pending_review_action(self):
        c=self.case;at=c["signal_d1_open_time_ms"]+DAY+2*HOUR
        price=c["level"]+closed_hourly_atr(self.h,at)["value"]
        kwargs=dict(level_bounds=self.review["level_bounds"],
            price_event=dict(price=price,observed_at_ms=at+1000),
            market_symbol=c["market_symbol"],market_category=c["market_category"])
        old=predict_with_retained_chop_breakout(self.d,self.h,c["level"],at,
            c["signal_d1_open_time_ms"],self.model,**kwargs)
        new=predict_with_reviewed_reverse_lp_atr(self.d,self.h,c["level"],at,
            c["signal_d1_open_time_ms"],self.model,**kwargs)
        self.assertEqual(new,old)
        self.assertEqual(self.predict(hour=2)["action"],old["action"])


if __name__ == "__main__":
    unittest.main()
