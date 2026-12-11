from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_full_h1_zone_tie import apply_full_h1_zone_tie, predict_with_full_h1_zone_tie
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_reviewed_reverse_lp_atr import predict_with_reviewed_reverse_lp_atr


PERMISSION = 20*DAY
CUTOFF = PERMISSION+6*HOUR


def fixture(side="long", price=None, at=CUTOFF+60000):
    sign = 1 if side == "long" else -1
    price = 100+sign*.25 if price is None else price
    def bar(opening, interval, prices):
        return dict(open_time_ms=opening, close_time_ms=opening+interval,
                    **dict(zip(("open", "high", "low", "close"), prices)))
    d = [bar(i*DAY, DAY, (99, 100.1, 98, 99.5)) for i in range(20)]
    h = [bar(CUTOFF-(20-i)*HOUR, HOUR, (99, 100.1, 98, 99.5)) for i in range(20)]
    h[-1].update(open=100.1, high=100.5, low=100.05, close=100.25)
    if side == "short":
        d, h = [[{**b, "open": 200-b["open"], "high": 200-b["low"],
                  "low": 200-b["high"], "close": 200-b["close"]} for b in bars] for bars in (d,h)]
    facts = [dict(prerequisite_id="D1."+direction, direction=direction, confirmed=True,
                  known_at_ms=PERMISSION, timeframe="D1") for direction in ("long", "short")]
    assessment = count_prerequisites(facts, PERMISSION)
    zone = sorted((100*(1+sign*.002),100*(1+sign*.003)))
    raw = dict(trigger_met=True, setup_confirmed=True, status="observed_price_in_entry_zone",
        confirmation_known_at_ms=CUTOFF, observed_price=price, observed_at_ms=at,
        policy="wait_for_level_proximity", entry_zone=dict(lower=zone[0], upper=zone[1],
            min_distance_fraction=.002, max_distance_fraction=.003))
    cycle = f"{PERMISSION-DAY}:{float(100).hex()}:{side}"
    b = dict(schema=SCHEMA, action="wait", execution_signal=False, predicts_entry=False,
        predicted_direction=side, selected_setup="full_bar_confirmation", setup_ready=False,
        reason="no_strict_prerequisite_majority", decision_time_ms=CUTOFF, observed_at_ms=at,
        setup_cycle=cycle, automatic_order_execution_allowed=False,
        execution_condition={**raw, "trigger": None, "execution_signal": False},
        prerequisite_majority=assessment,
        daily_prerequisite_ledger=dict(facts=facts, cutoff_ms=CUTOFF, context_known_at_ms=PERMISSION,
            signal_daily_open_time_ms=PERMISSION-DAY, context_bar_open_times=[b["open_time_ms"] for b in d[-4:]]),
        prerequisite_majority_guard=dict(blocked_existing_signal=True, original_action=side,
            original_execution_signal=True, original_execution_condition=raw,
            original_reason="causal_full_bar_beyond_level", original_predicted_direction=side),
        setup_expiry=dict(setup_known_at_ms=PERMISSION, deadline_ms=PERMISSION+30*HOUR,
            lifetime_ms=30*HOUR, observed_at_ms=at, expired=False))
    return d,h,b,dict(price=price,observed_at_ms=at)


def run_fixture(side="long", price=None, change=None, with_quote=True):
    d,h,b,event = fixture(side,price, at=CUTOFF+60000 if with_quote else CUTOFF)
    if change:
        change(d,h,b,event)
    return apply_full_h1_zone_tie(b,d,h,100,CUTOFF,PERMISSION-DAY,
        price_event=event if with_quote else None)


