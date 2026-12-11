"""Read-only boundary/close attribution observer, not a strength consumer.

The caller supplies already evidenced boundaries and the existing proximity
parameter. Nothing here discovers a level, grants strength or changes contacts.
"""
from math import isfinite


def observe_next_close_cross(bars, contact_index, kind, wick_level_price, atr,
                             boundaries, close_near_atr):
    if (kind not in ("H", "L") or type(contact_index) is not int
            or not 0 <= contact_index < len(bars) - 1
            or not all(isfinite(x) for x in (wick_level_price, atr, close_near_atr))
            or atr <= 0 or wick_level_price <= 0 or close_near_atr < 0):
        return []
    direction = 1 if kind == "L" else -1
    current = bars[contact_index]["close"]
    following = bars[contact_index + 1]["close"]
    observations = []
    for boundary in boundaries:
        if not isinstance(boundary, dict) or not all(
                name in boundary for name in ("price", "known_index", "origin_index",
                                               "proof_indices", "source_field")):
            continue
        price = boundary["price"]
        if not isinstance(price, (int, float)) or not isfinite(price) or price <= 0 or direction * (price - wick_level_price) <= 0:
            continue
        distance = abs(current - price) / atr
        if distance > close_near_atr:
            continue
        known, origin = boundary["known_index"], boundary["origin_index"]
        indices = boundary["proof_indices"]
        retrospective = boundary.get("attribution_mode") == "retrospective_quote_geometry"
        source_count = boundary.get("source_closed_count") if retrospective else len(bars)
        clock_valid = (
            type(known) is int and type(origin) is int and indices
            and all(type(i) is int and 0 <= i <= known for i in indices)
            and type(source_count) is int and 0 <= origin < source_count
            and 0 <= known < len(bars)
            and (retrospective or origin <= known)
        )
        refusals = []
        if not clock_valid:
            refusals.append("invalid_boundary_clock")
        elif known > contact_index or (not retrospective and origin >= contact_index):
            refusals.append("boundary_not_known_independently_before_breakout")
        if contact_index in indices:
            refusals.append("boundary_uses_the_disputed_contact_endpoint")
        if direction * (current - price) > 0:
            refusals.append("contact_close_already_beyond_exact_boundary")
        if direction * (following - price) <= 0:
            refusals.append("next_close_does_not_cross_boundary_in_departure_direction")
        observations.append({
            "boundary": boundary,
            "distance_close_to_boundary_atr": distance,
            "existing_close_near_atr": close_near_atr,
            "contact_close": current, "next_close": following,
            "breakout_known_index": contact_index + 1,
            "eligible_for_attribution_review": not refusals,
            "refusals": refusals,
            "contact_roles_changed": False,
            "strength_change_authorized": False,
            "attribution_mode": "retrospective_quote_geometry" if retrospective else "known_origin",
            "actual_historical_candidate_availability_established": False,
        })
    return sorted(observations, key=lambda o: (
        o["distance_close_to_boundary_atr"], o["boundary"]["price"],
        o["boundary"]["origin_index"], str(o["boundary"]["source_field"])))


def departure_partition(bars, contact_index, last_index, kind, wick_level_price, atr):
    """Exact close-path arithmetic, not a new reaction rule or best search."""
    direction = 1 if kind == "L" else -1
    first = direction * (bars[contact_index]["close"] - wick_level_price)
    steps = [
        {"index": i, "directional_step": direction * (bars[i]["close"] - bars[i - 1]["close"])}
        for i in range(contact_index + 1, last_index + 1)
    ]
    positive = sum(max(0.0, s["directional_step"]) for s in steps)
    negative = sum(min(0.0, s["directional_step"]) for s in steps)
    total = direction * (bars[last_index]["close"] - wick_level_price)
    first_next = max(0.0, steps[0]["directional_step"]) if steps else 0.0
    return {
        "contact_close_displacement": first,
        "contact_close_displacement_atr": first / atr,
        "later_positive_close_steps": positive,
        "later_negative_close_steps": negative,
        "net_close_displacement": total,
        "net_close_displacement_atr": total / atr,
        "first_next_positive_step_atr": first_next / atr,
        "net_displacement_minus_only_first_next_positive_step_atr": (total - first_next) / atr,
        "steps": steps,
        "identity_error": total - (first + positive + negative),
        "no_entry_gain_or_other_existing_adjustment_recomputed": True,
        "this_is_not_recomputed_episode_quality": True,
        "this_is_not_an_implemented_cap": True,
    }


