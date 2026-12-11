"""Research execution interface: observed triggers, pre-D1 context and deduplication.

This consumes frozen model readiness but never presents readiness as an entry.
No scenario IDs or teacher labels are accepted. It does not place orders.
"""
from __future__ import annotations

import math

from .daily_false_breakout_pipeline import assess_daily_false_breakout
from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_hourly_atr import closed_hourly_atr
from .unified_setup_pipeline import build_inputs, predict_from_inputs

SCHEMA = 'observed_entry_with_closed_D1_context_v1'


def _event(price_event, cutoff):
    if price_event is None:
        return None
    if (not isinstance(price_event, dict) or set(price_event) not in (
            {'price', 'observed_at_ms'}, {'price', 'previous_price', 'observed_at_ms'})
            or type(price_event['observed_at_ms']) is not int
            or not cutoff <= price_event['observed_at_ms'] < cutoff+HOUR
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0
                   for k,v in price_event.items() if k != 'observed_at_ms')):
        raise ValueError('invalid_execution_price_event')
    return {k:price_event[k] for k in ('price','observed_at_ms')}


def assess_daily_breakout_continuation(daily, hourly, level, cutoff, signal_daily_open, *,
                                       level_bounds=None, price_event=None):
    """Closed D1 through the level: full confirmed H1 OR observed one-H1-ATR.

The OR condition comes from the author's supplied H1 caption. Selecting it for
every clean D1 body crossing is an explicit research convention to evaluate,
not a claim that the author labelled a universal family hierarchy.
"""
    if (type(cutoff) is not int or type(signal_daily_open) is not int
            or cutoff % HOUR or signal_daily_open % DAY or cutoff < signal_daily_open+DAY):
        raise ValueError('continuation_requires_closed_signal_D1')
    if isinstance(level,bool) or not isinstance(level,(int,float)) or not math.isfinite(level) or level <= 0:
        raise ValueError('invalid_continuation_level')
    bounds=(level,level) if level_bounds is None else level_bounds
    if (not isinstance(bounds,(tuple,list)) or len(bounds)!=2
            or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in bounds)
            or not bounds[0]<=level<=bounds[1]):
        raise ValueError('invalid_continuation_level_bounds')
    event=_event(price_event,cutoff)
    daily_close=signal_daily_open+DAY
    d=closed_prefix(daily,daily_close,DAY)
    h=closed_prefix(hourly,cutoff,HOUR,limit=len(hourly))
    if d[-1]['open_time_ms']!=signal_daily_open:
        raise ValueError('continuation_signal_D1_unavailable')
    b=d[-1]
    for x in [b]+[x for x in h if x['open_time_ms']>=daily_close]:
        if (any(isinstance(x[k],bool) or not isinstance(x[k],(int,float)) or not math.isfinite(x[k]) or x[k]<=0
                for k in ('open','high','low','close'))
                or x['high']<max(x['open'],x['close']) or x['low']>min(x['open'],x['close'])):
            raise ValueError('invalid_continuation_closed_OHLC')
    atr=closed_hourly_atr(h,cutoff)['value']
    side=('long' if b['open']<bounds[0] and b['close']>bounds[1] else
          'short' if b['open']>bounds[1] and b['close']<bounds[0] else None)
    result=dict(applies=False,direction=side,execution_signal=False,setup_ready=False,
                decision_time_ms=cutoff,daily_close_time_ms=daily_close,
                selection_is_research_convention=True,exact_fill_assumed=False,
                automatic_order_execution_allowed=False)
    if side is None:
        return {**result,'status':'no_closed_D1_body_crossing'}
    sign=1 if side=='long' else -1
    post=[x for x in h if x['open_time_ms']>=daily_close]
    invalid=next((x for x in post if sign*(x['close']-level)<=0),None)
    if invalid:
        return {**result,'status':'D1_breakout_side_lost','invalidated_at_ms':invalid['close_time_ms'],
                'cancellation_is_research_convention':True}
    full=next((x for x in post if (x['low']>bounds[1] if side=='long' else x['high']<bounds[0])),None)
    at_permission=closed_prefix(h,daily_close,HOUR)
    last,previous=at_permission[-1],at_permission[-2]
    pre_full=(last['low']>bounds[1] if side=='long' else last['high']<bounds[0])
    # A full H1 already closed at the daily permission boundary must not be
    # discarded. It must follow an earlier closed price beyond the band, so
    # a first gap/breakout bar cannot confirm itself.
    pre_full=pre_full and sign*(previous['close']-(bounds[1] if side=='long' else bounds[0]))>0
    known_at=daily_close if pre_full else full['close_time_ms'] if full else None
    full_now=known_at==cutoff
    price=None if event is None else event['price']
    distance=None if price is None else sign*(price-level)
    reached=distance is not None and (distance>=atr or math.isclose(distance,atr,rel_tol=1e-12))
    return {**result,'applies':True,'setup_ready':True,'status':'wait_full_H1_or_one_H1_ATR',
            'daily_signal_bar':b,'current_h1_atr':atr,'one_atr_price':level+sign*atr,
            'full_H1_known_at_ms':known_at,'full_H1_already_closed_at_D1_permission':pre_full,
            'execution_signal':full_now or reached,
            'trigger':'full_closed_H1' if full_now else 'observed_one_H1_ATR' if reached else None,
            'observed_price':price,'observed_at_ms':None if event is None else event['observed_at_ms'],
            'cancellation_is_research_convention':True}


