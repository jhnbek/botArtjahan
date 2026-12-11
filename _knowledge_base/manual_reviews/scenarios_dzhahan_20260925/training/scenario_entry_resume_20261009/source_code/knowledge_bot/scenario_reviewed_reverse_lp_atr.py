"""Observed ATR entry after a source-reviewed failure of the opposite D1 LP.

The author-reviewed train example supplies no reaction and a long ATR entry.
This module consumes that explicit supervision; it does not invent a general
no-reaction/accumulation detector, infer reviews from scenario IDs, or fit data.
Source bytes must be verified by the caller before supplying a review.
"""
from __future__ import annotations

from copy import deepcopy
import math
import re

from .daily_false_breakout_pipeline import assess_daily_false_breakout
from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_confirmation_zone_policy import POLICIES
from .scenario_entry_execution import SCHEMA, _event
from .scenario_hourly_atr import closed_hourly_atr
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_prior_atr_chop import assess_prior_atr_chop
from .scenario_retained_chop_breakout import predict_with_retained_chop_breakout
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


REVIEW_SCHEMA = "author_reviewed_reverse_LP_ATR_v1"
RULE_VERSION = "reviewed_reverse_LP_observed_H1_ATR_v1"
_OHLC = ("open", "high", "low", "close")


def _number(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _bar(value, opening, interval):
    if (not isinstance(value, dict)
            or type(value.get("open_time_ms")) is not int
            or type(value.get("close_time_ms")) is not int
            or value["open_time_ms"] != opening or opening % interval
            or value["close_time_ms"] != opening + interval
            or not all(_number(value.get(key)) for key in _OHLC)
            or value["high"] < max(value["open"], value["close"])
            or value["low"] > min(value["open"], value["close"])):
        raise ValueError("reverse_LP_review_invalid_bar")
    return {key: value[key] for key in ("open_time_ms", "close_time_ms", *_OHLC)}


def _review_context(review, daily, hourly, level, bounds, cutoff, signal_daily_open,
                    market_symbol, market_category):
    if not isinstance(review, dict) or review.get("schema") != REVIEW_SCHEMA:
        raise ValueError("invalid_reverse_LP_review_schema")
    if (review.get("explicit_author_supervision") is not True
            or review.get("no_false_breakout_reaction_confirmed") is not True
            or review.get("entry_trigger") != "observed_one_H1_ATR"):
        raise ValueError("reverse_LP_requires_explicit_author_ATR_and_no_reaction_review")
    if (not isinstance(market_symbol, str) or not market_symbol.strip()
            or not isinstance(market_category, str) or not market_category.strip()
            or review.get("market_symbol") != market_symbol
            or review.get("market_category") != market_category):
        raise ValueError("reverse_LP_review_market_identity_mismatch")
    if (not _number(review.get("level")) or review["level"] != level
            or not isinstance(review.get("level_bounds"), (list, tuple))
            or len(review["level_bounds"]) != 2
            or not all(_number(x) for x in review["level_bounds"])
            or list(review["level_bounds"]) != list(bounds)):
        raise ValueError("reverse_LP_review_level_or_bounds_mismatch")
    if (not isinstance(review.get("source_ref"), str) or not review["source_ref"].strip()
            or not isinstance(review.get("source_sha256"), str)
            or re.fullmatch(r"[0-9a-fA-F]{64}", review["source_sha256"]) is None):
        raise ValueError("reverse_LP_review_requires_source_reference_and_SHA256")
    side = review.get("direction")
    if side not in ("long", "short"):
        raise ValueError("reverse_LP_review_invalid_direction")
    permission = signal_daily_open + DAY
    known = review.get("known_at_ms")
    if (type(review.get("daily_known_at_ms")) is not int
            or review["daily_known_at_ms"] != permission
            or type(known) is not int or known % HOUR
            or not permission + HOUR <= known < permission + SCENARIO_LIFETIME_MS):
        raise ValueError("reverse_LP_review_invalid_known_time")
    d = closed_prefix(daily, permission, DAY)
    if _bar(d[-1], signal_daily_open, DAY) != _bar(
            review.get("signal_daily_bar"), signal_daily_open, DAY):
        raise ValueError("reverse_LP_review_signal_D1_mismatch")
    rows = review.get("hourly_bars")
    if not isinstance(rows, list) or len(rows) != (known - permission) // HOUR:
        raise ValueError("reverse_LP_review_requires_complete_post_D1_H1_sequence")
    context = dict(direction=side, known_at_ms=known, daily_known_at_ms=permission,
        source_ref=review["source_ref"], source_sha256=review["source_sha256"],
        source_bytes_verification_required_by_caller=True,
        explicit_author_supervision=True, automatic_no_reaction_detector=False,
        reviewed_H1_count=len(rows), hourly_bars_verified=False)
    # A future review neither inspects future OHLC nor changes a base action.
    if cutoff < known:
        return context, d
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    by_open = {b["open_time_ms"]: b for b in h}
    checked = []
    for index, expected in enumerate(rows):
        opening = permission + index * HOUR
        declared = _bar(expected, opening, HOUR)
        if _bar(by_open.get(opening), opening, HOUR) != declared:
            raise ValueError("reverse_LP_review_closed_H1_OHLC_mismatch")
        checked.append(declared)
    return {**context, "hourly_bars_verified": True, "hourly_bars": checked}, d


def apply_reviewed_reverse_lp_atr(base, daily, hourly, level, cutoff, signal_daily_open, *,
                                  reverse_lp_atr_review=None,
                                  entry_policy="at_confirmation", level_bounds=None,
                                  price_event=None, market_symbol=None, market_category=None,
                                  daily_scale_method=None):
    """Add a separately reviewed opposite-LP ATR route to an exact-time base.

    The D1 ledger must be the validated causal ledger supplied by the public
    chain. Reviews supply H1 supervision and never manufacture extra D1 votes.
    Existing executable families and explicit obligations have precedence.
    An omitted scale inherits the causal author ledger. Unmarked historical
    ledgers retain their old scale; the public predictor passes it explicitly.
    """
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY):
        raise ValueError("invalid_reverse_LP_time")
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _number(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_number(x) for x in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError("invalid_reverse_LP_level_or_bounds")
    if entry_policy not in POLICIES:
        raise ValueError("invalid_reverse_LP_entry_policy")
    if (not isinstance(base, dict) or base.get("schema") != SCHEMA
            or type(base.get("execution_signal")) is not bool
            or base.get("automatic_order_execution_allowed") is not False):
        raise ValueError("invalid_reverse_LP_base")
    for key in ("setup_expiry", "daily_false_breakout", "daily_breakout_continuation",
                "execution_condition", "confirmation_zone_policy", "prior_atr_chop",
                "daily_prerequisite_ledger", "prerequisite_majority"):
        if base.get(key) is not None and not isinstance(base[key], dict):
            raise ValueError("invalid_reverse_LP_base_context")
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event["observed_at_ms"]
    permission = signal_daily_open + DAY
    if (type(base.get("decision_time_ms")) is not int or base["decision_time_ms"] != cutoff
            or type(base.get("observed_at_ms")) is not int or base["observed_at_ms"] != at):
        raise ValueError("reverse_LP_base_must_match_cutoff_and_observation")
    expiry = base.get("setup_expiry")
    if expiry is not None and (
            expiry.get("setup_known_at_ms") != permission
            or expiry.get("deadline_ms") != permission + SCENARIO_LIFETIME_MS
            or expiry.get("lifetime_ms") != SCENARIO_LIFETIME_MS):
        raise ValueError("reverse_LP_base_must_match_original_D1_lifetime")
    for key in ("daily_false_breakout", "daily_breakout_continuation"):
        original = (base.get(key) or {}).get("daily_close_time_ms")
        if original is not None and original != permission:
            raise ValueError("reverse_LP_base_must_match_original_D1_context")
    if reverse_lp_atr_review is None:
        return dict(base)
    context, d = _review_context(reverse_lp_atr_review, daily, hourly, level, bounds,
        cutoff, signal_daily_open, market_symbol, market_category)
    result = apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    rule = dict(rule_version=RULE_VERSION, applies=False, execution_signal=False,
        review=context, original_D1_known_at_ms=permission, observed_at_ms=at,
        direction=context["direction"], previous_setup_cycle=base.get("setup_cycle"),
        previous_predicted_direction=base.get("predicted_direction"),
        general_reverse_LP_selector_implemented=False, exact_fill_assumed=False,
        automatic_order_execution_allowed=False)

    def unchanged(status, **details):
        return {**result, "reviewed_reverse_lp_atr": {**rule, "status": status, **details}}

    if not result["setup_expiry"]["active"]:
        return unchanged("original_D1_scenario_not_active")
    if result.get("execution_signal"):
        return unchanged("existing_execution_family_preserved")
    if result.get("duplicate_signal_suppressed"):
        return unchanged("already_consumed_signal_preserved")
    if cutoff < context["known_at_ms"]:
        return unchanged("reviewed_H1_evidence_not_yet_closed")
    old = result.get("execution_condition") or {}
    inherited = (result.get("confirmation_zone_policy") or {}).get("entry_policy")
    if entry_policy == "after_full_H1_zone" or inherited == "after_full_H1_zone":
        return unchanged("explicit_full_H1_zone_policy_preserved")
    side = context["direction"]
    inherited_prior = result.get("prior_atr_chop") or {}
    inherited_same_side = inherited_prior.get("direction") in (None, side)
    if (old.get("full_H1_or_ATR_alone_sufficient") is False
            or old.get("one_ATR_entry_permitted") is False
            or (inherited_same_side and inherited_prior.get("block_ATR_entry"))):
        return unchanged("existing_explicit_ATR_obligation_preserved")
    # Never substitute reviewed direction for the cancelled LP's own trigger.
    opposite = "short" if side == "long" else "long"
    ledger = result.get("daily_prerequisite_ledger") or {}
    assessment = result.get("prerequisite_majority") or {}
    if (ledger.get("cutoff_ms") != cutoff or ledger.get("context_known_at_ms") != permission
            or ledger.get("signal_daily_open_time_ms") != signal_daily_open
            or ledger.get("context_bar_open_times") != [b["open_time_ms"] for b in d[-4:]]
            or assessment.get("cutoff_ms") != permission):
        raise ValueError("reverse_LP_base_requires_exact_causal_D1_ledger_context")
    methods = ("legacy_prior_TR14", "author_prior_closed_D1_ATR5")
    inherited_method = ledger.get("daily_scale_method", "legacy_prior_TR14")
    if inherited_method not in methods or (daily_scale_method is not None
                                          and daily_scale_method not in methods):
        raise ValueError("invalid_reverse_LP_daily_scale_method")
    if daily_scale_method is None:
        daily_scale_method = inherited_method
    if daily_scale_method != inherited_method:
        raise ValueError("reverse_LP_daily_scale_must_match_causal_ledger")
    lp_method = (base.get("daily_false_breakout") or {}).get("daily_scale_method")
    if lp_method is not None and lp_method != daily_scale_method:
        raise ValueError("reverse_LP_daily_scale_must_match_original_LP")
    lp = assess_daily_false_breakout(daily, hourly, level, cutoff, signal_daily_open,
        near_close_fraction=.003, pn_timeframe="D1", level_bounds=bounds, price_event=event,
        daily_scale_method=daily_scale_method)
    if (lp.get("status") != "daily_false_breakout_return_side_lost"
            or lp.get("former_direction") != opposite):
        return unchanged("reviewed_opposite_D1_LP_failure_not_reproduced")
    counted = count_prerequisites(ledger.get("facts", []), permission)
    if (assessment.get("counts") != counted["counts"]
            or any(type(x) is not int for x in (assessment.get("counts") or {}).values())
            or assessment.get("votes") != counted["votes"]
            or assessment.get("chosen_direction") != counted["chosen_direction"]):
        raise ValueError("reverse_LP_base_D1_assessment_mismatch")
    if (not any(v["prerequisite_id"] == "D1.false_breakout" and v["direction"] == opposite
                for v in counted["votes"])
            or counted["counts"][side] == 0
            or counted["counts"][side] < counted["counts"][opposite]):
        return unchanged("D1_votes_do_not_allow_reviewed_reverse_direction",
                         prerequisite_counts=counted["counts"])
    prior = assess_prior_atr_chop(hourly, level, cutoff, signal_daily_open, side,
                                 level_bounds=bounds)
    rule.update(applies=True, original_LP_direction=opposite,
        original_LP_invalidated_at_ms=lp["invalidated_at_ms"],
        prerequisite_counts=counted["counts"], prior_atr_chop=prior,
        D1_votes_unchanged=True, original_LP_trigger_reused=False)
    if prior["block_ATR_entry"]:
        return unchanged("wait_full_H1_after_prior_ATR_and_chop")
    atr = closed_hourly_atr(hourly, cutoff)["value"]
    sign = 1 if side == "long" else -1
    price = None if event is None else event["price"]
    distance = None if price is None else sign * (price - level)
    reached = distance is not None and (
        distance >= atr or math.isclose(distance, atr, rel_tol=1e-12))
    held = price is not None and sign * (price - (bounds[1] if sign == 1 else bounds[0])) > 0
    rule.update(current_h1_atr=atr, one_atr_price=level + sign * atr,
        observed_price=price, observed_price_holds_beyond_band=held,
        ATR_uses_closed_prefix_at_ms=cutoff, ongoing_H1_high_low_used_for_signal=False)
    if not reached or not held:
        return unchanged("wait_observed_reviewed_direction_one_H1_ATR")
    cycle = f"{signal_daily_open}:{float(level).hex()}:{side}"
    rule.update(execution_signal=True, trigger="observed_one_H1_ATR_after_reviewed_LP_failure",
        status="observed_one_H1_ATR_after_reviewed_LP_failure", setup_cycle=cycle,
        setup_known_at_ms=permission, deadline_ms=result["setup_expiry"]["deadline_ms"],
        expiry_clock_reset=False)
    result = {**result, "action": side, "predicted_direction": side,
        "chosen_direction": side, "chosen_direction_source": "reviewed_H1_no_reaction_and_observed_ATR",
        "predicts_entry": True, "execution_signal": True, "setup_ready": True,
        "execution_supported": True, "selected_setup": "reviewed_reverse_LP_ATR",
        "reason": rule["status"], "execution_condition": deepcopy(rule),
        "reviewed_reverse_lp_atr": deepcopy(rule), "setup_cycle": cycle,
        "observed_at_ms": at, "research_only": True,
        "automatic_order_execution_allowed": False}
    return apply_setup_expiry(result, setup_known_at_ms=permission, observed_at_ms=at)


def predict_with_reviewed_reverse_lp_atr(daily, hourly, level, cutoff, signal_daily_open,
                                         model, *, reverse_lp_atr_review=None,
                                         entry_policy="at_confirmation", level_bounds=None,
                                         price_event=None, intraday_accumulation_review=None,
                                         direction_prerequisite_review=None,
                                         no_reaction_review=None, market_symbol=None,
                                         market_category=None, daily_scale_method='legacy_prior_TR14'):
    base = predict_with_retained_chop_breakout(daily, hourly, level, cutoff,
        signal_daily_open, model, entry_policy=entry_policy, level_bounds=level_bounds,
        price_event=price_event, intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol,
        market_category=market_category, daily_scale_method=daily_scale_method)
    return apply_reviewed_reverse_lp_atr(base, daily, hourly, level, cutoff,
        signal_daily_open, reverse_lp_atr_review=reverse_lp_atr_review,
        entry_policy=entry_policy, level_bounds=level_bounds, price_event=price_event,
        market_symbol=market_symbol, market_category=market_category,
        daily_scale_method=daily_scale_method)
