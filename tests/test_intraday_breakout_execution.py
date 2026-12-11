import math
import unittest
from unittest.mock import patch

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_full_bar_confirmation import evaluate_confirmation_execution
from knowledge_bot.scenario_intraday_breakout import (
    BREAKOUT_SETUPS,
    apply_breakout_entry_distance,
    apply_intraday_breakout,
    apply_observed_intraday_crossing,
)


class BreakoutPriceTests(unittest.TestCase):
    def decision(self, side, setup='full_bar_confirmation', **extra):
        return dict(action=side, selected_setup=setup, execution_signal=True,
                    execution_condition={'trigger':'full_closed_H1'}, **extra)

    def test_exact_limit_is_inclusive_and_one_tick_further_is_rejected(self):
        for side, boundary, beyond in [('long', 100.3, math.inf), ('short', 99.7, -math.inf)]:
            for setup in BREAKOUT_SETUPS:
                base = self.decision(side, setup)
                for price, allowed in ((boundary, True), (math.nextafter(boundary, beyond), False)):
                    with self.subTest(side=side, setup=setup, price=price):
                        result = apply_breakout_entry_distance(base, [], 100, DAY,
                                    price_event={'observed_at_ms': DAY+60000, 'price':price})
                        self.assertEqual(result['execution_signal'], allowed)
                        if not allowed:
                            self.assertEqual(result['action'], 'wait')
                            self.assertTrue(result['execution_condition']['setup_confirmed'])

    def test_only_the_observed_price_or_this_completed_hour_can_be_used(self):
        base = self.decision('short')
        bars = [dict(close_time_ms=DAY, close=99.5, high=100),
                dict(close_time_ms=DAY+HOUR, close=99.8)]
        self.assertFalse(apply_breakout_entry_distance(base,bars,100,DAY)['execution_signal'])
        event = dict(observed_at_ms=DAY+60000,price=99.77)
        self.assertIs(apply_breakout_entry_distance(base,bars,100,DAY,price_event=event),base)
        waited = {**base, 'action':'wait','execution_signal':False}
        self.assertIs(apply_breakout_entry_distance(waited,bars,100,DAY,price_event=event),waited)
        lp = self.decision('short','daily_false_breakout')
        self.assertIs(apply_breakout_entry_distance(lp,bars,100,DAY),lp)

    def test_return_to_exact_zone_boundary_triggers_the_H1_route(self):
        for side, price in (('long',100.3),('short',99.7)):
            state = dict(direction=side, level=100, decision_time_ms=DAY, confirmation_event=None,
                         active_confirmation={'known_at_ms':DAY-HOUR})
            result = evaluate_confirmation_execution(state, policy='wait_for_level_proximity',
                         price_event={'price':price,'observed_at_ms':DAY+60000})
            self.assertTrue(result['trigger_met'])


class IntradayCrossingTests(unittest.TestCase):
    @staticmethod
    def ready(side):
        return dict(action='wait',selected_setup='learned_incoming_breakout',predicted_direction=side,
                    reason='joint_model_entry_readiness',setup_expiry={'active':True},execution_signal=False)

    def cross(self, base, previous, price, *, cutoff=DAY+HOUR, blocked=False, bounds=None):
        state = dict(blocked=blocked,trigger_armed=not blocked)
        event = dict(price=price,observed_at_ms=cutoff+60000)
        if previous is not None:
            event['previous_price'] = previous
        with patch('knowledge_bot.scenario_intraday_breakout.replay_breakout_state', return_value=state):
            return apply_observed_intraday_crossing(base, [], 100, cutoff, 0,
                        price_event=event, level_bounds=bounds)

    def test_observed_crossing_in_both_directions_at_a_live_session(self):
        for side, sign in [('short',-1),('long',1)]:
            base = self.ready(side)
            for previous, current, expected in [(0,.1,True), (.02,.03,True),(-.1,.02,False),
                                               (-.1,0,False),(.04,.1,False),(.05,-.2,False)]:
                with self.subTest(side=side,previous=previous,current=current):
                    result = self.cross(base, 100+sign*previous,100+sign*current)
                    self.assertEqual(result['execution_signal'],expected)
                    if expected:
                        self.assertEqual(result['action'],side)
                        self.assertEqual(result['execution_condition']['observed_at_ms'],DAY+HOUR+60000)

    def test_existing_restrictions_and_outer_band_still_apply(self):
        base = self.ready('long')
        for change in (dict(setup_expiry={'active':False}),dict(chosen_direction='short'),
                       dict(duplicate_signal_suppressed=True),dict(selected_setup='wait'),
                       dict(prerequisite_majority_guard={'blocked_existing_signal':True})):
            restricted = {**base,**change}
            self.assertIs(self.cross(restricted,99.9,100.1),restricted)
        self.assertIs(self.cross(base,99.9,100.1,blocked=True),base)
        self.assertIs(self.cross(base,None,100.1),base)
        self.assertIs(self.cross(base,99.9,100.1,cutoff=DAY-HOUR),base)
        self.assertTrue(self.cross(base,99.9,100.1,cutoff=2*DAY)['execution_signal'])
        self.assertIs(self.cross(base,99.9,100.1,bounds=(99.8,100.2)),base)
        self.assertTrue(self.cross(base,100.1,100.22,bounds=(99.8,100.2))['execution_signal'])

    def test_return_hours_after_a_distant_daily_continuation_confirmation(self):
        cutoff = DAY+2*HOUR
        for side, sign in [('long',1),('short',-1)]:
            far = 100+sign*1.1
            bars = [dict(open_time_ms=i*HOUR, close_time_ms=(i+1)*HOUR,
                         open=far, close=far, low=far-.1, high=far+.1) for i in range(26)]
            known = DAY
            condition = dict(applies=True, setup_ready=True, direction=side, full_H1_known_at_ms=known)
            base = dict(selected_setup='daily_breakout_continuation', predicted_direction=side, action='wait',
                        reason='wait_full_H1_or_one_H1_ATR', setup_expiry={'active':True,'setup_known_at_ms':DAY},
                        execution_signal=False, execution_condition=condition)
            def decide(b, price):
                return apply_intraday_breakout(b, bars, 100, cutoff, 0,
                           price_event={'observed_at_ms':cutoff+60000,'price':price})
            hit = decide(base,100+sign*.25)
            self.assertTrue(hit['execution_signal'])
            self.assertEqual(hit['execution_condition']['confirmation_known_at_ms'],known)
            self.assertEqual(hit['setup_expiry']['deadline_ms'],DAY+30*HOUR)
            self.assertIs(decide(base,100-sign*.25),base)
            self.assertIs(decide(base,far),base)
            cancelled = {**base,'reason':'D1_breakout_side_lost'}
            self.assertIs(decide(cancelled,100+sign*.25),cancelled)
