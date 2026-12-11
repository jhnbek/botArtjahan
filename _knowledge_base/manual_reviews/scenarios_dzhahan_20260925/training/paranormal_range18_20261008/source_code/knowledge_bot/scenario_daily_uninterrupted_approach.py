"""Closed D1 same-colour approach with author ATR frozen before its origin.

The author confirmed the origin-time ATR for the26-28May example. A strict
two-ATR net displacement to the level is measured without a bar-count floor.
This narrow observation does not claim that D1 colour proves intrabar path
continuity; opposite colour/doji ends this observable sequence. A current
observed opposite-direction false breakout remains necessary for a vote.
"""
from copy import deepcopy
from math import isfinite

from .prepare_market_training import DAY
from .scenario_author_atr import closed_author_atr


RULE = 'closed_D1_same_colour_origin_frozen_author_ATR2_into_LP_v1'


def _number(value):
    try:
        return type(value) in (int, float) and isfinite(value) and value > 0
    except OverflowError:
        return False


def analyze_daily_uninterrupted_approach(bars, level, signal_daily_open, cutoff,
                                        false_breakout_events, *,
                                        market_symbol=None, market_category=None):
    """Return diagnostics plus zero/one fact; no case identifier is accepted.

    All supplied history participates in selecting the colour run; it is not
    clipped to the model's80-bar feature window. Unknown/truncated origin or
    unavailable ATR yields no vote. Unfinished OHLC is never inspected.
    The caller supplies false-breakout evidence from the current rule geometry.
    """
    if (type(signal_daily_open) is not int or signal_daily_open < 0 or signal_daily_open % DAY
            or type(cutoff) is not int or cutoff < signal_daily_open+DAY):
        raise ValueError('daily_approach_requires_closed_signal_D1')
    if not _number(level):
        raise ValueError('daily_approach_invalid_level')
    known = signal_daily_open+DAY
    result = dict(rule=RULE, fact=None, confirmed=False, known_at_ms=known,
        market_symbol=market_symbol, market_category=market_category, level=level,
        threshold_ATR=2., comparison='unrounded_greater_or_equal',
        minimum_bar_count_not_prescribed=True, intrabar_continuity_proven=False,
        entry_permission_granted=False)

    def unavailable(reason):
        return dict(result, status=reason)

    if (not isinstance(market_symbol,str) or not market_symbol.strip() or
            not isinstance(market_category,str) or not market_category.strip()):
        return unavailable('market_identity_unavailable')
    if not isinstance(bars,(list,tuple)):
        raise ValueError('daily_approach_invalid_history')
    history=[]
    for b in bars:
        if (not isinstance(b,dict) or type(b.get('close_time_ms')) is not int
                or b['close_time_ms'] < 0):
            raise ValueError('daily_approach_invalid_close_time')
        if b['close_time_ms']<=known:
            history.append(b)
    if not history or history[-1]['close_time_ms']!=known:
        raise ValueError('daily_approach_missing_signal_close')
    for i,b in enumerate(history):
        if (type(b.get('open_time_ms')) is not int or b['open_time_ms']<0
                or b['open_time_ms']%DAY or b['close_time_ms']!=b['open_time_ms']+DAY
                or (i and history[i-1]['close_time_ms']!=b['open_time_ms'])):
            raise ValueError('daily_approach_invalid_D1_history_boundary')
        if any(not _number(b.get(k)) for k in ('open','high','low','close')):
            raise ValueError('daily_approach_invalid_OHLC')
        if b['low']>min(b['open'],b['close']) or b['high']<max(b['open'],b['close']):
            raise ValueError('daily_approach_invalid_OHLC_order')
    if not isinstance(false_breakout_events,(list,tuple)):
        raise ValueError('daily_approach_invalid_false_breakout_events')
    last=history[-1]
    if last['close']==last['open']:
        return unavailable('signal_body_doji_no_directional_run')
    sign=1 if last['close']>last['open'] else -1
    approach='long' if sign==1 else 'short'
    support='short' if sign==1 else 'long'
    result.update(approach_direction=approach,supports_direction=support)
    matches=[e for e in false_breakout_events if isinstance(e,dict)
        and e.get('code') in ('false_breakout','false_breakout_two_bar')
        and e.get('direction')==support and e.get('supports_direction') is True]
    for e in matches:
        if type(e.get('known_at_ms')) is not int or e['known_at_ms']!=known:
            raise ValueError('daily_approach_false_breakout_must_be_current_D1')
    if not matches:
        return unavailable('no_current_opposite_false_breakout')
    start=len(history)-1
    while start and sign*(history[start-1]['close']-history[start-1]['open'])>0:
        start-=1
    if start==0:
        return unavailable('run_origin_truncated_by_available_history')
    run=history[start:]
    origin=run[0]
    result.update(observed_run_bars=len(run),
        observed_run_open_times_ms=[b['open_time_ms'] for b in run],
        origin_open_time_ms=origin['open_time_ms'],origin_price=origin['open'],
        run_termination='first_preceding_opposite_colour_or_doji')
    if sign*(level-origin['open'])<=0:
        return unavailable('origin_not_on_approach_side')
    if sign*(last['open']-level)>=0 or sign*(last['close']-level)>=0:
        return unavailable('signal_not_open_and_returned_on_approach_side')
    if start<10:
        return unavailable('insufficient_prior_closed_ATR_history')
    try:
        atr=closed_author_atr(history[start-10:start],origin['open_time_ms'],interval_ms=DAY)
    except ValueError as error:
        return dict(unavailable('origin_ATR_unavailable'),ATR_unavailable_reason=str(error))
    distance=sign*(level-origin['open'])
    ratio=distance/atr['value']
    if not isfinite(distance) or not isfinite(ratio):
        raise ValueError('daily_approach_nonfinite_distance')
    result.update(origin_to_level_price=distance,origin_to_level_ATR=ratio,ATR=atr,
        ATR_freeze='last_closed_D1_before_first_same_colour_bar_open')
    if ratio<2.:
        return unavailable('whole_approach_below_two_ATR')
    evidence={k:deepcopy(v) for k,v in result.items() if k not in ('fact','confirmed')}
    evidence.update(observed_daily_run=deepcopy(run),
        observed_false_breakout_events=deepcopy(matches),
        source_rule='training/compression215_resume_20261008/author_approach262_ATR.json',
        automatic_approach_detector_implemented=True,
        scope='same_colour_closed_D1_run_with_origin_frozen_ATR_and_current_opposite_LP',
        distinct_from_false_breakout_prerequisite=True)
    fact=dict(prerequisite_id='D1.long_uninterrupted_approach',direction=support,
        confirmed=True,known_at_ms=known,timeframe='D1',
        explicit_author_supervision=False,evidence=evidence)
    return dict(result,status='confirmed',confirmed=True,fact=fact)
