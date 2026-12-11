"""A separate stop-quality view for the existing relational channel policy.

This does not delete confirmations, deny a level foundation, or change own
comparison. An incoming-stop shortcut is not proof of a fresh independent
stop when the previous traded wick already passed this same line.
"""
from copy import deepcopy


def channel_stop_quality(bars, level, profile, details, params, *, attribution=None):
    from .level_selection import previous_wick_passed_level, ordinary_departures
    from .level_evidence_strength import origin_evidence
    from .reaction_minimum_clock import reaction_minimum
    contexts={(c['index'],c['kind']):dict(c) for c in details['stopping_contacts']}
    excluded=[]
    for (index,kind), context in contexts.items():
        if (context.get('basis')=='incoming_stop'
                and previous_wick_passed_level(bars,index,level.price,kind)):
            excluded.append(dict(index=index,kind=kind,prior_index=index-1,
                prior_wick=bars[index-1].high if kind=='H' else bars[index-1].low,
                known_index=max(index,context['known_index']),
                reason='incoming_stop_not_independent_of_previous_traded_extreme'))
    original_score=details['native_admission_strength_score']
    # Native admission score can include later own-role bonuses. The existing
    # channel comparison deliberately uses the earlier ordinary score.
    original_score=details.get('ordinary_strength_before_current_leg',
        details.get('ordinary_strength_before_channel_role',original_score))
    if not excluded:
        return dict(reaction_episodes=details['reaction_episodes'],native_admission_score=original_score,
                    excluded_stop_contacts=[],filtered_origin_evidence=details['origin_evidence'],
                    stopping_contacts=details['stopping_contacts'])
    excluded_keys={(x['index'],x['kind']) for x in excluded}
    revised_contexts=deepcopy(contexts)
    for key in excluded_keys:revised_contexts[key]['basis']=None
    minimum,minimum_evidence=reaction_minimum(bars,profile,params)
    # Re-run the existing consumer so an overlapping episode can use another
    # genuine witness. Reuse the same closed attribution proofs and thresholds.
    episodes=ordinary_departures(bars,level.price,profile['events'],params,minimum,
        contexts=revised_contexts,attribution=attribution,minimum_evidence=minimum_evidence,
        subject_origin_index=level.bsu_index,subject_origin_kind=profile['kind'])
    evidence=origin_evidence(bars,level,profile,revised_contexts,episodes,params,
        details['interaction_chopping']['runs'],attribution=attribution)
    old=details['origin_evidence']
    oldq=sorted((e['best']['quality'] for e in details['reaction_episodes']),reverse=True)
    newq=sorted((e['best']['quality'] for e in episodes),reverse=True)
    delta=(sum(oldq[:2])-sum(newq[:2])
           +0.4*(min(len(details['reaction_episodes']),4)-min(len(episodes),4))
           +old['strength_bonus']-evidence['strength_bonus'])
    # The structural source proof is retained. Recomputed own-origin reaction
    # above is not used for admission and never supplies positive extra credit.
    adjusted=max(0.,original_score-max(0.,delta))
    return dict(schema='relational_channel_standalone_stop_quality_v1',
        reaction_episodes=episodes,native_admission_score=adjusted,
        original_native_admission_score=original_score,excluded_stop_contacts=excluded,
        filtered_origin_evidence=evidence,
        stopping_contacts=[{**c,'index':i,'kind':k} for (i,k),c in sorted(revised_contexts.items())],
        removed_channel_comparison_score=max(0.,delta),
        refusal_known_index=max(x['known_index'] for x in excluded),
        evaluation_known_index=len(bars)-1, earliest_historical_policy_availability_claimed=False,
        scope='existing_channel_weakness_policy_only',
        physical_reactions_preserved=True,own_strength_unchanged=True,
        ordinary_contacts_preserved=True,native_origin_admission_unchanged=True,
        hypothetical_quality_rule_not_author_numeric_threshold=True)


def channel_review_details(details, view):
    """A consumer view; no mutation of native physical evidence or clocks."""
    return dict(details, reaction_episodes=view['reaction_episodes'],
                origin_evidence=view['filtered_origin_evidence'],
                stopping_contacts=view['stopping_contacts'])
