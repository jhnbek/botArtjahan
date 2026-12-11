"""Isolated research interpretation: own turn at an established channel boundary.

The first channel visit defines structural context rather than a new numerical
lookback. Existing native incoming, efficiency, reversal size and window remain
unchanged. This module consumes a separately eligible exact origin and cannot
create candidates, alter prior-origin exclusions or waive channel admission.
"""
from dataclasses import replace
from datetime import datetime, timezone
from .level_structure import confirming_contact, ordinary_held_departure

DAY=86_400_000


def channel_origin_role(bars, level, profile, p, params, atrs):
    origin=level.bsu_index
    kind=profile.get('kind')
    price=level.price
    if (kind not in ('H','L') or not 0<=origin<len(bars)-1
            or profile.get('bsu_index')!=origin or profile.get('price')!=price
            or not profile.get('strong') or not atrs[origin]):
        return None
    if getattr(bars[origin],'high' if kind=='H' else 'low')!=price:
        return None
    sign=1 if kind=='H' else -1
    end=min(len(bars),origin+p.reversal_lookahead+1)
    contact=confirming_contact(bars[:end],origin,price,kind,params,atrs[:end])
    if contact is None:return None
    reaction_params=replace(params,reaction_bars=p.reversal_lookahead,
                            strong_reaction_atr=p.inflection_move_atr)
    departure=ordinary_held_departure(bars[:end],origin,price,kind,reaction_params,atrs[:end])
    if departure is None:return None
    if sign*(bars[origin+1].close-bars[origin].close)>0:return None
    atr=atrs[origin]
    observed_cutoff=bars[-1].open_time+DAY
    for channel in profile.get('channels',[]):
        if channel.get('upper' if kind=='H' else 'lower')!=price:continue
        visits=channel.get('visits',[])
        if not visits:continue
        start=visits[0]['index']
        if not 0<=start<origin<=channel['end_index']<len(bars):continue
        channel_known=int(datetime.fromisoformat(channel['known_time']).timestamp()*1000)+DAY
        if channel_known>observed_cutoff:continue
        if any(sign*(bars[origin].close-b.close)<=0 for b in bars[start:origin]):continue
        opposite=[v['index'] for v in visits if v['side']!=kind and start<=v['index']<origin]
        if not opposite:continue
        leg=opposite[-1]
        incoming=sign*(price-bars[leg].close)/atr
        travel=sum(abs(bars[j].close-bars[j-1].close) for j in range(leg+1,origin+1))
        efficiency=sign*(bars[origin].close-bars[leg].close)/travel if travel else 0
        if incoming<p.inflection_move_atr or efficiency<p.inflection_min_efficiency:continue
        # The graph and channel competition are evaluated at the supplied
        # cutoff. Record that conservative availability, not a claim that a
        # full-history channel choice already existed at its earlier endpoint.
        known=len(bars)-1
        return dict(index=origin,kind=kind,price=price,status='confirmed',
            confirmation_index=known,confirmation_time=datetime.fromtimestamp(bars[known].open_time/1000,timezone.utc).isoformat(),
            known_at_ms=observed_cutoff,availability_policy='current_closed_asof_no_earliest_claim',
            role='channel_boundary_own_turn',research_interpretation_not_author_numeric_rule=True,
            context=dict(reason='directional_close_extreme_since_first_channel_visit',
                first_visit_index=start,last_opposite_visit_index=leg,
                origin_close=bars[origin].close,next_close=bars[origin+1].close,
                previous_directional_close_extreme=(max if kind=='H' else min)(b.close for b in bars[start:origin]),
                channel=channel,channel_known_at_ms=channel_known),
            incoming_atr=incoming,efficiency=efficiency,atr_at_bsu=atr,
            ordinary_departure=departure,ordinary_contact_known_index=contact['known_index'],
            original_numeric_thresholds=dict(incoming_ATR=p.inflection_move_atr,
                ordinary_reversal_ATR=p.inflection_move_atr,efficiency=p.inflection_min_efficiency,
                reversal_window_bars=p.reversal_lookahead),
            pre_role_admission_unchanged=True,foreign_origin_graph_unchanged=True)
    return None
