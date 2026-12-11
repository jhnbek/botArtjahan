"""Research working admission: mirror geometry alone is not own strength.

This does not remove geometric candidates, invalidate mirror confirmations or
define a new body/ATR threshold. Existing independent roles and held groups
remain valid. Separated contacts need not hold one side continuously. A later
ordinary reaction on the opposite side can reinforce an independently observed
own stopping contact. This is mirror evidence, not a newly invented limit type.
It is evaluated after the native own-role classification.
"""
from math import isclose


def reinforced_own_mirror(evidence, contexts, events, episodes, closed_count):
    """Bounded salience witness using existing native contact/reaction rules.

    A geometric mirror alone is insufficient. Its exact origin must already be
    an ordinary stopping contact, and a later opposite-side contact must have
    its own ordinary reaction. Own LP/chop and continuation are never witnesses.
    No score, BSU, contact tolerance or historical availability is reassigned.
    """
    mirror=evidence.get('own_mirror_witness') or {}
    origin,kind=mirror.get('origin_index'),mirror.get('origin_kind')
    price,mirror_known=mirror.get('price'),mirror.get('known_index')
    ready=lambda i: type(i) is int and 0<=i<closed_count
    if (not evidence.get('own_mirror_research_route')
            or not mirror.get('origin_is_participant') or not mirror.get('fresh_prefix_validated')
            or not ready(origin) or not ready(mirror_known) or mirror_known<origin
            or kind not in ('H','L') or not isinstance(price,(int,float))):
        return None
    forbidden={i for e in events if e.get('entry_context_only') or e.get('role') in
               ('chop','false_breakout','false_breakout_two_bar')
               for i in e.get('indices',[e['index']])}
    ordinary={(e['index'],e['kind']):e for e in events
              if e.get('confirms_level') and not e.get('entry_context_only')
              and e.get('role') in ('touch','near_touch') and ready(e.get('index'))
              and ready(e.get('known_index')) and e['index']<=e['known_index']
              and e['index'] not in forbidden}
    def context_ready(index,side):
        event=ordinary.get((index,side));context=contexts.get((index,side),{})
        if (event is None or context.get('basis') not in ('rejection_tail','incoming_stop','clean_hold')
                or context.get('formation_chop') or context.get('continuation_context')
                or not ready(context.get('known_index')) or context['known_index']<index):
            return None
        return max(event['known_index'],context['known_index'])
    own_ready=context_ready(origin,kind)
    if own_ready is None or not isclose(ordinary[origin,kind].get('price',float('nan')),
                                       price,rel_tol=1e-12,abs_tol=1e-9):
        return None
    # The previously checked mirror participants must still be ordinary under
    # the current ledger. Later known contradictory roles cannot be ignored.
    for contact in mirror.get('contacts',[]):
        key=contact.get('index'),contact.get('kind')
        if key not in ordinary or ordinary[key]['known_index']>mirror_known:
            return None
    if (len(mirror.get('contacts',[]))<2 or
            {c.get('kind') for c in mirror['contacts']}!={'H','L'}):
        return None
    witnesses=[]
    opposite='H' if kind=='L' else 'L'
    for episode in episodes:
        reaction=episode.get('best',{});index=reaction.get('index');known=reaction.get('known_index')
        if (not ready(index) or index<=origin or reaction.get('kind')!=opposite
                or not ready(known) or known<index or known<mirror_known):
            continue
        contact_ready=context_ready(index,opposite)
        if contact_ready is None or known<contact_ready:
            continue
        available=max(own_ready,mirror_known,known)
        witnesses.append(dict(schema='ordinary_own_stop_reinforced_by_later_mirror_v1',
            origin_index=origin,origin_kind=kind,price=price,origin_known_index=own_ready,
            mirror_indices=mirror['indices'],mirror_known_index=mirror_known,
            confirmation_index=index,confirmation_kind=opposite,reaction_known_index=known,
            known_index=available,ordinary_reaction=reaction,
            scope='working_salience_only_after_joint_known_time',
            continuous_same_side_holding_required=False,distributed_limit_type_claimed=False,
            original_BSU_or_score_changed=False,new_numeric_threshold=False,
            engineering_conjunction=True))
    return min(witnesses,key=lambda w:(w['known_index'],w['confirmation_index'])) if witnesses else None


def review_origin_salience(evidence, confirmed_inflection, held_limit,
                           contexts, events, closed_count, *, mirror_salience=None,
                           profile=None):
    if (not evidence.get('own_mirror_research_route')
        or evidence.get('original_foundation_valid')
        or evidence.get('confirmed_PN_research_route')
        or confirmed_inflection):return None
    if mirror_salience and type(mirror_salience.get('known_index')) is int and 0<=mirror_salience['known_index']<closed_count:
        return None
    from .held_salience_clock import latest_closed_own_chop, held_proof_is_current
    mirror = evidence.get('own_mirror_witness') or {}
    barrier = latest_closed_own_chop(profile, events, closed_count,
                                   expected_price=mirror.get('price'))
    stale_held_exemptions = []
    if held_limit and type(held_limit.get('known_index')) is int and held_limit['known_index']<closed_count:
        if held_proof_is_current(held_limit.get('indices'), held_limit['known_index'], barrier, closed_count):
            return None
        stale_held_exemptions.append(dict(source='independent_held_limit_basis',
            indices=held_limit.get('indices'), known_index=held_limit['known_index']))
    ordinary={(e['index'],e['kind']):e for e in events
              if e.get('confirms_level') and not e.get('entry_context_only')
              and type(e.get('known_index')) is int and e['known_index']<closed_count}
    for (index,kind),context in contexts.items():
        if context.get('basis')!='clean_hold' or (index,kind) not in ordinary:continue
        known=context.get('known_index');indices=context.get('hold_indices',[])
        if (type(known) is int and 0<=known<closed_count and len(set(indices))>=2
            and all(type(i) is int and 0<=i<=known and (i,kind) in ordinary
                    and ordinary[i,kind]['known_index']<=known for i in indices)):
            if held_proof_is_current(indices, known, barrier, closed_count):
                return None
            stale_held_exemptions.append(dict(source='ordinary_clean_hold_context',
                index=index, kind=kind, indices=indices, known_index=known))
    if stale_held_exemptions:
        proof_clocks = [barrier['known_index']] + [p['known_index'] for p in stale_held_exemptions]
        if type(mirror.get('known_index')) is int:
            proof_clocks.append(mirror['known_index'])
        return dict(reason='historical_held_exemption_precedes_own_chop',
            scope='working_salience_only_fragile_own_mirror_route',
            own_chop_barrier=barrier, stale_held_exemptions=stale_held_exemptions,
            known_index=max(proof_clocks), evaluated_at_index=closed_count-1,
            no_age_based_recovery=True,
            fresh_independent_held_support_can_reopen=True,
            historical_reaction_and_foundation_preserved=True,
            continuous_same_side_holding_required=False,
            scores_events_and_ATR_unchanged=True, new_numeric_threshold=False,
            engineering_conjunction=True)
    return dict(reason='mirror_alignment_without_salient_own_foundation',
        scope='working_admission_only',geometric_mirror_preserved=True,
        existing_own_roles_evaluated_before_guard=True,
        independently_held_groups_checked=True,new_body_or_ATR_threshold=False,
        numeric_prices_or_dates_used=False,engineering_hypothesis=True)
