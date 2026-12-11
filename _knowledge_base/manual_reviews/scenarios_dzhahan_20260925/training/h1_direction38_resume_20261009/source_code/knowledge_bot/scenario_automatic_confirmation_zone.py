"""Author-approved automatic distance policy for an unresolved prior-ATR chop.

The closed-D1 context and first complete outgoing H1 select the policy. A
later quote only executes that choice; it cannot replace the first bar with
a more convenient confirmation. Existing execution, reviews and expiry are
evaluated by the preserved public executor, including on the zone rerun.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_confirmation_zone_policy import POLICIES, ZONE_MAX
from .scenario_entry_execution import SCHEMA, _event
from .scenario_full_bar_confirmation import evaluate_full_bar_confirmation, evaluate_confirmation_execution
from .scenario_prior_atr_chop import assess_prior_atr_chop
from .scenario_reviewed_h1_lp_veto import predict_with_reviewed_h1_lp_veto
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS


RULE_VERSION = "automatic_first_full_H1_distance_after_prior_ATR_chop_v1"
AUTO_POLICY = "auto_prior_ATR_chop_zone"


def select_automatic_confirmation_policy(base, hourly, level, cutoff, signal_daily_open, *,
                                         level_bounds=None, price_event=None):
    """Select a policy, without creating a signal or overriding a daily guard.

