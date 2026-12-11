"""Closed-bar compression under the author's 2026-10-02 correction.

This detector supplements, rather than changes, the frozen prerequisite/model
feature schema. A LONG pair passes when its low rises, or when its low falls
but its close rises. SHORT uses the author's explicit mirror: falling highs,
or a higher high with a lower close. A favorable extreme does not additionally
require a favorable close. Equal extremes have not been specified and remain
unknown. There is no invented limit on the number of permitted exceptions.

Four bars are an observation convention matching the reviewed example, not a
universal minimum established by the author. The caller supplies closed bars
and a level already known at that time; this module cannot infer closure from
raw OHLC. It does not choose a trade direction or grant an entry.
"""
from __future__ import annotations

from math import isfinite
from numbers import Integral
from typing import Mapping, Sequence


AUTHOR_COMPRESSION_SCHEMA = "author_compression_terminal_breakout_v2"


def _finite(value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite numeric data")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be finite numeric data") from exc
    if not isfinite(number):
        raise ValueError(f"{name} must be finite numeric data")
    return number


def analyze_author_compression(
    bars: Sequence[Mapping[str, float]],
    level: float,
    *,
    decision_index: int | None = None,
    observation_window: int = 4,
) -> dict:
    """Return two symmetric, source-visible compression observations.

    ``decision_index`` is inclusive; omitting it asserts every supplied bar is
    closed. Slice before parsing so future bars cannot affect this observation.
    Sequence evidence and approach-side context are separate. The inherited
    context requires closes at/below resistance for LONG, at/above support
    for SHORT. A final body crossing from that side preserves the completed
    compression; earlier closes still must be on the incoming side. Wicks
    may cross it. Equality of *closes with the level*
    is allowed. Equality of consecutive *extremes* is unspecified and unknown.

    ``confirmed`` is true only for a fully supported sequence on the approach
    side. An unknown sequence/insufficient history never supplies a vote.
    Counts summarize this one prerequisite; its pairs are not separate votes.
    """
    level = _finite(level, "level")
    if (isinstance(observation_window, bool)
            or not isinstance(observation_window, Integral)
            or observation_window < 2):
        raise ValueError("observation_window must be an integer of at least two")
    observation_window = int(observation_window)
    if decision_index is None:
        decision_index = len(bars) - 1
    if (isinstance(decision_index, bool) or not isinstance(decision_index, Integral)
            or not 0 <= decision_index < len(bars)):
        raise ValueError("decision_index must identify an available closed bar")
    decision_index = int(decision_index)
    prefix = bars[:decision_index + 1]
    start = max(0, len(prefix) - observation_window)
    rows = []
    for index, source in enumerate(prefix[start:], start):
        try:
            values = {key: _finite(source[key], f"bar {index} {key}")
                      for key in ("open", "high", "low", "close")}
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Missing OHLC at bar {index}") from exc
        if (values["high"] < max(values["open"], values["close"])
                or values["low"] > min(values["open"], values["close"])):
            raise ValueError(f"Invalid OHLC ordering at bar {index}")
        rows.append(values)
    complete = len(rows) == observation_window
    sides = {}
    for side, sign, extreme in (("long", 1, "low"), ("short", -1, "high")):
        pairs = []
        for offset, (previous, current) in enumerate(zip(rows, rows[1:]), start):
            extreme_progress = sign * (current[extreme] - previous[extreme])
            close_progress = sign * (current["close"] - previous["close"])
            if not all(isfinite(value) for value in (extreme_progress, close_progress)):
                raise ValueError("OHLC difference arithmetic overflow")
            if extreme_progress > 0:
                status, reason = "confirmed", "extreme_progresses_toward_level"
            elif extreme_progress < 0 and close_progress > 0:
                status, reason = "confirmed", "adverse_extreme_but_close_progresses"
            elif extreme_progress < 0:
                status, reason = "not_confirmed", "adverse_extreme_without_close_progress"
            else:
                status, reason = "unknown", "equal_extreme_not_specified"
            pairs.append({
                "bar_indices": [offset, offset + 1],
                "known_index": offset + 1,
                "extreme": extreme,
                "previous_extreme": previous[extreme],
                "current_extreme": current[extreme],
                "previous_close": previous["close"],
                "current_close": current["close"],
                "directional_extreme_progress": extreme_progress,
                "directional_close_progress": close_progress,
                "status": status,
                "reason": reason,
            })
        approach = [sign * (row["close"] - level) <= 0 for row in rows]
        terminal_breakout = (complete and all(approach[:-1]) and not approach[-1]
                             and sign * (rows[-1]['open'] - level) <= 0)
        approach_confirmed = all(approach) or terminal_breakout
        if not complete:
            sequence_status = "unknown"
        elif any(pair["status"] == "not_confirmed" for pair in pairs):
            sequence_status = "not_confirmed"
        elif any(pair["status"] == "unknown" for pair in pairs):
            sequence_status = "unknown"
        else:
            sequence_status = "confirmed"
        if not complete:
            status, reason = "unknown", "insufficient_observation_history"
        elif not approach_confirmed:
            status, reason = "not_confirmed", "closes_not_all_on_approach_side"
        elif sequence_status == "confirmed":
            status, reason = "confirmed", ("author_compression_into_terminal_breakout"
                                            if terminal_breakout else "author_compression_sequence")
        else:
            status, reason = sequence_status, "sequence_" + sequence_status
        sides[side] = {
            "status": status,
            "confirmed": status == "confirmed",
            "supports_direction": status == "confirmed",
            "reason": reason,
            "sequence_status": sequence_status,
            "all_closes_on_approach_side": all(approach),
            "approach_context_confirmed": approach_confirmed,
            "terminal_body_breakout": terminal_breakout,
            "approach_side_by_bar": approach,
            "bar_indices": list(range(start, decision_index + 1)),
            "known_index": decision_index,
            "pairs": pairs,
            "allowed_adverse_extreme_pairs": sum(
                pair["reason"] == "adverse_extreme_but_close_progresses" for pair in pairs
            ),
        }
    return {
        "schema": AUTHOR_COMPRESSION_SCHEMA,
        "decision_index": decision_index,
        "level": level,
        "observation_window": observation_window,
        "observed_bars": len(rows),
        "window_is_universal_minimum": False,
        "decision_convention": "after_caller_confirmed_bar_close",
        "approach_context_convention": "incoming_closes_with_optional_final_body_breakout",
        "sides": sides,
        "caveats": [
            "caller_must_verify_bar_closure_and_prior_level_availability",
            "equal_consecutive_extremes_are_unspecified_and_do_not_confirm",
            "pair_evidence_describes_one_prerequisite_not_multiple_votes",
            "confirmation_does_not_grant_entry_or_choose_direction",
        ],
    }