def execution_from_inputs(daily, hourly, level, cutoff, signal_daily_open, model,
                          features, snapshot, *, level_bounds=None, price_event=None,
                          daily_scale_method='legacy_prior_TR14'):
    """Return an actionable research signal, not just a positive model score."""
    event=_event(price_event,cutoff)
    base=predict_from_inputs(features,snapshot,model,price_event=price_event)
    lp=assess_daily_false_breakout(daily,hourly,level,cutoff,signal_daily_open,
        near_close_fraction=.003,pn_timeframe='D1',experimental_pn_widen=False,
        level_bounds=level_bounds,price_event=event,daily_scale_method=daily_scale_method)
    continuation=assess_daily_breakout_continuation(daily,hourly,level,cutoff,signal_daily_open,
        level_bounds=level_bounds,price_event=event)
    if lp['applies']:
        rule,setup=lp,'daily_false_breakout'
    elif continuation['applies']:
        rule,setup=continuation,'daily_breakout_continuation'
    else:
        rule,setup=None,base['selected_setup']
    direction=rule['direction'] if rule else base['predicted_direction']
    signal=rule['execution_signal'] if rule else base['execution_signal']
    post_chop_confirmation=None
    if (rule is None and base['selected_setup']=='full_bar_confirmation'
            and snapshot['sides'][direction]['approach']['full_bar_confirmation_time_ms']==cutoff
            and snapshot['sides'][direction]['confirmation']['confirmation_event'] is not None):
        # The author explicitly enters on the full bar ending chop. That is
        # distinct from the optional price-proximity policy after an isolated
        # first-breakout confirmation. Keep the frozen direction selection.
        event_info=snapshot['sides'][direction]['confirmation']['confirmation_event']
        signal=True
        setup='post_chop_full_bar_confirmation'
        post_chop_confirmation=dict(trigger='full_closed_H1_ending_chop',
            execution_signal=True,confirmation_known_at_ms=cutoff,
            observed_price=event_info['observed_close'],exact_fill_assumed=False)
    supported=rule is not None or base['strategy_family_fully_identified']
    # Stable within a daily setup. A later H1/quote cannot mint a new identity.
    # One emitted entry per side/level/D1 is conservative; reentry after an
    # exit requires a separate explicit lifecycle rather than automatic reset.
    cycle=f'{signal_daily_open}:{float(level).hex()}:{direction}'
    reason=rule['status'] if rule else base['reason']
    return dict(schema=SCHEMA,action=direction if signal else 'wait',
        predicts_entry=bool(signal),execution_signal=bool(signal),predicted_direction=direction,
        setup_ready=rule.get('setup_ready',rule.get('predicts_entry_window_readiness',False)) if rule else base['predicts_entry_window_readiness'],
        execution_supported=supported,selected_setup=setup,reason='closed_full_H1_ended_chop' if post_chop_confirmation else reason,
        decision_time_ms=cutoff,observed_at_ms=event['observed_at_ms'] if event else cutoff,
        setup_cycle=cycle,model_readiness=base,execution_condition=post_chop_confirmation or rule or base.get('execution_trigger'),
        daily_false_breakout=lp,daily_breakout_continuation=continuation,
        hierarchy_is_research_convention=True,exact_fill_assumed=False,
        research_only=True,automatic_order_execution_allowed=False)


def predict_observed_entry(daily,hourly,level,cutoff,signal_daily_open,model,*,
                           level_bounds=None,price_event=None,daily_scale_method='legacy_prior_TR14'):
    features,snapshot=build_inputs(daily,hourly,level,cutoff,signal_daily_open,
        level_bounds=level_bounds,feature_schema=model.get('feature_schema'))
    return execution_from_inputs(daily,hourly,level,cutoff,signal_daily_open,model,
        features,snapshot,level_bounds=level_bounds,price_event=price_event,
        daily_scale_method=daily_scale_method)


def consume_once(decision,memory=None):
    """Pure persistent state: emit once, retain waiting, reject time reversal.

    Persist the returned memory for one instrument/level stream. Emission is
    not a broker acknowledgement or a fill. Resetting memory to permit reentry
    is an explicit caller action and not inferred from bars or a missing quote.
    """
    if (decision.get('schema')!=SCHEMA or decision.get('automatic_order_execution_allowed') is not False
            or type(decision.get('execution_signal')) is not bool
            or type(decision.get('observed_at_ms')) is not int
            or not isinstance(decision.get('setup_cycle'),str)):
        raise ValueError('invalid_execution_decision')
    memory=dict(last_observed_at_ms=None,emitted_cycles=[]) if memory is None else memory
    if (set(memory)!={'last_observed_at_ms','emitted_cycles'}
            or not isinstance(memory['emitted_cycles'],list)
            or not all(isinstance(x,str) for x in memory['emitted_cycles'])
            or (memory['last_observed_at_ms'] is not None and type(memory['last_observed_at_ms']) is not int)):
        raise ValueError('invalid_execution_memory')
    at=decision['observed_at_ms']
    if memory['last_observed_at_ms'] is not None and at<memory['last_observed_at_ms']:
        raise ValueError('out_of_order_execution_event')
    emitted=list(memory['emitted_cycles'])
    repeated=decision['execution_signal'] and decision['setup_cycle'] in emitted
    result={**decision,'duplicate_signal_suppressed':repeated,'fill_confirmed':False}
    if repeated:
        result.update(action='wait',predicts_entry=False,execution_signal=False,reason='setup_signal_already_emitted')
    elif decision['execution_signal']:
        emitted.append(decision['setup_cycle'])
    return result,dict(last_observed_at_ms=at,emitted_cycles=emitted)
