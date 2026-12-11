"""Distinct causal votes and guard counterexamples; no manufactured entries."""
import copy
import unittest

from knowledge_bot.scenario_prerequisite_majority import (
    apply_prerequisite_majority, count_prerequisites)
from knowledge_bot.scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


def fact(identifier, direction="long", *, known=1000, confirmed=True, **extra):
    return dict(prerequisite_id=identifier, direction=direction, known_at_ms=known,
                confirmed=confirmed, **extra)


def base(direction="short", *, action=None, at=2000):
    action = direction if action is None else action
    signal = action != "wait"
    return dict(action=action, predicted_direction=direction, decision_time_ms=at,
                predicts_entry=signal, execution_signal=signal, setup_ready=True,
                probabilities={"short": .6, "long": .3, "wait": .1},
                selected_setup="closed_full_H1", reason="closed_confirmation",
                setup_cycle="frozen_D1_level_side_cycle",
                execution_condition={"execution_signal": signal,
                                     "trigger": "closed_short_H1" if signal else None})


class PrerequisiteMajorityTests(unittest.TestCase):
    def test_seven_distinct_long_three_short_and_exact_mirror(self):
        facts = [fact(f"long_{i}") for i in range(7)]
        facts += [fact(f"short_{i}", "short") for i in range(3)]
        result = count_prerequisites(facts, 1000)
        self.assertEqual(result["counts"], {"long": 7, "short": 3})
        self.assertEqual(result["chosen_direction"], "long")
        mirrored = count_prerequisites([
            {**item, "direction": "short" if item["direction"] == "long" else "long"}
            for item in facts], 1000)
        self.assertEqual(mirrored["counts"], {"long": 3, "short": 7})
        self.assertEqual(mirrored["chosen_direction"], "short")

    def test_duplicate_semantic_premise_one_vote_even_with_new_evidence(self):
        facts = [fact("compression", known=1000, bars=[0, 1, 2, 3]),
                 fact("compression", known=1500, bars=[1, 2, 3, 4]),
                 fact("compression", known=500, bars=[0, 1]),
                 fact("false_breakout", "short")]
        result = count_prerequisites(facts, 2000)
        self.assertEqual(result["counts"], {"long": 1, "short": 1})
        self.assertEqual(result["duplicate_facts_not_counted"], 2)
        self.assertEqual(result["votes"][0]["known_at_ms"], 500)
        self.assertEqual(result["action"], "wait")

    def test_conflicting_confirmed_directions_for_same_premise_rejected(self):
        with self.assertRaisesRegex(ValueError, "conflicting_confirmed_directions"):
            count_prerequisites([fact("compression"), fact("compression", "short")], 1000)

    def test_future_fact_payload_not_parsed_and_boundary_is_inclusive(self):
        facts = [fact("known_on_boundary", known=1000),
                 {"known_at_ms": 1001, "confirmed": "invalid", "prerequisite_id": [],
                  "direction": {"poison": "not available"}}]
        result = count_prerequisites(facts, 1000)
        self.assertEqual(result["counts"], {"long": 1, "short": 0})
        self.assertEqual(result["ignored_future_facts"], 1)
        self.assertEqual(result["votes"][0]["known_at_ms"], 1000)

    def test_unknown_and_false_are_no_votes_not_opposite_votes(self):
        result = count_prerequisites([
            fact("compression", confirmed=False), fact("trend", confirmed=None),
            {"known_at_ms": 900, "confirmed": None}], 1000)
        self.assertEqual(result["counts"], {"long": 0, "short": 0})
        self.assertIsNone(result["chosen_direction"])
        self.assertEqual(result["status"], "no_confirmed_prerequisites")
        self.assertFalse(result["entry_permission_granted"])

    def test_zero_and_tie_suppress_entry_without_direction(self):
        for facts in ([], [fact("one"), fact("two", "short")]):
            with self.subTest(facts=facts):
                result = apply_prerequisite_majority(base(), count_prerequisites(facts, 2000))
                self.assertEqual(result["action"], "wait")
                self.assertIsNone(result["chosen_direction"])
                self.assertFalse(result["execution_signal"])
                self.assertIsNone(result["execution_condition"]["trigger"])

    def test_contrary_short_trigger_is_blocked_never_turned_into_long_entry(self):
        original = base("short")
        snapshot = copy.deepcopy(original)
        result = apply_prerequisite_majority(original, count_prerequisites([fact("compression")], 2000))
        self.assertEqual(original, snapshot)
        self.assertEqual(result["action"], "wait")
        self.assertEqual(result["chosen_direction"], "long")
        self.assertEqual(result["predicted_direction"], "short")
        self.assertFalse(result["predicts_entry"])
        self.assertFalse(result["execution_signal"])
        self.assertIsNone(result["execution_condition"]["trigger"])
        self.assertEqual(result["probabilities"], original["probabilities"])
        self.assertEqual(result["setup_cycle"], original["setup_cycle"])
        self.assertEqual(result["prerequisite_majority_guard"]["original_execution_condition"],
                         original["execution_condition"])
        self.assertTrue(result["prerequisite_majority_guard"]["correct_side_family_routing_needed"])

    def test_matching_existing_entry_kept_without_altering_its_evidence(self):
        original = base("long")
        result = apply_prerequisite_majority(original, count_prerequisites([fact("compression")], 2000))
        for key in original:
            self.assertEqual(result[key], original[key], msg=key)
        self.assertFalse(result["prerequisite_majority_guard"]["blocked_existing_signal"])

    def test_majority_does_not_create_entry_when_base_waits(self):
        for direction in ("long", "short"):
            original = base(direction, action="wait")
            result = apply_prerequisite_majority(original, count_prerequisites([fact("compression")], 2000))
            self.assertEqual(result["action"], "wait")
            self.assertFalse(result["execution_signal"])
            self.assertEqual(result["reason"], original["reason"])

    def test_same_cycle_clock_and_30h_expiry_never_renewed(self):
        permission = 1000
        for at in (permission + SCENARIO_LIFETIME_MS - 1,
                   permission + SCENARIO_LIFETIME_MS):
            before = apply_setup_expiry(base("short", at=at), setup_known_at_ms=permission)
            majority = count_prerequisites([fact("compression", known=at)], at)
            result = apply_prerequisite_majority(before, majority)
            self.assertEqual(result["setup_cycle"], before["setup_cycle"])
            self.assertEqual(result["setup_expiry"], before["setup_expiry"])
            self.assertEqual(result["setup_expiry"]["deadline_ms"], permission + SCENARIO_LIFETIME_MS)
            if at == permission + SCENARIO_LIFETIME_MS:
                self.assertEqual(result["reason"], "scenario_expired_after_30h")
                self.assertEqual(result["action"], "wait")
            with self.assertRaisesRegex(ValueError, "same_scenario_cannot_reset"):
                apply_setup_expiry(result, setup_known_at_ms=permission + 1)

    def test_assessment_from_future_rejected_at_guard(self):
        with self.assertRaisesRegex(ValueError, "assessment_is_from_future"):
            apply_prerequisite_majority(base(at=1000), count_prerequisites([fact("later", known=1001)], 1001))

    def test_invalid_known_past_payload_and_timestamps_rejected(self):
        for item in (fact("", "long"), fact("a", "neutral"), fact("a", confirmed=1),
                     fact("a", known=-1), fact("a", known=True)):
            with self.subTest(item=item), self.assertRaises(ValueError):
                count_prerequisites([item], 1000)
        with self.assertRaises(ValueError):
            count_prerequisites([], True)


if __name__ == "__main__":
    unittest.main()
