"""Retain an original D1 body-breakout during subsequent H1 chop.

The author keeps the original scenario after opposite H1 closes and allows
its observed one-H1-ATR trigger. This version adds that missing route only
when confirmed D1 prerequisites still have a strict matching majority. It
does not infer a reverse-LP family, replace other explicit entry obligations,
fit weights, reset the scenario clock, or place orders.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR
from .scenario_confirmation_zone_policy import POLICIES
from .scenario_daily_prerequisite_ledger import predict_daily_majority_candidate
from .scenario_entry_execution import SCHEMA, _event, assess_daily_breakout_continuation
from .scenario_hourly_atr import closed_hourly_atr
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_prior_atr_chop import assess_prior_atr_chop
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


RULE_VERSION = "retained_original_D1_chop_observed_H1_ATR_v1"


def apply_retained_chop_breakout(base, daily, hourly, level, cutoff, signal_daily_open, *,
                                entry_policy="at_confirmation", level_bounds=None,
                                price_event=None):
    """Add a missing same-scenario ATR route after the current majority guard.

    ``base`` must be computed for this exact cutoff and observation and
    include the existing causal prerequisite assessment. A
    learned WAIT/full-H1 preference alone does not prohibit the author ATR
    alternative; an explicit confirmation-zone, retest or prior-ATR obligation
    does. Existing execution signals retain their original family.
    """
    if (type(cutoff) is not int or cutoff % HOUR or type(signal_daily_open) is not int
            or signal_daily_open % DAY or cutoff < signal_daily_open + DAY):
        raise ValueError("invalid_retained_chop_time")
    if (isinstance(level, bool) or not isinstance(level, (int, float))
            or not math.isfinite(level) or level <= 0):
        raise ValueError("invalid_retained_chop_level")
    if entry_policy not in POLICIES:
        raise ValueError("invalid_retained_chop_entry_policy")
    if base.get("schema") != SCHEMA or type(base.get("execution_signal")) is not bool:
        raise ValueError("invalid_retained_chop_base")
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event["observed_at_ms"]
    permission = signal_daily_open + DAY
    if (type(base.get("decision_time_ms")) is not int or base["decision_time_ms"] != cutoff
            or type(base.get("observed_at_ms")) is not int or base["observed_at_ms"] != at):
        raise ValueError("retained_chop_base_must_match_cutoff_and_observation")
    prior_expiry = base.get("setup_expiry")
    if prior_expiry is not None and (
            prior_expiry.get("setup_known_at_ms") != permission
            or prior_expiry.get("deadline_ms") != permission + SCENARIO_LIFETIME_MS
            or prior_expiry.get("lifetime_ms") != SCENARIO_LIFETIME_MS):
        raise ValueError("retained_chop_base_must_match_original_D1_lifetime")
    original_known = (base.get("daily_breakout_continuation") or {}).get("daily_close_time_ms")
    if original_known is not None and original_known != permission:
        raise ValueError("retained_chop_base_must_match_original_D1_context")
    result = apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    rule = dict(rule_version=RULE_VERSION, applies=False, execution_signal=False,
                original_D1_known_at_ms=permission, observed_at_ms=at,
                original_model_direction=(base.get("model_readiness") or {}).get(
                    "predicted_direction", base.get("predicted_direction")),
                previous_predicted_direction=base.get("predicted_direction"),
                previous_setup_cycle=base.get("setup_cycle"),
                confirms_general_reverse_LP_family=False,
                exact_fill_assumed=False, automatic_order_execution_allowed=False)

    def unchanged(status, **details):
        return {**result, "retained_chop_breakout": {**rule, "status": status, **details},
                "retained_chop_candidate": True}

    if not result["setup_expiry"]["active"]:
        return unchanged("original_D1_scenario_not_active")
    if result.get("execution_signal"):
        return unchanged("existing_execution_family_preserved")
    if result.get("duplicate_signal_suppressed"):
        return unchanged("already_consumed_signal_preserved")
    old = result.get("execution_condition") or {}
    inherited_policy = (result.get("confirmation_zone_policy") or {}).get("entry_policy")
    if entry_policy == "after_full_H1_zone" or inherited_policy == "after_full_H1_zone":
        return unchanged("explicit_full_H1_zone_policy_preserved")
    if (old.get("full_H1_or_ATR_alone_sufficient") is False
            or old.get("one_ATR_entry_permitted") is False
            or (result.get("prior_atr_chop") or {}).get("block_ATR_entry")):
        return unchanged("existing_explicit_ATR_obligation_preserved")
    # A two-bar D1 false breakout can also mathematically cross the line
    # with the last candle's body. The existing LP route has priority, and
    # losing its return side must not silently turn it into this new family.
    lp = result.get("daily_false_breakout") or {}
    if (lp.get("applies") is True
            or lp.get("status") == "daily_false_breakout_return_side_lost"
            or lp.get("former_direction") in ("long", "short")):
        return unchanged("original_D1_false_breakout_family_preserved")
    previous_continuation = result.get("daily_breakout_continuation") or {}
    if previous_continuation.get("status") != "D1_breakout_side_lost":
        return unchanged("not_cancelled_original_D1_body_breakout")

    # Verify the actual D1 crossing and causal opposite H1 close rather than
    # accepting a cached status as proof of the original setup.
    continuation = assess_daily_breakout_continuation(
        daily, hourly, level, cutoff, signal_daily_open,
        level_bounds=level_bounds, price_event=price_event)
    if continuation.get("status") != "D1_breakout_side_lost":
        return unchanged("cancelled_D1_body_breakout_not_reproduced")
    side = continuation["direction"]
    assessment = result.get("prerequisite_majority") or {}
    counted = count_prerequisites(assessment.get("votes", []), permission)
    if (assessment.get("cutoff_ms") != permission
            or counted["chosen_direction"] != side
            or assessment.get("counts") != counted["counts"]
            or assessment.get("chosen_direction") != side
            or result.get("chosen_direction") != side):
        return unchanged("no_confirmed_majority_for_original_direction", direction=side)
    prior_atr = assess_prior_atr_chop(hourly, level, cutoff, signal_daily_open,
                                    side, level_bounds=level_bounds)
    rule.update(applies=True, direction=side,
                former_cancellation_at_ms=continuation["invalidated_at_ms"],
                opposite_H1_closes_retained_as_chop=True,
                prerequisite_counts=counted["counts"], prior_atr_chop=prior_atr,
                selection_uses_partial_prerequisite_registry=True)
    if prior_atr["block_ATR_entry"]:
        return unchanged("wait_full_H1_after_prior_ATR_and_chop")
    atr = closed_hourly_atr(hourly, cutoff)["value"]
    sign = 1 if side == "long" else -1
    price = None if event is None else event["price"]
    distance = None if price is None else sign * (price - level)
    reached = distance is not None and (distance >= atr or math.isclose(distance, atr, rel_tol=1e-12))
    bounds = (level, level) if level_bounds is None else level_bounds
    held = price is not None and sign * (price - (bounds[1] if sign == 1 else bounds[0])) > 0
    rule.update(current_h1_atr=atr, one_atr_price=level + sign * atr,
                observed_price=price, observed_price_holds_beyond_band=held,
                ATR_uses_closed_prefix_at_ms=cutoff,
                ongoing_H1_high_low_used_for_signal=False)
    if not reached or not held:
        return unchanged("wait_observed_original_direction_one_H1_ATR")

    cycle = f"{signal_daily_open}:{float(level).hex()}:{side}"
    rule.update(execution_signal=True, trigger="observed_one_H1_ATR_in_retained_D1_chop",
                status="observed_one_H1_ATR_in_retained_D1_chop", canonical_original_side_cycle=cycle,
                cycle_changed_from_model_side=cycle != base.get("setup_cycle"),
                setup_known_at_ms=permission, deadline_ms=result["setup_expiry"]["deadline_ms"],
                expiry_clock_reset=False)
    result = {**result, "action": side, "predicted_direction": side,
              "predicts_entry": True, "execution_signal": True,
              "execution_supported": True, "setup_ready": True,
              "selected_setup": "retained_D1_chop_breakout", "reason": rule["status"],
              "execution_condition": rule, "retained_chop_breakout": rule,
              "retained_chop_candidate": True, "setup_cycle": cycle,
              "observed_at_ms": at, "research_only": True,
              "automatic_order_execution_allowed": False}
    return apply_setup_expiry(result, setup_known_at_ms=permission, observed_at_ms=at)


def predict_with_retained_chop_breakout(daily, hourly, level, cutoff, signal_daily_open,
                                       model, *, entry_policy="at_confirmation",
                                       level_bounds=None, price_event=None,
                                       intraday_accumulation_review=None,
                                       direction_prerequisite_review=None,
                                       no_reaction_review=None,
                                       market_symbol=None, market_category=None, daily_scale_method='legacy_prior_TR14'):
    base = predict_daily_majority_candidate(
        daily, hourly, level, cutoff, signal_daily_open, model,
        entry_policy=entry_policy, level_bounds=level_bounds, price_event=price_event,
        intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review,
        market_symbol=market_symbol, market_category=market_category, daily_scale_method=daily_scale_method)
    return apply_retained_chop_breakout(base, daily, hourly, level, cutoff, signal_daily_open,
        entry_policy=entry_policy, level_bounds=level_bounds, price_event=price_event)