This accepts the complete previous executor's ``at_confirmation`` decision
for the same observation. The original bounded episode can also survive a
crossing close during chop: its selected full-bar family and same-D1 retained
ATR arm inherit the same distance obligation. A first whole incoming bar
ends that episode. Independent entry families are not converted.
"""
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY):
        raise ValueError("invalid_automatic_confirmation_time")
    if (isinstance(level, bool) or not isinstance(level, (int, float))
            or not math.isfinite(level) or level <= 0):
        raise ValueError("invalid_automatic_confirmation_level")
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or any(isinstance(x, bool) or not isinstance(x, (int, float))
                   or not math.isfinite(x) or x <= 0 for x in bounds)
            or not bounds[0] <= level <= bounds[1]):
        raise ValueError("invalid_automatic_confirmation_bounds")
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event["observed_at_ms"]
    permission = signal_daily_open + DAY
    if (base.get("schema") != SCHEMA or type(base.get("execution_signal")) is not bool
            or type(base.get("decision_time_ms")) is not int or base["decision_time_ms"] != cutoff
            or type(base.get("observed_at_ms")) is not int or base["observed_at_ms"] != at):
        raise ValueError("automatic_confirmation_base_must_match_observation")
    inherited = base.get("confirmation_zone_policy") or {}
    if inherited.get("entry_policy") != "at_confirmation":
        raise ValueError("automatic_confirmation_requires_at_confirmation_base")
    expiry = base.get("setup_expiry") or {}
    if (expiry.get("setup_known_at_ms") != permission
            or expiry.get("deadline_ms") != permission + SCENARIO_LIFETIME_MS
            or expiry.get("lifetime_ms") != SCENARIO_LIFETIME_MS
            or expiry.get("observed_at_ms") != at
            or expiry.get("setup_cycle") != base.get("setup_cycle")):
        raise ValueError("automatic_confirmation_requires_original_D1_lifetime")
    selection = dict(rule_version=RULE_VERSION, requested_policy=AUTO_POLICY,
        selected_policy="at_confirmation", applies=False,
        policy_source="author_approved_automatic_prior_ATR_chop_distance",
        original_D1_known_at_ms=permission, deadline_ms=permission + SCENARIO_LIFETIME_MS,
        decision_time_ms=cutoff, observed_at_ms=at,
        first_full_H1_known_at_ms=None, first_full_H1_close=None,
        first_full_H1_distance_fraction=None, level_bounds=list(bounds),
        first_confirmation_latched=True, confirmation_or_zone_resets_clock=False,
        later_quote_selects_policy=False, automatic_order_execution_allowed=False)

    def unchanged(reason, **details):
        return {**selection, "reason": reason, **details}

    if at >= permission + SCENARIO_LIFETIME_MS:
        return unchanged("original_D1_scenario_expired")
    if base.get("duplicate_signal_suppressed"):
        return unchanged("already_consumed_signal_preserved")
    family = base.get("selected_setup")
    retained = family == "retained_D1_chop_breakout"
    full_family = family in ("pre_daily_chop_full_bar_confirmation", "full_bar_confirmation")
    if family not in ("daily_breakout_continuation", "retained_D1_chop_breakout",
                      "pre_daily_chop_full_bar_confirmation", "full_bar_confirmation"):
        return unchanged("independent_execution_family_preserved")
    condition = base.get("daily_breakout_continuation") or {}
    side = condition.get("direction")
    if full_family and (side not in ("long", "short") or side != base.get("predicted_direction")):
        return unchanged("full_H1_family_not_from_original_D1_body_breakout")
    if (side not in ("long", "short") or side != base.get("predicted_direction")
            or condition.get("daily_close_time_ms") != permission
            or condition.get("decision_time_ms") != cutoff
            or base.get("setup_cycle") != f"{signal_daily_open}:{float(level).hex()}:{side}"):
        raise ValueError("automatic_confirmation_original_D1_context_mismatch")
    if not retained and not full_family and (condition.get("applies") is not True
                                            or condition.get("setup_ready") is not True):
        return unchanged("cancelled_continuation_cannot_be_revived")
    if retained and condition.get("status") != "D1_breakout_side_lost":
        raise ValueError("automatic_confirmation_retained_context_mismatch")
    prior = assess_prior_atr_chop(hourly, level, cutoff, signal_daily_open, side,
                                  level_bounds=bounds)
    saved_prior = ((base.get("retained_chop_breakout") or {}).get("prior_atr_chop")
                   if retained else base.get("prior_atr_chop"))
    if not full_family and saved_prior != prior:
        raise ValueError("automatic_confirmation_prior_ATR_chop_not_reproduced")
    selection.update(direction=side, prior_ATR_chop_applies=prior["applies"],
                     inherited_same_D1_zone_obligation=retained,
                     bounded_full_H1_family=full_family, original_selected_setup=family)
    if not prior["applies"]:
        return unchanged("no_prior_ATR_in_extended_unresolved_D1_chop")
    if prior["released_at_ms"] is None:
        return unchanged("wait_first_complete_H1_old_prior_ATR_guard_preserved")
    if prior["release_side"] != "outgoing":
        return unchanged("first_complete_H1_ended_episode_on_incoming_side")
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    post = [b for b in h if b["open_time_ms"] >= permission]
    sign = 1 if side == "long" else -1
    full = next((b for b in post
                 if (b["low"] > bounds[1] if side == "long" else b["high"] < bounds[0])), None)
    if full is None or full["close_time_ms"] != prior["released_at_ms"]:
        raise ValueError("automatic_confirmation_first_full_H1_not_reproduced")
    known_at = full["close_time_ms"]
    invalid = next((b for b in post if sign * (b["close"] - level) <= 0), None)
    if retained:
        if (invalid is None or condition.get("invalidated_at_ms") != invalid["close_time_ms"]):
            raise ValueError("automatic_confirmation_retained_cancellation_not_reproduced")
    elif full_family:
        confirmation = evaluate_full_bar_confirmation(hourly, level, cutoff, permission, side,
                                                       level_bounds=bounds)
        active = confirmation.get("active_confirmation") or {}
        if active.get("known_at_ms") != known_at:
            return unchanged("full_H1_family_has_a_different_or_cancelled_confirmation")
        model_trigger = (base.get("model_readiness") or {}).get("execution_trigger") or {}
        if model_trigger.get("confirmation_known_at_ms") != known_at:
            return unchanged("selected_model_confirmation_is_not_original_episode_first_full_H1")
        if family == "pre_daily_chop_full_bar_confirmation":
            reviewed = base.get("pre_daily_chop_confirmation") or {}
            frozen = assess_prior_atr_chop(hourly, level, permission, signal_daily_open, side,
                                           level_bounds=bounds)
            if (reviewed.get("pre_D1_context") != frozen
                    or reviewed.get("confirmation_known_at_ms") != known_at
                    or reviewed.get("first_whole_post_D1_bar") != full):
                raise ValueError("automatic_confirmation_pre_D1_chop_not_reproduced")
    elif invalid is not None:
        raise ValueError("automatic_confirmation_continuation_already_cancelled")
    elif condition.get("full_H1_known_at_ms") != known_at:
        raise ValueError("automatic_confirmation_first_full_H1_metadata_mismatch")
    distance = sign * (full["close"] / level - 1)
    selection.update(first_full_H1_known_at_ms=known_at, first_full_H1_close=full["close"],
                     first_full_H1_distance_fraction=distance,
                     first_full_H1_bar_open_time_ms=full["open_time_ms"])
    # Match the preserved zone's inclusive upper-bound tolerance. There is
    # deliberately no lower-distance test for the immediate policy.
    distant = distance > ZONE_MAX and not math.isclose(distance, ZONE_MAX, abs_tol=1e-12)
    if not distant:
        return unchanged("first_full_H1_close_not_farther_than_0_3_percent")
    return {**selection, "selected_policy": "after_full_H1_zone", "applies": True,
        "reason": ("same_D1_retained_ATR_cannot_bypass_selected_zone" if retained
                   else "prior_ATR_chop_first_full_H1_close_farther_than_0_3_percent")}


def apply_automatic_confirmation_selection(raw, result, selection, hourly, level, cutoff,
        signal_daily_open, *, level_bounds=None, price_event=None):
    """Finish the narrow full-bar filter after rerunning the preserved chain.

