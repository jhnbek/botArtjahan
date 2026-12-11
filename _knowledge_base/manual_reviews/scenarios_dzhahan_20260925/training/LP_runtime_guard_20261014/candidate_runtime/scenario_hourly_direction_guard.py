"""Filter entry directions inside an explicitly reviewed original H1 context.

This is not an automatic adhesion/no-response/retest detector. The source
supplies qualitative premises. Closed market data provide a conservative
availability time: the first fresh opposite H1 LP followed by a LATER H1
retouch of its extreme. This sufficient binding is not a universal earliest
confirmation rule. The reviewed context then persists within the original
30-hour D1 episode, an explicit research lifecycle rather than a universal
market invalidation rule. Source bytes must be verified by the caller.

The helper never creates an entry or changes D1 votes/model probabilities.
Call it after all entry generators and BEFORE the final D1 direction guard.
"""
from copy import deepcopy
import math
import re

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_daily_direction_guard import _review_context as _daily_review_context
from .scenario_entry_execution import SCHEMA, _event
from .scenario_hourly_false_breakout import assess_closed_hourly_false_breakout
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


REVIEW_SCHEMA = "source_reviewed_H1_direction_context_v1"
RULE_VERSION = "source_reviewed_H1_context_direction_filter_v1"
AUTHOR_SCALE = "author_prior_closed_D1_ATR5"
PREREQUISITE_IDS = frozenset((
    "H1.adhesion", "H1.no_reaction_to_false_breakout",
    "H1.nearby_retest_after_false_breakout",
))
# Author-confirmed descriptive distinction; no numeric weight was supplied.
# This specialized retest remains ONE semantic fact, not an additional vote
# beside an automatically invented plain-retest fact.
FACT_DEFINITIONS = {
    "H1.nearby_retest_after_false_breakout": {
        "variant": "nearby_retest_via_false_breakout",
        "relative_strength": "stronger_than_plain_nearby_retest",
        "numeric_weight_not_specified": True,
    },
}
_REVIEW_FIELDS = frozenset((
    "schema", "scope", "explicit_author_supervision", "direction",
    "source_ref", "source_sha256", "source_quote", "market_symbol",
    "market_category", "level", "level_bounds", "signal_daily_bar",
    "daily_known_at_ms", "confirmed_prerequisites",
))


def _positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _bar(value, opening, interval):
    if (not isinstance(value, dict) or type(opening) is not int
            or opening % interval or type(value.get("open_time_ms")) is not int
            or value["open_time_ms"] != opening
            or type(value.get("close_time_ms")) is not int
            or value["close_time_ms"] != opening + interval
            or not all(_positive(value.get(k)) for k in ("open", "high", "low", "close"))
            or value["high"] < max(value["open"], value["close"])
            or value["low"] > min(value["open"], value["close"])):
        raise ValueError("hourly_direction_guard_invalid_closed_bar")
    return {k: value[k] for k in
            ("open_time_ms", "close_time_ms", "open", "high", "low", "close")}


