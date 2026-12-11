"""Independent native boundary evidence before a disputed later contact.

This restricts a competing boundary's causal use, not level existence. A mirror
alone is still a valid formation. No single strong formative bar is required:
an ordinary departure or an independent ordinary group can qualify the quote.
Existing native thresholds are reused; attribution and selection are disabled.
"""
from copy import deepcopy
from math import isfinite

DAY = 86400000


def qualify_boundary(bars, price, seed_index, kind, params, *, as_of_ms):
    """Rebuild with the exact supplied closed-prefix foreign/manual guards.

    The caller supplies a freshly resolved precontact DiscoveryParams frame.
    This function never removes an exclusion or constructs a PN lineage. Its
    result is a necessary quality precondition in a bounded causal hypothesis,
    not a proof that this boundary owns all subsequent movement.
    """
    from . import level_discovery as d
    from . import level_structure as g
    from .breakout_attribution import closed_guard
    from .level_selection import (interaction_chopping, stopping_contexts, ordinary_departures,
                                  independent_held_limit_basis)
    from .level_evidence_strength import dense_stopping_group, separated_stopping_group

    result = dict(schema='precontact_native_boundary_qualification_v1', qualified=False,
        price=price, origin_index=seed_index, origin_kind=kind, closed_count=len(bars),
        as_of_ms=as_of_ms, evidence=[], attribution_enabled=False,
        selection_evaluated=False, single_strong_origin_required=False,
        native_foreign_guards_retained=True, numerical_parameters_changed=False)
    def refuse(reason):
        return dict(result, reason=reason)
    if (not bars or type(seed_index) is not int or not 0 <= seed_index < len(bars)
            or kind not in ('H', 'L') or type(price) not in (float, int)
            or not isfinite(price) or price <= 0 or type(as_of_ms) is not int
            or any(type(b.open_time) is not int or b.open_time % DAY != 0
                   or b.open_time + DAY > as_of_ms
                   or any(type(v) not in (int, float) or not isfinite(v) or v <= 0
                          for v in (b.open, b.high, b.low, b.close))
                   or not b.low <= min(b.open, b.close) <= max(b.open, b.close) <= b.high
                   for b in bars)
            or any(b.open_time - a.open_time != DAY for a, b in zip(bars, bars[1:]))):
        return refuse('invalid_or_unclosed_boundary_frame')
    if price != getattr(bars[seed_index], 'high' if kind == 'H' else 'low'):
        return refuse('boundary_origin_not_exact_wick')
    if any(g.exact_price(price, excluded) for excluded in params.excluded_level_prices):
        return refuse('explicitly_excluded_boundary_price')
    _, constraints, invalid = closed_guard(params.automatic_origin_events, bars)
    if invalid or not set(map(tuple, params.automatic_origin_exclusions)) <= set(constraints):
        return refuse('invalid_or_orphan_closed_prefix_guard')
    for origin in params.research_PN_lineage_origins:
        index, known = origin.get('index'), origin.get('known_index')
        if (type(index) is not int or type(known) is not int
                or not 0 <= index <= known < len(bars)):
            return refuse('unclosed_retained_PN_foundation')

    atrs = g.atr_series(bars, params.atr_period)
    native = g.level_profile(bars, price, seed_index, kind, d.structure_params(params), atrs)
    events = native['events']
    chop = interaction_chopping(bars, price, events, atrs, params)
    contexts = stopping_contexts(bars, price, events, params, chop['runs'], origin_index=seed_index)
    # No origin-evidence/selector recursion, and no late attribution of the
    # evidence used to establish attribution eligibility itself.
    reactions = ordinary_departures(bars, price, events, params, contexts=contexts,
        attribution=None, role_events=events, subject_origin_index=seed_index)
    forbidden = {(i, e['kind']) for e in events
                 if e.get('entry_context_only') or e.get('role') == 'chop'
                 for i in e.get('indices', [e['index']])}
    ordinary = {(e['index'], e['kind']): e for e in events
                if e.get('confirms_level') is True and e.get('role') in ('touch', 'near_touch')
                and (e['index'], e['kind']) not in forbidden}
    proofs = []
    for episode in reactions:
        best = episode['best']
        index, side, known = best['index'], best['kind'], best.get('known_index')
        physical_end = best.get('reaction_end_index', known)
        event, context = ordinary.get((index, side)), contexts.get((index, side), {})
        if (not event or not context.get('basis')
                or not all(type(v) is int for v in (known, physical_end, event.get('known_index'), context.get('known_index')))
                or not index <= physical_end <= known < len(bars)
                or max(event['known_index'], context['known_index']) > known):
            continue
        proofs.append(dict(kind='native_ordinary_departure', indices=[index], contact_kind=side,
            reaction_end_index=physical_end, known_index=known,
            known_at_ms=bars[known].open_time + DAY, event=deepcopy(event),
            stopping_context=deepcopy(context), native_episode=deepcopy(episode)))
    contacts = list(ordinary.values())
    groups = [('dense_stopping_group', dense_stopping_group(contacts, contexts, price,
                   chop_runs=chop['runs'], bars=bars, events=events)),
              ('separated_stopping_group', separated_stopping_group(contacts, contexts, price,
                   chop_runs=chop['runs'], bars=bars, events=events))]
    for name, group in groups:
        if not group:
            continue
        indices, side, known = group.get('indices'), group.get('kind'), group.get('known_index')
        if (not isinstance(indices, list) or not indices or type(known) is not int
                or not 0 <= known < len(bars) or side not in ('H', 'L')
                or any(type(i) is not int or not 0 <= i <= known for i in indices)):
            continue
        members = [ordinary.get((i, side)) for i in indices]
        if any(e is None or type(e.get('known_index')) is not int or e['known_index'] > known for e in members):
            continue
        # These two producers require independently stopping endpoints. The
        # distinct native held-limit route below only requires its actual pair
        # to be held; its original technical endpoint may have no stop context.
        if any(not contexts.get((i, side), {}).get('basis')
               or type(contexts[i, side].get('known_index')) is not int
               or contexts[i, side]['known_index'] > known for i in indices):
            continue
        proofs.append(dict(kind=name, indices=list(indices), contact_kind=side,
            known_index=known, known_at_ms=bars[known].open_time + DAY,
            group=deepcopy(group), events=deepcopy(members),
            stopping_contexts=[deepcopy(contexts[i, side]) for i in indices],
            technical_origin_is_participant=seed_index in indices))
    held = independent_held_limit_basis(bars, native, contexts, d.structure_params(params), atrs)
    if held:
        indices, known = held.get('indices'), held.get('known_index')
        if (isinstance(indices, list) and indices and type(known) is int
                and 0 <= known < len(bars)
                and all(type(i) is int and 0 <= i <= known for i in indices)):
            for side in ('H', 'L'):
                members = [ordinary.get((i, side)) for i in indices]
                if any(e is None or type(e.get('known_index')) is not int or e['known_index'] > known for e in members):
                    continue
                proofs.append(dict(kind='native_independent_held_limit_basis', indices=list(indices),
                    contact_kind=side, known_index=known, known_at_ms=bars[known].open_time + DAY,
                    native_basis=deepcopy(held), events=deepcopy(members),
                    stopping_contexts=[deepcopy(contexts.get((i, side), {})) for i in indices],
                    technical_origin_is_participant=seed_index in indices,
                    every_member_stopping_basis_required=False))
    proofs.sort(key=lambda proof: (proof['known_index'], proof['kind'], proof['indices']))
    result.update(evidence=proofs, qualified=bool(proofs),
        reason='independent_native_ordinary_evidence' if proofs else 'no_independent_native_ordinary_evidence',
        known_index=proofs[0]['known_index'] if proofs else None,
        known_at_ms=proofs[0]['known_at_ms'] if proofs else None,
        own_origin_stopping_context=deepcopy(contexts.get((seed_index, kind))),
        currently_chopped=native['currently_chopped'],
        native_ordinary_contact_count=len(ordinary),
        native_reaction_count=len(reactions),
        guard_event_count=len(params.automatic_origin_events),
        guard_constraint_count=len(params.automatic_origin_exclusions))
    return result
