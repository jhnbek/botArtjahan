"""Similarity invariants and failure handling, not classifier accuracy tests."""
from copy import deepcopy
import json
import unittest

from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.scenario_adhesion_full_range import describe_adhesion_full_range
from knowledge_bot.scenario_adhesion_retrieval import (
    adhesion_vector, distance, rank_adhesion,
)


class AdhesionRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.level = 100.
        self.start, self.end = 100 * HOUR, 103 * HOUR
        self.bars = [dict(open_time_ms=i * HOUR, close_time_ms=(i + 1) * HOUR,
                          open=98., high=102. + i % 3, low=96., close=101., closed=True)
                     for i in range(76, 105)]
        for i, high, low in ((24, 99.9, 99.), (25, 99.8, 99.1), (26, 99.7, 99.2)):
            self.bars[i].update(open=99.3, close=99.5, high=high, low=low)
        self.description = self.describe()

    def describe(self, bars=None, level=None):
        return describe_adhesion_full_range(
            self.bars if bars is None else bars, self.level if level is None else level,
            self.start, self.end)

    def test_fixed_features_retain_every_context_median_and_worst_bar(self):
        vector = adhesion_vector(self.description)
        self.assertEqual(len(vector['groups']['size']), 20)
        self.assertEqual(len(vector['groups']['proximity']), 3)
        self.assertEqual(vector['missing_features'], [])
        for count in (3, 5, 8, 12, 24):
            for selected in ('median', 'max'):
                for reference in ('median', 'q75'):
                    self.assertIn(f'prior{count}_selected_{selected}_over_{reference}',
                                  vector['groups']['size'])
        serialized = json.dumps(vector['groups'])
        for forbidden in ('body', 'close', 'open', 'contact', 'overlap'):
            self.assertNotIn(forbidden, serialized)

    def test_open_close_changes_do_not_change_vectors_or_rank(self):
        changed = deepcopy(self.bars)
        for bar in changed:
            bar.update(open=bar['low'], close=bar['high'])
        actual = self.describe(changed)
        self.assertEqual(adhesion_vector(actual), adhesion_vector(self.description))
        self.assertEqual(distance(actual, self.description)['distance'], 0.)
        references = [dict(id='reference', description=self.description)]
        self.assertEqual(rank_adhesion(actual, references),
                         rank_adhesion(self.description, references))

    def test_long_tail_cannot_be_hidden_by_unchanged_body_or_median(self):
        changed = deepcopy(self.bars)
        changed[24]['low'] = 90.
        actual = self.describe(changed)
        self.assertEqual(actual['core']['statistics']['median_full_range'],
                         self.description['core']['statistics']['median_full_range'])
        before = adhesion_vector(self.description)['groups']['size']
        after = adhesion_vector(actual)['groups']['size']
        for count in (3, 5, 8, 12, 24):
            for reference in ('median', 'q75'):
                key = f'prior{count}_selected_max_over_{reference}'
                self.assertGreater(after[key], before[key])
        comparison = distance(actual, self.description)
        self.assertGreater(comparison['group_distances']['size'], 0.)
        self.assertGreater(comparison['distance'], 0.)

    def test_no_touch_is_required_and_zero_distance_does_not_confirm_adhesion(self):
        self.assertTrue(all(row['minimum_level_gap'] > 0.
                            for row in self.description['core']['selected_bars']))
        ranked = rank_adhesion(self.description,
                              [dict(id='non_touching_reference', description=self.description)])
        self.assertEqual(ranked['nearest_reference_id'], 'non_touching_reference')
        self.assertEqual(ranked['distance'], 0.)
        self.assertIsNone(ranked['adhesion_confirmed'])
        self.assertIsNone(ranked['probability'])
        self.assertIsNone(ranked['numeric_thresholds'])
        self.assertFalse(ranked['automatic_order_execution_allowed'])
        self.assertTrue(ranked['research_only'])

    def test_size_disagreement_is_not_averaged_away_by_perfect_proximity(self):
        reference = adhesion_vector(self.description)
        candidate = deepcopy(reference)
        for key in candidate['groups']['size']:
            candidate['groups']['size'][key] = 10.
        result = distance(candidate, reference)
        self.assertEqual(result['group_distances']['proximity'], 0.)
        self.assertEqual(result['distance'], result['group_distances']['size'])
        self.assertGreater(result['distance'], .7)

    def test_all_contexts_affect_distance_without_best_context_selection(self):
        reference = adhesion_vector(self.description)
        for count in (3, 5, 8, 12, 24):
            with self.subTest(count=count):
                candidate = deepcopy(reference)
                candidate['groups']['size'][f'prior{count}_selected_max_over_q75'] = 10.
                self.assertGreater(distance(candidate, reference)['distance'], 0.)

    def test_scale_and_mirror_preserve_numeric_similarity(self):
        reference = adhesion_vector(self.description)
        variants = []
        for factor in (.001, 1000.):
            scaled = [dict(bar, **{key: bar[key] * factor for key in ('open', 'high', 'low', 'close')})
                      for bar in self.bars]
            variants.append(self.describe(scaled, self.level * factor))
        mirrored = [dict(bar, open=200. - bar['open'], close=200. - bar['close'],
                         high=200. - bar['low'], low=200. - bar['high'])
                    for bar in self.bars]
        variants.append(self.describe(mirrored))
        for description in variants:
            actual = adhesion_vector(description)
            for group, features in reference['groups'].items():
                for name, value in features.items():
                    self.assertAlmostEqual(actual['groups'][group][name], value, places=10)
            self.assertAlmostEqual(distance(actual, reference)['distance'], 0., places=10)

    def test_future_prices_are_never_retrieval_evidence(self):
        poisoned = deepcopy(self.bars)
        for bar in poisoned:
            if bar['open_time_ms'] >= self.end:
                bar.update(open=float('nan'), high=float('nan'), low=float('nan'), close=float('nan'),
                           close_time_ms='future', closed=False)
        self.assertEqual(adhesion_vector(self.describe(poisoned)),
                         adhesion_vector(self.description))

    def test_nonfinite_negative_boolean_string_and_missing_are_not_perfect_matches(self):
        for value in (None, float('nan'), float('inf'), float('-inf'), -1., True, '0', 10 ** 1000):
            with self.subTest(value_type=type(value).__name__):
                candidate = deepcopy(self.description)
                candidate['core']['reference_contexts']['3']['selected_max_over_median'] = value
                result = distance(candidate, self.description)
                self.assertIsNone(result['distance'])
                self.assertIsNone(result['group_distances']['size'])
                self.assertIn('size.prior3_selected_max_over_median',
                              result['missing_features']['candidate'])
                json.dumps(result, allow_nan=False)
        malformed = deepcopy(self.description)
        del malformed['core']['statistics']['max_minimum_level_gap_over_prior24_median_range']
        result = distance(malformed, self.description)
        self.assertIsNone(result['distance'])
        self.assertIsNone(result['group_distances']['proximity'])

    def test_invalid_extracted_vector_is_revalidated(self):
        vector = adhesion_vector(self.description)
        vector['groups']['size']['prior3_selected_max_over_median'] = float('nan')
        vector['missing_features'] = []
        self.assertIsNone(distance(vector, self.description)['distance'])

    def test_zero_ratios_are_valid_but_zero_reference_denominators_are_missing(self):
        zero = adhesion_vector(self.description)
        for features in zero['groups'].values():
            for key in features:
                features[key] = 0.
        self.assertEqual(distance(zero, zero)['distance'], 0.)
        flat = [dict(bar, open=100., close=100., low=100., high=100.) for bar in self.bars]
        description = self.describe(flat)
        self.assertIsNone(distance(description, description)['distance'])
        self.assertTrue(adhesion_vector(description)['missing_features'])

    def test_extreme_finite_ratios_remain_finite_and_bounded(self):
        large = adhesion_vector(self.description)
        for features in large['groups'].values():
            for key in features:
                features[key] = 1e308
        result = distance(large, self.description)
        self.assertGreater(result['distance'], 0.)
        self.assertLessEqual(result['distance'], 1.)
        json.dumps(result, allow_nan=False)

    def test_sorted_reference_list_uses_lexical_ties_and_incomplete_comparisons_last(self):
        references = [dict(id=key, description=self.description) for key in ('z', 'b', 'a')]
        references.insert(0, dict(id='0_missing', description={}))
        ranked = rank_adhesion(self.description, references)
        self.assertEqual(ranked['nearest_reference_id'], 'a')
        self.assertEqual([item['reference_id'] for item in ranked['reference_distances']],
                         ['a', 'b', 'z', '0_missing'])
        self.assertEqual(ranked['complete_reference_count'], 3)
        self.assertEqual(ranked, rank_adhesion(self.description, list(reversed(references))))

    def test_unknown_or_absent_evidence_never_selects_a_reference(self):
        for candidate, references in (
            ({}, [dict(id='good', description=self.description)]),
            (self.description, []),
            (self.description, [dict(id='bad', description={})]),
        ):
            ranked = rank_adhesion(candidate, references)
            self.assertIsNone(ranked['nearest_reference_id'])
            self.assertIsNone(ranked['distance'])
            self.assertIsNone(ranked['adhesion_confirmed'])
        unknown = deepcopy(self.description)
        unknown['schema'] = 'unrecognized'
        self.assertIsNone(distance(unknown, unknown)['distance'])

    def test_invalid_or_duplicate_reference_ids_are_rejected(self):
        for references in ([{'id': ''}], [{'id': 5}], [{}, {}],
                           [{'id': 'same'}, {'id': 'same'}]):
            with self.assertRaisesRegex(ValueError, 'unique_nonempty_string_id'):
                rank_adhesion(self.description, references)

    def test_inputs_remain_unchanged_and_distance_is_symmetric(self):
        original = deepcopy(self.description)
        changed = deepcopy(self.bars)
        changed[24]['low'] = 95.
        other = self.describe(changed)
        result = distance(self.description, other)
        self.assertEqual(result['distance'], distance(other, self.description)['distance'])
        rank_adhesion(self.description, [dict(id='other', description=other)])
        self.assertEqual(original, self.description)


if __name__ == '__main__':
    unittest.main()
