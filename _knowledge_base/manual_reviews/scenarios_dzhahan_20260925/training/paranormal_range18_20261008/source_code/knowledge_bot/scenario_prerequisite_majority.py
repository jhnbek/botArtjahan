"""Equal-weight, distinct prerequisite majority and a non-fabricating guard.

The author chooses direction by the greater number of confirmed prerequisites.
This module counts facts already supplied by separate, sourced detectors. It
does not claim the detector registry is complete. A repeated semantic premise
is one vote even when its evidence contains several bars or several features.

Tie/no evidence -> no direction is a conservative implementation convention.
The guard can suppress an entry contrary to the majority but cannot construct
the other direction's entry condition. Model direction, probabilities, cycle
identity and expiry metadata remain available unchanged.
"""
from __future__ import annotations

from collections.abc import Mapping


MAJORITY_SCHEMA = "distinct_confirmed_prerequisite_majority_v1"


def _timestamp(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative integer timestamp")
    return value


def count_prerequisites(facts, cutoff_ms):
    """Count causal facts; each semantic ``prerequisite_id`` has one vote.

    Fact schema: ``prerequisite_id``, ``direction`` (long/short),
    ``known_at_ms`` and ``confirmed`` (True, False or None). False/None means
    no confirmed positive fact, never a vote for the opposite direction.
    Future records are discarded after reading their timestamp, before any
    other payload is parsed. Unconfirmed records need no directional payload.

    Repeated confirmed IDs in one direction count once. Confirmed conflicting
    directions for one ID are a registry error and are rejected, not guessed.
    Detector evidence on the earliest available duplicate is retained.
    """
    cutoff_ms = _timestamp(cutoff_ms, "cutoff_ms")
    by_id = {}
    ignored_future = ignored_unconfirmed = duplicates = 0
    for position, fact in enumerate(facts):
        if not isinstance(fact, Mapping):
            raise ValueError(f"fact {position} must be a mapping")
        known = _timestamp(fact.get("known_at_ms"), f"fact {position} known_at_ms")
        if known > cutoff_ms:
            ignored_future += 1
            continue
        confirmed = fact.get("confirmed")
        if confirmed is not True:
            if confirmed is not False and confirmed is not None:
                raise ValueError(f"fact {position} confirmed must be True, False or None")
            ignored_unconfirmed += 1
            continue
        identifier, direction = fact.get("prerequisite_id"), fact.get("direction")
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError(f"fact {position} prerequisite_id must be a nonempty semantic string")
        if direction not in ("long", "short"):
            raise ValueError(f"fact {position} direction must be long or short")
        previous = by_id.get(identifier)
        if previous is not None:
            if previous["direction"] != direction:
                raise ValueError(f"conflicting_confirmed_directions_for_prerequisite:{identifier}")
            duplicates += 1
            if known >= previous["known_at_ms"]:
                continue
        by_id[identifier] = dict(fact)
    votes = sorted(by_id.values(), key=lambda fact: fact["prerequisite_id"])
    counts = {side: sum(fact["direction"] == side for fact in votes)
              for side in ("long", "short")}
    chosen = ("long" if counts["long"] > counts["short"] else
              "short" if counts["short"] > counts["long"] else None)
    status = ("strict_prerequisite_majority" if chosen else
              "no_confirmed_prerequisites" if not votes else "tied_prerequisites")
    return {
        "schema": MAJORITY_SCHEMA,
        "cutoff_ms": cutoff_ms,
        "counts": counts,
        "chosen_direction": chosen,
        "action": chosen or "wait",
        "status": status,
        "votes": votes,
        "counted_distinct_prerequisites": len(votes),
        "ignored_future_facts": ignored_future,
        "ignored_unconfirmed_facts": ignored_unconfirmed,
        "duplicate_facts_not_counted": duplicates,
        "all_prerequisites_equal_weight": True,
        "tie_policy_is_conservative_implementation": True,
        "registry_completeness_established": False,
        "entry_permission_granted": False,
    }


def apply_prerequisite_majority(base, assessment):
    """Suppress unsupported direction; never turn a contrary trigger into entry.

    ``predicted_direction`` remains the original model's direction. The separate
    ``chosen_direction`` is the counted majority, possibly None. Their mismatch
    means correct-side family selection is still needed. The original cycle
    must never silently become the opposite direction's cycle.

    Existing WAIT/expiry decisions are preserved. A matching existing entry is
    preserved; a contrary or tied entry becomes WAIT with its trigger removed.
    When base has an observation timestamp, an assessment from its future is
    rejected. Otherwise the caller must bind this assessment to its cutoff.
    """
    if not isinstance(base, Mapping) or not isinstance(assessment, Mapping):
        raise ValueError("base and assessment must be mappings")
    if assessment.get("schema") != MAJORITY_SCHEMA:
        raise ValueError("invalid_prerequisite_majority_schema")
    cutoff = _timestamp(assessment.get("cutoff_ms"), "assessment cutoff_ms")
    counts = assessment.get("counts")
    if (not isinstance(counts, Mapping)
            or any(type(counts.get(side)) is not int or counts[side] < 0
                   for side in ("long", "short"))):
        raise ValueError("invalid_prerequisite_counts")
    expected = ("long" if counts["long"] > counts["short"] else
                "short" if counts["short"] > counts["long"] else None)
    if assessment.get("chosen_direction") != expected:
        raise ValueError("chosen_direction_does_not_match_strict_majority")
    observed = base.get("observed_at_ms", base.get("decision_time_ms"))
    if observed is not None:
        observed = _timestamp(observed, "base observation time")
        if cutoff > observed:
            raise ValueError("prerequisite_assessment_is_from_future")
    action = base.get("action", "wait")
    emits_entry = (action in ("long", "short") or base.get("execution_signal") is True
                   or base.get("predicts_entry") is True)
    trigger_direction = (action if action in ("long", "short")
                         else base.get("predicted_direction"))
    if emits_entry and trigger_direction not in ("long", "short"):
        raise ValueError("entry_signal_has_no_valid_direction")
    blocked = emits_entry and (expected is None or trigger_direction != expected)
    guard = {
        "schema": "prerequisite_majority_direction_guard_v1",
        "blocked_existing_signal": blocked,
        "original_action": action,
        "original_reason": base.get("reason"),
        "original_predicted_direction": base.get("predicted_direction"),
        "original_execution_signal": base.get("execution_signal"),
        "original_execution_condition": base.get("execution_condition"),
        "correct_side_family_routing_needed": (
            expected is not None and base.get("predicted_direction") != expected),
        "opposite_trigger_reused_for_entry": False,
        "setup_cycle_changed": False,
        "expiry_clock_reset": False,
    }
    result = {**base, "chosen_direction": expected,
              "prerequisite_majority": dict(assessment),
              "prerequisite_majority_guard": guard}
    if not blocked:
        return result
    reason = ("no_strict_prerequisite_majority" if expected is None
              else "entry_direction_opposes_prerequisite_majority")
    condition = {**(base.get("execution_condition") or {}),
                 "execution_signal": False, "trigger": None, "status": reason}
    return {**result, "action": "wait", "predicts_entry": False,
            "execution_signal": False, "setup_ready": False,
            "reason": reason, "execution_condition": condition}
