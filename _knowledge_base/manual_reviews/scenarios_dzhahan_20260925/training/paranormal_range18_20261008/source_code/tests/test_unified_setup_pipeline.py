"""The unified decision must remain causal and distinguish setup from execution."""
from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.unified_setup_pipeline import (
    CLASSES, FEATURE_NAMES, SCHEMA, action_probabilities, build_inputs,
    predict_unified, route_action,
)
from tests.test_scenario_breakout_state import append
from tests.test_scenario_full_bar_confirmation import approach_and_confirmation, reflected
from tests.test_whole_approach_pipeline import bars


SIGNAL = 19*DAY
DAILY_CLOSE = SIGNAL+DAY


def histories(hourly, side='long'):
    """Place an independently specified H1 path after a closed daily signal."""
    h = deepcopy(hourly if side == 'long' else reflected(hourly))
    shift = DAILY_CLOSE-16*HOUR
    for b in h:
        b['open_time_ms'] += shift
        b['close_time_ms'] += shift
    d = [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
              open=100., high=102., low=98., close=100.) for i in range(20)]
    return d, h, 102. if side == 'long' else 98.


def frozen(side='long', wait=False):
    n = len(FEATURE_NAMES)
    bias = [4. if wait else -4., -1., -1.]
    bias[CLASSES.index(side)] = 1.
    return dict(feature_schema=SCHEMA, feature_names=list(FEATURE_NAMES),
                classes=list(CLASSES), mean=[0.]*n, scale=[1.]*n,
                weights=[[0.]*len(CLASSES) for _ in range(n)], bias=bias,
                research_only=True, automatic_order_execution_allowed=False)


def decision(hourly, side='long', *, wait=False, price_event=None, cutoff=None):
    daily, h, level = histories(hourly, side)
    cutoff = h[-1]['close_time_ms'] if cutoff is None else cutoff
    return predict_unified(daily, h, level, cutoff, SIGNAL, frozen(side, wait),
                           price_event=price_event)


