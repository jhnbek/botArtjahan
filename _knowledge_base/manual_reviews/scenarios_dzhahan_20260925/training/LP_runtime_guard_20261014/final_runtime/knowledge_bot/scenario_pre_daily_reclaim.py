"""Bounded research candidate for a completed reclaim at the D1 permission.

The author permits an immediate D1 alternative in the fitting example. The
combination of an earlier full H1, a prior half-ATR counterbody and a closed
two-bar price reclaim is a conservative family-selection convention, not a
newly asserted universal author rule. A reclaim observation is NOT an LP2:
the independent LP classifier still requires its non-crossing predecessor.
This family supplies no LP prerequisite or level strength. No scenario IDs
or caption labels enter the execution path.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_confirmation_zone_policy import (
    ZONE_MIN, ZONE_MAX, predict_with_confirmation_zone_policy)
from .scenario_entry_execution import _event
from .scenario_hourly_atr import closed_hourly_atr
from .scenario_setup_expiry import apply_setup_expiry


RULE_VERSION = 'pre_D1_price_reclaim_at_permission_candidate_v2'


def _closed_price_reclaim(h, bounds, direction, permission):
    """Observe a two-close return across the band; do not classify an LP.

    Only the final two fully closed bars participate. Their first open, first
    close and returning close must clear the same band used by the previous
    family. A body crossing also implies the former wick-crossing condition
    because OHLC validity is checked before this helper is called.
    """
    first, last = h[-2:]
    if (first['open_time_ms'] != permission-2*HOUR
            or first['close_time_ms'] != last['open_time_ms']
            or last['close_time_ms'] != permission):
        return None
    if direction == 'long':
        clear = first['open'] > bounds[1] and first['close'] < bounds[0] and last['close'] > bounds[1]
    else:
        clear = first['open'] < bounds[0] and first['close'] > bounds[1] and last['close'] < bounds[0]
    if not clear:
        return None
    return dict(kind='closed_two_bar_price_reclaim', bars=[first,last], known_at_ms=permission,
        is_false_breakout_classification=False, adds_direction_prerequisite=False,
        confirms_or_strengthens_level=False, future_OHLC_used=False)


def assess_pre_daily_reclaim(hourly, level, cutoff, signal_daily_open, direction, *, level_bounds=None,
                             daily_scale_method='legacy_prior_TR14'):
    if daily_scale_method not in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5'):
        raise ValueError('unknown_hourly_LP_scale_method')
    if (type(cutoff) is not int or cutoff % HOUR or type(signal_daily_open) is not int
            or signal_daily_open % DAY or direction not in ('long', 'short')):
        raise ValueError('invalid_pre_daily_reclaim_time_or_direction')
    if isinstance(level, bool) or not isinstance(level, (int, float)) or not math.isfinite(level) or level <= 0:
        raise ValueError('invalid_pre_daily_reclaim_level')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not isinstance(bounds, (tuple, list)) or len(bounds) != 2
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                   or v <= 0 for v in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_pre_daily_reclaim_bounds')
    permission = signal_daily_open + DAY
    result = dict(rule_version=RULE_VERSION, applies=False, direction=direction,
        daily_permission_ms=permission, decision_time_ms=cutoff, level_bounds=list(bounds),
        family_selection_is_research_convention=True,
        before_two_bar_reclaim_body_requirement_is_research_convention=True,
        is_false_breakout_classification=False, adds_direction_prerequisite=False,
        author_thresholds_used=dict(opposite_body_ATR=.5, zone_min=ZONE_MIN, zone_max=ZONE_MAX),
        exact_fill_assumed=False, automatic_order_execution_allowed=False)
    if cutoff != permission:
        return {**result, 'status': 'not_first_D1_permission_boundary'}
    h = closed_prefix(hourly, permission, HOUR, limit=len(hourly))
    if len(h) < 12:
        raise ValueError('insufficient_pre_daily_reclaim_history')
    for b in h:
        if (any(isinstance(b[k], bool) or not isinstance(b[k], (int, float))
                or not math.isfinite(b[k]) or b[k] <= 0 for k in ('open', 'high', 'low', 'close'))
                or b['low'] > min(b['open'], b['close']) or b['high'] < max(b['open'], b['close'])):
            raise ValueError('invalid_pre_daily_reclaim_closed_OHLC')
    event = _closed_price_reclaim(h, bounds, direction, permission)
    result['closed_two_bar_reclaim'] = event
    result['confirmation_price'] = h[-1]['close']
    if event is None:
        return {**result, 'status': 'no_two_closed_H1_reclaim_at_D1'}
    sign = 1 if direction == 'long' else -1
    incoming = lambda b: b['high'] < bounds[0] if sign == 1 else b['low'] > bounds[1]
    outgoing = lambda b: b['low'] > bounds[1] if sign == 1 else b['high'] < bounds[0]
    first_open = event['bars'][0]['open_time_ms']
    index = next((i for i in range(len(h)-1, -1, -1)
                  if h[i]['close_time_ms'] <= first_open and incoming(h[i])), None)
    if index is None or index+1 >= len(h):
        return {**result, 'status': 'no_bounded_incoming_episode'}
    start = h[index+1]['open_time_ms']
    prior = [b for b in h if b['open_time_ms'] >= start and b['close_time_ms'] <= first_open]
    full = [dict(open_time_ms=b['open_time_ms'], known_at_ms=b['close_time_ms'],
                 high=b['high'], low=b['low']) for b in prior if outgoing(b)]
    bodies, unavailable_ATR = [], []
    for b in prior:
        if sign*(b['close']-b['open']) >= 0:
            continue
        if sum(x['close_time_ms'] <= b['open_time_ms'] for x in h) < 10:
            unavailable_ATR.append(dict(open_time_ms=b['open_time_ms'],
                status='historical_ATR_unavailable_not_used_as_confirmation'))
            continue
        atr = closed_hourly_atr(h, b['open_time_ms'])['value']
        magnitude = abs(b['close']-b['open'])
        if magnitude >= .5*atr or math.isclose(magnitude, .5*atr, rel_tol=1e-12):
            bodies.append(dict(open_time_ms=b['open_time_ms'], known_at_ms=b['close_time_ms'],
                body=magnitude, atr_at_bar_open=atr, body_atr=magnitude/atr))
    result.update(episode_start_ms=start, earlier_full_H1_beyond_band=full,
                  earlier_closed_opposite_bodies=bodies, unavailable_historical_ATR=unavailable_ATR,
                  context_frozen_at_D1=True)
    if not full:
        return {**result, 'status': 'no_earlier_whole_H1_in_current_episode'}
    if not bodies:
        return {**result, 'status': ('insufficient_history_for_prior_opposite_body' if unavailable_ATR
                                    else 'no_prior_half_ATR_body_before_two_bar_reclaim')}
    return {**result, 'applies': True, 'status': 'closed_pre_D1_reclaim_context_confirmed'}


def apply_pre_daily_reclaim(base, hourly, level, cutoff, signal_daily_open, *,
                            level_bounds=None, price_event=None):
    """Add a missing boundary execution only inside the selected D1 continuation.

    A later H1 LP cannot revive a cancelled D1 branch. Existing entry policies,
    signals, prior-ATR obligations, cycle identity and the common lifetime stay
    in force. This wrapper observes a price; it does not claim an order fill.
    """
    if (type(cutoff) is not int or cutoff % HOUR or type(signal_daily_open) is not int
            or signal_daily_open % DAY):
        raise ValueError('invalid_pre_daily_reclaim_time')
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event['observed_at_ms']
    permission = signal_daily_open+DAY
    result = apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    result = {**result, 'pre_daily_reclaim': None, 'pre_daily_reclaim_candidate': True}
    condition = result.get('execution_condition') or {}
    if (not result['setup_expiry']['active'] or result.get('execution_signal')
            or result.get('selected_setup') != 'daily_breakout_continuation'
            or not condition.get('applies') or not condition.get('setup_ready')
            or (result.get('prior_atr_chop') or {}).get('block_ATR_entry')
            or cutoff != permission or at != permission):
        return result
    rule = assess_pre_daily_reclaim(hourly, level, cutoff, signal_daily_open,
        result['predicted_direction'], level_bounds=level_bounds,
        daily_scale_method=(base.get('daily_false_breakout') or {}).get('daily_scale_method','legacy_prior_TR14'))
    price = rule.get('confirmation_price') if event is None else event['price']
    if not rule['applies']:
        return {**result, 'pre_daily_reclaim': rule}
    sign = 1 if result['predicted_direction'] == 'long' else -1
    distance = sign*(price/level-1)
    inside = ((distance >= ZONE_MIN or math.isclose(distance, ZONE_MIN, abs_tol=1e-12))
              and (distance <= ZONE_MAX or math.isclose(distance, ZONE_MAX, abs_tol=1e-12)))
    held = price > rule['level_bounds'][1] if sign == 1 else price < rule['level_bounds'][0]
    signal = inside and held
    rule = {**rule, 'observed_at_ms': at, 'observed_price': price, 'distance_fraction': distance,
        'observed_price_holds_beyond_band': held, 'execution_signal': signal,
        'trigger': 'closed_pre_D1_reclaim_in_observed_zone' if signal else None,
        'status': ('closed_pre_D1_reclaim_in_observed_zone' if signal else
                   'D1_reclaim_quote_not_beyond_level_band' if not held else 'D1_reclaim_quote_outside_zone')}
    if not signal:
        return {**result, 'pre_daily_reclaim': rule}
    return {**result, 'action': result['predicted_direction'], 'predicts_entry': True,
        'execution_signal': True, 'execution_supported': True, 'setup_ready': True,
        'selected_setup': 'pre_D1_reclaim_at_permission', 'reason': rule['status'],
        'pre_daily_reclaim': rule, 'execution_condition': rule}


def predict_with_pre_daily_reclaim(daily, hourly, level, cutoff, signal_daily_open, model, *,
                                  entry_policy='at_confirmation', level_bounds=None, price_event=None, daily_scale_method='legacy_prior_TR14'):
    base = predict_with_confirmation_zone_policy(daily, hourly, level, cutoff, signal_daily_open,
        model, entry_policy=entry_policy, level_bounds=level_bounds, price_event=price_event, daily_scale_method=daily_scale_method)
    return apply_pre_daily_reclaim(base, hourly, level, cutoff, signal_daily_open,
        level_bounds=level_bounds, price_event=price_event)
