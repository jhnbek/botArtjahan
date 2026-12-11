import unittest

from knowledge_bot.scenario_close_at_extreme import analyze_close_at_extreme


class CloseAtExtremeTests(unittest.TestCase):
    def bar(self, wick=1., opposite_wick=2., mirror=False):
        b = dict(open=100., close=110., high=110.+wick, low=100.-opposite_wick)
        if mirror:
            b = dict(open=300-b['open'], close=300-b['close'],
                     high=300-b['low'], low=300-b['high'])
        return b

    def test_ten_percent_body_inclusive_and_mirrored(self):
        for mirror, side in ((False, 'long'), (True, 'short')):
            for wick in (0., .99999, 1.):
                with self.subTest(mirror=mirror, wick=wick):
                    r = analyze_close_at_extreme(self.bar(wick, mirror=mirror), 10.)
                    self.assertIs(r['confirmed'], True)
                    self.assertEqual(r['direction'], side)

    def test_above_ten_percent_body_fails_even_with_large_opposite_wick(self):
        for mirror in (False, True):
            for opposite_wick in (2., 50.):
                r = analyze_close_at_extreme(self.bar(1.0001, opposite_wick, mirror), 10.)
                self.assertIs(r['confirmed'], False)

    def test_a_short_body_near_range_extreme_does_not_pass(self):
        r = analyze_close_at_extreme(dict(open=108, close=109, high=110, low=90), 10.)
        self.assertIs(r['confirmed'], False)
        self.assertEqual(r['wick_body_fraction'], 1.)

    def test_doji_and_zero_range_have_no_direction_vote(self):
        for high, low in ((100, 100), (101, 99)):
            r = analyze_close_at_extreme(dict(open=100, close=100, high=high, low=low), 10.)
            self.assertIsNone(r['direction'])
            self.assertIs(r['confirmed'], False)

    def test_paranormal_threshold_requires_intraday_evidence_in_both_directions(self):
        for mirror in (False, True):
            # Full range18 / author ATR10 = exactly1.8; body remains10.
            r = analyze_close_at_extreme(self.bar(0., opposite_wick=8., mirror=mirror), 10.)
            self.assertIs(r['paranormal'], True)
            self.assertIsNone(r['confirmed'])
            self.assertTrue(r['intraday_accumulation_required'])
            self.assertEqual(r['range_prior_ATR'], 1.8)
            self.assertEqual(r['body_prior_ATR'], 1.)
            r = analyze_close_at_extreme(self.bar(0., opposite_wick=7.999, mirror=mirror), 10.)
            self.assertIs(r['confirmed'], True)

    def test_old_body_threshold_no_longer_classifies_PN_and_small_body_can(self):
        ordinary = analyze_close_at_extreme(dict(open=100., close=116., high=116., low=99.9), 10.)
        self.assertFalse(ordinary['paranormal'])
        self.assertTrue(ordinary['confirmed'])
        large_range = analyze_close_at_extreme(dict(open=109., close=110., high=110., low=92.), 10.)
        self.assertEqual(large_range['body_prior_ATR'], .1)
        self.assertTrue(large_range['paranormal'])
        self.assertIsNone(large_range['confirmed'])

    def test_invalid_geometry_or_scale_is_rejected(self):
        for atr in (0., -1., float('nan'), True, '10'):
            with self.assertRaises(ValueError):
                analyze_close_at_extreme(self.bar(), atr)
        with self.assertRaises(ValueError):
            analyze_close_at_extreme(dict(open=100, close=110, high=109, low=99), 10.)


if __name__ == '__main__':
    unittest.main()
