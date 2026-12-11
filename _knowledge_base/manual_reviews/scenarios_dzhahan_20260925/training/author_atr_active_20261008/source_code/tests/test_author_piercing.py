import math
import unittest

from knowledge_bot.scenario_author_piercing import (
    classify_level_piercing, LUFT_MAX_FRACTION, BREAKOUT_MIN_FRACTION,
    AUTHOR_BREAKOUT_FRACTION, METHOD,
)


def at_fraction(fraction, direction='short', level=100.):
    return classify_level_piercing(level, level * (1 + fraction if direction == 'long' else 1 - fraction), direction)


class AuthorPiercingTests(unittest.TestCase):
    def test_original_reviewed_examples_keep_their_author_classification(self):
        luft = classify_level_piercing(59081.4, 59065.8, 'short')
        breakout = classify_level_piercing(633.6455279478943, 633.4, 'short')
        self.assertEqual(luft['status'], 'luft')
        self.assertEqual(breakout['status'], 'breakout')
        self.assertEqual(luft['penetration_fraction'], LUFT_MAX_FRACTION)
        self.assertEqual(breakout['penetration_fraction'], BREAKOUT_MIN_FRACTION)
        self.assertFalse(luft['breakout_confirmed'])
        self.assertTrue(breakout['breakout_confirmed'])

    def test_historical_examples_do_not_replace_new_exact_boundary(self):
        result = classify_level_piercing(633.6455279478943, 633.4, 'short')
        self.assertLess(result['penetration_percent'], .039)
        self.assertEqual(result['status'], 'breakout')
        self.assertEqual(result['calibration']['breakout']['author_rounded_percent'], .039)
        self.assertEqual(result['calibration']['luft']['author_rounded_percent'], .026)
        self.assertGreater(LUFT_MAX_FRACTION * 100, .026)
        self.assertNotEqual(LUFT_MAX_FRACTION, .026 / 100)
        self.assertNotEqual(BREAKOUT_MIN_FRACTION, .039 / 100)
        self.assertTrue(result['calibration']['historical_examples_only'])
        self.assertEqual(result['author_breakout_fraction'], .0003)
        self.assertEqual(result['author_breakout_percent'], .03)
        self.assertEqual(result['method'], METHOD)
        self.assertTrue(METHOD.endswith('_v2'))

    def test_previously_unknown_depths_use_confirmed_exact_boundary(self):
        for direction in ('long', 'short'):
            for fraction, expected in [(.00027, 'luft'), (.000299, 'luft'),
                                       (.0003, 'breakout'), (.000301, 'breakout'),
                                       (.00032, 'breakout'), (.00038, 'breakout')]:
                result = at_fraction(fraction, direction)
                self.assertEqual(result['status'], expected)
                self.assertEqual(result['breakout_confirmed'], expected == 'breakout')
                self.assertEqual(result['luft_confirmed'], expected == 'luft')
                self.assertFalse(result['intermediate_threshold_invented'])
                self.assertIsNone(result['bounds']['intermediate_interval'])

    def test_shallower_and_deeper_piercings_classify_without_ATR(self):
        for direction in ('long', 'short'):
            self.assertEqual(at_fraction(.5 * LUFT_MAX_FRACTION, direction)['status'], 'luft')
            self.assertEqual(at_fraction(BREAKOUT_MIN_FRACTION * 2, direction)['status'], 'breakout')
            self.assertFalse(at_fraction(BREAKOUT_MIN_FRACTION * 2, direction)['ATR_used'])

    def test_real_examples_mirror_after_price_subtraction(self):
        for level, low, expected in [(59081.4, 59065.8, 'luft'), (633.6455279478943, 633.4, 'breakout')]:
            high = 2 * level - low
            self.assertEqual(classify_level_piercing(level, high, 'long')['status'], expected)
            for scale in (1e-150, 1e-8, 1., 1e8, 1e150):
                self.assertEqual(classify_level_piercing(level * scale, low * scale, 'short')['status'], expected)
                self.assertEqual(classify_level_piercing(level * scale, high * scale, 'long')['status'], expected)

    def test_boundary_is_inclusive_with_only_machine_roundoff_tolerance(self):
        sample = at_fraction(AUTHOR_BREAKOUT_FRACTION)
        tolerance = sample['machine_comparison_absolute_fraction_tolerance']
        self.assertLess(tolerance, 2e-15)
        for direction in ('long', 'short'):
            for level in (1e-150, 1e-8, 1., 100., 1e8, 1e150):
                for delta, expected in [(-tolerance * 100, 'luft'),
                                        (0., 'breakout'),
                                        (tolerance * 100, 'breakout')]:
                    self.assertEqual(at_fraction(AUTHOR_BREAKOUT_FRACTION + delta,
                                                 direction, level)['status'], expected)
        self.assertFalse(sample['bounds']['lower_inclusive'])
        self.assertTrue(sample['bounds']['upper_inclusive'])

    def test_no_piercing_when_exact_or_on_the_other_side(self):
        for direction in ('long', 'short'):
            for fraction in (0., -.01):
                result = at_fraction(fraction, direction)
                self.assertEqual(result['status'], 'no_piercing')
                self.assertEqual(result['penetration_fraction'], 0.)
                self.assertFalse(result['breakout_confirmed'])
                self.assertFalse(result['luft_confirmed'])
                self.assertLessEqual(result['signed_fraction'], 0.)

    def test_price_denominator_is_the_level(self):
        result = classify_level_piercing(200., 201., 'long')
        self.assertEqual(result['penetration_fraction'], .005)
        self.assertEqual(result['penetration_percent'], .5)
        self.assertNotEqual(result['penetration_fraction'], 1 / 201.)

    def test_invalid_numbers_and_direction_are_rejected(self):
        for invalid in [None, True, False, 0, -1, '100', float('nan'), float('inf'), -float('inf'), 10**1000]:
            with self.subTest(value=invalid):
                with self.assertRaises(ValueError):
                    classify_level_piercing(invalid, 100, 'short')
                with self.assertRaises(ValueError):
                    classify_level_piercing(100, invalid, 'short')
        for direction in ['LONG', 'buy', '', None, True, [], {}]:
            with self.assertRaises(ValueError):
                classify_level_piercing(100, 101, direction)
        with self.assertRaisesRegex(ValueError, 'nonfinite_fraction'):
            classify_level_piercing(math.ulp(0.), 1e308, 'long')

    def test_no_hidden_timeframe_ATR_or_case_dependencies(self):
        for name in ['atr', 'interval_ms', 'scenario_id', 'previous_bars']:
            with self.assertRaises(TypeError):
                classify_level_piercing(100, 99, 'short', **{name: 1})
        first = classify_level_piercing(100, 99, 'short')
        first['bounds']['luft_max_fraction'] = 99
        first['calibration']['luft']['level'] = -1
        second = classify_level_piercing(100, 99, 'short')
        self.assertEqual(second['bounds']['luft_max_fraction'], AUTHOR_BREAKOUT_FRACTION)
        self.assertEqual(second['calibration']['luft']['level'], 59081.4)


if __name__ == '__main__':
    unittest.main()
