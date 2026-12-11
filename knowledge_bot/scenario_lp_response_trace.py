"""Closed-H1 measurements after an original closed-D1 false breakout.

This is a trace, not a no-reaction/nearby-retest classifier. The primary
lecture context distinguishes an unchanged extreme from the size and origin
of the preceding movement. No impulse anchor, acceptable retracement, number
of bars, direction vote or entry permission is inferred here.

The reaction anchor is explicitly the SIGNAL D1 extreme, including for LP2;
it is never silently replaced by the final H1 or a later hourly LP extreme.
Every post-D1 event becomes known only at the respective H1 close. Observed
highs/lows do not identify their intrabar time or an executable price.
"""
from __future__ import annotations

from copy import deepcopy
import math

from .prepare_market_training import DAY, HOUR
from .scenario_author_atr import closed_author_atr
from .scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS


SCHEMA = "closed_H1_post_D1_LP_response_trace_v1"
_OHLC = ("open", "high", "low", "close")


def _time(value):
    return type(value) is int and value >= 0


def _price(value):
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def _closed_rows(bars, cutoff, interval):
    """Filter by close timestamp BEFORE inspecting any future OHLC/open."""
    rows = []
    for bar in bars:
        if not isinstance(bar, dict) or not _time(bar.get("close_time_ms")):
            raise ValueError("LP_trace_invalid_close_timestamp")
        if bar["close_time_ms"] > cutoff:
            continue
        opening = bar.get("open_time_ms")
        if (not _time(opening) or opening % interval
                or bar["close_time_ms"] != opening + interval):
            raise ValueError("LP_trace_invalid_observed_interval")
        if rows and opening < rows[-1]["close_time_ms"]:
            raise ValueError("LP_trace_observed_history_order_or_duplicate")
        if (any(not _price(bar.get(k)) for k in _OHLC)
                or bar["high"] < max(bar["open"], bar["close"])
                or bar["low"] > min(bar["open"], bar["close"])):
            raise ValueError("LP_trace_invalid_observed_OHLC")
        rows.append({k: bar[k] for k in ("open_time_ms", "close_time_ms", *_OHLC)})
    return rows


def _event(bar, index, **extra):
    return dict(bar_index_after_D1=index,
                bar_open_time_ms=bar["open_time_ms"],
                known_at_ms=bar["close_time_ms"], close=bar["close"], **extra)


