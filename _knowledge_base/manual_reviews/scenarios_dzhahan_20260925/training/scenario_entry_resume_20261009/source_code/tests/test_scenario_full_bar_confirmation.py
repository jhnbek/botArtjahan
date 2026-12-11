from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_full_bar_confirmation import SETUP, evaluate_full_bar_confirmation
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.whole_approach_pipeline import predict_entry
from tests.test_scenario_breakout_state import append
from tests.test_whole_approach_pipeline import bars, model


def approach_and_confirmation():
    h = bars([100.]*16)
    append(h, 100., 101.2, 99.9, 101.1)
    append(h, 101.1, 101.9, 101., 101.8)
    append(h, 101.8, 102.8, 101.7, 102.6)
    append(h, 102.6, 102.7, 102.2, 102.5)
    return h


def reflected(h):
    return [{**b, 'open':200-b['open'], 'close':200-b['close'],
             'high':200-b['low'], 'low':200-b['high']} for b in h]


def predict(h, *, direction='long', level=102., cutoff=None, level_bounds=None):
    frozen = model(-10.)
    frozen['entry_setup'] = SETUP
    return predict_entry(h, level, len(h)*HOUR if cutoff is None else cutoff,
                         16*HOUR, direction, frozen, level_bounds=level_bounds)


class FullBarConfirmationTests(unittest.TestCase):
    def test_small_counterbar_confirms_at_its_close_despite_negative_score(self):
        original = approach_and_confirmation()
        for direction in ('long', 'short'):
            h = original if direction == 'long' else reflected(original)
            level = 102. if direction == 'long' else 98.
            with self.subTest(direction=direction):
                atr = closed_hourly_atr(h, 19*HOUR)['value']
                self.assertLess(abs(h[-1]['close']-h[-1]['open']), .5*atr)
                out = predict(h, direction=direction, level=level)
                self.assertLess(out['raw_entry_score'], 0.)
                self.assertTrue(out['predicts_entry'])
                self.assertTrue(out['execution_signal'])
                self.assertEqual(out['execution_trigger']['known_at_ms'], 20*HOUR)
                self.assertEqual(out['execution_trigger']['breakout_known_at_ms'], 19*HOUR)
                self.assertEqual(out['execution_trigger']['observed_close'], h[-1]['close'])
                self.assertFalse(out['exact_fill_assumed'])
                self.assertFalse(out['automatic_order_execution_allowed'])

    def test_breakout_and_unclosed_confirmation_do_not_signal(self):
        h = approach_and_confirmation()
        for cutoff in (18*HOUR, 19*HOUR):
            with self.subTest(cutoff=cutoff):
                out = predict(h, cutoff=cutoff)
                self.assertFalse(out['predicts_entry'])
                self.assertFalse(out['execution_signal'])
                self.assertIsNone(out['execution_trigger'])
        self.assertEqual(predict(h, cutoff=19*HOUR), predict(h[:19]))

    def test_gap_breakout_is_not_its_own_full_bar_confirmation(self):
        h = bars([100.]*16)
        append(h, 102.3, 102.8, 102.1, 102.6)
        self.assertFalse(predict(h)['predicts_entry'])
        append(h, 102.6, 102.7, 102.2, 102.5)
        self.assertTrue(predict(h)['predicts_entry'])

    def test_confirming_bar_colour_is_not_required(self):
        for close in (102.5, 102.6, 102.65):
            h = approach_and_confirmation()
            h[-1]['close'] = close
            with self.subTest(close=close):
                self.assertTrue(predict(h)['predicts_entry'])

    def test_touching_wick_blocks_at_line_and_uncertainty_boundary(self):
        for direction in ('long', 'short'):
            for use_bounds in (False, True):
                h = approach_and_confirmation()
                level = 102.
                bounds = [101.9, 102.1] if use_bounds else None
                h[-1]['low'] = 102.1 if use_bounds else level
                if direction == 'short':
                    h = reflected(h)
                    level = 98.
                    bounds = [97.9, 98.1] if use_bounds else None
                with self.subTest(direction=direction, use_bounds=use_bounds):
                    out = predict(h, direction=direction, level=level, level_bounds=bounds)
                    self.assertFalse(out['predicts_entry'])
                    self.assertEqual(out['automatic_approach_gate']['status'],
                                     'waiting_for_full_bar_confirmation')
                    if direction == 'long':
                        h[-1]['low'] += .01
                    else:
                        h[-1]['high'] -= .01
                    self.assertTrue(predict(h, direction=direction, level=level,
                                            level_bounds=bounds)['predicts_entry'])

    def test_confirmation_signal_does_not_repeat_on_later_bars(self):
        h = approach_and_confirmation()
        self.assertTrue(predict(h)['execution_signal'])
        for _ in range(2):
            append(h, 102.5, 102.7, 102.3, 102.5)
            out = predict(h)
            self.assertFalse(out['predicts_entry'])
            self.assertFalse(out['execution_signal'])
            self.assertIsNone(out['execution_trigger'])
            self.assertEqual(len(out['automatic_approach_gate']['confirmed_events']), 1)

    def test_return_across_level_cancels_pending_breakout(self):
        h = approach_and_confirmation()[:19]
        append(h, 102.6, 102.7, 101.7, 101.9)
        out = predict(h)
        self.assertFalse(out['predicts_entry'])
        self.assertIsNone(out['automatic_approach_gate']['pending_breakout'])
        append(h, 102.3, 102.8, 102.1, 102.6)
        self.assertFalse(predict(h)['predicts_entry'])
        append(h, 102.6, 102.7, 102.2, 102.5)
        self.assertTrue(predict(h)['predicts_entry'])

    def test_future_ohlc_mutation_cannot_change_confirmation(self):
        h = approach_and_confirmation()
        for cutoff in (19*HOUR, 20*HOUR):
            before = predict(h, cutoff=cutoff)
            changed = deepcopy(h)
            if cutoff == 20*HOUR:
                append(changed, 102.5, 102.7, 102.3, 102.5)
            changed[-1].update(open=-1., high=float('inf'), low=-1., close=float('nan'))
            with self.subTest(cutoff=cutoff):
                self.assertEqual(before, predict(changed, cutoff=cutoff))

    def test_confirmation_api_does_not_accept_scenario_or_author_labels(self):
        h = approach_and_confirmation()
        for forbidden in ({'scenario_id':159}, {'author_direction':'long'}):
            with self.subTest(forbidden=forbidden):
                with self.assertRaises(TypeError):
                    evaluate_full_bar_confirmation(h, 102., 20*HOUR, 16*HOUR,
                                                   'long', **forbidden)


if __name__ == '__main__':
    unittest.main()
