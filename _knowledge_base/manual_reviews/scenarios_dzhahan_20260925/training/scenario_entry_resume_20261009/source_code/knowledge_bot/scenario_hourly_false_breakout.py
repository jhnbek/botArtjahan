"""Closed one-bar H1 false-breakout execution after a D1 body breakout.

This candidate uses the shared structural LP classifier. Selecting this family
after D1 continuation is an explicit research convention, evaluated separately
from the preserved observed-entry baseline. No case IDs or author labels enter
the execution path.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_prerequisites import analyze_prerequisites
from .scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from .scenario_entry_execution import predict_observed_entry,_event


def assess_closed_hourly_false_breakout(hourly, level, cutoff, direction,
                                       earliest_open, *, level_bounds=None,
                                       daily_scale_method='legacy_prior_TR14'):
    """Recognize an LP1/LP2 only after its returning H1 has closed.

    All participating bars must start after the caller's D1 permission.
    Open/return must clear the supplied line band. The shared classifier also
    rejects mere wick luft and adjacent wick-sweep chopping.
    """
    if daily_scale_method not in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5'):
        raise ValueError('unknown_hourly_LP_scale_method')
    if (type(cutoff) is not int or type(earliest_open) is not int
            or cutoff % HOUR or earliest_open % HOUR or earliest_open > cutoff
            or direction not in ('long', 'short')):
        raise ValueError('invalid_hourly_lp_time_or_direction')
    if (isinstance(level, bool) or not isinstance(level, (int, float))
            or not math.isfinite(level) or level <= 0):
        raise ValueError('invalid_hourly_lp_level')
    bounds=(level,level) if level_bounds is None else level_bounds
    if (not isinstance(bounds,(list,tuple)) or len(bounds)!=2
            or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in bounds)
            or not bounds[0]<=level<=bounds[1]):
        raise ValueError('invalid_hourly_lp_level_bounds')
    h=closed_prefix(hourly,cutoff,HOUR,limit=80)
    if any(isinstance(b[k],bool) or not isinstance(b[k],(int,float))
           or not math.isfinite(b[k]) or b[k]<=0 for b in h for k in ('open','high','low','close')):
        raise ValueError('invalid_hourly_lp_price')
    analysis=(analyze_prerequisites(h,level) if daily_scale_method=='legacy_prior_TR14'
              else analyze_prerequisites_with_author_atr(h,level,interval_ms=HOUR))
    events=[]
    for evidence in analysis['evidence'][direction]:
        if evidence['code'] not in ('false_breakout','false_breakout_two_bar'):
            continue
        bars=[h[i] for i in evidence['bar_indices']]
        if any(b['open_time_ms']<earliest_open for b in bars):
            continue
        first,last=bars[0],bars[-1]
        if direction=='long':
            clear=first['open']>bounds[1] and last['close']>bounds[1] and min(b['low'] for b in bars)<bounds[0]
            if len(bars)==2:clear=clear and first['close']<bounds[0]
        else:
            clear=first['open']<bounds[0] and last['close']<bounds[0] and max(b['high'] for b in bars)>bounds[1]
            if len(bars)==2:clear=clear and first['close']>bounds[1]
        if clear:
            events.append(dict(kind=evidence['code'],bars=bars,known_at_ms=last['close_time_ms']))
    result=dict(applies=bool(events),direction=direction,events=events,
                decision_time_ms=cutoff,earliest_open_ms=earliest_open,
                confirmation_price=h[-1]['close'],execution_signal=bool(events),
                trigger='closed_hourly_false_breakout' if events else None,
                confirms_or_strengthens_level=False,future_OHLC_used=False)
    if daily_scale_method=='author_prior_closed_D1_ATR5':
        result.update(daily_scale_method=daily_scale_method, timeframe='1H',
            scale_method=analysis['scale_method'], prior_H1_ATR=analysis['scale_evidence'])
    return result


def apply_hourly_false_breakout(base, hourly, level, cutoff, signal_daily_open, *,
                                level_bounds=None, price_event=None):
    """Add the closed-H1 family only inside the already selected D1 continuation.

    A D1 false-breakout policy (including its distance rule) has priority.
    Signals are emitted at the return close, not on later quotes in that hour.
    Existing cycle identity is retained for consume_once.
    LP2 is observable by the helper but cannot reactivate the D1 continuation
    cancelled by its first across-level close. This candidate enables LP1 only.
    """
    event=_event(price_event,cutoff)
    if base['selected_setup']!='daily_breakout_continuation':
        return {**base,'hourly_false_breakout':None,'hourly_false_breakout_candidate':True}
    rule=assess_closed_hourly_false_breakout(hourly,level,cutoff,base['predicted_direction'],
        signal_daily_open+DAY,level_bounds=level_bounds)
    lp1=any(e['kind']=='false_breakout' for e in rule['events'])
    rule={**rule,'execution_signal':rule['execution_signal'] and lp1,
          'LP2_reactivation_supported':False}
    bounds=(level,level) if level_bounds is None else level_bounds
    at_close=event is None or event['observed_at_ms']==cutoff
    price=rule['confirmation_price'] if event is None else event['price']
    held=price>bounds[1] if base['predicted_direction']=='long' else price<bounds[0]
    if not lp1 or not at_close or not held:
        return {**base,'hourly_false_breakout':rule,'hourly_false_breakout_candidate':True}
    rule={**rule,'observed_at_ms':cutoff,'observed_price':price,
          'selection_is_research_convention':True,'exact_fill_assumed':False}
    return {**base,'action':base['predicted_direction'],'predicts_entry':True,
            'execution_signal':True,'setup_ready':True,'execution_supported':True,
            'selected_setup':'closed_hourly_false_breakout_after_D1',
            'reason':'closed_H1_reclaimed_D1_breakout_side',
            'execution_condition':rule,'hourly_false_breakout':rule,
            'hourly_false_breakout_candidate':True}


def predict_with_hourly_false_breakout(daily,hourly,level,cutoff,signal_daily_open,model,*,
                                      level_bounds=None,price_event=None):
    base=predict_observed_entry(daily,hourly,level,cutoff,signal_daily_open,model,
                               level_bounds=level_bounds,price_event=price_event)
    return apply_hourly_false_breakout(base,hourly,level,cutoff,signal_daily_open,
                                       level_bounds=level_bounds,price_event=price_event)
