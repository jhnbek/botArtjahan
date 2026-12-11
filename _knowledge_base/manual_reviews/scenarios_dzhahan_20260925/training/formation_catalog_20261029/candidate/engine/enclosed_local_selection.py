"""Bounded current-set hypothesis for a local boundary inside a PN transition.

This is not a channel detector or a universal rank of PN over limit/mirror.
Historical existence, ordinary contacts and scores remain intact. Both outside
boundaries need their own proof; numerical proximity alone is not used here.
"""
from math import isclose


def _known(value, count):
    return type(value) is int and 0 <= value < count


def _same(a, b):
    return (type(a) in (int, float) and type(b) in (int, float)
            and isclose(a, b, rel_tol=1e-12, abs_tol=1e-9))


def _native(event, count):
    return (not event.get('context_source')
            and not event.get('entry_context_only')
            and _known(event.get('index'), count)
            and _known(event.get('known_index'), count)
            and event['known_index'] >= event['index'])


def _ordinary(event, count):
    return (_native(event, count) and event.get('confirms_level') is True
            and event.get('role') in ('touch', 'near_touch'))


def _strong_origin_clock(level, record, count):
    evidence = record.get('origin_evidence', {})
    if not evidence.get('valid'):
        return None
    clocks = []
    if record.get('confirmed_inflection'):
        proof = level.inflection_check or {}
        known = proof.get('confirmation_index')
        if proof.get('status') == 'confirmed' and _known(known, count):
            clocks.append(known)
    if evidence.get('confirmed_PN_research_route'):
        known = evidence.get('PN_route_known_index')
        if _known(known, count):
            clocks.append(known)
    return min(clocks) if clocks else None