def breakout_path_partition(bars, contact_index, last_index, kind, wick_level_price,
                            atr, boundary_observation, already_excluded_positive_steps=None):
    """Partition a closed close-path at one independently evidenced boundary.

    Preserve movement up to the crossed boundary. Remove only its further
    positive expansion and continuation, with negative steps still in the path.
    Existing per-step LP deductions must be supplied to avoid double subtraction.
    This function neither authorizes a boundary nor selects a best episode.
    """
    if (kind not in ("H", "L") or type(contact_index) is not int or type(last_index) is not int
            or not 0 <= contact_index <= last_index < len(bars)
            or not isfinite(wick_level_price) or wick_level_price <= 0
            or not isfinite(atr) or atr <= 0):
        raise ValueError("invalid closed path coordinates")
    direction = 1 if kind == "L" else -1
    previous = wick_level_price
    path = []
    supplied = already_excluded_positive_steps or {}
    for i in range(contact_index, last_index + 1):
        close = bars[i]["close"]
        if not isfinite(close):
            raise ValueError("nonfinite close")
        step = direction * (close - previous)
        excluded = supplied.get(i, 0.0)
        if not isfinite(excluded) or excluded < 0 or excluded > max(0.0, step):
            raise ValueError("prior positive gain must fit its actual step")
        path.append({"index": i, "previous_close_or_level": previous, "close": close,
                     "directional_step": step, "already_excluded_positive_gain": excluded,
                     "breakout_excluded_positive_gain": 0.0})
        previous = close
    if any(type(i) is not int or not contact_index <= i <= last_index for i in supplied):
        raise ValueError("prior gain index outside path")
    total = direction * (bars[last_index]["close"] - wick_level_price)
    full_path = sum(abs(row["directional_step"]) for row in path)
    already = sum(row["already_excluded_positive_gain"] for row in path)
    refusals = []
    accepted = False
    boundary = (boundary_observation or {}).get("boundary")
    if not isinstance(boundary, dict) or not all(
            key in boundary for key in ("price", "origin_index", "known_index",
                                        "proof_indices", "source_field")):
        refusals.append("missing_independent_boundary_proof")
    elif last_index <= contact_index:
        refusals.append("no_closed_next_bar")
    else:
        proximity = (boundary_observation or {}).get("existing_close_near_atr")
        if not isinstance(proximity, (int, float)) or not isfinite(proximity):
            refusals.append("missing_proximity_contract")
        else:
            validated = observe_next_close_cross(
                bars[:last_index + 1], contact_index, kind, wick_level_price, atr,
                [boundary], proximity)
            accepted = bool(validated and validated[0]["eligible_for_attribution_review"])
            if not accepted:
                refusals.extend(validated[0]["refusals"] if validated else ["boundary_not_near_or_directional"])
    if accepted:
        price = boundary["price"]
        for row in path:
            if row["index"] <= contact_index:
                continue
            positive = max(0.0, row["directional_step"])
            # Only the portion beyond the crossing boundary belongs to the
            # first breakout step; later positive continuation is separate.
            proposed = (max(0.0, direction * (row["close"] - price))
                        if row["index"] == contact_index + 1 else positive)
            proposed = min(positive, proposed)
            # Conservative overlap: a previously excluded LP gain may occupy
            # this segment; never charge that gain twice.
            row["breakout_excluded_positive_gain"] = max(
                0.0, proposed - row["already_excluded_positive_gain"])
    gain = sum(row["breakout_excluded_positive_gain"] for row in path)
    displacement = max(0.0, total - already - gain)
    adjusted_path = max(0.0, full_path - already - gain)
    return {
        "applied": accepted, "refusals": refusals, "steps": path,
        "raw_displacement": total, "raw_path": full_path,
        "already_excluded_positive_gain": already,
        "breakout_excluded_positive_gain": gain,
        "base_displacement": max(0.0, total - already), "base_path": max(0.0, full_path - already),
        "adjusted_displacement": displacement, "adjusted_path": adjusted_path,
        "adjusted_distance_atr": displacement / atr,
        "adjusted_efficiency": displacement / adjusted_path if adjusted_path else 0.0,
        "new_best_episode_or_score_not_computed": True,
        "native_contact_and_strength_decisions_unchanged": True,
        "applied_breakout_gain_is_engineering_experiment": accepted,
        "actual_historical_candidate_availability_established": False,
    }
