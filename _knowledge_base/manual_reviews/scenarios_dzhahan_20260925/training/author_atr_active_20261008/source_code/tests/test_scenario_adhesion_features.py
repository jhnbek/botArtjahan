"""Causality and geometry contracts; these tests do not label adhesion."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_adhesion_features import describe_adhesion_window


class PriceAccessForbidden(dict):
    def __getitem__(self, key):
        if key in ('open', 'high', 'low', 'close', 'close_time_ms'):
            raise AssertionError('irrelevant prices or closing timestamp accessed')
        return super().__getitem__(key)

    def get(self, key, default=None):
        if key in ('open', 'high', 'low', 'close', 'close_time_ms'):
            raise AssertionError('irrelevant prices or closing timestamp accessed')
        return super().get(key, default)


class AdhesionFeatureTests(unittest.TestCase):
    def setUp(self):
        self.start = 100 * HOUR
        self.end = self.start + 3 * HOUR
        self.level = 100.
        self.bars = [dict(open_time_ms=i * HOUR, close_time_ms=(i + 1) * HOUR,
                          open=98. + i % 3 * .2, high=101. + i % 4 * .1,
                          low=97. - i % 3 * .1, close=99. + i % 3 * .1,
                          closed=True) for i in range(70, 110)]
        chosen = [b for b in self.bars if self.start <= b['open_time_ms'] < self.end]
        chosen[0].update(open=99.4, high=100.2, low=99., close=99.7)
        chosen[1].update(open=99.7, high=100., low=99.2, close=99.8)
        chosen[2].update(open=99.8, high=100.3, low=99.1, close=99.5)

    def describe(self, bars=None, **kwargs):
        return describe_adhesion_window(self.bars if bars is None else bars,
                                       self.level, self.start, self.end, **kwargs)

    def test_prices_outside_required_window_never_read_and_later_cutoff_is_irrelevant(self):
        expected = self.describe()
        poisoned = [PriceAccessForbidden(b) if b['open_time_ms'] < self.start - 24 * HOUR
                    or b['open_time_ms'] >= self.end else b for b in self.bars]
        self.assertEqual(self.describe(poisoned, cutoff=self.end + 20 * HOUR), expected)
        prefix = [b for b in self.bars if b['open_time_ms'] < self.end]
        self.assertEqual(self.describe(prefix), expected)

    def test_input_order_and_unrelated_metadata_do_not_change_features(self):
        altered = [dict(b, volume=float('nan'), unrelated='ignore me') for b in reversed(self.bars)]
        self.assertEqual(self.describe(altered), self.describe())

    def test_complete_explicit_closed_window_and_reference_are_required(self):
        for index in (6, 29, 30, 32):
            with self.subTest(missing_index=index):
                with self.assertRaisesRegex(ValueError, 'contiguous'):
                    self.describe(self.bars[:index] + self.bars[index + 1:])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.describe(self.bars + [self.bars[30]])
        altered = deepcopy(self.bars)
        altered[30]['closed'] = False
        with self.assertRaisesRegex(ValueError, 'unclosed'):
            self.describe(altered)
        with self.assertRaisesRegex(ValueError, 'closed_window'):
            self.describe(cutoff=self.end - 1)

    def test_malformed_boundaries_and_ohlc_are_rejected(self):
        alterations = [('close_time_ms', self.start + HOUR - 1),
                       ('open', float('nan')), ('close', float('inf')),
                       ('high', 0.), ('low', -1.), ('open', True),
                       ('low', 101.), ('high', 98.), ('close', '99.5')]
        for key, value in alterations:
            with self.subTest(key=key, value=value):
                altered = deepcopy(self.bars)
                altered[30][key] = value
                with self.assertRaises(ValueError):
                    self.describe(altered)
        altered = deepcopy(self.bars)
        altered[30]['open_time_ms'] += 1
        with self.assertRaisesRegex(ValueError, 'boundaries'):
            self.describe(altered)

    def test_window_and_level_arguments_are_validated(self):
        for level in (0, -1, True, float('nan'), float('inf'), '100'):
            with self.subTest(level=level), self.assertRaisesRegex(ValueError, 'invalid_level'):
                describe_adhesion_window(self.bars, level, self.start, self.end)
        for start, end in ((self.start + 1, self.end), (self.start, self.end - 1),
                           (self.start, self.start + HOUR), (self.start, self.start + 25 * HOUR),
                           (self.start, self.start - HOUR), (True, self.end)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                describe_adhesion_window(self.bars, self.level, start, end)

    def test_zero_denominators_are_missing_not_labels_or_fake_zero_features(self):
        flat = [dict(b, open=100., high=100., low=100., close=100.) for b in self.bars]
        result = self.describe(flat)
        self.assertIsNone(result['statistics']['median_range_over_prior24'])
        self.assertIsNone(result['statistics']['median_body_over_prior24'])
        self.assertIsNone(result['statistics']['mean_adjacent_overlap_fraction'])
        self.assertIsNone(result['statistics']['last_range_over_previous_window_median'])
        self.assertIsNone(result['statistics']['max_consecutive_range_ratio'])
        self.assertIsNone(result['statistics']['max_range_over_window_median'])
        self.assertEqual(result['statistics']['max_close_distance_percent'], 0.)
        self.assertEqual(result['statistics']['contact_count'], 3)
        self.assertIn('statistics.median_range_over_prior24', result['missing_features'])
        self.assertIn('selected_bars[0].body_fraction_of_range', result['missing_features'])
        self.assertEqual(result['zero_range_adjacent_pairs'], 2)
        self.assertEqual(result['zero_range_previous_bars'], 2)
        self.assertIsNone(result['adhesion_confirmed'])
        self.assertTrue(result['research_only'])
        self.assertFalse(result['automatic_order_execution_allowed'])
        json.dumps(result, allow_nan=False)

    def test_one_zero_range_pair_is_reported_while_other_overlap_stays_defined(self):
        altered = deepcopy(self.bars)
        altered[30].update(open=99.5, high=99.5, low=99.5, close=99.5)
        result = self.describe(altered)
        self.assertIsNone(result['adjacent_overlap_fractions'][0])
        self.assertEqual(result['zero_range_adjacent_pairs'], 1)
        self.assertEqual(result['statistics']['mean_adjacent_overlap_fraction'],
                         result['adjacent_overlap_fractions'][1])
        self.assertIn('adjacent_overlap_fractions[0]', result['missing_features'])
        self.assertIsNone(result['consecutive_range_ratios'][0])
        self.assertEqual(result['statistics']['max_consecutive_range_ratio'],
                         result['consecutive_range_ratios'][1])

    def test_normalized_statistics_are_scale_and_level_mirror_invariant(self):
        expected = self.describe()['statistics']
        for factor in (.001, 1000.):
            scaled = [{**b, **{k: b[k] * factor for k in ('open', 'high', 'low', 'close')}} for b in self.bars]
            result = describe_adhesion_window(scaled, self.level * factor, self.start, self.end)
            for key, value in expected.items():
                with self.subTest(transform='scale', factor=factor, key=key):
                    self.assertAlmostEqual(result['statistics'][key], value, places=10)
        mirrored = [dict(b, open=2 * self.level - b['open'], close=2 * self.level - b['close'],
                         high=2 * self.level - b['low'], low=2 * self.level - b['high']) for b in self.bars]
        result = self.describe(mirrored)
        for key, value in expected.items():
            with self.subTest(transform='mirror', key=key):
                self.assertAlmostEqual(result['statistics'][key], value, places=10)
        original = self.describe()['selected_bars']
        for old, new in zip(original, result['selected_bars']):
            self.assertAlmostEqual(old['upper_wick'], new['lower_wick'])
            self.assertEqual(old['upper_wick_false_breakout_geometry'], new['lower_wick_false_breakout_geometry'])

    def test_matches_saved_author_descriptions_without_copying_labels(self):
        stage = (Path(__file__).resolve().parents[1] / '_knowledge_base' / 'manual_reviews'
                 / 'scenarios_dzhahan_20260925' / 'training' / 'adhesion_examples_20261006')
        cases = json.loads((stage / 'feature_cases.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases), 4)
        for case in cases:
            with self.subTest(example=case['example']['id']):
                result = describe_adhesion_window(case['prior24_bars'] + case['selected_bars'],
                    case['example']['level'], case['start_ms'], case['known_at_ms'])
                for key, value in case['statistics'].items():
                    self.assertAlmostEqual(result['statistics'][key], value, places=10)
                self.assertIsNone(result['adhesion_confirmed'])
                self.assertNotIn('adhesion_label', result)
                if case['example']['symbol'] == 'ETHUSDT':
                    self.assertEqual(result['selected_bar_count'], 2)


if __name__ == '__main__':
    unittest.main()