class FullH1ZoneTieTests(unittest.TestCase):
    def test_symmetric_actual_zone_and_fresh_closed_confirmation(self):
        for side in ("long","short"):
            result = run_fixture(side)
            self.assertEqual(result["action"], side)
            self.assertEqual(result["chosen_direction"], side)
            self.assertEqual(result["prerequisite_majority"]["counts"],dict(long=1,short=1))
            self.assertTrue(result["daily_tie_H1_zone_confirmation"]["original_entry_gate_preserved"])
            self.assertEqual(result["execution_condition"], fixture(side)[2]["prerequisite_majority_guard"]["original_execution_condition"])
            self.assertEqual(result["setup_cycle"],fixture(side)[2]["setup_cycle"])
            self.assertEqual(run_fixture(side,with_quote=False)["action"],side)

    def test_signed_zone_limits_and_outside_quote(self):
        for side in ("long","short"):
            sign=1 if side=="long" else -1
            for distance,expected in ((.0019,"wait"),(.002,side),(.0025,side),(.003,side),(.0031,"wait"),(-.0025,"wait")):
                with self.subTest(side=side,distance=distance):
                    self.assertEqual(run_fixture(side,100*(1+sign*distance))["action"],expected)

    def test_unrelated_families_and_existing_WAIT_and_duplicate_gates_are_exactly_preserved(self):
        for update in (dict(selected_setup="daily_false_breakout"),dict(selected_setup="reviewed_reverse_LP_ATR"),
                       dict(reason="scenario_entry_expired"),dict(reason="wait_observed_zone"),
                       dict(duplicate_signal_suppressed=True),dict(action="short",execution_signal=True)):
            d,h,b,event=fixture()
            b.update(update)
            self.assertEqual(apply_full_h1_zone_tie(b,d,h,100,CUTOFF,PERMISSION-DAY,price_event=event),b)

    def test_no_string_trigger_or_model_readiness_fabrication(self):
        for key,value in (("policy","at_confirmation"),("status","wait_observed_zone"),
                          ("trigger_met",False),("setup_confirmed",False)):
            result=run_fixture(change=lambda d,h,b,e:b["prerequisite_majority_guard"]["original_execution_condition"].update({key:value}))
            self.assertEqual(result["action"],"wait")
        self.assertEqual(run_fixture(change=lambda d,h,b,e:b["prerequisite_majority_guard"].update(original_execution_signal=False))["action"],"wait")

    def test_old_future_or_pre_D1_full_bar_cannot_resolve_tie(self):
        for known in (CUTOFF-HOUR,CUTOFF+HOUR,PERMISSION):
            result=run_fixture(change=lambda d,h,b,e:b["prerequisite_majority_guard"]["original_execution_condition"].update(confirmation_known_at_ms=known))
            self.assertEqual(result["action"],"wait")

    def test_touching_level_or_only_body_above_is_not_full_confirmation(self):
        for side in ("long","short"):
            def change(d,h,b,e):
                h[-1]["low" if side=="long" else "high"]=100
            self.assertEqual(run_fixture(side,change=change)["action"],"wait")

    def test_current_future_OHLC_poison_and_inputs_are_unchanged(self):
        d,h,b,event=fixture()
        before=deepcopy((d,h,b,event))
        expected=apply_full_h1_zone_tie(b,d,h,100,CUTOFF,PERMISSION-DAY,price_event=event)
        self.assertEqual((d,h,b,event),before)
        h.append(dict(open_time_ms=CUTOFF,close_time_ms=CUTOFF+HOUR,open=float("nan"),high=-1,low=1000,close=float("nan")))
        d.append(dict(open_time_ms=PERMISSION,close_time_ms=PERMISSION+DAY,open=float("nan"),high=-1,low=1000,close=float("nan")))
        self.assertEqual(apply_full_h1_zone_tie(b,d,h,100,CUTOFF,PERMISSION-DAY,price_event=event),expected)

    def test_stale_base_quote_ledger_and_assessment_are_rejected(self):
        changes=[lambda b:b.update(observed_at_ms=CUTOFF), lambda b:b.update(decision_time_ms=CUTOFF-HOUR),
                 lambda b:b["daily_prerequisite_ledger"].update(cutoff_ms=CUTOFF-HOUR),
                 lambda b:b["daily_prerequisite_ledger"].update(context_known_at_ms=PERMISSION+DAY),
                 lambda b:b["prerequisite_majority"]["counts"].update(long=2),
                 lambda b:b["prerequisite_majority_guard"]["original_execution_condition"].update(observed_price=100.28),
                 lambda b:b["prerequisite_majority_guard"]["original_execution_condition"]["entry_zone"].update(upper=101),
                 lambda b:b["setup_expiry"].update(deadline_ms=PERMISSION+31*HOUR)]
        for mutate in changes:
            with self.assertRaises(ValueError):
                run_fixture(change=lambda d,h,b,e:mutate(b))

    def test_zero_or_strict_daily_majority_never_overridden(self):
        for facts in ([],[dict(prerequisite_id="short_only",direction="short",confirmed=True,known_at_ms=PERMISSION)]):
            def change(d,h,b,e):
                b["daily_prerequisite_ledger"]["facts"]=facts
                b["prerequisite_majority"]=count_prerequisites(facts,PERMISSION)
            self.assertEqual(run_fixture(change=change)["action"],"wait")

    def test_expiry_keeps_original_clock_and_suppresses_at_deadline(self):
        d,h,b,event=fixture()
        deadline=PERMISSION+30*HOUR
        b.update(decision_time_ms=deadline,observed_at_ms=deadline)
        b["setup_expiry"].update(observed_at_ms=deadline)
        event["observed_at_ms"]=deadline
        result=apply_full_h1_zone_tie(b,d,h,100,deadline,PERMISSION-DAY,price_event=event)
        self.assertEqual(result["action"],"wait")
        self.assertTrue(result["setup_expiry"]["expired"])
        self.assertEqual(result["setup_expiry"]["deadline_ms"],deadline)

    def test_one_cycle_emits_once(self):
        result=run_fixture()
        first,memory=consume_once(result,None)
        second,_=consume_once(result,memory)
        self.assertEqual(first["action"],"long")
        self.assertEqual(second["action"],"wait")
        self.assertTrue(second["duplicate_signal_suppressed"])


