"""Independent existing limit foundations at the hard channel-quality gate.

This bounded route uses the already revalidated foreign-limit certificate.
It is not the definition of every limit group, and does not widen discovery.
The original reaction can precede the final confirming touch; usable evidence
waits for all witnesses. Numerical strength and neighbour selection are intact.
"""
from .level_structure import exact_price

DAY = 86_400_000


def limit_group_reinforcement(bars, profile, details):
    proof = profile.get('independent_limit_foundation')
    audit = profile.get('independent_limit_clock_audit', {})
    evidence = details.get('origin_evidence', {})
    group = evidence.get('separated_stopping_group')
    valid = lambda i: type(i) is int and 0 <= i < len(bars)
    if (not proof or not audit.get('permitted') or not group
            or details.get('independent_limit_foundation') != proof
            or details.get('independent_limit_clock_audit') != audit
            or proof.get('schema') != 'independent_own_limit_foreign_chop_scope_v1'
            or proof.get('scope') != 'exact_own_limit_consumer_only_after_all_witnesses'
            or not exact_price(proof.get('price', -1), profile.get('price', -2))
            or not group.get('independent_stopping_contexts_verified')):
        return None
    first, ready, kind = proof.get('index'), proof.get('known_index'), proof.get('kind')
    indices = group.get('indices', [])
    if (not valid(first) or not valid(ready) or not first < ready
            or profile.get('bsu_index') != first or profile.get('kind') != kind
            or kind not in ('H', 'L') or group.get('kind') != kind
            or not valid(group.get('known_index'))
            or proof.get('known_at_ms') != bars[ready].open_time + DAY
            or audit.get('proof_known_index') != ready
            or not {first, ready}.issubset(indices)
            or not {first, ready}.issubset(audit.get('indices', []))):
        return None
    forbidden = {(j, e['kind']) for e in profile.get('events', [])
                 if e.get('entry_context_only') or e.get('role') == 'chop'
                 for j in e.get('indices', [e['index']])}
    contacts = {(e['index'], e['kind']): e for e in profile.get('events', [])
                if e.get('confirms_level') and not e.get('entry_context_only')
                and e.get('role') in ('touch', 'near_touch')}
    contexts = {(c['index'], c['kind']): c for c in details.get('stopping_contacts', [])}
    clocks = [ready, group['known_index']]
    for index in indices:
        event, context = contacts.get((index, kind)), contexts.get((index, kind), {})
        if (not valid(index) or (index, kind) in forbidden or event is None
                or not valid(event.get('known_index')) or event['known_index'] < index
                or not valid(context.get('known_index')) or context['known_index'] < event['known_index']
                or context.get('basis') not in ('rejection_tail', 'incoming_stop', 'clean_hold')
                or context.get('formation_chop') or context.get('continuation_context')):
            return None
        if index in (first, ready):
            marker = event.get('independent_limit_reaction_clock', {})
            if (marker.get('schema') != 'independent_limit_reaction_availability_v1'
                    or not marker.get('current_owner_and_own_role_verified')
                    or marker.get('origin_index') != first or marker.get('kind') != kind
                    or marker.get('proof_known_index') != ready
                    or marker.get('proof_known_at_ms') != proof['known_at_ms']
                    or not exact_price(marker.get('profile_price', -1), profile['price'])):
                return None
        clocks.extend((event['known_index'], context['known_index']))
    witnesses = []
    for episode in details.get('reaction_episodes', []):
        reaction = episode.get('best', {})
        index, known = reaction.get('index'), reaction.get('known_index')
        end = reaction.get('reaction_end_index', known)
        if (index not in indices or reaction.get('kind') != kind
                or not valid(known) or not valid(end) or not index <= end <= known
                or episode.get('end_index') != end
                or known < max(clocks)
                or reaction.get('distance_atr', 0) <= 0 or reaction.get('quality', 0) <= 0):
            continue
        witnesses.append(dict(
            schema='verified_limit_group_reinforced_by_ordinary_reaction_v1',
            price=profile['price'], kind=kind, group_indices=list(indices),
            formation_known_index=ready, reaction_index=index,
            reaction_end_index=end, reaction_known_index=known,
            known_index=max(*clocks, known), known_at_ms=bars[max(*clocks, known)].open_time+DAY,
            independent_ordinary_reaction=reaction,
            all_current_owners_and_own_roles_verified=True,
            historical_trading_availability_claimed=False,
            channel_penalty_preserved=True, neighbour_selection_preserved=True,
            numeric_strength_bonus=0, scope='hard_channel_interior_rejection_only',
            bounded_existing_limit_route=True))
    return min(witnesses, key=lambda w: (w['known_index'], w['reaction_index'])) if witnesses else None
