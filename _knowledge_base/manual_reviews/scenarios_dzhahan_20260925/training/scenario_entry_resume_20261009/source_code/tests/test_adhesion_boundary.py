"""Causal geometry and honest training limits, not market accuracy tests."""
from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_adhesion_boundary import (
    describe_boundary_extension, fit_boundary_limit, score_boundary_extension,
)


class ForbiddenPriceAccess(dict):
    def get(self, key, default=None):
        if key in ('open', 'high', 'low', 'close', 'close_time_ms'):
            raise AssertionError('outside prices accessed')
        return super().get(key, default)

    def __getitem__(self, key):
        if key in ('open', 'high', 'low', 'close', 'close_time_ms'):
            raise AssertionError('outside prices accessed')
        return super().__getitem__(key)


class BoundaryDescriptionTests(unittest.TestCase):
    def setUp(self):
        self.start = 100 * HOUR
        self.prefix_end = 102 * HOUR
        self.bars = [dict(open_time_ms=i * HOUR, close_time_ms=(i + 1) * HOUR,
                          open=98., high=104., low=96., close=102., closed=True)
                     for i in range(70, 110)]
        self.bars[30].update(open=99., high=100., low=98., close=99.5)
        self.bars[31].update(open=99.5, high=100.5, low=98.5, close=100.)
        self.bars[32].update(open=100., high=101., low=97., close=99.)

    def describe(self, bars=None, **kwargs):
        return describe_boundary_extension(self.bars if bars is None else bars,
            100., self.start, self.prefix_end, **kwargs)

    def test_full_range_and_frozen_context_features_are_exact(self):
        result = self.describe()
        self.assertEqual(result['features'], {
            'range_over_prefix_max': 2., 'range_over_prefix_median': 2.,
            'union_span_over_prefix_span': 1.6,
            'union_span_expansion_over_prior24_median': .1875,
            'farthest_level_distance_over_prefix_max': 1.5,
            'range_over_prior24_median': .5,
        })
        self.assertEqual(result['prior24_median_range'], 8.)
        self.assertEqual(result['known_at_ms'], 103 * HOUR)
        self.assertEqual(result['prefix_bar_count'], 2)
        self.assertEqual(result['missing_features'], [])
        self.assertIsNone(result['adhesion_confirmed'])
        self.assertFalse(result['automatic_order_execution_allowed'])

    def test_prefix_can_have_one_bar_without_using_later_members(self):
        result = describe_boundary_extension(self.bars, 100., self.start, self.start + HOUR)
        self.assertEqual(result['prefix_bar_count'], 1)
        self.assertEqual(result['features']['range_over_prefix_max'], 1.)
        altered = deepcopy(self.bars)
        altered[32].update(open=1., high=10000., low=1., close=10000.)
        self.assertEqual(result, describe_boundary_extension(
            altered, 100., self.start, self.start + HOUR))

    def test_past_and_future_price_poison_and_cutoff_cannot_change_output(self):
        poisoned = [ForbiddenPriceAccess(bar) if bar['open_time_ms'] < 76 * HOUR
                    or bar['open_time_ms'] >= 103 * HOUR else bar for bar in self.bars]
        self.assertEqual(self.describe(), self.describe(poisoned, cutoff=1000 * HOUR))
        self.assertEqual(self.describe(), self.describe(self.bars[:33]))

    def test_shuffle_metadata_and_future_duplicates_are_irrelevant(self):
        bars = [dict(bar, volume=float('nan')) for bar in reversed(self.bars)]
        bars.extend([dict(self.bars[-1])])
        self.assertEqual(self.describe(), self.describe(bars))

    def test_full_range_features_ignore_body_and_require_no_level_contact(self):
        altered = deepcopy(self.bars)
        for bar in altered:
            bar.update(open=bar['high'], close=bar['low'])
        self.assertEqual(self.describe()['features'], self.describe(altered)['features'])
        # A group entirely below a line is still described, without touch gate.
        result = describe_boundary_extension(self.bars, 1000., self.start, self.prefix_end)
        self.assertEqual(result['features']['range_over_prefix_max'], 2.)
        self.assertIsNone(result['adhesion_confirmed'])

    def test_scale_translation_and_direction_mirror_invariance(self):
        expected = self.describe()['features']
        transforms = [(7., 0.), (1., 100.), (-1., 200.)]
        for factor, offset in transforms:
            altered = deepcopy(self.bars)
            for bar in altered:
                values = {key: offset + factor * bar[key] for key in ('open', 'high', 'low', 'close')}
                if factor < 0:
                    values['high'], values['low'] = values['low'], values['high']
                bar.update(values)
            result = describe_boundary_extension(altered, offset + factor * 100.,
                self.start, self.prefix_end)['features']
            for key, value in expected.items():
                with self.subTest(factor=factor, offset=offset, feature=key):
                    self.assertAlmostEqual(value, result[key])

    def test_flat_bars_produce_missing_ratios_never_synthetic_zeros(self):
        flat = [dict(bar, open=100., high=100., low=100., close=100.) for bar in self.bars]
        result = self.describe(flat)
        self.assertTrue(all(value is None for value in result['features'].values()))
        self.assertEqual(set(result['missing_features']), set(result['features']))

    def test_partial_missing_gapped_duplicate_and_unclosed_data_rejected(self):
        for index in (6, 29, 30, 31, 32):
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'contiguous'):
                self.describe(self.bars[:index] + self.bars[index + 1:])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.describe(self.bars + [self.bars[32]])
        changed = deepcopy(self.bars)
        changed[32]['closed'] = False
        with self.assertRaisesRegex(ValueError, 'unclosed'):
            self.describe(changed)
        with self.assertRaisesRegex(ValueError, 'closed_next'):
            self.describe(cutoff=103 * HOUR - 1)

    def test_malformed_required_ohlc_and_timestamps_rejected(self):
        for key, value in [('open', float('nan')), ('close', float('inf')),
                           ('high', 0.), ('low', -1.), ('open', True),
                           ('low', 102.), ('high', 96.), ('close', '99'),
                           ('close_time_ms', 103 * HOUR - 1),
                           ('open_time_ms', 102 * HOUR + 1)]:
            changed = deepcopy(self.bars)
            changed[32][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.describe(changed)

    def test_level_window_and_cutoff_types_are_validated(self):
        for level in (0, -1, True, float('nan'), float('inf'), '100'):
            with self.subTest(level=level), self.assertRaisesRegex(ValueError, 'level'):
                describe_boundary_extension(self.bars, level, self.start, self.prefix_end)
        for start, end in [(self.start + 1, self.prefix_end),
                           (self.start, self.prefix_end - 1), (self.start, self.start),
                           (self.start, self.start + 25 * HOUR), (True, self.prefix_end)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                describe_boundary_extension(self.bars, 100., start, end)
        with self.assertRaises(ValueError):
            self.describe(cutoff=True)


class BoundaryLimitTests(unittest.TestCase):
    def sample(self, value, label='continue', split='train'):
        return dict(split=split, label=label, features={'range_over_prefix_max': value})

    def description(self, value):
        return dict(schema='causal_h1_adhesion_boundary_features_v1',
                    features={'range_over_prefix_max': value}, known_at_ms=100 * HOUR)

    def fit(self):
        return fit_boundary_limit([self.sample(1.), self.sample(1.3), self.sample(1.5, 'stop')])

    def test_fit_uses_smallest_train_limit_and_half_open_feasible_interval(self):
        model = self.fit()
        self.assertEqual(model['threshold'], 1.3)
        self.assertEqual(model['feasible_interval'], dict(lower=1.3, lower_inclusive=True,
                                                         upper=1.5, upper_inclusive=False))
        self.assertEqual(model['training_counts'], {'continue': 2, 'stop': 1})
        self.assertFalse(model['validated'])
        self.assertFalse(model['adhesion_classifier'])
        self.assertFalse(model['automatic_order_execution_allowed'])

    def test_equal_and_overlapping_classes_produce_unknown_without_fit(self):
        for negative in (1., .9):
            model = fit_boundary_limit([self.sample(1.), self.sample(negative, 'stop')])
            self.assertEqual(model['status'], 'training_boundaries_not_separable')
            self.assertIsNone(model['threshold'])
            self.assertIsNone(model['feasible_interval'])
            self.assertEqual(score_boundary_extension(self.description(.1), model)['boundary_decision'], 'unknown')

    def test_missing_class_or_feature_produces_unknown_without_dropping_sample(self):
        cases = [[], [self.sample(1.)], [self.sample(1.5, 'stop')],
                 [self.sample(1.), self.sample(1.5, 'stop'), self.sample(None)]]
        for samples in cases:
            model = fit_boundary_limit(samples)
            self.assertIsNone(model['threshold'])
            self.assertEqual(sum(model['training_counts'].values()), len(samples))
            self.assertEqual(score_boundary_extension(self.description(1.), model)['boundary_decision'], 'unknown')
        self.assertEqual(model['status'], 'missing_training_features')
        self.assertEqual(model['missing_training_features'], 1)

    def test_nontraining_labels_are_rejected_before_any_fit(self):
        for split in ('validation', 'test', None, 'unknown'):
            with self.subTest(split=split), self.assertRaisesRegex(ValueError, 'train_only'):
                fit_boundary_limit([self.sample(1.), self.sample(1.5, 'stop', split)])

    def test_invalid_training_features_fail_explicitly_never_silently_drop(self):
        for value in (float('nan'), float('inf'), -1., True, '1.2'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'training_feature'):
                fit_boundary_limit([self.sample(1.), self.sample(1.5, 'stop'), self.sample(value)])
        with self.assertRaisesRegex(ValueError, 'boundary_label'):
            fit_boundary_limit([self.sample(1., 'adhesion')])
        with self.assertRaisesRegex(ValueError, 'unknown_feature'):
            fit_boundary_limit([], feature='body_size')

    def test_boundary_prediction_has_no_adhesion_entry_or_validity_claim(self):
        model = self.fit()
        for value, expected in [(1., 'continue'), (1.3, 'continue'),
                                (1.30001, 'unknown'), (1.49999, 'unknown'),
                                (1.5, 'stop'), (2., 'stop'), (None, 'unknown')]:
            scored = score_boundary_extension(self.description(value), model)
            self.assertEqual(scored['boundary_decision'], expected)
            self.assertIsNone(scored['adhesion_confirmed'])
            self.assertIsNone(scored['entry'])
            self.assertFalse(scored['validated'])
            self.assertFalse(scored['automatic_order_execution_allowed'])
        self.assertEqual(model['threshold'], 1.3)

    def test_unseen_gap_is_unknown_without_inventing_intermediate_boundary(self):
        model = self.fit()
        result = score_boundary_extension(self.description(1.4), model)
        self.assertEqual(result['boundary_decision'], 'unknown')
        self.assertEqual(result['reason'], 'between_observed_support_bounds')
        self.assertEqual(result['threshold'], 1.3)
        self.assertEqual(result['stop_bound'], 1.5)

    def test_real_bnb_and_eth_endpoint_decisions_survive_scale_and_mirror(self):
        # Exact reviewed H1 OHLC: BNB #264 Apr 22 00:00/01:00 UTC,
        # ETH Jul 25 14:00/15:00 positive prefix and excluded 16:00 bar.
        # Prior bars are synthetic context because these boundary ratios
        # depend only on selected full ranges, never the reference prices.
        cases = {
            'bnb264': (633.5660896752925, [
                (631.3, 632.9, 631.3, 632.5),
                (632.5, 632.7, 630.6, 632.1),
            ]),
            'eth': (1870.28, [
                (1866.45, 1868.45, 1864.41, 1867.79),
                (1867.79, 1870.51, 1866.22, 1867.18),
                (1867.18, 1870.35, 1863.63, 1867.29),
            ]),
        }

        def describe(case, factor=1., mirror=False):
            level, selected = cases[case]
            values = [(level, level + 10., level - 10., level)] * 24 + selected
            bars = []
            for index, row in enumerate(values, start=76):
                opened, high, low, closed = row
                if mirror:
                    opened, high, low, closed = (2 * level - opened, 2 * level - low,
                                                 2 * level - high, 2 * level - closed)
                bars.append(dict(open_time_ms=index * HOUR, close_time_ms=(index + 1) * HOUR,
                    open=factor * opened, high=factor * high, low=factor * low,
                    close=factor * closed, closed=True))
            return describe_boundary_extension(bars, factor * level,
                100 * HOUR, (100 + len(selected) - 1) * HOUR)

        positive = describe('bnb264')['features']['range_over_prefix_max']
        negative = describe('eth')['features']['range_over_prefix_max']
        model = fit_boundary_limit([self.sample(positive), self.sample(negative, 'stop')])
        self.assertEqual(model['status'], 'separable_training_boundaries')
        for factor in (1., .001, .01, 1000.):
            for mirror in (False, True):
                for case, decision in [('bnb264', 'continue'), ('eth', 'stop')]:
                    with self.subTest(case=case, factor=factor, mirror=mirror):
                        scored = score_boundary_extension(describe(case, factor, mirror), model)
                        self.assertEqual(scored['boundary_decision'], decision)
        midpoint = (positive + negative) / 2
        scored = score_boundary_extension(self.description(midpoint), model)
        self.assertEqual(scored['boundary_decision'], 'unknown')
        self.assertEqual(scored['reason'], 'between_observed_support_bounds')

    def test_numerically_equal_class_bounds_are_unseparable_at_fit_and_score(self):
        for positive, negative in [(1.3, 1.3 + 5e-13), (1e-8, 1e-8 + 5e-13),
                                   (1000., 1000. + 5e-10)]:
            with self.subTest(positive=positive, negative=negative):
                model = fit_boundary_limit([self.sample(positive), self.sample(negative, 'stop')])
                self.assertEqual(model['status'], 'training_boundaries_not_separable')
                self.assertIsNone(model['threshold'])
                self.assertEqual(score_boundary_extension(
                    self.description(positive), model)['boundary_decision'], 'unknown')
                # Even a stale, previously fitted model cannot create
                # overlapping continuation and stop support at score time.
                stale_model = self.fit()
                stale_model.update(threshold=positive, positive_max=positive, negative_min=negative)
                self.assertEqual(score_boundary_extension(self.description(positive),
                    stale_model)['boundary_decision'], 'unknown')
                self.assertEqual(score_boundary_extension(self.description(negative),
                    stale_model)['boundary_decision'], 'unknown')

    def test_numerical_equality_does_not_fill_unsupported_gap(self):
        model = self.fit()
        for value in (model['threshold'] + 1e-10, model['negative_min'] - 1e-10):
            scored = score_boundary_extension(self.description(value), model)
            self.assertEqual(scored['boundary_decision'], 'unknown')
            self.assertEqual(scored['reason'], 'between_observed_support_bounds')

    def test_overlapping_numerical_support_abstains_without_branch_order_bias(self):
        positive, negative = 1., 1.0000000000015
        midpoint = 1.00000000000075
        model = fit_boundary_limit([self.sample(positive), self.sample(negative, 'stop')])
        self.assertEqual(model['status'], 'separable_training_boundaries')
        result = score_boundary_extension(self.description(midpoint), model)
        self.assertEqual(result['boundary_decision'], 'unknown')
        self.assertEqual(result['reason'], 'overlapping_numerical_support')
        self.assertEqual(score_boundary_extension(self.description(positive),
            model)['boundary_decision'], 'continue')
        self.assertEqual(score_boundary_extension(self.description(negative),
            model)['boundary_decision'], 'stop')

    def test_invalid_scoring_inputs_cannot_be_converted_to_decisions(self):
        for value in (float('nan'), -1., True):
            with self.assertRaisesRegex(ValueError, 'scoring_feature'):
                score_boundary_extension(self.description(value), self.fit())
        with self.assertRaisesRegex(ValueError, 'invalid_model'):
            score_boundary_extension(self.description(1.), {})
        with self.assertRaisesRegex(ValueError, 'invalid_description'):
            score_boundary_extension({}, self.fit())
        model = self.fit()
        model['threshold'] = float('nan')
        with self.assertRaisesRegex(ValueError, 'model_threshold'):
            score_boundary_extension(self.description(1.), model)


if __name__ == '__main__':
    unittest.main()