class FullH1ZoneTieHistoricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cls.cases={c["scenario_id"]:c for c in load_prepared_cases(COLLECTION)[0] if c["scenario_id"] in (260,307)}
        cls.hist={sid:[load_case_history(COLLECTION,c,tf) for tf in ("daily","hourly")] for sid,c in cls.cases.items()}
        cls.stage=COLLECTION/"training/direction_entry_260_307_20261007"
        cls.model=json.loads((COLLECTION/"training/unified_setup_candidate/model.json").read_text(encoding="utf8"))
        cls.reviews=json.loads((cls.stage/"review_inputs.json").read_text(encoding="utf8"))
        cls.bounds260=json.loads((cls.stage/"case260_diagnostic.json").read_text(encoding="utf8"))["level_bounds"]

    def test_real_260_author_approved_0601_zone(self):
        c=self.cases[260]
        args=(*self.hist[260],c["level"],1745128800000,c["signal_d1_open_time_ms"],self.model)
        kwargs=dict(level_bounds=self.bounds260,price_event=dict(price=13.035,observed_at_ms=1745128860000),
                    market_symbol=c["market_symbol"],market_category=c["market_category"])
        previous=predict_with_reviewed_reverse_lp_atr(*args,**kwargs)
        result=predict_with_full_h1_zone_tie(*args,**kwargs)
        self.assertEqual(previous["action"],"wait")
        self.assertEqual(result["action"],"long")
        self.assertEqual(result["daily_tie_H1_zone_confirmation"]["known_at_ms"],1745128800000)
        for key in ("setup_cycle","setup_expiry","daily_prerequisite_ledger","prerequisite_majority"):
            self.assertEqual(result[key],previous[key])

    def test_real_307_short_and_reviewed_long_unchanged(self):
        c=self.cases[307]
        review=self.reviews["307"]
        for cutoff,at,price in ((1745118000000,1745119800000,297.87),(1745128800000,1745128860000,305.42)):
            args=(*self.hist[307],c["level"],cutoff,c["signal_d1_open_time_ms"],self.model)
            kwargs=dict(reverse_lp_atr_review=review,level_bounds=review["level_bounds"],
                price_event=dict(price=price,observed_at_ms=at),market_symbol=c["market_symbol"],market_category=c["market_category"])
            previous=predict_with_reviewed_reverse_lp_atr(*args,**kwargs)
            self.assertEqual(predict_with_full_h1_zone_tie(*args,**kwargs),previous)
            self.assertEqual(previous["action"],"short" if price<300 else "long")


if __name__=="__main__":
    unittest.main()
