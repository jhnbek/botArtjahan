"""Boundary regressions for the version-bound negative quote memoization."""
import unittest

from scan_latest import quote_predicates


class QuotePredicateTests(unittest.TestCase):
    def key(self, price, previous=100, at=1, atr=1):
        return quote_predicates(100, atr, 0, dict(
            price=price, previous_price=previous, observed_at_ms=at))

    def test_exact_hour_boundary_never_reuses_intrahour_wait(self):
        self.assertNotEqual(self.key(99, at=0), self.key(99, at=1))
        self.assertEqual(self.key(99, at=1), self.key(99, at=2))

    def test_strict_ATR_and_tolerant_ATR_are_distinct_predicates(self):
        almost = self.key(101-5e-13)
        exact = self.key(101)
        self.assertFalse(almost[7])
        self.assertTrue(almost[8])
        self.assertTrue(exact[7])
        self.assertNotEqual(almost, exact)

    def test_fractional_zone_default_relative_tolerance_is_preserved(self):
        just_outside_direct = self.key(100*(1+.003+2e-12))
        self.assertFalse(just_outside_direct[9])
        self.assertTrue(just_outside_direct[10])
        self.assertFalse(self.key(100*(1+.003+4e-12))[10])

    def test_previous_price_equality_is_not_an_incoming_crossing(self):
        self.assertNotEqual(self.key(100.1, previous=99.9), self.key(100.1, previous=100))
        self.assertNotEqual(self.key(99.9, previous=100.1), self.key(99.9, previous=100))

    def test_new_closed_H1_ATR_does_not_reuse_old_trigger_state(self):
        self.assertNotEqual(self.key(101.1, atr=1), self.key(101.1, atr=1.2))

    def test_both_directional_price_predicates_are_present(self):
        positive = self.key(101, previous=99)
        negative = self.key(99, previous=101)
        self.assertEqual(positive[7:12], negative[12:17])
        self.assertEqual(positive[12:17], negative[7:12])


if __name__ == "__main__":
    unittest.main()
