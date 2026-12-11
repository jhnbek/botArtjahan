"""Unpromoted hypothesis: separate a weak local origin from later singles.

This deliberately exposes a bounded engineering comparison, not a new author
law. Full pre-window reaction coverage must be reviewed before integration.
Raw candidates, ordinary contact roles, scores and PN graph are never edited.
"""
from datetime import datetime


def mark_weak_local_origins(bars, levels, records, profiles):
    """Annotate/reject working eligibility in an isolated saved-profile replay."""
    cutoff = bars[-1].open_time + 86_400_000
    channels = {}
    for profile in profiles.values():
        for channel in profile.get('channels', []):
            lo, hi = channel['lower'], channel['upper']
            lower, upper = records.get(lo), records.get(hi)
            if not lower or not upper or lower['reasons'] or upper['reasons']:
                continue
            if (not profiles[lo].get('strong') or not profiles[hi].get('strong')
                    or not lower['origin_evidence']['valid'] or not upper['origin_evidence']['valid']):
                continue
            known = int(datetime.fromisoformat(channel['known_time']).timestamp()*1000)+86_400_000
            if known > cutoff:
                continue
            key = (lo, hi, channel['start_index'], channel['end_index'])
            channels[key] = {'lower':lo,'upper':hi,'start_index':key[2],'end_index':key[3],
                'known_after_close_ms':known,'both_boundaries_independently_eligible':True,
                'scope':'classification_at_current_closed_cutoff_not_at_origin'}
    for level in levels:
        record=records[level.price]
        evidence=record['origin_evidence']
        profile=profiles[level.price]
        if (record['reasons'] or not evidence.get('own_mirror_research_route')
                or evidence.get('original_foundation_valid') or evidence.get('confirmed_PN_research_route')
                or record['confirmed_inflection'] or record.get('own_current_leg_evidence')
                or record.get('own_channel_origin_evidence') or record.get('independent_held_limit_basis')
                or profile.get('channels') or profile.get('clean_limit_group')
                or profile.get('reinforced_round_origin')):
            continue
        kind=profile['kind']
        own=next((c for c in record['stopping_contacts']
                  if c['index']==level.bsu_index and c['kind']==kind),None)
        if own is None or own.get('basis') is not None:
            continue
        episodes=record['reaction_episodes']
        if not episodes or any(e['best']['index']<=level.bsu_index
                or e['best'].get('stopping_context',{}).get('basis')=='clean_hold' for e in episodes):
            continue
        interiors=[channel for channel in channels.values()
                   if channel['lower']<level.price<channel['upper']
                   and channel['start_index']<=level.bsu_index<=channel['end_index']]
        if not interiors:
            continue
        record['weak_local_origin_hypothesis']={
            'original_own_foundation_absent':True,'own_stop_absent':True,
            'later_single_contact_reaction_indices':[e['best']['index'] for e in episodes],
            'own_origin_inside_independently_eligible_channel':interiors,
            'scores_ordinary_roles_and_raw_origin_preserved':True,
            'prewindow_strength_coverage_required_before_promotion':True,
            'universal_author_formula':False}
        record.update(decision='rejected',reasons=['weak_local_origin_only_later_single_confirmations'])
    return [level for level in levels if records[level.price]['decision']!='rejected']
