"""Read-only potential causal transitions inside already recorded episodes.

No boundary gets causal ownership. No episode, contact, weight or selection is
changed. A producer-verified boundary clock may be later than the contact but
must precede the crossed bar. This observer supplies a narrower next review.
"""
from math import isfinite


def observe_crossings(bars, subject_price, episode, event_atr, boundaries):
    best = episode.get("best", {})
    start = best.get("index")
    end = best.get("reaction_end_index", episode.get("end_index"))
    kind = best.get("kind")
    if (kind not in ("H", "L") or type(start) is not int or type(end) is not int
            or not 0 <= start < end < len(bars)
            or not isinstance(event_atr, (int, float)) or not isfinite(event_atr) or event_atr <= 0):
        return []
    direction = 1 if kind == "L" else -1
    results = []
    for boundary in boundaries:
        price, known = boundary.get("price"), boundary.get("known_index")
        if (not isinstance(price, (int, float)) or not isfinite(price) or price <= 0
                or type(known) is not int or not 0 <= known < end
                or direction * (price - subject_price) <= 0):
            continue
        # Keep the established return-crossing safeguard as an observation.
        lost_by_contact = (direction * (bars[start]["open"] - price) > 0
                           and direction * (bars[start]["close"] - price) <= 0)
        for index in range(start + 1, end + 1):
            bar = bars[index]
            if not (direction * (bar["open"] - price) <= 0
                    and direction * (bar["close"] - price) > 0):
                continue
            if known >= index:
                continue
            pre = bars[start:index]
            max_pre_close = max(direction * (bar["close"] - subject_price) for bar in pre)
            minmax_pre = max(0.0, max_pre_close) / event_atr
            results.append({
                "subject_price": subject_price, "contact_index": start, "contact_kind": kind,
                "boundary_price": price, "boundary_origin_index": boundary.get("origin_index"),
                "boundary_known_index": known, "boundary_proof_source": boundary.get("proof_source"),
                "body_cross_index": index, "closed_before_cross": known < index,
                "boundary_known_before_contact": known < start,
                "cross_is_next_bar": index == start + 1,
                "contact_body_lost_boundary": lost_by_contact,
                "raw_max_pre_cross_close_displacement_ATR": minmax_pre,
                "recorded_episode_distance_ATR": best.get("distance_atr"),
                "entry_gain_removed_from_pre_cross_metric": False,
                "raw_pre_cross_metric_is_upper_bound_on_LP_excluded_credit": True,
                "exclusive_causal_ownership_proved": False,
                "reaction_or_strength_modified": False,
            })
            break
    return results
