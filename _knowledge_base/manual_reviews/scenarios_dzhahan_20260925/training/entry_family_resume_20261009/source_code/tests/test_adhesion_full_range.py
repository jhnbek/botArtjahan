"""Full-bar geometry, invariance and causality; no classifier accuracy claim."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_adhesion_full_range import describe_adhesion_full_range


class FullRangeAdhesionTests(unittest.TestCase):
    def setUp(self):
        self.level = 100.
        self.start, self.end = 100 * HOUR, 103 * HOUR
        self.bars = [dict(open_time_ms=i * HOUR, close_time_ms=(i + 1) * HOUR,
                          open=98., high=102. + i % 3, low=96., close=101., closed=True)
                     for i in range(70, 110)]
        for i, high, low in ((30, 99.9, 99.), (31, 99.8, 99.1), (32, 99.7, 99.2)):
            self.bars[i].update(open=99.3, close=99.5, high=high, low=low)

    def describe(self, bars=None, **kwargs):
        return describe_adhesion_full_range(self.bars if bars is None else bars,
                                           self.level, self.start, self.end, **kwargs)

    def test_same_high_low_different_bodies_gives_identical_core(self):
        changed = deepcopy(self.bars)
        for bar in changed:
            bar.update(open=bar['low'], close=bar['high'])
        self.assertEqual(self.describe()['core'], self.describe(changed)['core'])

    def test_long_wick_changes_full_size_and_whole_bar_distance_with_same_close(self):
        before = self.describe()['core']['selected_bars'][0]
        changed = deepcopy(self.bars)
        changed[30]['low'] = 90.
        after = self.describe(changed)['core']['selected_bars'][0]
        self.assertEqual(changed[30]['close'], self.bars[30]['close'])
        self.assertGreater(after['full_range'], before['full_range'])
        self.assertGreater(after['farthest_level_edge_distance'], before['farthest_level_edge_distance'])
        self.assertEqual(after['minimum_level_gap'], before['minimum_level_gap'])

    def test_whole_interval_distances_and_no_touch_requirement(self):
        result = self.describe()
        row = result['core']['selected_bars'][0]
        self.assertAlmostEqual(row['full_range'], .9)
        self.assertAlmostEqual(row['minimum_level_gap'], .1)
        self.assertAlmostEqual(row['farthest_level_edge_distance'], 1.)
        self.assertAlmostEqual(row['center_level_distance'], .55)
        self.assertFalse(result['required_author_conditions']['level_touch_required'])
        self.assertIsNone(result['adhesion_confirmed'])
        self.assertIsNone(result['numeric_thresholds'])
        self.assertNotIn('contact_count', result['core']['statistics'])

    def test_gap_is_zero_for_crossing_or_exact_touch_without_label_inference(self):
        changed = deepcopy(self.bars)
        changed[30]['high'] = 100.
        changed[31]['high'] = 100.1
        result = self.describe(changed)
        self.assertEqual(result['core']['selected_bars'][0]['minimum_level_gap'], 0.)
        self.assertEqual(result['core']['selected_bars'][1]['minimum_level_gap'], 0.)
        self.assertIsNone(result['adhesion_confirmed'])

    def test_context_medians_and_nearest_rank_quartiles_are_explicit(self):
        result = self.describe()
        contexts = result['core']['reference_contexts']
        self.assertEqual(set(contexts), {'3', '5', '8', '12', '24'})
        self.assertEqual(contexts['3']['median_full_range'], 7.)
        self.assertEqual(contexts['3']['q75_full_range'], 8.)
        self.assertAlmostEqual(contexts['3']['selected_median_over_median'], .7 / 7)
        self.assertAlmostEqual(contexts['3']['selected_max_over_q75'], .9 / 8)

    def test_scale_and_mirror_preserve_normalized_core(self):
        expected = self.describe()['core']
        for factor in (.001, 1000.):
            scaled = [dict(bar, **{key: bar[key] * factor for key in ('open', 'high', 'low', 'close')})
                      for bar in self.bars]
            actual = describe_adhesion_full_range(scaled, self.level * factor,
                                                   self.start, self.end)['core']
            self.assertNormalizedEqual(expected, actual)
        mirrored = [dict(bar, open=2 * self.level - bar['open'], close=2 * self.level - bar['close'],
                         high=2 * self.level - bar['low'], low=2 * self.level - bar['high'])
                    for bar in self.bars]
        actual = self.describe(mirrored)['core']
        self.assertNormalizedEqual(expected, actual)
        for original, reflected in zip(expected['selected_bars'], actual['selected_bars']):
            for key in ('full_range', 'minimum_level_gap', 'farthest_level_edge_distance', 'center_level_distance'):
                self.assertAlmostEqual(original[key], reflected[key], places=10)

    def assertNormalizedEqual(self, expected, actual):
        for key, value in expected['statistics'].items():
            if '_over_' in key:
                self.assertAlmostEqual(value, actual['statistics'][key], places=10)
        for original, result in zip(expected['selected_bars'], actual['selected_bars']):
            for key, value in original.items():
                if '_over_' in key:
                    self.assertAlmostEqual(value, result[key], places=10)
        for length, context in expected['reference_contexts'].items():
            for key, value in context.items():
                if '_over_' in key:
                    self.assertAlmostEqual(value, actual['reference_contexts'][length][key], places=10)

    def test_future_prices_and_later_cutoff_do_not_change_description(self):
        expected = self.describe()
        poisoned = deepcopy(self.bars)
        for bar in poisoned:
            if bar['open_time_ms'] < self.start - 24 * HOUR or bar['open_time_ms'] >= self.end:
                bar.update(open=float('nan'), high=float('nan'), low=float('nan'), close=float('nan'),
                           close_time_ms='not-read', closed=False)
        self.assertEqual(self.describe(poisoned, cutoff=self.end + 30 * HOUR), expected)
        self.assertEqual(self.describe([b for b in self.bars if b['open_time_ms'] < self.end]), expected)

    def test_zero_references_produce_missing_ratios_not_false_classification(self):
        flat = [dict(bar, open=100., high=100., low=100., close=100.) for bar in self.bars]
        result = self.describe(flat)
        self.assertIsNone(result['core']['statistics']['median_full_range_over_prior24_median_range'])
        self.assertIsNone(result['core']['reference_contexts']['3']['selected_max_over_q75'])
        self.assertIn('core.selected_bars[0].full_range_over_prior24_median_range', result['missing_features'])
        self.assertIsNone(result['adhesion_confirmed'])
        self.assertEqual(result['core']['selected_bars'][0]['minimum_level_gap'], 0.)
        json.dumps(result, allow_nan=False)

    def test_known_zec_window_without_contacts_is_described_not_rejected(self):
        stage = (Path(__file__).resolve().parents[1] / '_knowledge_base' / 'manual_reviews'
                 / 'scenarios_dzhahan_20260925' / 'training' / 'adhesion_candidate_20261007')
        anchors = json.loads((stage / 'reference_features.json').read_text(encoding='utf-8'))
        source = next(a['description'] for a in anchors if a['id'] == 'ZEC_20260819')
        self.assertTrue(all(b['high'] < source['level'] for b in source['selected_bars']))
        result = describe_adhesion_full_range(source['prior24_bars'] + source['selected_bars'],
            source['level'], source['start_ms'], source['known_at_ms'])
        self.assertEqual(result['selected_bar_count'], 3)
        self.assertTrue(all(b['minimum_level_gap'] > 0 for b in result['core']['selected_bars']))
        self.assertAlmostEqual(result['core']['statistics']['median_full_range'], 3.14)
        self.assertFalse(result['required_author_conditions']['level_touch_required'])
        self.assertIsNone(result['adhesion_confirmed'])


if __name__ == '__main__':
    unittest.main()