def _review_context(review, daily, level, bounds, signal_daily_open,
                    market_symbol, market_category):
    if (not isinstance(review, dict) or set(review) != _REVIEW_FIELDS
            or review.get("schema") != REVIEW_SCHEMA
            or review.get("scope") != "source_reviewed_original_D1_H1_episode"
            or review.get("explicit_author_supervision") is not True
            or review.get("direction") not in ("long", "short")):
        raise ValueError("invalid_hourly_direction_review_schema_or_scope")
    if (not isinstance(market_symbol, str) or not market_symbol.strip()
            or not isinstance(market_category, str) or not market_category.strip()
            or review["market_symbol"] != market_symbol
            or review["market_category"] != market_category):
        raise ValueError("hourly_direction_review_market_mismatch")
    rb = review["level_bounds"]
    if (not _positive(review["level"]) or review["level"] != level
            or not isinstance(rb, (list, tuple)) or len(rb) != 2
            or not all(_positive(x) for x in rb) or list(rb) != list(bounds)):
        raise ValueError("hourly_direction_review_level_or_bounds_mismatch")
    if (not isinstance(review["source_ref"], str) or not review["source_ref"].strip()
            or not isinstance(review["source_sha256"], str)
            or re.fullmatch(r"[a-fA-F0-9]{64}", review["source_sha256"]) is None
            or not isinstance(review["source_quote"], str) or not review["source_quote"].strip()):
        raise ValueError("hourly_direction_review_requires_source_and_quote")
    permission = signal_daily_open + DAY
    if type(review["daily_known_at_ms"]) is not int or review["daily_known_at_ms"] != permission:
        raise ValueError("hourly_direction_review_D1_known_time_mismatch")
    premises = review["confirmed_prerequisites"]
    if not isinstance(premises, list) or not premises:
        raise ValueError("hourly_direction_review_requires_confirmed_prerequisites")
    seen = set()
    for premise in premises:
        if (not isinstance(premise, dict) or set(premise) != {"prerequisite_id", "name"}
                or not isinstance(premise.get("prerequisite_id"), str)
                or premise.get("prerequisite_id") not in PREREQUISITE_IDS
                or not isinstance(premise.get("name"), str) or not premise["name"].strip()
                or premise["prerequisite_id"] in seen):
            raise ValueError("hourly_direction_review_invalid_or_duplicate_prerequisite")
        seen.add(premise["prerequisite_id"])
    d = closed_prefix(daily, permission, DAY)
    for bar in d:
        _bar(bar, bar["open_time_ms"], DAY)
    if _bar(d[-1], signal_daily_open, DAY) != _bar(review["signal_daily_bar"], signal_daily_open, DAY):
        raise ValueError("hourly_direction_review_source_D1_mismatch")
    return d, deepcopy(review)


def _first_lp_and_retouch(hourly, level, bounds, cutoff, permission, direction):
    # Select timestamps before OHLC validation, including when the caller has
    # supplied future bars whose payload is deliberately unusable.
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    for bar in h:
        _bar(bar, bar["open_time_ms"], HOUR)
    if not any(bar["close_time_ms"] == permission for bar in h):
        raise ValueError("hourly_direction_guard_missing_original_H1_boundary")
    opposite = "short" if direction == "long" else "long"
    first = None
    # The shared assessment exports only the currently fresh event. Looking
    # only at the final cutoff would erase the earlier LP after later chop.
    for bar in h:
        if bar["open_time_ms"] < permission:
            continue
        assessment = assess_closed_hourly_false_breakout(
            h, level, bar["close_time_ms"], opposite, permission,
            level_bounds=bounds, daily_scale_method=AUTHOR_SCALE)
        fresh = [event for event in assessment["events"]
                 if event["known_at_ms"] == bar["close_time_ms"]]
        if fresh:
            first = min(fresh, key=lambda event: (
                event["known_at_ms"], event["bars"][0]["open_time_ms"], event["kind"]))
            break
    if first is None:
        return dict(status="waiting_for_first_closed_opposite_H1_LP",
                    first_opposite_H1_LP=None, retouch_bar=None, known_at_ms=None)
    tip = (max(bar["high"] for bar in first["bars"]) if direction == "long"
           else min(bar["low"] for bar in first["bars"]))
    retouch = next((bar for bar in h
                   if bar["open_time_ms"] >= first["known_at_ms"]
                   and (bar["high"] >= tip if direction == "long" else bar["low"] <= tip)), None)
    return dict(status="reviewed_H1_context_available" if retouch else "waiting_for_later_closed_H1_tip_retouch",
                first_opposite_H1_LP=deepcopy(first), opposite_LP_direction=opposite,
                LP_extreme=tip, LP_extreme_field="high" if direction == "long" else "low",
                retouch_bar=deepcopy(retouch), known_at_ms=retouch["close_time_ms"] if retouch else None,
                retouch_is_strictly_later_bar=True, equality_at_extreme_is_retouch=True,
                H1_LP_geometry_scale_method=AUTHOR_SCALE)


