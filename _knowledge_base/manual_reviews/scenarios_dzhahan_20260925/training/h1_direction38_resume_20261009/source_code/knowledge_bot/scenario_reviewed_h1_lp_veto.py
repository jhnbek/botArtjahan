"""Source-reviewed veto of one H1 LP used to resolve a positive D1 tie.

This consumes an explicit author's rejection of an exact closed H1 pattern.
It does not detect a universal dangerous-wick ratio, create an opposite entry,
change daily votes, or prohibit later independent direction confirmations.
Source bytes must be verified by the caller before supplying the review.
"""
from __future__ import annotations

from copy import deepcopy
import math
import re

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_entry_execution import SCHEMA, _event
from .scenario_full_h1_zone_tie import predict_with_full_h1_zone_tie
from .scenario_hourly_false_breakout import assess_closed_hourly_false_breakout
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


REVIEW_SCHEMA = "reviewed_H1_false_breakout_direction_veto_v1"
RULE_VERSION = "source_reviewed_H1_LP_tie_confirmation_veto_v1"


def _positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _bar(value, opening, interval):
    if (not isinstance(value, dict)
            or type(value.get("open_time_ms")) is not int
            or type(value.get("close_time_ms")) is not int
            or value["open_time_ms"] != opening or opening % interval
            or value["close_time_ms"] != opening + interval
            or not all(_positive(value.get(k)) for k in ("open", "high", "low", "close"))
            or value["high"] < max(value["open"], value["close"])
            or value["low"] > min(value["open"], value["close"])):
        raise ValueError("H1_LP_veto_invalid_source_bar")
    return {key: value[key] for key in ("open_time_ms", "close_time_ms", "open", "high", "low", "close")}


def _context(review, daily, hourly, level, bounds, cutoff, signal_daily_open,
             market_symbol, market_category):
    if (not isinstance(review, dict) or review.get("schema") != REVIEW_SCHEMA
            or review.get("explicit_author_supervision") is not True
            or review.get("decision") != "reject_this_H1_LP_as_D1_tie_confirmation"
            or review.get("scope") != "exact_reviewed_closed_H1_confirmation_only"):
        raise ValueError("invalid_H1_LP_veto_review_schema_or_scope")
    side = review.get("forbidden_direction")
    if side not in ("long", "short"):
        raise ValueError("invalid_H1_LP_veto_direction")
    if (not isinstance(market_symbol, str) or not market_symbol.strip()
            or not isinstance(market_category, str) or not market_category.strip()
            or review.get("market_symbol") != market_symbol
            or review.get("market_category") != market_category):
        raise ValueError("H1_LP_veto_market_identity_mismatch")
    if (not _positive(review.get("level")) or review["level"] != level
            or not isinstance(review.get("level_bounds"), (list, tuple))
            or len(review["level_bounds"]) != 2
            or not all(_positive(x) for x in review["level_bounds"])
            or list(review["level_bounds"]) != list(bounds)):
        raise ValueError("H1_LP_veto_level_or_bounds_mismatch")
    if (not isinstance(review.get("source_ref"), str) or not review["source_ref"].strip()
            or not isinstance(review.get("source_sha256"), str)
            or re.fullmatch(r"[0-9a-fA-F]{64}", review["source_sha256"]) is None):
        raise ValueError("H1_LP_veto_requires_source_reference_and_SHA256")
    permission = signal_daily_open + DAY
    known = review.get("known_at_ms")
    if (type(review.get("daily_known_at_ms")) is not int
            or review["daily_known_at_ms"] != permission
            or type(known) is not int or known % HOUR
            or not permission + HOUR <= known < permission + SCENARIO_LIFETIME_MS):
        raise ValueError("H1_LP_veto_invalid_known_time")
    d = closed_prefix(daily, permission, DAY)
    if _bar(d[-1], signal_daily_open, DAY) != _bar(review.get("signal_daily_bar"), signal_daily_open, DAY):
        raise ValueError("H1_LP_veto_source_D1_mismatch")
    rows = review.get("hourly_bars")
    if not isinstance(rows, list) or len(rows) != (known-permission)//HOUR:
        raise ValueError("H1_LP_veto_requires_complete_closed_H1_context")
    context = dict(direction=side, known_at_ms=known, daily_known_at_ms=permission,
        source_ref=review["source_ref"], source_sha256=review["source_sha256"],
        source_bytes_verification_required_by_caller=True,
        explicit_author_supervision=True, general_dangerous_wick_detector=False,
        forbids_other_future_confirmations=False, hourly_bars_verified=False)
    # A source-reviewed H1 premise explains this veto. It is not a new D1
    # vote, an automatic detector, or permission for an opposite entry.
    premise = review.get("hourly_prerequisite")
    if premise is not None:
        if (not isinstance(premise, dict)
                or set(premise) != {"prerequisite_id", "direction", "name"}
                or premise["prerequisite_id"] != "H1.adhesion_without_D1_LP_reaction"
                or premise["direction"] != ("long" if side == "short" else "short")
                or not isinstance(premise["name"], str) or not premise["name"].strip()):
            raise ValueError("H1_LP_veto_invalid_hourly_prerequisite")
        context["hourly_prerequisite"] = dict(premise, timeframe="H1",
            known_at_ms=known, explicit_author_supervision=True,
            source_ref=review["source_ref"], source_sha256=review["source_sha256"],
            automatic_detector=False, changes_D1_votes=False,
            grants_opposite_entry=False, scope="exact_reviewed_closed_H1_confirmation_only")
    # A review known later cannot inspect future H1 prices or change a decision.
    if cutoff < known:
        return context, d
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    by_open = {b["open_time_ms"]: b for b in h}
    checked = []
    for index, declared in enumerate(rows):
        opening = permission+index*HOUR
        expected = _bar(declared, opening, HOUR)
        if _bar(by_open.get(opening), opening, HOUR) != expected:
            raise ValueError("H1_LP_veto_source_H1_OHLC_mismatch")
        checked.append(expected)
    return {**context, "hourly_bars_verified": True, "hourly_bars": checked}, d


