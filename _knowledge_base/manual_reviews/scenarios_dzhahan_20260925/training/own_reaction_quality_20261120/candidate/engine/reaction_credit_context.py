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


def continuation_cross_index(bars, index, kind, price):
    """Find a closed earlier body-cross joined by continuing closes and wicks.

    No fixed lookback, ATR or price threshold. This is an engineering subset of
    continuation, not a definition of accumulation or a level existence veto.
    """
    if kind not in ("H", "L") or type(index) is not int or not 1 < index < len(bars):
        return None
    sign = 1 if kind == "L" else -1
    wick = "low" if kind == "L" else "high"
    current = bars[index]
    if (sign * (_field(current, "open") - price) < 0
            or sign * (_field(current, "close") - _field(current, "open")) <= 0):
        return None
    for j in range(index-1, -1, -1):
        before, after = bars[j], bars[j+1]
        if (sign * (_field(after, "close") - _field(before, "close")) <= 0
                or sign * (_field(after, wick) - _field(before, wick)) <= 0
                or sign * (_field(after, "open") - price) < 0
                or sign * (_field(before, "close") - price) <= 0):
            return None
        if sign * (_field(before, "open") - price) < 0:
            return j
    return None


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
        old_body_cross = body_cross_continuation(bars, index, kind, price)
        cross_index = index-1 if old_body_cross else continuation_cross_index(bars, index, kind, price)
        if cross_index is None:
            continue
        ordinary = [e for e in events if e.get("index") == index and e.get("kind") == kind
                    and e.get("confirms_level") is True and not e.get("entry_context_only")
                    and type(e.get("known_index")) is int and e["known_index"] <= index]
        own_entry, unresolved = [], []
        for event in events:
            if (not event.get("entry_context_only")
                    or event.get("role") not in ("false_breakout", "false_breakout_two_bar")
                    or not set(range(cross_index, index)).intersection(event.get("indices", [event.get("index")]))):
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
                "reason": ("ordinary_body_breakout_then_continuation" if old_body_cross
                           else "earlier_body_cross_then_continuing_closes_and_wicks"),
                "prior_index": index - 1,
                **({"cross_index": cross_index} if not old_body_cross else {}),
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
            observation_known_index=index, cross_index=cross_index, changed=changed, refusals=refusals,
            causal_prior_own_entry_events=own_entry,
            unresolved_prior_own_entry_events=unresolved,
            hypothesis_not_author_numeric_rule=True,
            raw_contact_or_foundation_modified=False,
            score_or_selection_recomputed=False))
    return result, diagnostics


def excluded_reaction_credit(bars, price, event, events, context):
    if (not event.get('confirms_level') or not context
            or context.get('basis')!='rejection_tail'):
        return None
    key=(event['index'], event['kind'])
    reviewed, diagnostics=separate_continuation_tail_contexts(bars,price,events,{key:context})
    observation=reviewed[key].get('continuation_context',{})
    if (reviewed[key].get('basis') is not None
            or observation.get('reason')!='earlier_body_cross_then_continuing_closes_and_wicks'):
        return None
    return dict(index=event['index'],kind=event['kind'],known_index=event['index'],
        cross_index=observation['cross_index'],
        reason='continuation_displacement_not_independent_rejection_credit',
        ordinary_contact_and_stopping_context_unchanged=True,
        independent_origin_and_group_require_separate_proof=True,
        engineering_subset_not_universal_accumulation_detector=True)
