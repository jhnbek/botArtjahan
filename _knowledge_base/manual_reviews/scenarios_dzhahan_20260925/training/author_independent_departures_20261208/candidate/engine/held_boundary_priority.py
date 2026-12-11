"""Isolated archived held-boundary comparison; no foreign-role strength consumer.

The two functions below are copied unchanged from confirmed_limit_strength_20261019/
proposal/isolated_reaction_strength.py. Existing scores and spacing stay unchanged.
This is a bounded proposal, not an active candidate.
"""
from math import isclose


def holding_preference_edges(levels,records,profiles,p,bars):
    """Only existing spacing conflicts: own held channel boundary vs borrowed mirror."""
    edges=[]
    for level in levels:
        record=records[level.price];profile=profiles[level.price]
        proof=record.get('independent_held_limit_basis')
        group=profile.get('clean_limit_group')
        channels=[c for c in profile.get('channels',[]) if 0<=c['end_index']<len(bars)]
        if (not proof or not group or level.bsu_index not in group['indices']
                or not 0<=proof['known_index']<len(bars) or not channels):
            continue
        for other in levels:
            if other.price==level.price:
                continue
            alternative=records[other.price];e=alternative['origin_evidence']
            if (e.get('original_foundation_valid') or e.get('confirmed_PN_research_route')
                    or alternative['confirmed_inflection'] or alternative.get('independent_held_limit_basis')
                    or profiles[other.price].get('channels') or not e.get('own_mirror_research_route')
                    or not alternative['reaction_episodes']
                    or any(x['best']['index']<=other.bsu_index for x in alternative['reaction_episodes'])):
                continue
            gap=abs(level.price-other.price)/min(level.price,other.price)
            if gap>=p.min_level_distance_fraction or isclose(gap,p.min_level_distance_fraction,rel_tol=1e-12,abs_tol=1e-15):
                continue
            edges.append({'preferred':level.price,'other':other.price,'gap_fraction':gap,
                          'held_foundation_known_index':proof['known_index'],
                          'channel_observation_end_index':min(c['end_index'] for c in channels),
                          'comparison_known_index':max(proof['known_index'],min(c['end_index'] for c in channels)),
                          'scope':'current_closed_cutoff_existing_spacing_conflict_only'})
    return edges


def spacing_with_holding_preference(levels,min_fraction,score_by_price,*,edges,original,direct_preference=None):
    """Stable dependency ordering; no prices or numeric strength bonuses."""
    if not edges and direct_preference is None:
        return original(levels,min_fraction,score_by_price)
    order=[];remaining={level.price:level for level in levels}
    while remaining:
        ready=[level for price,level in remaining.items()
               if not any(e['other']==price and e['preferred'] in remaining for e in edges)]
        if not ready:
            return original(levels,min_fraction,score_by_price)
        nextlevel=min(ready,key=lambda lv:(-score_by_price[lv.price],lv.bsu_index,lv.price))
        order.append(nextlevel);remaining.pop(nextlevel.price)
    selected=[];audit=[]
    for candidate in order:
        conflicts=[old for old in selected if abs(candidate.price-old.price)/min(candidate.price,old.price)<min_fraction
            and not isclose(abs(candidate.price-old.price)/min(candidate.price,old.price),min_fraction,rel_tol=1e-12,abs_tol=1e-15)]
        conflict=conflicts[0] if conflicts else None
        preference=(direct_preference(candidate,conflict) if direct_preference is not None
                    and len(conflicts)==1 else None)
        if preference is not None:
            selected[selected.index(conflict)]=candidate
            prior=next(row for row in audit if row['price']==conflict.price)
            prior.update(decision='rejected',reasons=['nearby_confirmed_turn_group'],
                stronger_price=candidate.price,
                gap_percent=100*abs(candidate.price-conflict.price)/min(candidate.price,conflict.price),
                confirmed_turn_neighbor_comparison=preference)
            audit.append({'price':candidate.price,'decision':'kept','reasons':[],
                'confirmed_turn_neighbor_comparison':preference})
            continue
        if conflict is None:
            selected.append(candidate);audit.append({'price':candidate.price,'decision':'kept','reasons':[]})
        else:
            direct=next((e for e in edges if e['preferred']==conflict.price and e['other']==candidate.price),None)
            row={'price':candidate.price,'decision':'rejected','reasons':['nearby_independent_held_boundary' if direct else 'too_close_to_stronger_level'],
                 'stronger_price':conflict.price,'gap_percent':100*abs(candidate.price-conflict.price)/min(candidate.price,conflict.price)}
            if direct:row['held_boundary_comparison']=direct
            audit.append(row)
    return selected,audit


def native_holding_spacing(eligible,records,profiles,p,bars,scores):
    from .level_selection import enforce_minimum_spacing
    from .confirmed_turn_neighbor import prefer_confirmed_turn_group
    edges=holding_preference_edges(eligible,records,profiles,p,bars)
    return spacing_with_holding_preference(eligible,p.min_level_distance_fraction,scores,
        edges=edges,original=enforce_minimum_spacing,
        direct_preference=lambda candidate,other:prefer_confirmed_turn_group(candidate,other,records,bars))