def apply_reviewed_h1_lp_veto(base, daily, hourly, level, cutoff, signal_daily_open, *,
                              h1_false_breakout_review=None, level_bounds=None,
                              price_event=None, market_symbol=None, market_category=None):
    """Veto the reviewed H1 LP confirmation; all other public output is retained."""
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY):
        raise ValueError("invalid_H1_LP_veto_time")
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _positive(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_positive(x) for x in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError("invalid_H1_LP_veto_level_or_bounds")
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event["observed_at_ms"]
    if (not isinstance(base, dict) or base.get("schema") != SCHEMA
            or type(base.get("execution_signal")) is not bool
            or base.get("automatic_order_execution_allowed") is not False
            or type(base.get("decision_time_ms")) is not int or base["decision_time_ms"] != cutoff
            or type(base.get("observed_at_ms")) is not int or base["observed_at_ms"] != at):
        raise ValueError("H1_LP_veto_requires_exact_time_public_base")
    if h1_false_breakout_review is None:
        return dict(base)
    context, d = _context(h1_false_breakout_review, daily, hourly, level, bounds,
        cutoff, signal_daily_open, market_symbol, market_category)
    if cutoff < context["known_at_ms"]:
        return dict(base)
    permission = signal_daily_open+DAY
    expiry = base.get("setup_expiry") or {}
    if (expiry.get("setup_known_at_ms") != permission
            or expiry.get("deadline_ms") != permission+SCENARIO_LIFETIME_MS
            or expiry.get("lifetime_ms") != SCENARIO_LIFETIME_MS
            or expiry.get("observed_at_ms") != at):
        raise ValueError("H1_LP_veto_requires_original_D1_lifetime")
    if at >= permission+SCENARIO_LIFETIME_MS:
        return apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    side = context["direction"]
    confirmation = base.get("daily_tie_H1_confirmation") or {}
    guard = base.get("prerequisite_majority_guard") or {}
    condition = base.get("execution_condition") or {}
    # The author's rejection concerns this exact event and existing family.
    # A new H1, a different family, a strict D1 majority or an opposite entry
    # cannot inherit a blanket direction ban from that event's review.
    if (cutoff != context["known_at_ms"] or base.get("action") != side
            or base.get("execution_signal") is not True
            or base.get("selected_setup") != "daily_false_breakout"
            or base.get("predicted_direction") != side or base.get("chosen_direction") != side
            or base.get("reason") != "daily_LP_near_level_entry"
            or condition.get("trigger") != "observed_level_proximity"
            or condition.get("direction") != side
            or condition.get("daily_close_time_ms") != permission
            or confirmation.get("applied") is not True
            or confirmation.get("direction") != side
            or confirmation.get("kind") != "closed_H1_false_breakout"
            or confirmation.get("known_at_ms") != context["known_at_ms"]
            or guard.get("daily_tie_resolved_by_closed_H1") is not True):
        return dict(base)
    if _bar(confirmation.get("bar"), cutoff-HOUR, HOUR) != context["hourly_bars"][-1]:
        raise ValueError("H1_LP_veto_confirmation_does_not_match_review")
    ledger = base.get("daily_prerequisite_ledger") or {}
    assessment = base.get("prerequisite_majority") or {}
    if (ledger.get("cutoff_ms") != cutoff or ledger.get("context_known_at_ms") != permission
            or ledger.get("signal_daily_open_time_ms") != signal_daily_open
            or ledger.get("context_bar_open_times") != [b["open_time_ms"] for b in d[-4:]]
            or assessment.get("cutoff_ms") != permission):
        raise ValueError("H1_LP_veto_requires_exact_causal_D1_ledger")
    counted = count_prerequisites(ledger.get("facts", []), permission)
    if (assessment.get("counts") != counted["counts"]
            or any(type(x) is not int for x in (assessment.get("counts") or {}).values())
            or assessment.get("votes") != counted["votes"]
            or assessment.get("chosen_direction") != counted["chosen_direction"]):
        raise ValueError("H1_LP_veto_D1_assessment_mismatch")
    if counted["counts"]["long"] != counted["counts"]["short"] or counted["counts"]["long"] == 0:
        return dict(base)
    lp = assess_closed_hourly_false_breakout(hourly, level, cutoff, side, permission, level_bounds=bounds,
        daily_scale_method=ledger.get('daily_scale_method','legacy_prior_TR14'))
    if not lp["applies"] or not any(e["known_at_ms"] == cutoff for e in lp["events"]):
        raise ValueError("H1_LP_veto_original_H1_LP_not_reproduced")
    evidence = dict(rule_version=RULE_VERSION, applied=True, review=context,
        rejected_direction=side, observed_at_ms=at, original_action=side,
        original_reason=base["reason"], original_confirmation=deepcopy(confirmation),
        original_execution_condition=deepcopy(condition), original_D1_votes_unchanged=True,
        opposite_entry_created=False, general_dangerous_wick_detector=False,
        setup_cycle_changed=False, expiry_clock_reset=False,
        forbidden_scope="exact_reviewed_closed_H1_confirmation_only",
        automatic_order_execution_allowed=False)
    reason = "author_review_rejects_this_H1_LP_direction_confirmation"
    result = {**base, "action": "wait", "predicts_entry": False, "execution_signal": False,
        "setup_ready": False, "chosen_direction": None,
        "chosen_direction_source": "source_review_vetoed_H1_tie_confirmation",
        "reason": reason, "execution_condition": {**condition, "execution_signal": False,
            "trigger": None, "status": reason},
        "daily_tie_H1_confirmation": {**confirmation, "applied": False, "source_review_vetoed": True},
        "prerequisite_majority_guard": {**guard, "blocked_existing_signal": True,
            "daily_tie_resolved_by_closed_H1": False, "source_review_vetoed_H1_confirmation": True},
        "reviewed_H1_LP_direction_veto": evidence}
    return apply_setup_expiry(result, setup_known_at_ms=permission, observed_at_ms=at)


def predict_with_reviewed_h1_lp_veto(daily, hourly, level, cutoff, signal_daily_open,
                                     model, *, h1_false_breakout_review=None,
                                     reverse_lp_atr_review=None, entry_policy="at_confirmation",
                                     level_bounds=None, price_event=None,
                                     intraday_accumulation_review=None,
                                     direction_prerequisite_review=None, no_reaction_review=None,
                                     market_symbol=None, market_category=None, daily_scale_method='legacy_prior_TR14'):
    base = predict_with_full_h1_zone_tie(daily, hourly, level, cutoff, signal_daily_open, model,
        reverse_lp_atr_review=reverse_lp_atr_review, entry_policy=entry_policy,
        level_bounds=level_bounds, price_event=price_event,
        intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol, market_category=market_category, daily_scale_method=daily_scale_method)
    return apply_reviewed_h1_lp_veto(base, daily, hourly, level, cutoff, signal_daily_open,
        h1_false_breakout_review=h1_false_breakout_review, level_bounds=level_bounds,
        price_event=price_event, market_symbol=market_symbol, market_category=market_category)