The historical pre-D1 chop adapter can emit at a distant confirmation close.
The existing full-bar executor already supports observed proximity later.
Only remove an existing signal outside that zone; never turn a guarded WAIT
into an entry, change the side, or extend the original scenario's lifetime.
"""
    if selection.get("selected_policy") not in POLICIES:
        raise ValueError("invalid_automatic_confirmation_selection")
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event["observed_at_ms"]
    if (selection.get("decision_time_ms") != cutoff or selection.get("observed_at_ms") != at
            or selection.get("original_D1_known_at_ms") != signal_daily_open+DAY
            or selection.get("deadline_ms") != signal_daily_open+DAY+SCENARIO_LIFETIME_MS):
        raise ValueError("automatic_confirmation_selection_must_match_observation")
    result = {**result, "automatic_confirmation_zone_selection": selection}
    if not selection.get("applies") or selection["selected_policy"] != "after_full_H1_zone":
        return result
    if raw.get("selected_setup") == "retained_D1_chop_breakout" and not result.get("execution_signal"):
        # The legacy retained arm changes a model-side cycle to its original
        # D1 side only on emission. Suppressing that arm must not relabel the
        # pending original cycle, nor restart any of its timestamps.
        result = {**result, "setup_cycle": raw["setup_cycle"],
                  "setup_expiry": {**result["setup_expiry"], "setup_cycle": raw["setup_cycle"]}}
    families = ("pre_daily_chop_full_bar_confirmation", "full_bar_confirmation")
    if (raw.get("selected_setup") not in families or result.get("selected_setup") not in families
            or not result.get("execution_signal") or result.get("action") != selection.get("direction")):
        return result
    state = evaluate_full_bar_confirmation(hourly, level, cutoff, signal_daily_open+DAY,
        selection["direction"], level_bounds=level_bounds)
    if (state.get("active_confirmation") or {}).get("known_at_ms") != selection["first_full_H1_known_at_ms"]:
        raise ValueError("automatic_confirmation_filter_requires_original_full_H1")
    execution = evaluate_confirmation_execution(state, policy="wait_for_level_proximity", price_event=event)
    evidence = dict(applies=True, creates_entry_from_WAIT=False,
                    original_action=result["action"], original_reason=result["reason"],
                    execution=execution, original_daily_guards_preserved=True)
    if execution["trigger_met"]:
        return {**result, "automatic_confirmation_zone_filter": {**evidence, "blocked": False}}
    reason = "wait_observed_zone_after_original_prior_ATR_chop_full_H1"
    return {**result, "action": "wait", "execution_signal": False, "predicts_entry": False,
        "reason": reason, "execution_condition": {**(result.get("execution_condition") or {}),
            "execution_signal": False, "trigger": None, "trigger_met": False, "status": reason},
        "automatic_confirmation_zone_filter": {**evidence, "blocked": True}}


def predict_with_automatic_confirmation_zone(daily, hourly, level, cutoff, signal_daily_open,
        model, *, entry_policy=AUTO_POLICY, h1_false_breakout_review=None,
        reverse_lp_atr_review=None, level_bounds=None, price_event=None,
        intraday_accumulation_review=None, direction_prerequisite_review=None,
        no_reaction_review=None, market_symbol=None, market_category=None, daily_scale_method='legacy_prior_TR14'):
    """Select automatically by default; retain the old explicit policies."""
    if entry_policy not in (*POLICIES, AUTO_POLICY):
        raise ValueError("invalid_automatic_confirmation_entry_policy")
    kwargs = dict(h1_false_breakout_review=h1_false_breakout_review,
        reverse_lp_atr_review=reverse_lp_atr_review, level_bounds=level_bounds,
        price_event=price_event, intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol,
        market_category=market_category, daily_scale_method=daily_scale_method)
    args = (daily, hourly, level, cutoff, signal_daily_open, model)
    base = predict_with_reviewed_h1_lp_veto(*args,
        entry_policy="at_confirmation" if entry_policy == AUTO_POLICY else entry_policy, **kwargs)
    if entry_policy != AUTO_POLICY:
        return {**base, "automatic_confirmation_zone_selection": dict(
            rule_version=RULE_VERSION, requested_policy=entry_policy, selected_policy=entry_policy,
            applies=False, reason="explicit_compatibility_policy", policy_source="explicit_caller_choice")}
    selection = select_automatic_confirmation_policy(base, hourly, level, cutoff, signal_daily_open,
        level_bounds=level_bounds, price_event=price_event)
    result = base
    if selection["selected_policy"] == "after_full_H1_zone":
        result = predict_with_reviewed_h1_lp_veto(*args, entry_policy="after_full_H1_zone", **kwargs)
    return apply_automatic_confirmation_selection(base, result, selection, hourly, level, cutoff,
        signal_daily_open, level_bounds=level_bounds, price_event=price_event)
