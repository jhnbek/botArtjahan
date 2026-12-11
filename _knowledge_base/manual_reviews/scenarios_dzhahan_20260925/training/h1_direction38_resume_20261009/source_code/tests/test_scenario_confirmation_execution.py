import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_full_bar_confirmation import (
    SETUP, evaluate_confirmation_execution, evaluate_full_bar_confirmation,
)
from knowledge_bot.whole_approach_pipeline import predict_entry
from tests.test_scenario_breakout_state import append
from tests.test_scenario_full_bar_confirmation import approach_and_confirmation, reflected
from tests.test_whole_approach_pipeline import model


PROXIMITY = 'wait_for_level_proximity'


def confirmation(h, *, direction='long', level=102., level_bounds=None):
    return evaluate_full_bar_confirmation(h, level, len(h)*HOUR, 16*HOUR, direction,
                                          level_bounds=level_bounds)


def prediction(h, *, policy=PROXIMITY, price_event=None):
    frozen = model(-10.)
    frozen.update(entry_setup=SETUP, execution_policy=policy)
    return predict_entry(h, 102., len(h)*HOUR, 16*HOUR, 'long', frozen,
                         price_event=price_event)


class ConfirmationExecutionTests(unittest.TestCase):
    def test_default_immediate_policy_signals_only_at_confirmation_close(self):
        h = approach_and_confirmation()
        current = evaluate_confirmation_execution(confirmation(h))
        self.assertTrue(current['trigger_met'])
        self.assertTrue(current['setup_confirmed'])
        self.assertEqual(current['confirmation_known_at_ms'], 20*HOUR)
        self.assertFalse(current['exact_fill_assumed'])
        append(h, 102.5, 102.8, 102.3, 102.6)
        later = evaluate_confirmation_execution(confirmation(h))
        self.assertFalse(later['trigger_met'])

    def test_immediate_policy_rejects_external_price_event(self):
        event = dict(price=102.255, observed_at_ms=20*HOUR+100)
        with self.assertRaises(ValueError):
            evaluate_confirmation_execution(confirmation(approach_and_confirmation()),
                                            price_event=event)
        with self.assertRaises(ValueError):
            prediction(approach_and_confirmation(), policy='immediate_close', price_event=event)

    def test_proximity_waits_after_confirmation_and_accepts_later_observed_price(self):
        h = approach_and_confirmation()
        for _ in range(2):
            state = confirmation(h)
            waiting = evaluate_confirmation_execution(state, policy=PROXIMITY)
            self.assertTrue(waiting['setup_confirmed'])
            self.assertFalse(waiting['trigger_met'])
            self.assertEqual(waiting['confirmation_known_at_ms'], 20*HOUR)
            event = dict(price=102.255, observed_at_ms=len(h)*HOUR+100)
            observed = evaluate_confirmation_execution(state, policy=PROXIMITY, price_event=event)
            self.assertTrue(observed['trigger_met'])
            self.assertFalse(observed['exact_fill_assumed'])
            append(h, 102.5, 102.8, 102.3, 102.6)

    def test_observed_zone_boundaries_are_inclusive_and_short_is_mirrored(self):
        original = approach_and_confirmation()
        for direction in ('long', 'short'):
            h = original if direction == 'long' else reflected(original)
            level = 102. if direction == 'long' else 98.
            lower = level*1.002 if direction == 'long' else level*(1-.003)
            upper = level*1.003 if direction == 'long' else level*(1-.002)
            state = confirmation(h, direction=direction, level=level)
            for price, expected in ((lower, True), (upper, True),
                                    ((lower+upper)/2, True), (lower-.00001, False),
                                    (upper+.00001, False)):
                with self.subTest(direction=direction, price=price):
                    out = evaluate_confirmation_execution(
                        state, policy=PROXIMITY,
                        price_event=dict(price=price, observed_at_ms=20*HOUR))
                    self.assertEqual(out['trigger_met'], expected)
                    self.assertAlmostEqual(out['entry_zone']['lower'], lower)
                    self.assertAlmostEqual(out['entry_zone']['upper'], upper)
                    self.assertEqual(out['entry_zone']['min_distance_fraction'], .002)
                    self.assertEqual(out['entry_zone']['max_distance_fraction'], .003)

    def test_confirmation_close_already_in_zone_needs_no_fabricated_price_event(self):
        h = approach_and_confirmation()
        h[-1]['close'] = 102.25
        out = evaluate_confirmation_execution(confirmation(h), policy=PROXIMITY)
        self.assertTrue(out['trigger_met'])
        self.assertFalse(out['exact_fill_assumed'])
        append(h, 102.25, 102.5, 102.15, 102.25)
        later = evaluate_confirmation_execution(confirmation(h), policy=PROXIMITY)
        self.assertFalse(later['trigger_met'])

    def test_price_event_requires_current_closed_history_and_valid_price(self):
        state = confirmation(approach_and_confirmation())
        for event in (
            dict(price=102.255, observed_at_ms=20*HOUR-1),
            dict(price=102.255, observed_at_ms=21*HOUR),
            dict(price=0., observed_at_ms=20*HOUR),
            dict(price=float('nan'), observed_at_ms=20*HOUR),
            dict(price=float('inf'), observed_at_ms=20*HOUR),
        ):
            with self.subTest(event=event):
                with self.assertRaises(ValueError):
                    evaluate_confirmation_execution(state, policy=PROXIMITY, price_event=event)

    def test_price_in_zone_before_confirmation_is_not_armed(self):
        h = approach_and_confirmation()[:19]
        out = evaluate_confirmation_execution(
            confirmation(h), policy=PROXIMITY,
            price_event=dict(price=102.255, observed_at_ms=19*HOUR+100))
        self.assertFalse(out['setup_confirmed'])
        self.assertFalse(out['trigger_met'])

    def test_later_close_at_band_edge_invalidates_waiting_confirmation(self):
        for direction in ('long', 'short'):
            h = approach_and_confirmation()
            append(h, 102.5, 102.7, 102.05, 102.1)
            level, bounds = 102., [101.9, 102.1]
            if direction == 'short':
                h = reflected(h)
                level, bounds = 98., [97.9, 98.1]
            with self.subTest(direction=direction):
                state = confirmation(h, direction=direction, level=level, level_bounds=bounds)
                self.assertIsNone(state['active_confirmation'])
                price = level*1.0025 if direction == 'long' else level*(1-.0025)
                out = evaluate_confirmation_execution(
                    state, policy=PROXIMITY,
                    price_event=dict(price=price, observed_at_ms=len(h)*HOUR+100))
                self.assertFalse(out['setup_confirmed'])
                self.assertFalse(out['trigger_met'])

    def test_pipeline_separates_active_readiness_from_observed_execution(self):
        h = approach_and_confirmation()
        for _ in range(2):
            waiting = prediction(h)
            self.assertLess(waiting['raw_entry_score'], 0.)
            self.assertTrue(waiting['predicts_entry_window_readiness'])
            self.assertFalse(waiting['execution_signal'])
            observed = prediction(h, price_event=dict(price=102.255,
                                                       observed_at_ms=len(h)*HOUR+100))
            self.assertTrue(observed['execution_signal'])
            self.assertFalse(observed['exact_fill_assumed'])
            self.assertFalse(observed['automatic_order_execution_allowed'])
            append(h, 102.5, 102.8, 102.3, 102.6)


if __name__ == '__main__':
    unittest.main()