def enclosed_local_relation(bars, child, lower, upper, records):
    """Return a reviewable relation, or None; all indices share the input frame.

The result is available only at the current closed cutoff. Its geometric
knowledge time is not an earlier selector verdict. A later independently
credited departure outside the parent's own chop invalidates this relation.
"""
    count = len(bars)
    if not count or not lower.price < child.price < upper.price:
        return None
    group = (child, lower, upper)
    if any(v.price not in records or records[v.price].get('decision') != 'kept'
           or not _known(v.bsu_index, count) for v in group):
        return None
    c = records[child.price]
    cp = child.structure or {}
    ce = c.get('origin_evidence', {})
    if (c.get('confirmed_inflection') or child.higher_timeframe_confirmed
            or ce.get('confirmed_PN_research_route')
            or cp.get('independent_mirror_formation')
            or cp.get('independent_limit_foundation') or cp.get('channels')
            or cp.get('reinforced_round_origin')
            or not ce.get('valid') or not c.get('reaction_episodes')):
        return None
    kind = cp.get('kind')
    if kind == 'L':
        parent, other, direction, parent_kind = upper, lower, 1, 'H'
    elif kind == 'H':
        parent, other, direction, parent_kind = lower, upper, -1, 'L'
    else:
        return None
    pp, op = parent.structure or {}, other.structure or {}
    pr, other_record = records[parent.price], records[other.price]
    pe = pr.get('origin_evidence', {})
    parent_known = pe.get('PN_route_known_index')
    if (pp.get('kind') != parent_kind or op.get('kind') != parent_kind
            or not other.bsu_index < parent.bsu_index < child.bsu_index
            or not pe.get('valid') or not pe.get('confirmed_PN_research_route')
            or not _known(parent_known, count) or parent_known < parent.bsu_index):
        return None
    other_known = _strong_origin_clock(other, other_record, count)
    if other_known is None or not other.bsu_index <= other_known < parent.bsu_index:
        return None
    pn = bars[parent.bsu_index]
    if (direction * (pn.open - other.price) >= 0
            or direction * (pn.close - other.price) <= 0
            or not _same(pn.high if direction > 0 else pn.low, parent.price)):
        return None
    prior = [e for e in op.get('events', []) if _ordinary(e, count)
             and e['index'] == parent.bsu_index - 1 and e['kind'] == parent_kind
             and e['known_index'] < parent.bsu_index]
    opposite = [e for e in op.get('events', []) if _ordinary(e, count)
                and e['index'] > child.bsu_index and e['kind'] == kind]
    if not prior or not opposite:
        return None
    own_chop = [e for e in pp.get('events', []) if _native(e, count)
                and e.get('role') == 'chop' and not e.get('confirms_level')]
    exact_origin = [e for e in own_chop if e['index'] == child.bsu_index
                    and e.get('kind') == kind and _same(e.get('price'), child.price)]
    if not exact_origin:
        return None
    # Membership is physical and known, never borrowed from a foreign event.
    chop_by_index = {}
    for e in own_chop:
        for index in e.get('indices', [e['index']]):
            if _known(index, count) and index <= e['known_index']:
                chop_by_index.setdefault(index, []).append(e)
    spans = []
    for episode in c['reaction_episodes']:
        start, end = episode.get('index'), episode.get('end_index')
        known = episode.get('best', {}).get('known_index')
        if (not _known(start, count) or not _known(end, count)
                or not _known(known, count) or not child.bsu_index <= start <= end <= known):
            return None
        members = list(range(start, end + 1))
        if any(i not in chop_by_index for i in members):
            return None
        # Each native own-chop member must physically straddle the parent line.
        if any(not bars[i].low <= parent.price <= bars[i].high for i in members):
            return None
        spans.append(dict(indices=members, reaction_known_index=known,
            parent_chop_known_index=max(min(e['known_index'] for e in chop_by_index[i])
                                        for i in members)))
    # Late held contacts remain real. A later support outside this enclosure
    # is not described by this bounded local-interior hypothesis.
    support = c.get('independent_held_limit_basis')
    support_indices = support.get('indices', []) if support else []
    if not support or not _known(support.get('known_index'), count) or not support_indices:
        return None
    for i in support_indices:
        if not _known(i, count) or i > support['known_index']:
            return None
        if i > max(s['indices'][-1] for s in spans):
            if not lower.price < bars[i].low <= bars[i].high < upper.price:
                return None
    prior_event = min(prior, key=lambda e: e['known_index'])
    mirror_event = min(opposite, key=lambda e: e['known_index'])
    geometric_known = max(parent_known, other_known, prior_event['known_index'],
        mirror_event['known_index'], support['known_index'],
        *(s['reaction_known_index'] for s in spans),
        *(s['parent_chop_known_index'] for s in spans),
        *(e['known_index'] for e in exact_origin))
    return dict(
        rule='local_held_boundary_inside_confirmed_PN_transition',
        scope='bounded_current_working_subset_engineering_hypothesis',
        lower_price=lower.price, upper_price=upper.price,
        parent_price=parent.price, parent_bsu_index=parent.bsu_index,
        parent_PN_known_index=parent_known, child_bsu_index=child.bsu_index,
        other_boundary_price=other.price, other_boundary_bsu_index=other.bsu_index,
        other_boundary_known_index=other_known,
        prior_ordinary_contact=dict(index=prior_event['index'], kind=prior_event['kind'],
            price=prior_event.get('price'), known_index=prior_event['known_index']),
        transition=dict(index=parent.bsu_index, direction='long' if direction > 0 else 'short',
            open=pn.open, close=pn.close, crossed_price=other.price),
        opposite_ordinary_confirmation=dict(index=mirror_event['index'], kind=mirror_event['kind'],
            price=mirror_event.get('price'), known_index=mirror_event['known_index']),
        child_origin_parent_chop=[dict(index=e['index'], kind=e['kind'], price=e['price'],
            known_index=e['known_index']) for e in exact_origin],
        contained_reaction_spans=spans, held_support_indices=list(support_indices),
        held_support_known_index=support['known_index'], geometry_known_index=geometric_known,
        known_index=count-1, ordinary_foundation_and_scores_preserved=True,
        old_channel_relabelled=False, historical_reaction_reassigned=False,
        historical_selection_at_geometry_time_claimed=False, new_numeric_threshold=False,
        future_independent_departure_reopens_review=True)


def prune_enclosed_local_levels(bars, selected, records):
    """Monotone subset of the current set, with no fallback or deletion cascade."""
    ordered = sorted(selected, key=lambda v: v.price)
    refusals = {}
    for index in range(1, len(ordered)-1):
        child = ordered[index]
        relation = enclosed_local_relation(bars, child, ordered[index-1], ordered[index+1], records)
        if relation is not None:
            refusals[child.price] = relation
    # Both outside witnesses have protected independent main foundations.
    assert all(r['lower_price'] not in refusals and r['upper_price'] not in refusals
               for r in refusals.values())
    for price, relation in refusals.items():
        records[price].update(decision='rejected',
            reasons=[*records[price]['reasons'], 'local_held_boundary_inside_confirmed_PN_transition'],
            enclosed_local_relation=relation)
    return [v for v in selected if v.price not in refusals]
