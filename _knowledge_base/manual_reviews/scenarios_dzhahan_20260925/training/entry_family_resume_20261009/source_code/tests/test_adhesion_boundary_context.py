"""Contracts for conditional research boundaries, not market accuracy."""
from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_adhesion_boundary_context import (
    DESCRIPTION_SCHEMA, describe_context_boundary, fit_context_boundary,
    score_context_boundary,
)


class OutsidePricesForbidden(dict):
    def get(self, key, default=None):
        if key in ('open', 'high', 'low', 'close', 'close_time_ms'):
            raise AssertionError('outside price access')
        return super().get(key, default)

    def __getitem__(self, key):
        if key in ('open', 'high', 'low', 'close', 'close_time_ms'):
            raise AssertionError('outside price access')
        return super().__getitem__(key)


def sample(size, departure, label='continue', cause=None, split='train'):
    return dict(split=split, label=label, stop_reason=cause, features=dict(
        range_over_prior3_median=size, outgoing_close_over_prefix_span=departure))


def description(size, departure):
    return dict(schema=DESCRIPTION_SCHEMA, known_at_ms=103 * HOUR, features=dict(
        range_over_prior3_median=size, outgoing_close_over_prefix_span=departure))


def model():
    return fit_context_boundary([
        sample(.5, .6), sample(.8, 0., 'stop', 'range_expansion'),
        sample(.1, 1., 'stop', 'level_departure'),
    ])