def apply_hourly_direction_guard(base, daily, hourly, level, cutoff, signal_daily_open, *,
        hourly_direction_review=None, daily_direction_review=None, level_bounds=None,
        price_event=None, market_symbol=None, market_category=None):
    """Suppress an opposite executable entry; never manufacture a matching one."""
    if hourly_direction_review is None:
        return dict(base)
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY or not _positive(level)):
        raise ValueError("hourly_direction_guard_invalid_time_or_level")
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not isinstance(bounds, (tuple, list)) or len(bounds) != 2
            or not all(_positive(x) for x in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError("hourly_direction_guard_invalid_bounds")
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event["observed_at_ms"]
    if (not isinstance(base, dict) or base.get("schema") != SCHEMA
            or type(base.get("execution_signal")) is not bool
            or type(base.get("predicts_entry")) is not bool
            or base.get("action") not in ("wait", "long", "short")
            or base.get("predicted_direction") not in ("long", "short")
            or base.get("research_only") is not True
            or base.get("automatic_order_execution_allowed") is not False
            or (base.get("execution_condition") is not None
                and not isinstance(base["execution_condition"], dict))
            or type(base.get("decision_time_ms")) is not int or base["decision_time_ms"] != cutoff
            or type(base.get("observed_at_ms")) is not int or base["observed_at_ms"] != at):
        raise ValueError("hourly_direction_guard_requires_exact_time_public_base")
    permission = signal_daily_open + DAY
    d, review = _review_context(hourly_direction_review, daily, level, bounds,
                               signal_daily_open, market_symbol, market_category)
    ledger, majority = base.get("daily_prerequisite_ledger"), base.get("prerequisite_majority")
    if (not isinstance(ledger, dict) or not isinstance(ledger.get("facts"), list)
            or type(ledger.get("cutoff_ms")) is not int or ledger["cutoff_ms"] != cutoff
            or type(ledger.get("context_known_at_ms")) is not int or ledger["context_known_at_ms"] != permission
            or type(ledger.get("signal_daily_open_time_ms")) is not int
            or ledger["signal_daily_open_time_ms"] != signal_daily_open
            or ledger.get("context_bar_open_times") != [bar["open_time_ms"] for bar in d[-4:]]
            or ledger.get("daily_scale_method") != AUTHOR_SCALE
            or not isinstance(majority, dict) or type(majority.get("cutoff_ms")) is not int
            or majority["cutoff_ms"] != permission):
        raise ValueError("hourly_direction_guard_requires_original_author_ATR_D1_ledger")
    counted = count_prerequisites(ledger["facts"], permission)
    if any(fact.get("timeframe") != "D1" for fact in counted["votes"]):
        raise ValueError("hourly_direction_guard_rejects_H1_votes_in_D1_context")
    if (any(majority.get(k) != counted[k] for k in ("counts", "votes", "chosen_direction"))
            or any(type(x) is not int for x in (majority.get("counts") or {}).values())):
        raise ValueError("hourly_direction_guard_D1_recount_mismatch")
    cycles = {f"{signal_daily_open}:{float(level).hex()}:{side}" for side in ("long", "short")}
    if base.get("selected_setup") == "no_reaction_breakout":
        cycles.update(f"{permission}:{level:.12g}:{side}:reviewed_no_reaction_breakout"
                      for side in ("long", "short"))
    cycle, expiry = base.get("setup_cycle"), base.get("setup_expiry")
    if (not isinstance(cycle, str) or cycle not in cycles
            or not isinstance(expiry, dict) or expiry.get("setup_cycle") != cycle
            or any(type(expiry.get(k)) is not int for k in
                   ("setup_known_at_ms", "deadline_ms", "lifetime_ms", "observed_at_ms"))
            or expiry["setup_known_at_ms"] != permission
            or expiry["deadline_ms"] != permission + SCENARIO_LIFETIME_MS
            or expiry["lifetime_ms"] != SCENARIO_LIFETIME_MS or expiry["observed_at_ms"] != at):
        raise ValueError("hourly_direction_guard_requires_original_cycle_and_lifetime")
    chosen_daily = _daily_review_context(daily_direction_review, daily, level,
                                        signal_daily_open, market_symbol, market_category)
    if at >= permission + SCENARIO_LIFETIME_MS:
        return apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    # The final D1 guard cannot resurrect a matching D1 entry suppressed here.
    # Validate and honor its explicit chosen context before any H1 filtering.
    if (chosen_daily is not None or counted["counts"]["long"] == 0
            or counted["counts"]["long"] != counted["counts"]["short"]):
        return dict(base)
    observation = _first_lp_and_retouch(hourly, level, bounds, cutoff, permission, review["direction"])
    known = observation["known_at_ms"]
    facts = [] if known is None else [dict(
        **premise, direction=review["direction"], timeframe="H1", confirmed=True,
        known_at_ms=known, explicit_author_supervision=True,
        evidence=dict(source_ref=review["source_ref"], source_sha256=review["source_sha256"],
                      source_quote=review["source_quote"], automatic_detector=False,
                      **FACT_DEFINITIONS.get(premise["prerequisite_id"], {})))
        for premise in review["confirmed_prerequisites"]]
    assessment = count_prerequisites(facts, cutoff)
    diagnostic = dict(rule_version=RULE_VERSION, status=observation["status"],
        applied=False, blocked_existing_signal=False, confirmed_hourly_direction=assessment["chosen_direction"],
        hourly_prerequisites=deepcopy(facts), hourly_assessment=assessment,
        observation=observation, source_review=review, original_D1_known_at_ms=permission,
        deadline_ms=permission + SCENARIO_LIFETIME_MS, observed_at_ms=at,
        source_bytes_verification_required_by_caller=True,
        explicit_author_supervision=True, registry_completeness_established=False,
        automatic_qualitative_context_detector=False,
        availability_is_sufficient_binding_not_universal_earliest_confirmation=True,
        context_lifecycle="source_reviewed_original_D1_episode_until_original_30h_expiry",
        context_lifecycle_is_engineering_review_binding=True,
        universal_market_invalidation_rule_implemented=False,
        future_qualitative_context_changes_require_new_source_review=True,
        opposing_ATR_quote_alone_does_not_erase_source_premises=True,
        all_H1_entry_families=True, final_D1_direction_guard_required=True,
        D1_votes_changed=False, model_prediction_changed=False, creates_entry_from_WAIT=False,
        setup_cycle_changed=False, expiry_clock_reset=False, exact_fill_assumed=False,
        automatic_order_execution_allowed=False)
    result = {**base, "hourly_direction_guard": diagnostic}
    if known is None:
        return result
    diagnostic["applied"] = True
    result.update(chosen_direction=review["direction"],
                  chosen_direction_source="source_reviewed_closed_H1_context")
    emits = base["action"] in ("long", "short") or base["execution_signal"] or base["predicts_entry"]
    side = base["action"] if base["action"] in ("long", "short") else base["predicted_direction"]
    if not emits or side == review["direction"]:
        return result
    reason = "H1_entry_opposes_source_reviewed_hourly_direction"
    diagnostic.update(blocked_existing_signal=True, original_action=base["action"],
        original_execution_signal=base["execution_signal"], original_reason=base.get("reason"),
        original_selected_setup=base.get("selected_setup"),
        original_execution_condition=deepcopy(base.get("execution_condition")))
    return {**result, "action": "wait", "execution_signal": False, "predicts_entry": False,
        "setup_ready": False, "reason": reason,
        "execution_condition": {**(base.get("execution_condition") or {}),
            "execution_signal": False, "trigger": None, "trigger_met": False,
            "setup_ready": False, "status": reason}}
