"""Unpromoted scoped-strength and held-boundary comparison hypothesis."""
from copy import deepcopy
from math import isclose


def scoped_reaction_strength(bars, level, profile, record, p, *, full_events, retained,
                             offset, rebase, ordinary_departures, origin_evidence,
                             include_chop=True):
    """Preserve native foundation/roles; revise isolated reaction strength only."""
    ordinary={(e['index'],e['kind']):e for e in profile.get('events',[]) if e.get('confirms_level')}
    matching=[]
    roles=('false_breakout','false_breakout_two_bar','chop') if include_chop else ('false_breakout','false_breakout_two_bar')
    for source in full_events:
        if source.get('role') not in roles:
            continue
        # Repair only the projection gap: native local role handling remains
        # authoritative for parents whose own origin is inside this window.
        if not 0<=source.get('origin_index',-1)<offset:
            continue
        parent=retained.get((source['origin_index'],source['origin_kind'],source['origin_price']))
        if not parent or source.get('origin_known_index')!=parent['known_index']:
            continue
        if (not 0<=source['known_index']<len(bars)+offset
                or source.get('known_at_ms',float('inf'))>bars[-1].open_time+86_400_000
                or source.get('origin_known_at_ms')!=parent.get('known_at_ms')):
            continue
        endpoints=[]
        for c in source.get('suppressed_contacts',[]):
            i=c['index']-offset;kind=c['kind']
            if not 0<=i<len(bars) or (i,kind) not in ordinary:
                continue
            if (source['origin_known_index']>=c['index'] or source['origin_known_at_ms']>bars[i].open_time
                    or c.get('timestamp')!=bars[i].open_time
                    or c.get('price')!=(bars[i].high if kind=='H' else bars[i].low)):
                continue
            endpoints.append({'index':i,'kind':kind})
        if endpoints:
            matching.append({'source':rebase(source,-offset),'endpoints':endpoints})
    if not matching:
        return record['strength_score'],None
    evidence=record['origin_evidence']
    # Outside this isolated-reaction consumer: actual independent own proof.
    # A later-known proof is protected at this cutoff, never backdated to LP.
    protection=[]
    if evidence.get('confirmed_PN_research_route'):
        protection.append('confirmed_own_PN')
    if record['confirmed_inflection'] and evidence.get('original_foundation_valid'):
        protection.append('confirmed_own_turn')
    if record.get('independent_held_limit_basis'):
        protection.append('independent_held_limit_basis')
    dense=evidence.get('dense_group')
    if (dense and level.bsu_index in dense['indices'] and dense.get('held_side_verified')
            and dense['known_index']<len(bars)):
        protection.append('own_dense_held_group')
    anyrole={(ep['index'],ep['kind']) for item in matching for ep in item['endpoints']}
    independent_own=[e for e in evidence.get('own_reactions',[]) if
        (e['best']['index'],e['best']['kind']) not in anyrole and e['best']['known_index']<len(bars)]
    if independent_own:
        protection.append('own_ordinary_departure_outside_this_full_context')
    diagnostic={'matching_full_context':matching,'consumer_protection':protection,
        'scope':'current_cutoff_only_no_historical_reclassification',
        'parent_scope':'retained_PN_origins_before_working_window_only',
        'raw_contacts_and_native_foundation_unchanged':True,
        'opposite_wick_role_transferred':False}
    if protection:
        return record['strength_score'],diagnostic
    endpoints={(ep['index'],ep['kind']) for item in matching for ep in item['endpoints']}
    masked=deepcopy(profile)
    # Private endpoint-specific strength view. Do not manufacture an LP role or
    # use the old whole-bar exclusion adapter: the opposite wick stays intact.
    for event in masked['events']:
        if (event['index'],event.get('kind')) in endpoints and event.get('confirms_level'):
            event['confirms_level']=False
    contexts={(c['index'],c['kind']):{k:deepcopy(v) for k,v in c.items() if k not in ('index','kind')}
              for c in record['stopping_contacts']}
    minimum=1.5 if profile.get('clean_limit_group') or profile.get('reinforced_round_origin') else p.working_min_reaction_atr
    episodes=ordinary_departures(bars,level.price,masked['events'],p,minimum,contexts=contexts)
    updated=origin_evidence(bars,level,masked,contexts,episodes,p,record['interaction_chopping']['runs'])
    oldepisodes=record['reaction_episodes']
    oldquality=sum(sorted((e['best']['quality'] for e in oldepisodes),reverse=True)[:2])
    newquality=sum(sorted((e['best']['quality'] for e in episodes),reverse=True)[:2])
    delta=(newquality-oldquality + .4*(min(len(episodes),4)-min(len(oldepisodes),4))
           + updated['strength_bonus']-evidence['strength_bonus'])
    oldscore=record['strength_score'];newscore=max(0.,oldscore+delta)
    diagnostic.update(consumer_applied=True,old_strength_score=oldscore,new_strength_score=newscore,
        strength_delta=newscore-oldscore,blocked_ordinary_endpoints=[{'index':i,'kind':k} for i,k in sorted(endpoints)],
        original_reaction_episodes=deepcopy(oldepisodes),native_origin_evidence=deepcopy(evidence))
    record['reaction_episodes']=episodes
    for key in ('stopped_movements','stopped_movement_score','arrival_strength_score','body_strength_evidence',
                'body_strength_score','density_score','strength_bonus'):
        record['origin_evidence'][key]=updated[key]
    # Original dense_group remains native admission provenance. This separate
    # witness explains the effective density term used by the strength score.
    record['origin_evidence']['density_group_for_strength']=updated['dense_group']
    record['strength_score']=newscore
    if not episodes and record.get('independent_held_limit_basis') is None:
        if 'no_fast_strong_reaction' not in record['reasons']:
            record['reasons'].append('no_fast_strong_reaction')
        record['decision']='rejected'
    record['full_history_isolated_reaction_strength']=diagnostic
    return newscore,diagnostic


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


