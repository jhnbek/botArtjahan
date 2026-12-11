"""Arithmetic and time-boundary checks for the isolated attribution experiment."""
from copy import deepcopy
import unittest
from proposal.causal_breakout_observer import observe_next_close_cross, breakout_path_partition


class PathAttributionTests(unittest.TestCase):
    def setUp(self):
        self.bars = [{"close":v} for v in [100., 103., 104., 109., 112.]]
        self.boundary = dict(price=105., origin_index=0, known_index=1,
                             proof_indices=[0,1], source_field="independent_test_boundary")

    def observation(self, bars=None, boundary=None, kind="L", price=100.):
        return observe_next_close_cross(
            bars or self.bars, 2, kind, price, 10., [boundary or self.boundary], .5)[0]

    def partition(self, bars=None, observation=None, last=4, kind="L", prior=None):
        return breakout_path_partition(bars or self.bars, 2, last, kind, 100., 10.,
                                       observation, prior)

    def test_keeps_move_to_boundary_and_removes_continuation(self):
        result = self.partition(observation=self.observation())
        self.assertTrue(result["applied"])
        # 100→104 at contact, then 104→105 before breakout. Remove 105→109→112.
        self.assertEqual(result["raw_displacement"], 12.)
        self.assertEqual(result["breakout_excluded_positive_gain"], 7.)
        self.assertEqual(result["adjusted_displacement"], 5.)
        self.assertEqual(result["adjusted_path"], 5.)

    def test_short_is_exact_reflection(self):
        bars = [{"close":200.-b["close"]} for b in self.bars]
        boundary = dict(self.boundary, price=95.)
        observed = self.observation(bars, boundary, "H")
        short = self.partition(bars, observed, kind="H")
        long = self.partition(observation=self.observation())
        for key in ["raw_displacement","raw_path","breakout_excluded_positive_gain",
                    "adjusted_displacement","adjusted_path","adjusted_efficiency"]:
            self.assertEqual(short[key], long[key], key)

    def test_no_boundary_does_not_remove_genuine_rebound(self):
        result = self.partition()
        self.assertFalse(result["applied"])
        self.assertEqual(result["breakout_excluded_positive_gain"], 0.)
        self.assertEqual(result["adjusted_displacement"], 12.)

    def test_future_proof_cannot_change_past(self):
        boundary = dict(self.boundary, known_index=3, proof_indices=[0,3])
        observed = self.observation(boundary=boundary)
        observed["eligible_for_attribution_review"] = True  # Must not trust a claimed flag.
        result = self.partition(observation=observed)
        self.assertFalse(result["applied"])
        self.assertEqual(result["adjusted_displacement"], 12.)

    def test_same_contact_cannot_be_its_independent_boundary_proof(self):
        boundary = dict(self.boundary, known_index=2, proof_indices=[0,2])
        result = self.partition(observation=self.observation(boundary=boundary))
        self.assertFalse(result["applied"])

    def test_no_closed_next_bar_means_no_attribution(self):
        result = self.partition(observation=self.observation(), last=2)
        self.assertFalse(result["applied"])
        self.assertEqual(result["adjusted_displacement"], 4.)

    def test_negative_steps_still_reduce_efficiency(self):
        bars = self.bars[:4]+[{"close":107.},{"close":112.}]
        result = self.partition(bars, self.observation(bars), last=5)
        self.assertEqual(result["raw_path"], 16.)
        self.assertEqual(result["breakout_excluded_positive_gain"], 9.)
        self.assertEqual(result["adjusted_displacement"], 3.)
        self.assertEqual(result["adjusted_path"], 7.)
        self.assertAlmostEqual(result["adjusted_efficiency"], 3./7.)

    def test_existing_LP_gain_is_not_removed_twice(self):
        result = self.partition(observation=self.observation(), prior={3:5.})
        self.assertEqual(result["already_excluded_positive_gain"], 5.)
        self.assertEqual(result["breakout_excluded_positive_gain"], 3.)
        self.assertEqual(result["adjusted_displacement"], 4.)
        for step in result["steps"]:
            self.assertLessEqual(
                step["already_excluded_positive_gain"]+step["breakout_excluded_positive_gain"],
                max(0., step["directional_step"]))

    def test_beyond_boundary_at_contact_is_not_a_next_bar_breakout(self):
        bars = deepcopy(self.bars)
        bars[2]["close"] = 106.
        result = self.partition(bars, self.observation(bars))
        self.assertFalse(result["applied"])

    def test_no_next_close_cross_keeps_original_path(self):
        bars = deepcopy(self.bars)
        bars[3]["close"] = 104.5
        result = self.partition(bars, self.observation(bars))
        self.assertFalse(result["applied"])
        self.assertEqual(result["adjusted_displacement"], 12.)

    def test_unobserved_future_bars_do_not_change_result(self):
        observed = self.observation()
        result = self.partition(observation=observed)
        appended = self.bars+[{"close":200.},{"close":1.}]
        self.assertEqual(self.partition(appended, observed), result)

    def test_invalid_existing_gain_fails(self):
        with self.assertRaises(ValueError):
            self.partition(observation=self.observation(), prior={3:6.})

    def test_retrospective_quote_is_not_a_claim_of_early_discovery(self):
        boundary = dict(self.boundary, origin_index=10, source_closed_count=11,
                        attribution_mode="retrospective_quote_geometry")
        observed = self.observation(boundary=boundary)
        result = self.partition(observation=observed)
        self.assertTrue(result["applied"])
        self.assertEqual(result["adjusted_displacement"], 5.)
        self.assertFalse(observed["actual_historical_candidate_availability_established"])

    def test_retrospective_mode_does_not_allow_future_confirmation(self):
        boundary = dict(self.boundary, origin_index=10, source_closed_count=11,
                        attribution_mode="retrospective_quote_geometry",
                        known_index=3, proof_indices=[0,3])
        result = self.partition(observation=self.observation(boundary=boundary))
        self.assertFalse(result["applied"])
        self.assertEqual(result["adjusted_displacement"], 12.)


if __name__ == "__main__":
    unittest.main()
