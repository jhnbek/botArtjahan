from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.whole_approach_pipeline import (
    FEATURE_NAMES, SCHEMA, confirmed_approach_gate, entry_features, predict_entry, trajectory,
)
from knowledge_bot.train_whole_approach_candidate import train


def bars(closes):
    result = []
    previous = closes[0]
    for i, close in enumerate(closes):
        result.append(dict(open_time_ms=i*HOUR, close_time_ms=(i+1)*HOUR,
                           open=previous, high=max(previous, close)+.5,
                           low=min(previous, close)-.5, close=close))
        previous = close
    return result


def model(bias=1.):
    return dict(feature_schema=SCHEMA, feature_names=list(FEATURE_NAMES),
                mean=[0.]*len(FEATURE_NAMES), scale=[1.]*len(FEATURE_NAMES),
                weights=[0.]*len(FEATURE_NAMES), bias=bias,
                automatic_order_execution_allowed=False)


class WholeApproachPipelineTests(unittest.TestCase):
    def test_one_large_move_and_two_moves_have_same_gate(self):
        for closes in ([100.]*16+[102.2], [100.]*16+[101.1, 102.2]):
            h = bars(closes)
            evidence = dict(origin_time_ms=16*HOUR, known_at_ms=16*HOUR,
                            origin_price=100., uninterrupted_confirmed=True,
                            qualified_repeat_known_at_ms=None)
            prediction = predict_entry(h, 102.2, len(h)*HOUR, 16*HOUR, 'long', model(), evidence=evidence)
            self.assertGreater(prediction['raw_entry_score'], 0)
            self.assertFalse(prediction['predicts_entry'])
            self.assertAlmostEqual(prediction['approach_gate']['rule']['initial_distance_to_level_atr'], 2.2)

    def test_short_residual_and_new_bar_do_not_reset_gate_origin(self):
        h = bars([100.]*16+[101.1, 101.72])
        evidence = dict(origin_time_ms=16*HOUR, known_at_ms=16*HOUR, origin_price=100.,
                        uninterrupted_confirmed=True, qualified_repeat_known_at_ms=None)
        gate = confirmed_approach_gate(h, 102.2, 18*HOUR, 'long', evidence)
        self.assertTrue(gate['blocked'])
        self.assertAlmostEqual(gate['rule']['remaining_distance_to_level_atr'], .48)
        self.assertEqual(gate['rule']['approach_origin_price'], 100.)

    def test_crossing_memory_survives_new_green_run_and_is_not_repeat_permission(self):
        h = bars([100.]*16+[101.1, 102.3, 101.8, 101.9])
        features, audit = trajectory(h, 102.2, 20*HOUR, 16*HOUR, 'long')
        self.assertAlmostEqual(features['last_cross_origin_distance_atr'], 2.2)
        self.assertAlmostEqual(audit['retained_crossing_origin']['origin_price'], 100.)
        self.assertEqual(features['returned_after_cross'], 1.)
        self.assertIsNone(audit['repeated_setup_qualified'])
        self.assertIsNone(audit['author_rule']['first_breakout_permitted'])

    def test_wick_crosses_are_not_counted_as_closed_crosses(self):
        h = bars([100.]*16+[101., 101.1])
        for b in h[-2:]:
            b['high'] = 103.
        features, audit = trajectory(h, 102.2, 18*HOUR, 16*HOUR, 'long')
        self.assertEqual(features['closed_crossings_since_d1'], 0)
        self.assertIsNone(audit['repeated_setup_qualified'])

    def test_future_ohlc_does_not_change_features_or_predictions(self):
        h = bars([100.]*16+[101., 102., 103.])
        before = predict_entry(h, 102.2, 18*HOUR, 16*HOUR, 'long', model())
        changed = deepcopy(h)
        changed[-1].update(open=-1, high=float('inf'), low=-1, close=float('nan'))
        self.assertEqual(before, predict_entry(changed, 102.2, 18*HOUR, 16*HOUR, 'long', model()))

    def test_run_origin_is_not_lost_when_older_than_eighty_bars(self):
        h = bars([100.]*16+[100.+i*.01 for i in range(1, 101)])
        _, audit = trajectory(h, 102.2, len(h)*HOUR, 16*HOUR, 'long')
        self.assertEqual(audit['current_close_run']['origin_price'], 100.)
        self.assertEqual(audit['current_close_run']['origin_time_ms'], 16*HOUR)

    def test_future_or_unbound_evidence_is_rejected(self):
        h = bars([100.]*16+[101., 102.])
        evidence = dict(origin_time_ms=16*HOUR, known_at_ms=16*HOUR, origin_price=100.,
                        uninterrupted_confirmed=True, qualified_repeat_known_at_ms=None)
        for delta in ({'known_at_ms': 19*HOUR}, {'origin_price': 99.},
                      {'qualified_repeat_known_at_ms': 19*HOUR}):
            with self.assertRaises(ValueError):
                confirmed_approach_gate(h, 102.2, 18*HOUR, 'long', {**evidence, **delta})

    def test_qualified_repeat_is_explicit_not_inferred_from_touch_count(self):
        h = bars([100.]*16+[102.3, 101.8, 102.4])
        evidence = dict(origin_time_ms=16*HOUR, known_at_ms=16*HOUR, origin_price=100.,
                        uninterrupted_confirmed=True, qualified_repeat_known_at_ms=None)
        self.assertTrue(confirmed_approach_gate(h, 102.2, 19*HOUR, 'long', evidence)['blocked'])
        evidence['qualified_repeat_known_at_ms'] = 19*HOUR
        gate = confirmed_approach_gate(h, 102.2, 19*HOUR, 'long', evidence)
        self.assertFalse(gate['blocked'])
        self.assertEqual(gate['status'], 'qualified_repeat_observed')

    def test_undefined_interval_is_not_converted_into_hard_rule(self):
        h = bars([100.]*16+[100.2])
        evidence = dict(origin_time_ms=16*HOUR, known_at_ms=16*HOUR, origin_price=100.,
                        uninterrupted_confirmed=True, qualified_repeat_known_at_ms=None)
        gate = confirmed_approach_gate(h, 100.75, 17*HOUR, 'long', evidence)
        self.assertFalse(gate['blocked'])
        self.assertIsNone(gate['rule']['first_breakout_permitted'])
        self.assertEqual(confirmed_approach_gate(h, 100.75, 17*HOUR, 'short', evidence)['status'],
                         'long_rule_not_applicable')

    def test_full_bar_includes_wicks(self):
        h = bars([100.]*16+[101.])
        f, _ = entry_features(h, 100.5, 17*HOUR, 16*HOUR, 'long')
        self.assertEqual(f['full_bar_beyond'], 0.)
        h.append(dict(open_time_ms=17*HOUR, close_time_ms=18*HOUR, open=101., high=102., low=100.6, close=101.5))
        f, _ = entry_features(h, 100.5, 18*HOUR, 16*HOUR, 'long')
        self.assertEqual(f['full_bar_beyond'], 1.)

    def test_test_values_and_labels_cannot_change_fit_or_selection(self):
        rows = []
        for i in range(12):
            states = [dict.fromkeys(FEATURE_NAMES, 0.), dict.fromkeys(FEATURE_NAMES, 0.)]
            states[0]['full_bar_beyond'] = -.1*(i+1)
            states[1]['full_bar_beyond'] = .1*(i+1)
            rows.append(dict(scenario_id=i, group=str(i//4), split=('train','validation','test')[i//4], states=states))
        before, report = train(rows)
        changed = deepcopy(rows)
        for r in changed[8:]:
            r['states'] = [dict.fromkeys(FEATURE_NAMES, 1e6)]
        after, other = train(changed)
        self.assertEqual(before, after)
        self.assertEqual(report['validation_search'], other['validation_search'])
        changed[-1]['group'] = rows[0]['group']
        with self.assertRaisesRegex(ValueError, 'group_leakage'):
            train(changed)


if __name__ == '__main__':
    unittest.main()
