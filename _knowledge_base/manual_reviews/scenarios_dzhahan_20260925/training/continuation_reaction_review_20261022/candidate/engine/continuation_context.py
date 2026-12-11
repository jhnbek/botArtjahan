"""Isolated hypothesis: distinguish an unproven rejection tail from continuation.

No prices, dates, author labels, PN/ATR thresholds or foreign-role masks.
This changes a copied working context only. It does not alter the ordinary
contact, its historical foundation, entry roles or the candidate itself.
Downstream episodes/evidence/selection must be recalculated and reviewed.
"""
from copy import deepcopy
from math import isclose, isfinite


def _field(bar, name):
    return bar[name] if isinstance(bar, dict) else getattr(bar, name)


def body_cross_continuation(bars, index, kind, price):
    """Symmetric descriptive geometry, without claiming it proves weakness."""
    if kind not in ("H", "L") or type(index) is not int or not 0 < index < len(bars):
        return False
    direction = 1 if kind == "L" else -1
    previous, current = bars[index - 1], bars[index]
    return (
        direction * (_field(previous, "open") - price) < 0
        and direction * (_field(previous, "close") - price) > 0
        and direction * (_field(current, "open") - price) >= 0
        and direction * (_field(current, "close") - _field(current, "open")) > 0
    )


def prior_wick_continuation(bars, index, kind, price):
    """Previous wick crossed, bodies already returned, close/extreme continue.

    Uses the existing author piercing boundary. No new ATR/lookback limit.
    It observes continuation only; existing own LP and clean-hold guards apply.
    """
    if kind not in ("H", "L") or type(index) is not int or not 0 < index < len(bars):
        return False
    from ..author_scale import piercing
    direction = 1 if kind == "L" else -1
    previous, current = bars[index-1], bars[index]
    wick = "low" if kind == "L" else "high"
    return (
        piercing(price, _field(previous, wick), "short" if kind == "L" else "long")
        and direction * (_field(previous, "open") - price) >= 0
        and direction * (_field(previous, "close") - price) > 0
        and direction * (_field(current, "open") - price) >= 0
        and direction * (_field(current, "close") - _field(current, "open")) > 0
        and direction * (_field(current, "close") - _field(previous, "close")) > 0
        and direction * (_field(current, wick) - _field(previous, wick)) > 0
    )


def separate_continuation_tail_contexts(bars, price, events, contexts):
    """Return (copied_contexts, diagnostics); never mutate caller evidence.

    Only rejection_tail can be removed. Incoming_stop, clean_hold and the other
    independently assigned context types are untouched. A prior bar belonging
    to a causal own-line entry pattern is a return/retest control, not evidence
    of an ordinary directional breakout. Foreign patterns are not own patterns.
    """
    if not isinstance(price, (float, int)) or not isfinite(price) or price <= 0:
        raise ValueError("positive finite level quote required")
    result = deepcopy(contexts)
    diagnostics = []
    for (index, kind), context in contexts.items():
        if context.get("basis") != "rejection_tail":
            continue
        body_cross = body_cross_continuation(bars, index, kind, price)
        wick_continuation = prior_wick_continuation(bars, index, kind, price)
        if not (body_cross or wick_continuation):
            continue
        ordinary = [e for e in events if e.get("index") == index and e.get("kind") == kind
                    and e.get("confirms_level") is True and not e.get("entry_context_only")
                    and type(e.get("known_index")) is int and e["known_index"] <= index]
        own_entry, unresolved = [], []
        for event in events:
            if (not event.get("entry_context_only")
                    or event.get("role") not in ("false_breakout", "false_breakout_two_bar")
                    or index - 1 not in event.get("indices", [event.get("index")])):
                continue
            foreign_price = event.get("origin_price", event.get("protected_origin_price"))
            if foreign_price is not None and (
                    not isinstance(foreign_price, (int, float))
                    or not isclose(foreign_price, price, rel_tol=1e-12, abs_tol=1e-12)):
                continue
            known = event.get("known_index")
            if type(known) is not int:
                unresolved.append(deepcopy(event))
            elif known <= index:
                own_entry.append(deepcopy(event))
        refusals = []
        if not ordinary:
            refusals.append("ordinary_contact_not_known_at_this_close")
        if type(context.get("known_index")) is not int or context["known_index"] > index:
            refusals.append("working_context_not_known_at_this_close")
        if own_entry:
            refusals.append("prior_bar_has_causal_own_entry_context")
        if unresolved:
            refusals.append("unresolved_prior_own_entry_clock")
        changed = not refusals
        if changed:
            result[index, kind]["basis"] = None
            result[index, kind]["continuation_context"] = {
                "reason": ("ordinary_body_breakout_then_continuation" if body_cross
                           else "prior_wick_cross_then_continuation"),
                "prior_index": index - 1,
                "known_index": index,
                "removed_basis": "rejection_tail",
            }
        diagnostics.append(dict(
            contact_index=index, kind=kind, prior_index=index - 1,
            original_basis="rejection_tail", resulting_basis=result[index, kind]["basis"],
            previous_open=_field(bars[index - 1], "open"),
            previous_close=_field(bars[index - 1], "close"),
            current_open=_field(bars[index], "open"),
            current_close=_field(bars[index], "close"),
            observation_known_index=index, changed=changed, refusals=refusals,
            causal_prior_own_entry_events=own_entry,
            unresolved_prior_own_entry_events=unresolved,
            hypothesis_not_author_numeric_rule=True,
            raw_contact_or_foundation_modified=False,
            score_or_selection_recomputed=False))
    return result, diagnostics