def trace_lp_response(daily, hourly, level, cutoff, signal_daily_open, *, level_bounds=None):
    """Measure an original D1 LP using only history closed by ``cutoff``.

    ``cutoff`` must be a UTC H1 boundary at/after the signal D1 close. The
    post-D1 H1 sequence must cover every hour through cutoff. Daily geometry
    is frozen at that original close and uses the author's 0.03% piercing
    rule and prior-closed-D1 ATR. Normalization uses the author's H1 ATR at
    the ORIGINAL D1 close, not a later hourly scale or a live unfinished bar.

    Invalid/missing observed data raises ValueError. No unique D1 LP returns
    ``status='not_applicable'`` and no directional response classification.
    The trace may continue beyond 30h; expiry is informational and never
    resets or becomes an entry rule. No input is mutated.
    """
    if (not _time(cutoff) or cutoff % HOUR or not _time(signal_daily_open)
            or signal_daily_open % DAY or cutoff < signal_daily_open + DAY):
        raise ValueError("LP_trace_requires_closed_signal_D1_and_H1_boundary")
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _price(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_price(v) for v in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError("LP_trace_invalid_level_or_bounds")
    permission = signal_daily_open + DAY
    d = _closed_rows(daily, permission, DAY)
    h = _closed_rows(hourly, cutoff, HOUR)
    if not d or d[-1]["open_time_ms"] != signal_daily_open:
        raise ValueError("LP_trace_signal_D1_unavailable")
    post = [b for b in h if b["open_time_ms"] >= permission]
    if (len(post) != (cutoff - permission) // HOUR
            or any(b["open_time_ms"] != permission + i * HOUR for i, b in enumerate(post))):
        raise ValueError("LP_trace_requires_contiguous_post_D1_H1")
    geometry = analyze_prerequisites_with_author_atr(d, level)
    candidates = [(side, e) for side in ("long", "short")
                  for e in geometry["evidence"][side]
                  if e["code"] in ("false_breakout", "false_breakout_two_bar")]
    deadline = permission + SCENARIO_LIFETIME_MS
    result = dict(schema=SCHEMA, status="not_applicable", reason="no_unique_closed_D1_LP",
        level=level, level_bounds=list(bounds), cutoff_ms=cutoff,
        signal_daily_open_time_ms=signal_daily_open, original_D1_close_time_ms=permission,
        observed_closed_H1_count=len(post), original_LP_direction=None,
        opposite_breakout_direction=None, unique_D1_LP_event_count=len(candidates),
        D1_geometry=dict(frozen_at_ms=permission, scale_method=geometry["scale_method"],
                        prior_signal_D1_ATR=deepcopy(geometry["scale_evidence"]),
                        piercing_method=geometry["piercing_method"]),
        signal_daily_bar=deepcopy(d[-1]), signal_D1_range=d[-1]["high"]-d[-1]["low"],
        LP_event_extremes=None, signal_D1_reaction_extreme=None,
        frozen_H1_ATR_at_D1_close=None, first_return_side_loss=None,
        first_strict_close_beyond_line=None, first_strict_close_beyond_band=None,
        first_level_touch=None, closed_reclaims=[], closed_band_reclaims=[], trace=[],
        post_D1_min_low=None, post_D1_max_high=None,
        expected_reaction_excursion_from_D1_close=None,
        signal_D1_reaction_extreme_updated=None, first_signal_D1_extreme_update=None,
        expiry_information=dict(setup_known_at_ms=permission, deadline_ms=deadline,
            lifetime_ms=SCENARIO_LIFETIME_MS, observed_at_ms=cutoff,
            expired=cutoff >= deadline, remaining_ms=max(0, deadline-cutoff),
            informational_only=True, clock_reset=False),
        measurement_only=True, no_reaction_confirmed=None, nearby_retest_confirmed=None,
        authorizes_entry=False, adds_direction_votes=False,
        intrabar_event_time_or_fill_inferred=False, research_only=True,
        automatic_order_execution_allowed=False)
    if len(candidates) != 1:
        return result
    side, lp = candidates[0]
    sign = 1 if side == "long" else -1
    opposite = "short" if side == "long" else "long"
    signal = d[-1]
    atr = closed_author_atr(h, permission, interval_ms=HOUR)
    atr_value = atr["value"]
    event_bars = [d[i] for i in lp["bar_indices"]]
    extreme_name = "high" if side == "long" else "low"
    anchor = signal[extreme_name]
    breakout_edge = bounds[0] if opposite == "short" else bounds[1]
    result.update(status="observed", reason="measurements_only_no_response_classification",
        original_LP_direction=side, opposite_breakout_direction=opposite,
        D1_LP_event=deepcopy(lp), frozen_H1_ATR_at_D1_close=atr,
        signal_D1_reaction_extreme=dict(timeframe="D1", source="signal_D1_only",
            field=extreme_name, price=anchor, bar_open_time_ms=signal_daily_open,
            known_at_ms=permission, not_last_H1_or_later_H1_LP_extreme=True),
        LP_event_extremes=dict(scope="all_D1_bars_participating_in_original_LP_event",
            code=lp["code"], bar_open_times_ms=[b["open_time_ms"] for b in event_bars],
            known_at_ms=permission, low=min(b["low"] for b in event_bars),
            high=max(b["high"] for b in event_bars),
            used_as_reaction_anchor=False), signal_D1_reaction_extreme_updated=False)
    minimum = maximum = None
    prior_line = -sign * (signal["close"] - level) > 0
    prior_band = -sign * (signal["close"] - breakout_edge) > 0
    previous_close = signal["close"]
    for index, bar in enumerate(post):
        minimum = bar["low"] if minimum is None else min(minimum, bar["low"])
        maximum = bar["high"] if maximum is None else max(maximum, bar["high"])
        signed_close = sign * (bar["close"] - level)
        beyond_line = signed_close < 0
        beyond_band = -sign * (bar["close"] - breakout_edge) > 0
        event = _event(bar, index)
        if signed_close <= 0 and result["first_return_side_loss"] is None:
            result["first_return_side_loss"] = {**event,
                "criterion": "LP_sign_times_closed_price_minus_level_lte_zero",
                "existing_research_cancellation_convention_not_no_reaction_proof": True}
        for condition, key in [(beyond_line, "first_strict_close_beyond_line"),
                               (beyond_band, "first_strict_close_beyond_band"),
                               (bar["low"] <= level <= bar["high"], "first_level_touch")]:
            if condition and result[key] is None:
                result[key] = {**event, "intrabar_crossing_time_unknown": True}
        for current, prior, key in [(beyond_line, prior_line, "closed_reclaims"),
                                    (beyond_band, prior_band, "closed_band_reclaims")]:
            if current and not prior:
                result[key].append({**event, "kind": "renewed" if result[key] else "initial",
                    "previous_closed_price": previous_close,
                    "previous_close_known_at_ms": bar["open_time_ms"],
                    "criterion": "strict_breakout_close_after_non_breakout_close"})
        updated = maximum > anchor if side == "long" else minimum < anchor
        if updated and result["first_signal_D1_extreme_update"] is None:
            result["first_signal_D1_extreme_update"] = {**event,
                "field": extreme_name, "observed_extreme": bar[extreme_name],
                "signal_D1_extreme": anchor, "intrabar_time_unknown": True}
        excursion = max(0., maximum-signal["close"] if side == "long"
                        else signal["close"]-minimum)
        if not all(math.isfinite(v) for v in (excursion/level, excursion/atr_value)):
            raise ValueError("LP_trace_nonfinite_normalized_measurement")
        measurement = dict(anchor="signal_D1_close", anchor_price=signal["close"],
            direction=side, amount=excursion, fraction_of_level=excursion/level,
            in_frozen_H1_ATR=excursion/atr_value,
            ATR_known_at_ms=permission, known_at_ms=bar["close_time_ms"])
        result["trace"].append(dict(bar_index_after_D1=index, **bar,
            known_at_ms=bar["close_time_ms"],
            close_side=("original_LP_return_side" if signed_close > 0 else
                        "opposite_breakout_side" if signed_close < 0 else "at_level"),
            signed_distance_to_level_in_LP_direction=signed_close,
            close_beyond_line=beyond_line, close_beyond_band=beyond_band,
            level_touched_within_closed_bar=bar["low"] <= level <= bar["high"],
            post_D1_min_low=minimum, post_D1_max_high=maximum,
            expected_reaction_excursion_from_D1_close=measurement,
            signal_D1_reaction_extreme_updated=updated,
            first_signal_D1_extreme_update_known_at_ms=(None if result["first_signal_D1_extreme_update"] is None
                else result["first_signal_D1_extreme_update"]["known_at_ms"])))
        result.update(post_D1_min_low=minimum, post_D1_max_high=maximum,
            expected_reaction_excursion_from_D1_close=measurement,
            signal_D1_reaction_extreme_updated=updated)
        prior_line, prior_band, previous_close = beyond_line, beyond_band, bar["close"]
    return result
