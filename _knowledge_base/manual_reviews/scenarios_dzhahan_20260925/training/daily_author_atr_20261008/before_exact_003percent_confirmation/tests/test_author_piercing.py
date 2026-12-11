import math
import unittest

from knowledge_bot.scenario_author_piercing import (
    classify_level_piercing, LUFT_MAX_FRACTION, BREAKOUT_MIN_FRACTION,
)


def at_fraction(fraction, direction='short', level=100.):
    return classify_level_piercing(level, level * (1 + fraction if direction == 'long' else 1 - fraction), direction)


class AuthorPiercingTests(unittest.TestCase):
    def test_original_reviewed_prices_define_inclusive_bounds(self):
        luft = classify_level_piercing(59081.4, 59065.8, 'short')
        breakout = classify_level_piercing(633.6455279478943, 633.4, 'short')
        self.assertEqual(luft['status'], 'luft')
        self.assertEqual(breakout['status'], 'breakout')
        self.assertEqual(luft['penetration_fraction'], LUFT_MAX_FRACTION)
        self.assertEqual(breakout['penetration_fraction'], BREAKOUT_MIN_FRACTION)
        self.assertFalse(luft['breakout_confirmed'])
        self.assertTrue(breakout['breakout_confirmed'])

    def test_rounded_author_percentages_are_evidence_not_exact_replacement_bounds(self):
        result = classify_level_piercing(633.6455279478943, 633.4, 'short')
        self.assertLess(result['penetration_percent'], .039)
        self.assertEqual(result['status'], 'breakout')
        self.assertEqual(result['calibration']['breakout']['author_rounded_percent'], .039)
        self.assertEqual(result['calibration']['luft']['author_rounded_percent'], .026)
        self.assertGreater(LUFT_MAX_FRACTION * 100, .026)
        self.assertNotEqual(LUFT_MAX_FRACTION, .026 / 100)
        self.assertNotEqual(BREAKOUT_MIN_FRACTION, .039 / 100)

    def test_intermediate_depth_stays_unknown_in_both_directions(self):
        for direction in ('long', 'short'):
            for fraction in [LUFT_MAX_FRACTION + 1e-8,
                             (LUFT_MAX_FRACTION + BREAKOUT_MIN_FRACTION) / 2,
                             BREAKOUT_MIN_FRACTION - 1e-8]:
                result = at_fraction(fraction, direction)
                self.assertEqual(result['status'], 'uncertain')
                self.assertIsNone(result['breakout_confirmed'])
                self.assertIsNone(result['luft_confirmed'])
                self.assertFalse(result['intermediate_threshold_invented'])

    def test_shallower_and_deeper_piercings_classify_without_ATR(self):
        for direction in ('long', 'short'):
            self.assertEqual(at_fraction(.5 * LUFT_MAX_FRACTION, direction)['status'], 'luft')
            self.assertEqual(at_fraction(BREAKOUT_MIN_FRACTION * 2, direction)['status'], 'breakout')
            self.assertFalse(at_fraction(BREAKOUT_MIN_FRACTION * 2, direction)['ATR_used'])

    def test_real_upper_and_lower_bounds_mirror_after_price_subtraction(self):
        for level, low, expected in [(59081.4, 59065.8, 'luft'), (633.6455279478943, 633.4, 'breakout')]:
            high = 2 * level - low
            self.assertEqual(classify_level_piercing(level, high, 'long')['status'], expected)
            for scale in (1e-150, 1e-8, 1., 1e8, 1e150):
                self.assertEqual(classify_level_piercing(level * scale, low * scale, 'short')['status'], expected)
                self.assertEqual(classify_level_piercing(level * scale, high * scale, 'long')['status'], expected)

    def test_float_comparison_tolerance_does_not_fill_unconfirmed_gap(self):
        sample = at_fraction(LUFT_MAX_FRACTION)
        tolerance = sample['machine_comparison_absolute_fraction_tolerance']
        self.assertLess(tolerance, 2e-15)
        self.assertLess(tolerance * 1e9, BREAKOUT_MIN_FRACTION - LUFT_MAX_FRACTION)
        self.assertEqual(at_fraction(LUFT_MAX_FRACTION + tolerance * 100)['status'], 'uncertain')
        self.assertEqual(at_fraction(BREAKOUT_MIN_FRACTION - tolerance * 100)['status'], 'uncertain')
        self.assertEqual(at_fraction(LUFT_MAX_FRACTION)['status'], 'luft')
        self.assertEqual(at_fraction(BREAKOUT_MIN_FRACTION)['status'], 'breakout')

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
        self.assertEqual(second['bounds']['luft_max_fraction'], LUFT_MAX_FRACTION)
        self.assertEqual(second['calibration']['luft']['level'], 59081.4)


if __name__ == '__main__':
    unittest.main()
