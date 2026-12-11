"""Research route for a distant first confirmation after an extended approach.

Observe the D1 boundary once: a first uninterrupted breakout already has a
whole H1 beyond the level, but its close is distant. The old full/ATR arms do
not authorize chasing it. A fresh, closed H1 false return may reconfirm the
direction. This bounded route does not make every hourly false breakout an
entry. Family selection remains a research convention, never a case ID.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_breakout_state import replay_breakout_state
from .scenario_hourly_atr import closed_hourly_atr
from .scenario_hourly_false_breakout import assess_closed_hourly_false_breakout
from .scenario_entry_execution import _event
from .scenario_prior_atr_chop import predict_with_prior_atr_chop

RULE_VERSION='extended_first_preconfirmed_breakout_wait_closed_H1_retest_v1'


def assess_extended_confirmation_retest(hourly, level, cutoff, signal_daily_open,
                                       direction, *, level_bounds=None):
    if (type(cutoff) is not int or type(signal_daily_open) is not int
            or cutoff % HOUR or signal_daily_open % DAY or cutoff<signal_daily_open+DAY
            or direction not in ('long','short')):
        raise ValueError('invalid_extended_confirmation_time_or_direction')
    if isinstance(level,bool) or not isinstance(level,(int,float)) or not math.isfinite(level) or level<=0:
        raise ValueError('invalid_extended_confirmation_level')
    bounds=(level,level) if level_bounds is None else level_bounds
    if (not isinstance(bounds,(tuple,list)) or len(bounds)!=2
            or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<=0 for x in bounds)
            or not bounds[0]<=level<=bounds[1]):
        raise ValueError('invalid_extended_confirmation_bounds')
    permission=signal_daily_open+DAY
    h=closed_prefix(hourly,permission,HOUR,limit=len(hourly))
    for b in h:
        if (any(isinstance(b[k],bool) or not isinstance(b[k],(int,float)) or not math.isfinite(b[k]) or b[k]<=0
                for k in ('open','high','low','close'))
                or b['low']>min(b['open'],b['close']) or b['high']<max(b['open'],b['close'])):
            raise ValueError('invalid_extended_confirmation_closed_OHLC')
    sign=1 if direction=='long' else -1
    outgoing=lambda b:b['low']>bounds[1] if sign==1 else b['high']<bounds[0]
    incoming=lambda b:b['high']<bounds[0] if sign==1 else b['low']>bounds[1]
    result=dict(rule_version=RULE_VERSION,applies=False,direction=direction,
        daily_close_time_ms=permission,decision_time_ms=cutoff,context_frozen_at_D1=True,
        initial_close_distance_fraction=sign*(h[-1]['close']/level-1),level_bounds=list(bounds),
        inherited_confirmation_proximity_fraction=.003,
        proximity_boundary_extension_is_research_convention=True,
        family_selection_is_research_convention=True,automatic_order_execution_allowed=False)
    if not outgoing(h[-1]) or sign*(h[-2]['close']-(bounds[1] if sign==1 else bounds[0]))<=0:
        return {**result,'status':'no_full_H1_already_confirmed_at_D1'}
    if result['initial_close_distance_fraction']<=.003+1e-12:
        return {**result,'status':'preconfirmed_D1_close_not_distant'}
    index=next((i for i in range(len(h)-1,-1,-1) if incoming(h[i])),None)
    if index is None or index+1>=len(h):
        return {**result,'status':'no_bounded_approach_side_origin'}
    start=h[index+1]['open_time_ms']
    approach=replay_breakout_state(h,level,permission,start,direction,pullback_measure='body')
    first=approach['first_contact']
    result['approach']=approach
    if first is None or not first['skipped']:
        return {**result,'status':'first_approach_not_extended_and_skipped'}
    # A prior pullback must not disappear because later chop cleared the old
    # state object's qualifying_pullback field. Inspect its closed-body fact.
    pullbacks=[]
    for b in h:
        if b['open_time_ms']<first['origin']['time_ms'] or sign*(b['close']-b['open'])>=0:
            continue
        atr=closed_hourly_atr(h,b['open_time_ms'])['value']
        body=abs(b['close']-b['open'])
        if body>=.5*atr or math.isclose(body,.5*atr,rel_tol=1e-12):
            pullbacks.append(dict(bar_open_time_ms=b['open_time_ms'],known_at_ms=b['close_time_ms'],
                                  body_atr=body/atr,atr_at_bar_open=atr))
    result['historical_qualifying_pullbacks']=pullbacks
    if pullbacks:
        return {**result,'status':'historical_half_ATR_pullback_already_observed'}
    contacts=[b['open_time_ms'] for b in h if b['open_time_ms']>first['bar_open_time_ms']
              and b['low']<=bounds[1] and b['high']>=bounds[0]]
    result['subsequent_pre_D1_contact_bars']=contacts
    if contacts:
        # A full H1 ending an existing chop is a different accepted family.
        return {**result,'status':'pre_D1_retest_or_chop_already_completed'}
    return {**result,'applies':True,'status':'distant_first_confirmation_needs_closed_retest'}


def apply_extended_confirmation_retest(base,hourly,level,cutoff,signal_daily_open,*,
                                      level_bounds=None,price_event=None):
    event=_event(price_event,cutoff)
    if base['selected_setup']!='daily_breakout_continuation':
        return {**base,'extended_confirmation_retest':None}
    rule=assess_extended_confirmation_retest(hourly,level,cutoff,signal_daily_open,
        base['predicted_direction'],level_bounds=level_bounds)
    result={**base,'extended_confirmation_retest':rule}
    if not rule['applies']:
        return result
    if (base.get('prior_atr_chop') or {}).get('block_ATR_entry'):
        return result
    lp=assess_closed_hourly_false_breakout(hourly,level,cutoff,base['predicted_direction'],
        signal_daily_open+DAY,level_bounds=level_bounds,
        daily_scale_method=(base.get('daily_false_breakout') or {}).get('daily_scale_method','legacy_prior_TR14'))
    current=next((e for e in lp['events'] if e['kind']=='false_breakout' and e['known_at_ms']==cutoff),None)
    bounds=rule['level_bounds'];sign=1 if base['predicted_direction']=='long' else -1
    price=lp['confirmation_price'] if event is None else event['price']
    at_close=event is None or event['observed_at_ms']==cutoff
    held=sign*(price-(bounds[1] if sign==1 else bounds[0]))>0
    signal=current is not None and at_close and held
    condition=dict(rule_version=RULE_VERSION,execution_signal=signal,
        trigger='closed_hourly_false_breakout_after_distant_first_confirmation' if signal else None,
        status='closed_H1_return_reconfirmed_direction' if signal else 'wait_closed_H1_retest_after_distant_first_confirmation',
        observed_price=price if signal else None,observed_at_ms=cutoff if signal else None,
        full_H1_or_ATR_alone_sufficient=False,closed_hourly_false_breakout=lp,
        selection_is_research_convention=True,confirms_or_strengthens_level=False,
        exact_fill_assumed=False,automatic_order_execution_allowed=False)
    return {**result,'action':base['predicted_direction'] if signal else 'wait',
        'predicts_entry':signal,'execution_signal':signal,'execution_supported':True,'setup_ready':True,
        'selected_setup':'extended_first_confirmation_closed_retest',
        'reason':condition['status'],'execution_condition':condition}


def predict_with_extended_confirmation_retest(daily,hourly,level,cutoff,signal_daily_open,model,*,
                                             level_bounds=None,price_event=None):
    base=predict_with_prior_atr_chop(daily,hourly,level,cutoff,signal_daily_open,model,
                                    level_bounds=level_bounds,price_event=price_event)
    return apply_extended_confirmation_retest(base,hourly,level,cutoff,signal_daily_open,
                                              level_bounds=level_bounds,price_event=price_event)
