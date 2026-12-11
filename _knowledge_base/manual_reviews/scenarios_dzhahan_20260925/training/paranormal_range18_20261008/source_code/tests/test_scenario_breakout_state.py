from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_breakout_state import RULE_VERSION, replay_breakout_state, observe_trigger
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.whole_approach_pipeline import predict_entry
from tests.test_whole_approach_pipeline import bars, model


def state(h, level=102., side='long'):
    return replay_breakout_state(h, level, len(h)*HOUR, 16*HOUR, side, pullback_measure='body')


def append(h, o, high, low, c):
    i = len(h)
    h.append(dict(open_time_ms=i*HOUR, close_time_ms=(i+1)*HOUR,
                  open=o, high=high, low=low, close=c))


class BreakoutStateTests(unittest.TestCase):
    def test_half_atr_opposite_body_before_first_breakout_permits_that_first_breakout(self):
        for side in ('long', 'short'):
            for multiplier in (.49, .5):
                h = bars([100.]*16+[102.])
                atr = closed_hourly_atr(h, len(h)*HOUR)['value']
                c = 102.-multiplier*atr
                append(h, 102., 102.2, c-.1, c)
                level = 103.3
                if side == 'short':
                    h = [{**b, 'open':200-b['open'], 'close':200-b['close'],
                          'high':200-b['low'], 'low':200-b['high']} for b in h]
                    level = 200-level
                with self.subTest(side=side, body_atr=multiplier):
                    before = state(h, level, side)
                    self.assertIsNone(before['first_contact'])
                    self.assertEqual(before['blocked'], multiplier < .5)
                    if side == 'long':
                        append(h, h[-1]['close'], level+.2, h[-1]['close']-.1, level+.1)
                    else:
                        append(h, h[-1]['close'], h[-1]['close']+.1, level-.2, level-.1)
                    after = state(h, level, side)
                    self.assertEqual(after['first_contact']['skipped'], multiplier < .5)

    def test_new_green_bars_and_small_red_body_keep_whole_approach(self):
        h = bars([100.]*16+[101.1, 101.8])
        original = state(h)
        append(h, 101.8, 102.1, 101.6, 101.7)
        after = state(h)
        self.assertEqual(after['approach_origin'], original['approach_origin'])
        self.assertTrue(after['blocked'])
        self.assertIsNone(after['qualifying_pullback'])
        self.assertEqual(after['first_contact']['initial_distance_atr'], 2.)

    def test_same_bar_pullback_permission_survives_its_new_approach_anchor(self):
        for side in ('long', 'short'):
            h = bars([100.]*16+[103., 102., 106.1])
            level = 106.
            if side == 'short':
                h = [{**b, 'open':200-b['open'], 'close':200-b['close'],
                      'high':200-b['low'], 'low':200-b['high']} for b in h]
                level = 200-level
            with self.subTest(side=side):
                before = state(h[:18], level, side)
                self.assertEqual(before['qualifying_pullback']['known_at_ms'], 18*HOUR)
                self.assertEqual(before['approach_origin']['time_ms'], 18*HOUR)
                self.assertFalse(before['blocked'])
                self.assertFalse(state(h, level, side)['first_contact']['skipped'])

    def test_new_approach_anchor_revokes_pullback_from_an_older_run(self):
        for side in ('long', 'short'):
            for later_close, established_by in ((101., 'opposite_bar_half_atr'),
                                                 (101.9, 'new_observed_approach_extreme')):
                h = bars([100.]*16+[103., 102., 102.2, later_close, 104., 106.1])
                level = 106.
                if side == 'short':
                    h = [{**b, 'open':200-b['open'], 'close':200-b['close'],
                          'high':200-b['low'], 'low':200-b['high']} for b in h]
                    level = 200-level
                with self.subTest(side=side, established_by=established_by):
                    prior = state(h[:18], level, side)
                    self.assertEqual(prior['qualifying_pullback']['known_at_ms'], 18*HOUR)
                    restarted = state(h[:20], level, side)
                    self.assertEqual(restarted['approach_origin']['time_ms'], 20*HOUR)
                    self.assertEqual(restarted['approach_origin']['established_by'], established_by)
                    self.assertIsNone(restarted['qualifying_pullback'])
                    self.assertTrue(restarted['blocked'])
                    self.assertTrue(state(h, level, side)['first_contact']['skipped'])

    def test_half_body_inclusive_and_wicks_cannot_replace_body(self):
        initial = bars([100.]*16+[102.2])
        atr = closed_hourly_atr(initial, len(initial)*HOUR)['value']
        for multiplier in (.49, .5, .51):
            h = deepcopy(initial)
            close = 102.2-multiplier*atr
            append(h, 102.2, 104., min(close, 99.), close)
            s = state(h)
            if multiplier < .5:
                self.assertIsNone(s['qualifying_pullback'])
                self.assertTrue(s['blocked'])
            else:
                self.assertIsNotNone(s['qualifying_pullback'])
                self.assertFalse(s['blocked'])
                self.assertAlmostEqual(s['qualifying_pullback']['magnitude_atr'], multiplier)

    def test_two_small_red_bodies_are_not_one_half_atr_bar(self):
        h = bars([100.]*16+[102.2])
        for _ in range(2):
            atr = closed_hourly_atr(h, len(h)*HOUR)['value']
            o = h[-1]['close']
            append(h, o, o+.1, o-.3*atr-.1, o-.3*atr)
        self.assertIsNone(state(h)['qualifying_pullback'])

    def test_new_chop_contact_revokes_old_permission_until_confirmation(self):
        h = bars([100.]*16+[102.2])
        atr = closed_hourly_atr(h, len(h)*HOUR)['value']
        close = 102.2-.6*atr
        append(h, 102.2, 102.3, close-.1, close)
        self.assertIsNotNone(state(h)['qualifying_pullback'])
        append(h, close, 102.1, close-.1, 101.99)
        s = state(h)
        self.assertTrue(s['chop_active'])
        self.assertTrue(s['blocked'])
        self.assertIsNone(s['qualifying_pullback'])

    def test_chop_ends_only_with_entire_bar_including_wicks_on_approach_side(self):
        h = bars([100.]*16+[102.2])
        append(h, 102.2, 102.3, 101.8, 101.99)
        self.assertTrue(state(h)['chop_active'])
        append(h, 101.99, 102., 101.8, 101.95)
        self.assertTrue(state(h)['chop_active'])
        append(h, 101.95, 101.99, 101.8, 101.9)
        s = state(h)
        self.assertFalse(s['chop_active'])
        self.assertTrue(s['repeat_touch_armed'])
        self.assertFalse(s['blocked'])

    def test_retouch_arming_is_not_execution_and_requires_causal_price_event(self):
        h = bars([100.]*16+[102.2])
        append(h, 102.2, 102.3, 101.8, 101.99)
        append(h, 101.99, 101.99, 101.8, 101.9)
        s = state(h)
        self.assertTrue(s['trigger_armed'])
        self.assertFalse(observe_trigger(s, previous_price=101.9, price=101.99,
                                        observed_at_ms=len(h)*HOUR+100)['trigger_met'])
        self.assertTrue(observe_trigger(s, previous_price=101.99, price=102.,
                                       observed_at_ms=len(h)*HOUR+200)['trigger_met'])
        with self.assertRaises(ValueError):
            observe_trigger(s, previous_price=101.99, price=102., observed_at_ms=(len(h)+1)*HOUR)

    def test_full_bar_after_chop_is_a_separate_existing_confirmation_setup(self):
        h = bars([100.]*16+[102.2])
        append(h, 102.2, 102.4, 102.1, 102.3)
        self.assertTrue(state(h)['blocked'])
        self.assertIsNone(state(h)['full_bar_confirmation_time_ms'])
        append(h, 102.3, 102.4, 101.9, 102.2)
        self.assertTrue(state(h)['chop_active'])
        append(h, 102.2, 102.4, 102.1, 102.3)
        s = state(h)
        self.assertFalse(s['blocked'])
        self.assertEqual(s['status'], 'closed_full_bar_confirmation')
        self.assertEqual(s['full_bar_confirmation_time_ms'], len(h)*HOUR)

    def test_unfinished_counterbar_does_not_release_first_breakout(self):
        h = bars([100.]*16+[102.2])
        cutoff = len(h)*HOUR
        before = state(h)
        append(h, 102.2, 102.4, 99., 99.5)
        after = replay_breakout_state(h, 102., cutoff, 16*HOUR, 'long', pullback_measure='body')
        self.assertEqual(before, after)
        h[-1].update(open=-1, high=float('inf'), low=-1, close=float('nan'))
        self.assertEqual(before, replay_breakout_state(h, 102., cutoff, 16*HOUR, 'long', pullback_measure='body'))

    def test_counterbar_cannot_authorize_its_own_earlier_first_touch(self):
        h = bars([100.]*16)
        append(h, 100., 101.9, 99.9, 101.8)
        append(h, 101.8, 102.3, 100., 100.2)
        s = state(h)
        self.assertTrue(s['first_contact']['skipped'])
        self.assertEqual(s['first_contact']['known_at_ms'], s['qualifying_pullback']['known_at_ms'])

    def test_short_is_exact_mirror_with_green_body_and_chop_end_above(self):
        h = bars([100.]*16+[102.2])
        append(h, 102.2, 102.3, 101.8, 101.99)
        append(h, 101.99, 101.99, 101.8, 101.9)
        mirrored = [{**b, 'open':200-b['open'], 'close':200-b['close'],
                     'high':200-b['low'], 'low':200-b['high']} for b in h]
        long, short = state(h), state(mirrored, 98., 'short')
        for key in ('blocked', 'status', 'repeat_touch_armed', 'trigger_armed', 'chop_active'):
            self.assertEqual(long[key], short[key])
        self.assertAlmostEqual(long['initial_distance_atr'], short['initial_distance_atr'])
        self.assertTrue(observe_trigger(short, previous_price=98.01, price=98.,
                                       observed_at_ms=len(h)*HOUR)['trigger_met'])

    def test_frozen_prediction_invokes_rule_even_with_positive_model_score(self):
        h = bars([100.]*16+[101.1, 101.8])
        m = model(10.)
        m['breakout_policy'] = {'pullback_measure':'body', 'version':RULE_VERSION}
        out = predict_entry(h, 102., len(h)*HOUR, 16*HOUR, 'long', m)
        self.assertGreater(out['raw_entry_score'], 0)
        self.assertTrue(out['automatic_approach_gate']['blocked'])
        self.assertFalse(out['predicts_entry'])
        self.assertFalse(out['execution_signal'])


if __name__ == '__main__':
    unittest.main()
