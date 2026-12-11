"""Resolve a positive D1 tie for an already executable fresh full-H1 zone entry.

The existing full-bar family records a typed confirmation and proximity policy,
not the string trigger used by the older D1 tie resolver. This adapter bridges
that representation only. It never creates a missing family, changes votes,
chooses an opposite side, or revives a previous full-H1 confirmation.
"""
from __future__ import annotations

from copy import deepcopy
import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_confirmation_zone_policy import ZONE_MIN, ZONE_MAX
from .scenario_entry_execution import SCHEMA, _event
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_reviewed_reverse_lp_atr import predict_with_reviewed_reverse_lp_atr
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


RULE_VERSION = "fresh_full_H1_observed_zone_positive_D1_tie_v1"


def _positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def apply_full_h1_zone_tie(base, daily, hourly, level, cutoff, signal_daily_open, *,
                           level_bounds=None, price_event=None):
    """Restore only a selected, fresh full-H1 zone entry blocked by a D1 tie.

    The caller supplies the exact-time output of the current public chain.
    Other families, other WAIT gates, previously consumed cycles and expiry
    remain unchanged. An intrahour execution requires the current observed
    quote; a future/current candle's extremes cannot authorize the entry.
    """
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY):
        raise ValueError("invalid_full_H1_zone_tie_time")
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _positive(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_positive(x) for x in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError("invalid_full_H1_zone_tie_level_or_bounds")
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event["observed_at_ms"]
    if (not isinstance(base, dict) or base.get("schema") != SCHEMA
            or type(base.get("execution_signal")) is not bool
            or base.get("automatic_order_execution_allowed") is not False
            or type(base.get("decision_time_ms")) is not int or base["decision_time_ms"] != cutoff
            or type(base.get("observed_at_ms")) is not int or base["observed_at_ms"] != at):
        raise ValueError("full_H1_zone_tie_base_must_match_cutoff_and_observation")
    # Preserve the full public output byte-for-byte for unrelated families.
    if (base.get("action") != "wait" or base["execution_signal"]
            or base.get("reason") != "no_strict_prerequisite_majority"
            or base.get("selected_setup") != "full_bar_confirmation"
            or base.get("duplicate_signal_suppressed") is True):
        return dict(base)
    guard = base.get("prerequisite_majority_guard") or {}
    raw = guard.get("original_execution_condition") or {}
    side = guard.get("original_action")
    if (guard.get("blocked_existing_signal") is not True
            or guard.get("original_execution_signal") is not True
            or side not in ("long", "short")
            or base.get("predicted_direction") != side
            or guard.get("original_predicted_direction") != side
            or guard.get("original_reason") != "causal_full_bar_beyond_level"
            or raw.get("policy") != "wait_for_level_proximity"
            or raw.get("status") != "observed_price_in_entry_zone"
            or raw.get("trigger_met") is not True or raw.get("setup_confirmed") is not True):
        return dict(base)
    permission = signal_daily_open + DAY
    expiry = base.get("setup_expiry") or {}
    if (expiry.get("setup_known_at_ms") != permission
            or expiry.get("deadline_ms") != permission + SCENARIO_LIFETIME_MS
            or expiry.get("lifetime_ms") != SCENARIO_LIFETIME_MS
            or expiry.get("observed_at_ms") != at):
        raise ValueError("full_H1_zone_tie_requires_original_D1_lifetime")
    if expiry.get("expired") or at >= permission + SCENARIO_LIFETIME_MS:
        return apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    # A later proximity event cannot relabel an old full bar as fresh evidence.
    known = raw.get("confirmation_known_at_ms")
    if type(known) is not int or known != cutoff or known < permission + HOUR:
        return dict(base)
    ledger = base.get("daily_prerequisite_ledger") or {}
    assessment = base.get("prerequisite_majority") or {}
    d = closed_prefix(daily, permission, DAY)
    if (d[-1]["open_time_ms"] != signal_daily_open
            or ledger.get("cutoff_ms") != cutoff or ledger.get("context_known_at_ms") != permission
            or ledger.get("signal_daily_open_time_ms") != signal_daily_open
            or ledger.get("context_bar_open_times") != [b["open_time_ms"] for b in d[-4:]]
            or assessment.get("cutoff_ms") != permission):
        raise ValueError("full_H1_zone_tie_requires_exact_causal_D1_ledger")
    counted = count_prerequisites(ledger.get("facts", []), permission)
    if (assessment.get("counts") != counted["counts"]
            or any(type(x) is not int for x in (assessment.get("counts") or {}).values())
            or assessment.get("votes") != counted["votes"]
            or assessment.get("chosen_direction") != counted["chosen_direction"]):
        raise ValueError("full_H1_zone_tie_D1_assessment_mismatch")
    if counted["counts"]["long"] != counted["counts"]["short"] or counted["counts"]["long"] == 0:
        return dict(base)
    h = closed_prefix(hourly, cutoff, HOUR)
    last = h[-1]
    if (last["close_time_ms"] != known or last["open_time_ms"] != known-HOUR
            or not all(_positive(last.get(k)) for k in ("open", "high", "low", "close"))
            or last["high"] < max(last["open"], last["close"])
            or last["low"] > min(last["open"], last["close"])):
        raise ValueError("full_H1_zone_tie_invalid_confirmation_bar")
    if not (last["low"] > bounds[1] if side == "long" else last["high"] < bounds[0]):
        return dict(base)
    price = last["close"] if event is None else event["price"]
    if raw.get("observed_price") != price or raw.get("observed_at_ms") != at:
        raise ValueError("full_H1_zone_tie_original_quote_mismatch")
    sign = 1 if side == "long" else -1
    zone = sorted((level*(1+sign*ZONE_MIN), level*(1+sign*ZONE_MAX)))
    declared = raw.get("entry_zone") or {}
    if (declared.get("lower") != zone[0] or declared.get("upper") != zone[1]
            or declared.get("min_distance_fraction") != ZONE_MIN
            or declared.get("max_distance_fraction") != ZONE_MAX):
        raise ValueError("full_H1_zone_tie_original_zone_mismatch")
    distance = sign*(price/level-1)
    inside = ((distance >= ZONE_MIN or math.isclose(distance, ZONE_MIN, abs_tol=1e-12))
              and (distance <= ZONE_MAX or math.isclose(distance, ZONE_MAX, abs_tol=1e-12)))
    if not inside:
        return dict(base)
    evidence = dict(rule_version=RULE_VERSION, applied=True, direction=side,
        kind="closed_full_H1_then_observed_zone", known_at_ms=known, bar=deepcopy(last),
        level_bounds=list(bounds), observed_at_ms=at, observed_price=price,
        distance_fraction=distance, zone=zone, daily_votes_unchanged=True,
        entry_created_from_model_readiness=False, original_entry_gate_preserved=True,
        setup_cycle_changed=False, expiry_clock_reset=False, exact_fill_assumed=False,
        policy_is_research_candidate=True, automatic_order_execution_allowed=False)
    result = {**base, "action": side, "predicts_entry": True, "execution_signal": True,
        "setup_ready": True, "chosen_direction": side,
        "chosen_direction_source": "positive_D1_tie_resolved_by_closed_H1_and_zone",
        "reason": guard["original_reason"], "execution_condition": deepcopy(raw),
        "prerequisite_majority_guard": {**guard, "blocked_existing_signal": False,
            "daily_tie_resolved_by_closed_H1_and_zone": True},
        "daily_tie_H1_zone_confirmation": evidence}
    return apply_setup_expiry(result, setup_known_at_ms=permission, observed_at_ms=at)


def predict_with_full_h1_zone_tie(daily, hourly, level, cutoff, signal_daily_open,
                                  model, *, reverse_lp_atr_review=None,
                                  entry_policy="at_confirmation", level_bounds=None,
                                  price_event=None, intraday_accumulation_review=None,
                                  direction_prerequisite_review=None,
                                  no_reaction_review=None, market_symbol=None,
                                  market_category=None, daily_scale_method='legacy_prior_TR14'):
    base = predict_with_reviewed_reverse_lp_atr(daily, hourly, level, cutoff,
        signal_daily_open, model, reverse_lp_atr_review=reverse_lp_atr_review,
        entry_policy=entry_policy, level_bounds=level_bounds, price_event=price_event,
        intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol,
        market_category=market_category, daily_scale_method=daily_scale_method)
    return apply_full_h1_zone_tie(base, daily, hourly, level, cutoff, signal_daily_open,
        level_bounds=level_bounds, price_event=price_event)