class ContextDescriptionTests(unittest.TestCase):
    def setUp(self):
        self.start = 100 * HOUR
        self.prefix_end = 102 * HOUR
        self.level = 100.
        self.bars = [dict(open_time_ms=i * HOUR, close_time_ms=(i + 1) * HOUR,
            open=99., high=110., low=90., close=101., closed=True)
            for i in range(70, 110)]
        for index, width in zip((27, 28, 29), (4., 6., 8.)):
            self.bars[index].update(high=100. + width / 2, low=100. - width / 2)
        self.bars[30].update(open=99., high=100., low=98., close=99.)
        self.bars[31].update(open=99., high=100.5, low=98.5, close=100.2)
        self.bars[32].update(open=100.2, high=102., low=99., close=101.5)

    def describe(self, bars=None, **kwargs):
        return describe_context_boundary(self.bars if bars is None else bars,
            self.level, self.start, self.prefix_end, **kwargs)

    def test_frozen_prior3_and_initial_side_geometry(self):
        result = self.describe()
        self.assertEqual(result['features'], dict(range_over_prior3_median=.5,
            outgoing_close_over_prefix_span=.6, initial_level_side=1))
        self.assertEqual(result['reference']['prior3_median_range'], 6.)
        self.assertEqual(result['reference']['prefix_span'], 2.5)
        self.assertEqual([b['open_time_ms'] for b in result['reference']['prior3_bars']],
                         [97 * HOUR, 98 * HOUR, 99 * HOUR])
        self.assertEqual(result['base_description']['prior24_median_range'], 20.)
        self.assertEqual(result['missing_features'], [])
        self.assertIsNone(result['adhesion_confirmed'])
        self.assertIsNone(result['entry'])
        self.assertFalse(result['automatic_order_execution_allowed'])
        self.assertTrue(result['feature_conventions_selected_after_training_analysis'])

    def test_growing_prefix_keeps_reference_and_initial_side(self):
        first = describe_context_boundary(self.bars, self.level,
            self.start, self.start + HOUR)
        second = self.describe()
        self.assertEqual(first['features']['initial_level_side'], 1)
        self.assertEqual(second['features']['initial_level_side'], 1)
        self.assertGreater(self.bars[31]['close'], self.level)
        self.assertEqual(first['reference']['prior3_bars'], second['reference']['prior3_bars'])
        self.assertEqual(first['reference']['prior3_median_range'], 6.)
        self.assertAlmostEqual(first['features']['outgoing_close_over_prefix_span'], .1)

    def test_prior3_is_frozen_before_group_and_not_previous_three_at_each_extension(self):
        changed = deepcopy(self.bars)
        changed[31].update(high=109., low=91.)
        self.assertEqual(self.describe(changed)['features']['range_over_prior3_median'], .5)
        self.assertEqual(self.describe(changed)['reference']['prior3_median_range'], 6.)
        changed[28].update(high=103.5, low=96.5)
        self.assertEqual(self.describe(changed)['reference']['prior3_median_range'], 7.)

    def test_future_and_old_prices_are_never_accessed(self):
        poisoned = [OutsidePricesForbidden(bar) if bar['open_time_ms'] < 76 * HOUR
                    or bar['open_time_ms'] >= 103 * HOUR else bar for bar in self.bars]
        self.assertEqual(self.describe(poisoned, cutoff=1000 * HOUR), self.describe())
        self.assertEqual(self.describe(self.bars[:33]), self.describe())
        self.assertEqual(self.describe(list(reversed(self.bars))), self.describe())

    def test_full_ranges_include_tails_and_no_level_touch_required(self):
        changed = deepcopy(self.bars)
        changed[32]['high'] = 108.
        result = self.describe(changed)
        self.assertEqual(result['features']['range_over_prior3_median'], 1.5)
        self.assertEqual(result['features']['outgoing_close_over_prefix_span'], .6)
        no_touch = describe_context_boundary(self.bars, 200., self.start, self.prefix_end)
        self.assertEqual(no_touch['features']['range_over_prior3_median'], .5)
        self.assertEqual(no_touch['features']['outgoing_close_over_prefix_span'], 0.)
        self.assertIsNone(no_touch['adhesion_confirmed'])

    def test_return_to_initial_side_has_zero_departure(self):
        changed = deepcopy(self.bars)
        changed[32]['close'] = 99.5
        self.assertEqual(self.describe(changed)['features']['outgoing_close_over_prefix_span'], 0.)

    def test_exact_level_initial_close_leaves_departure_unknown(self):
        changed = deepcopy(self.bars)
        changed[30]['close'] = self.level
        result = self.describe(changed)
        self.assertEqual(result['features']['initial_level_side'], 0)
        self.assertIsNone(result['features']['outgoing_close_over_prefix_span'])
        self.assertIn('outgoing_close_over_prefix_span', result['missing_features'])

    def test_zero_prior_reference_and_prefix_span_are_missing(self):
        changed = deepcopy(self.bars)
        for index in (27, 28, 29):
            changed[index].update(open=100., high=100., low=100., close=100.)
        result = self.describe(changed)
        self.assertIsNone(result['features']['range_over_prior3_median'])
        self.assertEqual(result['features']['outgoing_close_over_prefix_span'], .6)
        for index in (30, 31):
            changed[index].update(open=99., high=99., low=99., close=99.)
        result = self.describe(changed)
        self.assertIsNone(result['features']['outgoing_close_over_prefix_span'])
        self.assertEqual(result['features']['initial_level_side'], 1)

    def test_closed_contiguous_exact_ohlc_evidence_required(self):
        for index in (6, 27, 30, 32):
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.describe(self.bars[:index] + self.bars[index + 1:])
        for key, value in [('closed', False), ('high', float('nan')),
                           ('close', True), ('close_time_ms', 103 * HOUR - 1)]:
            changed = deepcopy(self.bars)
            changed[32][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.describe(changed)
        with self.assertRaises(ValueError):
            self.describe(cutoff=103 * HOUR - 1)

    def test_scale_mirror_features_and_endpoint_decisions(self):
        base_model = model()
        cases = [('continue', {}), ('stop', dict(high=103.8, close=100.)),
                 ('stop', dict(low=100., high=103., close=102.5))]
        for expected, next_change in cases:
            original = deepcopy(self.bars)
            original[32].update(next_change)
            reference = self.describe(original)
            for factor in (.001, .01, 1., 1000.):
                for mirror in (False, True):
                    changed = deepcopy(original)
                    for bar in changed:
                        opened, high, low, close = [bar[k] for k in ('open', 'high', 'low', 'close')]
                        if mirror:
                            opened, high, low, close = 200 - opened, 200 - low, 200 - high, 200 - close
                        bar.update(open=opened * factor, high=high * factor,
                                   low=low * factor, close=close * factor)
                    result = describe_context_boundary(changed, self.level * factor,
                        self.start, self.prefix_end)
                    with self.subTest(expected=expected, factor=factor, mirror=mirror):
                        for feature in ('range_over_prior3_median', 'outgoing_close_over_prefix_span'):
                            self.assertAlmostEqual(reference['features'][feature], result['features'][feature])
                        self.assertEqual(result['features']['initial_level_side'], -1 if mirror else 1)
                        self.assertEqual(score_context_boundary(result, base_model)['boundary_decision'], expected)


class ContextFitTests(unittest.TestCase):
    def test_cause_specific_heads_never_relabel_other_stop_as_continuation(self):
        fitted = model()
        for cause, feature, lower, upper in [
            ('range_expansion', 'range_over_prior3_median', .5, .8),
            ('level_departure', 'outgoing_close_over_prefix_span', .6, 1.),
        ]:
            head = fitted['heads'][cause]
            self.assertEqual(head['feature'], feature)
            self.assertEqual(head['training_counts'], {'continue': 1, 'stop': 1})
            self.assertEqual(head['skipped_other_stop_reason'], 1)
            self.assertEqual(head['threshold'], lower)
            self.assertEqual(head['negative_min'], upper)
        self.assertEqual(fitted['training_sample_count'], 3)
        self.assertFalse(fitted['validated'])
        self.assertFalse(fitted['adhesion_classifier'])

    def test_missing_relevant_feature_blocks_whole_head_not_other_head(self):
        fitted = fit_context_boundary([sample(.5, .6), sample(None, 0., 'stop', 'range_expansion'),
            sample(.1, 1., 'stop', 'level_departure')])
        self.assertEqual(fitted['heads']['range_expansion']['status'], 'missing_training_features')
        self.assertEqual(fitted['heads']['level_departure']['status'], 'separable_training_boundaries')
        self.assertEqual(score_context_boundary(description(.1, .1), fitted)['boundary_decision'], 'unknown')
        self.assertEqual(score_context_boundary(description(None, 1.), fitted)['boundary_decision'], 'stop')

    def test_missing_cause_class_or_overlapping_support_never_default_to_continue(self):
        for samples in ([], [sample(.5, .6)],
                       [sample(.5, .6), sample(.8, 0., 'stop', 'range_expansion')]):
            fitted = fit_context_boundary(samples)
            self.assertEqual(score_context_boundary(description(.1, .1), fitted)['boundary_decision'], 'unknown')
        for negative in (.4, .5, .5 + 1e-13):
            fitted = fit_context_boundary([sample(.5, .6), sample(negative, 0., 'stop', 'range_expansion'),
                sample(.1, 1., 'stop', 'level_departure')])
            self.assertEqual(fitted['heads']['range_expansion']['status'], 'training_boundaries_not_separable')
            self.assertIsNone(fitted['heads']['range_expansion']['threshold'])

    def test_nontrain_missing_split_invalid_labels_and_causes_rejected(self):
        invalid = [sample(.5, .6, split=split) for split in ('test', 'validation', None)]
        missing_split = sample(.5, .6)
        del missing_split['split']
        invalid.extend([missing_split, sample(.5, .6, label='adhesion'),
                        sample(.5, .6, label='stop'), sample(.5, .6, label='stop', cause='unknown'),
                        sample(.5, .6, cause='level_departure')])
        for row in invalid:
            with self.subTest(row=row), self.assertRaises(ValueError):
                fit_context_boundary([row])

    def test_invalid_numeric_values_fail_before_any_subset_fit(self):
        for value in (float('nan'), float('inf'), True, -1., '.5'):
            for size, departure in ((value, .6), (.5, value)):
                with self.subTest(size=size, departure=departure), self.assertRaises(ValueError):
                    fit_context_boundary([sample(size, departure)])
        broken = sample(.5, .6)
        broken['features'] = None
        with self.assertRaises(ValueError):
            fit_context_boundary([broken])


class ContextScoringTests(unittest.TestCase):
    def test_both_continue_required_any_supported_stop_suffices(self):
        fitted = model()
        cases = [(.5, .6, 'continue', None), (.8, .1, 'stop', 'range_expansion'),
                 (.1, 1., 'stop', 'level_departure'),
                 (.8, 1., 'stop', 'range_expansion_and_level_departure'),
                 (None, .1, 'unknown', None), (.1, None, 'unknown', None),
                 (None, 1., 'stop', 'level_departure'),
                 (.8, None, 'stop', 'range_expansion'),
                 (.65, .1, 'unknown', None), (.1, .8, 'unknown', None)]
        for size, departure, expected, reason_type in cases:
            result = score_context_boundary(description(size, departure), fitted)
            with self.subTest(size=size, departure=departure):
                self.assertEqual(result['boundary_decision'], expected)
                self.assertEqual(result['reason_type'], reason_type)
                self.assertFalse(result['validated'])
                self.assertFalse(result['automatic_order_execution_allowed'])
                self.assertIsNone(result['adhesion_confirmed'])
                self.assertIsNone(result['entry'])

    def test_float_equality_support_and_overlap_are_consistent(self):
        fitted = model()
        self.assertEqual(score_context_boundary(description(.5 + 5e-14, .6), fitted)['boundary_decision'], 'continue')
        self.assertEqual(score_context_boundary(description(.8 - 5e-14, .1), fitted)['boundary_decision'], 'stop')
        self.assertEqual(score_context_boundary(description(.5 + 1e-10, .1), fitted)['boundary_decision'], 'unknown')
        narrow = fit_context_boundary([sample(1., .6), sample(1.0000000000015, 0., 'stop', 'range_expansion'),
            sample(.1, 1., 'stop', 'level_departure')])
        result = score_context_boundary(description(1.00000000000075, .1), narrow)
        self.assertEqual(result['boundary_decision'], 'unknown')
        self.assertEqual(result['head_scores']['range_expansion']['reason'], 'overlapping_numerical_support')
        self.assertEqual(score_context_boundary(description(1., .1), narrow)['boundary_decision'], 'continue')
        self.assertEqual(score_context_boundary(description(1.0000000000015, .1), narrow)['boundary_decision'], 'stop')

    def test_stale_numerically_coincident_bounds_cannot_give_head_decision(self):
        fitted = model()
        fitted['heads']['range_expansion'].update(threshold=1., negative_min=1. + 1e-13)
        self.assertEqual(score_context_boundary(description(1., .1), fitted)['boundary_decision'], 'unknown')
        # The independent, supported departure stop still has evidence.
        self.assertEqual(score_context_boundary(description(1., 1.), fitted)['boundary_decision'], 'stop')

    def test_invalid_input_schema_features_and_bounds_rejected(self):
        for bad_description, bad_model in [({}, model()), (description(.5, .6), {})]:
            with self.assertRaises(ValueError):
                score_context_boundary(bad_description, bad_model)
        for value in (float('nan'), float('inf'), True, -1., '.5'):
            with self.assertRaises(ValueError):
                score_context_boundary(description(value, .6), model())
        fitted = model()
        fitted['heads']['range_expansion']['threshold'] = float('nan')
        with self.assertRaises(ValueError):
            score_context_boundary(description(.5, .6), fitted)
        fitted = model()
        fitted['heads']['range_expansion']['feature'] = 'wrong_feature'
        with self.assertRaises(ValueError):
            score_context_boundary(description(.5, .6), fitted)


if __name__ == '__main__':
    unittest.main()