def spacing_with_holding_preference(levels,min_fraction,score_by_price,*,edges,original):
    """Stable dependency ordering; no prices or numeric strength bonuses."""
    if not edges:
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
        conflict=next((old for old in selected if abs(candidate.price-old.price)/min(candidate.price,old.price)<min_fraction
            and not isclose(abs(candidate.price-old.price)/min(candidate.price,old.price),min_fraction,rel_tol=1e-12,abs_tol=1e-15)),None)
        if conflict is None:
            selected.append(candidate);audit.append({'price':candidate.price,'decision':'kept','reasons':[]})
        else:
            direct=next((e for e in edges if e['preferred']==conflict.price and e['other']==candidate.price),None)
            row={'price':candidate.price,'decision':'rejected','reasons':['nearby_independent_held_boundary' if direct else 'too_close_to_stronger_level'],
                 'stronger_price':conflict.price,'gap_percent':100*abs(candidate.price-conflict.price)/min(candidate.price,conflict.price)}
            if direct:row['held_boundary_comparison']=direct
            audit.append(row)
    return selected,audit


def adjust_native_strength(bars,level,profile,record,p):
    """Read the complete retained ledger supplied by native discovery only."""
    context=getattr(p,'working_full_PN_context',None)
    if (not context or not bars or context.get('as_of_ms')!=bars[-1].open_time+86_400_000
            or context.get('closed_count',0)<len(bars)):
        return record['strength_score']
    from .level_history import rebase_bar_indices
    from .level_selection import ordinary_departures
    from .level_evidence_strength import origin_evidence
    retained={(a['index'],a['kind'],a['price']):a for a in context['retained_origins']}
    score,_=scoped_reaction_strength(bars,level,profile,record,p,
        full_events=context['events'],retained=retained,offset=context['closed_count']-len(bars),
        rebase=rebase_bar_indices,ordinary_departures=ordinary_departures,origin_evidence=origin_evidence)
    return score


def native_holding_spacing(eligible,records,profiles,p,bars,scores):
    from .level_selection import enforce_minimum_spacing
    edges=holding_preference_edges(eligible,records,profiles,p,bars)
    return spacing_with_holding_preference(eligible,p.min_level_distance_fraction,scores,
        edges=edges,original=enforce_minimum_spacing)
