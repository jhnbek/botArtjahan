"""The author's low-update comparison uses completed closes, not wick lows."""

import unittest

from knowledge_bot.author_bar_progression import updates_lows


class AuthorBarProgressionTests(unittest.TestCase):
    def test_btc_august_29_to_30_2025_does_not_update_lows(self):
        # Frozen BTC D1 history: Low falls from 107432.6 to 107300.0,
        # while Close rises from 108355.3 to 108780.7.
        self.assertFalse(updates_lows(108355.3, 108780.7))

    def test_btc_august_31_to_september_1_2025_does_not_update_lows(self):
        # Low falls from 108008.4 to 107202.0, but Close rises.
        self.assertFalse(updates_lows(108200.0, 109191.8))

    def test_lower_wick_with_higher_close_does_not_update_lows(self):
        previous = {"low": 90.0, "close": 100.0}
        current = {"low": 80.0, "close": 105.0}
        self.assertLess(current["low"], previous["low"])
        self.assertFalse(updates_lows(previous["close"], current["close"]))

    def test_lower_close_without_lower_wick_updates_lows(self):
        previous = {"low": 90.0, "close": 110.0}
        current = {"low": 95.0, "close": 100.0}
        self.assertGreater(current["low"], previous["low"])
        self.assertTrue(updates_lows(previous["close"], current["close"]))

    def test_equal_closes_do_not_update_lows(self):
        self.assertFalse(updates_lows(100, 100.0))

    def test_integer_comparison_does_not_require_float_conversion(self):
        self.assertTrue(updates_lows(10**400, 10**400 - 1))

    def test_rejects_non_numeric_values_in_either_position(self):
        for value in (None, True, False, "100", [], {}):
            for pair in ((value, 100.0), (100.0, value)):
                with self.subTest(pair=pair), self.assertRaises(TypeError):
                    updates_lows(*pair)

    def test_rejects_non_finite_values_in_either_position(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            for pair in ((value, 100.0), (100.0, value)):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    updates_lows(*pair)


if __name__ == "__main__":
    unittest.main()
