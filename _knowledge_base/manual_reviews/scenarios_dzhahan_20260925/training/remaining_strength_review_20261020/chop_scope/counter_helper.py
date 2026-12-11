"""Diagnostic support for existing same-quote chop roles; no new detector.

Callers supply closed chronological bars and a native event ledger. This
returns evidence only, never changes events, stopping contexts or scores.
"""
from math import isclose
from chop_context import spans_level, qualifying_two_bar_return


def value(bar, key):
    return bar[key] if isinstance(bar, dict) else getattr(bar, key)


def own_quote(event, price):
    for key in ("origin_price", "protected_origin_price"):
        foreign = event.get(key)
        if foreign is not None and (not isinstance(foreign, (int, float))
                or not isclose(foreign, price, rel_tol=1e-12, abs_tol=1e-12)):
            return False
    return True


def canonical_chop_support(bars, price, events, *, start_index=0, as_of_index=None):
    """Return canonical adjacent supports, separate LP2 refusals and unique bars.

    Native chop events normally store their own single endpoint. The preceding
    crossing is recoverable for an event known on its own close; a first repeated
    wick event known on the next close uses that next bar instead. Every inferred
    support is verified by the existing author crossing helper. Unsupported
    records are refused, not guessed.
    """
    end = len(bars)-1 if as_of_index is None else as_of_index
    if type(start_index) is not int or type(end) is not int or not 0 <= start_index <= end < len(bars):
        raise ValueError("closed source bounds required")
    own_lp2 = {}
    for event in events:
        indices, first = event.get("indices"), event.get("index")
        known, kind = event.get("known_index"), event.get("kind")
        if (event.get("role") != "false_breakout_two_bar" or not own_quote(event, price)
                or kind not in ("H", "L") or type(first) is not int
                or type(known) is not int or indices != [first, first+1]
                or known != first+1 or first < start_index or known > end
                or first <= 0):
            continue
        if qualifying_two_bar_return(bars, first, price, kind=="H", end=known+1):
            own_lp2[tuple(indices)] = dict(indices=indices[:], kind=kind, known_index=known,
                prebar_index=first-1, source_event_index=first)
    accepted, refused = [], []
    for number, event in enumerate(events):
        if event.get("role") != "chop":
            continue
        index, known, kind = event.get("index"), event.get("known_index"), event.get("kind")
        context = dict(source_event_ordinal=number, index=index, known_index=known, kind=kind)
        reason = None
        pair = None
        if not own_quote(event, price):
            reason = "foreign_parent_role_not_same_quote"
        elif (type(index) is not int or type(known) is not int or kind not in ("H","L")
                or event.get("indices") != [index] or event.get("entry_context_only") is True):
            reason = "unsupported_event_shape"
        elif index < start_index or known > end or known < index or index > end:
            reason = "outside_closed_scope"
        elif event.get("price") != value(bars[index], "high" if kind=="H" else "low"):
            reason = "source_endpoint_OHLC_mismatch"
        elif known == index:
            pair = [index-1,index]
        elif known == index+1:
            pair = [index,index+1]
        else:
            reason = "unsupported_geometry_clock"
        if pair is not None:
            if pair[0] < start_index or pair[-1] > end:
                reason = "support_outside_source_scope"
            elif not all(spans_level(bars[i],price) for i in pair):
                reason = "adjacent_author_crossing_not_proven"
            elif tuple(pair) in own_lp2:
                reason = "same_pair_is_causal_own_LP2"
                context["LP2_proof"] = own_lp2[tuple(pair)]
        if reason:
            refused.append(dict(**context, indices=pair, reason=reason))
        else:
            accepted.append(dict(**context, indices=pair,
                support_known_index=known, event_role_unchanged=True))
    # Preserve every source record but deduplicate the physical pairs and bars.
    pairs = {}
    for support in accepted:
        key = tuple(support["indices"])
        item = pairs.setdefault(key, dict(indices=list(key), known_index=support["support_known_index"],
                                         source_event_ordinals=[]))
        item["known_index"] = min(item["known_index"],support["support_known_index"])
        item["source_event_ordinals"].append(support["source_event_ordinal"])
    ordered = sorted(pairs.values(), key=lambda r:r["indices"])
    runs = []
    for pair in ordered:
        if runs and pair["indices"][0] <= runs[-1]["indices"][-1]:
            runs[-1]["indices"] = sorted(set(runs[-1]["indices"]+pair["indices"]))
            runs[-1]["known_index"] = max(runs[-1]["known_index"],pair["known_index"])
            runs[-1]["pair_proofs"].append(pair)
        else:
            runs.append(dict(indices=pair["indices"][:],known_index=pair["known_index"],
                             pair_proofs=[pair]))
    first_known = {}
    for pair in ordered:
        for index in pair["indices"]:
            first_known[index] = min(first_known.get(index,end+1),pair["known_index"])
    return dict(
        start_index=start_index, as_of_index=end,
        crossing_indices=sorted(first_known), crossing_count=len(first_known),
        first_chop_support_known_by_bar=[dict(index=i,known_index=first_known[i])
                                         for i in sorted(first_known)],
        pair_proofs=ordered, runs=runs, accepted_event_support=accepted,
        refused_event_support=refused, own_LP2_pairs=list(own_lp2.values()),
        strength_fraction_computed=False, stopping_runs_replaced=False,
        raw_roles_modified=False, current_quote_conditioned=True,
        historical_candidate_availability_claimed=False)