class UnifiedSetupPipelineTests(unittest.TestCase):
    def test_closed_confirmation_releases_learned_wait_in_both_directions(self):
        h = approach_and_confirmation()
        # At the close the entire counterbar is beyond the level, despite
        # having a small body and despite the classifier preferring WAIT.
        h[-1].update(low=102.1, close=102.25)
        for side in ('long', 'short'):
            with self.subTest(side=side):
                out = decision(h, side, wait=True)
                self.assertEqual(out['learned_action'], 'wait')
                self.assertEqual(out['predicted_direction'], side)
                self.assertEqual(out['selected_setup'], 'full_bar_confirmation')
                self.assertTrue(out['predicts_entry_window_readiness'])
                self.assertTrue(out['execution_signal'])
                self.assertEqual(out['execution_policy'], 'immediate_close')
                self.assertFalse(out['exact_fill_assumed'])
                self.assertFalse(out['automatic_order_execution_allowed'])

    def test_distant_confirmation_waits_for_observed_zone_without_next_bar_close(self):
        h = approach_and_confirmation()
        for side in ('long', 'short'):
            with self.subTest(side=side):
                daily, actual, level = histories(h, side)
                cut = actual[-1]['close_time_ms']
                sign = 1 if side == 'long' else -1
                out = decision(h, side, wait=True)
                self.assertTrue(out['predicts_entry'])
                self.assertFalse(out['execution_signal'])
                self.assertEqual(out['execution_policy'], 'wait_for_level_proximity')
                for fraction, expected in ((.004, False), (.0025, True)):
                    quote = dict(price=level*(1+sign*fraction), observed_at_ms=cut+12345)
                    observed = predict_unified(daily, actual, level, cut, SIGNAL,
                                               frozen(side, wait=True), price_event=quote)
                    self.assertEqual(observed['execution_signal'], expected)
                    self.assertEqual(observed['execution_trigger']['observed_at_ms'], cut+12345)
                    self.assertFalse(observed['exact_fill_assumed'])

    def test_extended_first_breakout_is_not_released_by_large_learned_entry_probability(self):
        h = approach_and_confirmation()[:19]
        for side in ('long', 'short'):
            with self.subTest(side=side):
                out = decision(h, side)
                self.assertEqual(out['learned_action'], side)
                self.assertFalse(out['predicts_entry'])
                self.assertFalse(out['execution_signal'])
                self.assertEqual(out['reason'], 'extended_first_breakout_just_closed')
                pending = decision(h[:18], side)
                self.assertFalse(pending['predicts_entry'])
                self.assertEqual(pending['reason'], 'incoming_extended_approach_or_chop_not_released')

    def test_unclosed_confirmation_cannot_release_the_first_breakout(self):
        h = approach_and_confirmation()
        d, actual, level = histories(h)
        cut = actual[-2]['close_time_ms']
        out = predict_unified(d, actual, level, cut, SIGNAL, frozen())
        self.assertEqual(out, predict_unified(d, actual[:-1], level, cut, SIGNAL, frozen()))
        self.assertFalse(out['predicts_entry'])

    def test_confirmation_requires_wick_clearance_and_agreement_with_model_side(self):
        h = approach_and_confirmation()
        h[-1].update(low=102.1, close=102.25)
        daily, actual, level = histories(h)
        cut = actual[-1]['close_time_ms']
        touches_band = predict_unified(daily, actual, level, cut, SIGNAL, frozen(wait=True),
                                        level_bounds=[101.9, 102.1])
        self.assertFalse(touches_band['predicts_entry'])
        agrees = predict_unified(daily, actual, level, cut, SIGNAL, frozen(wait=True))
        self.assertTrue(agrees['predicts_entry'])
        disagrees = predict_unified(daily, actual, level, cut, SIGNAL, frozen('short', wait=True))
        self.assertEqual(disagrees['predicted_direction'], 'short')
        self.assertFalse(disagrees['predicts_entry'])

    def test_later_direction_change_cannot_activate_a_rejected_old_confirmation(self):
        h = approach_and_confirmation()
        for side in ('long', 'short'):
            with self.subTest(side=side):
                daily, actual, level = histories(h, side)
                cut = actual[-1]['close_time_ms']
                # This frozen classifier prefers the opposite side at hour4,
                # then the confirmed side at hour5. WAIT wins at both times.
                model = frozen(side, wait=True)
                model['bias'] = [10., 0., 0.]
                model['bias'][CLASSES.index(side)] = -9.
                model['weights'][FEATURE_NAMES.index('hours_since_daily_close')][CLASSES.index(side)] = 2.
                rejected = predict_unified(daily, actual, level, cut, SIGNAL, model)
                self.assertNotEqual(rejected['predicted_direction'], side)
                self.assertFalse(rejected['predicts_entry'])
                later_h = deepcopy(h)
                append(later_h, 102.5, 102.6, 102.2, 102.4)
                daily, actual, level = histories(later_h, side)
                cut = actual[-1]['close_time_ms']
                _, snapshot = build_inputs(daily, actual, level, cut, SIGNAL)
                self.assertEqual(snapshot['confirmation_feature_snapshots'][side]['hours_since_daily_close'], 4.)
                quote = dict(price=level*(1.0025 if side == 'long' else .9975), observed_at_ms=cut+200)
                later = predict_unified(daily, actual, level, cut, SIGNAL, model, price_event=quote)
                self.assertEqual(later['predicted_direction'], side)
                self.assertEqual(later['learned_action'], 'wait')
                self.assertFalse(later['predicts_entry'])
                self.assertFalse(later['execution_signal'])

    def test_selected_confirmation_remains_available_for_a_later_observed_zone_entry(self):
        h = approach_and_confirmation()
        for side in ('long', 'short'):
            with self.subTest(side=side):
                initial = decision(h, side, wait=True)
                self.assertEqual(initial['selected_setup'], 'full_bar_confirmation')
                self.assertFalse(initial['execution_signal'])
                later_h = deepcopy(h)
                append(later_h, 102.5, 102.6, 102.2, 102.4)
                daily, actual, level = histories(later_h, side)
                cut = actual[-1]['close_time_ms']
                quote = dict(price=level*(1.0025 if side == 'long' else .9975), observed_at_ms=cut+200)
                later = predict_unified(daily, actual, level, cut, SIGNAL,
                                         frozen(side, wait=True), price_event=quote)
                self.assertEqual(later['learned_action'], 'wait')
                self.assertEqual(later['selected_setup'], 'full_bar_confirmation')
                self.assertTrue(later['predicts_entry'])
                self.assertTrue(later['execution_signal'])
                self.assertEqual(later['execution_trigger']['confirmation_known_at_ms'], cut-HOUR)
                self.assertEqual(later['execution_trigger']['observed_at_ms'], cut+200)
                self.assertFalse(later['exact_fill_assumed'])

    def test_qualifying_body_before_first_contact_selects_pullback_branch(self):
        h = bars([100.]*16+[102.])
        atr = closed_hourly_atr(h, len(h)*HOUR)['value']
        close = 102.-.5*atr
        append(h, 102., 102.2, close-.1, close)
        for side in ('long', 'short'):
            with self.subTest(side=side):
                daily, actual, _ = histories(h, side)
                level = 103.3 if side == 'long' else 96.7
                cut = actual[-1]['close_time_ms']
                _, snapshot = build_inputs(daily, actual, level, cut, SIGNAL)
                self.assertIsNone(snapshot['sides'][side]['approach']['first_contact'])
                out = predict_unified(daily, actual, level, cut, SIGNAL, frozen(side))
                self.assertEqual(out['selected_setup'], 'breakout_after_half_ATR_body')
                self.assertTrue(out['predicts_entry_window_readiness'])
                self.assertFalse(out['execution_signal'])

    def test_post_chop_readiness_requires_a_later_price_crossing_for_execution(self):
        h = bars([100.]*16+[102.2])
        append(h, 102.2, 102.3, 101.8, 101.99)
        append(h, 101.99, 101.99, 101.8, 101.9)
        for side in ('long', 'short'):
            with self.subTest(side=side):
                out = decision(h, side)
                self.assertEqual(out['selected_setup'], 'post_chop_retouch')
                self.assertTrue(out['predicts_entry'])
                self.assertFalse(out['execution_signal'])
                _, actual, level = histories(h, side)
                sign = 1 if side == 'long' else -1
                cut = actual[-1]['close_time_ms']
                quote = dict(previous_price=level-sign*.01, price=level,
                             observed_at_ms=cut+200)
                self.assertTrue(decision(h, side, price_event=quote)['execution_signal'])
                quote['price'] = level-sign*.001
                self.assertFalse(decision(h, side, price_event=quote)['execution_signal'])

    def test_no_post_daily_contact_is_not_a_global_veto_on_other_learned_patterns(self):
        # The direction is already beyond the level throughout available H1
        # history; no post-D1 incoming breakout belongs to this path.
        h = bars([104.]*18)
        for side in ('long', 'short'):
            with self.subTest(side=side):
                daily, actual, level = histories(h, side)
                _, snapshot = build_inputs(daily, actual, level, actual[-1]['close_time_ms'], SIGNAL)
                self.assertIsNone(snapshot['sides'][side]['approach']['first_contact'])
                self.assertFalse(snapshot['sides'][side]['approach']['trigger_armed'])
                out = decision(h, side)
                self.assertTrue(out['predicts_entry'])
                self.assertEqual(out['selected_setup'], 'learned_rejection_or_continuation_readiness')
                self.assertFalse(out['strategy_family_fully_identified'])
                self.assertFalse(out['execution_signal'])

    def test_future_daily_and_hourly_invalid_ohlc_cannot_change_inputs_or_predictions(self):
        daily, hourly, level = histories(approach_and_confirmation())
        cutoff = hourly[-1]['close_time_ms']
        before = build_inputs(daily, hourly, level, cutoff, SIGNAL)
        expected = predict_unified(daily, hourly, level, cutoff, SIGNAL, frozen(wait=True))
        future_d = deepcopy(daily)
        future_h = deepcopy(hourly)
        future_d.append(dict(open_time_ms=20*DAY, close_time_ms=21*DAY,
                             open=-1., high=float('inf'), low=-1., close=float('nan')))
        future_h.append(dict(open_time_ms=cutoff, close_time_ms=cutoff+HOUR,
                             open=-1., high=float('inf'), low=-1., close=float('nan')))
        self.assertEqual(before, build_inputs(future_d, future_h, level, cutoff, SIGNAL))
        self.assertEqual(expected, predict_unified(future_d, future_h, level, cutoff, SIGNAL, frozen(wait=True)))
        self.assertEqual(set(before[0]), set(FEATURE_NAMES))

    def test_inference_api_rejects_teacher_labels_and_scenario_identity(self):
        daily, hourly, level = histories(approach_and_confirmation())
        args = (daily, hourly, level, hourly[-1]['close_time_ms'], SIGNAL)
        for forbidden in ({'author_direction':'long'}, {'scenario_id':159}, {'entry_hour':20}):
            with self.subTest(forbidden=forbidden):
                with self.assertRaises(TypeError):
                    build_inputs(*args, **forbidden)
                with self.assertRaises(TypeError):
                    predict_unified(*args, frozen(), **forbidden)

    def test_softmax_is_finite_normalized_and_model_or_feature_schema_cannot_drift(self):
        features = dict.fromkeys(FEATURE_NAMES, 0.)
        model = frozen()
        model['bias'] = [10000., 10001., 9999.]
        probs = action_probabilities(features, model)
        self.assertAlmostEqual(sum(probs.values()), 1.)
        self.assertGreater(probs['short'], probs['wait'])
        self.assertGreater(probs['wait'], probs['long'])
        changes = [dict(feature_names=list(reversed(FEATURE_NAMES))),
                   dict(classes=['wait', 'long', 'short']),
                   dict(automatic_order_execution_allowed=True), dict(research_only=False),
                   dict(scale=[0.]*len(FEATURE_NAMES)), dict(bias=[0., 0.]),
                   dict(weights=[[float('nan')]*3 for _ in FEATURE_NAMES])]
        for change in changes:
            with self.subTest(change=list(change)):
                with self.assertRaises(ValueError):
                    action_probabilities(features, {**model, **change})
        for change in ({'author_direction':1.}, {FEATURE_NAMES[0]:float('inf')},
                       {FEATURE_NAMES[0]:True}):
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    action_probabilities({**features, **change}, model)

    def test_router_rejects_invalid_probabilities_and_stale_intrabar_observations(self):
        daily, h, level = histories(approach_and_confirmation())
        cut = h[-1]['close_time_ms']
        _, snapshot = build_inputs(daily, h, level, cut, SIGNAL)
        for probs in ({'wait':.1, 'short':.2, 'long':.3},
                      {'wait':-.1, 'short':.2, 'long':.9},
                      {'wait':float('nan'), 'short':.2, 'long':.8},
                      {'wait':.1, 'long':.9}):
            with self.subTest(probs=probs):
                with self.assertRaises(ValueError):
                    route_action(probs, snapshot)
        for observed_at in (cut-1, cut+HOUR):
            with self.subTest(observed_at=observed_at):
                with self.assertRaises(ValueError):
                    predict_unified(daily, h, level, cut, SIGNAL, frozen(wait=True),
                                    price_event=dict(price=level*1.0025, observed_at_ms=observed_at))


if __name__ == '__main__':
    unittest.main()
