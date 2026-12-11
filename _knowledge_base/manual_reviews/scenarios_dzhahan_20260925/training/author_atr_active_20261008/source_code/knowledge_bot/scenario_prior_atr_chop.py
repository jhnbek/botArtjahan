"""Bounded prior-ATR/chop restriction around a closed D1 permission.

The author's 195/173 clarification distinguishes an ATR already traversed in
an unresolved extended-breakout episode from its first later achievement.
This candidate wraps the preserved execution interface. It does not enable
the separately rejected hourly-false-breakout candidate or place orders.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_breakout_state import replay_breakout_state
from .scenario_entry_execution import _event, predict_observed_entry
from .scenario_hourly_atr import closed_hourly_atr


RULE_VERSION = 'bounded_prior_frozen_H1_ATR_and_unresolved_chop_v1'


def assess_prior_atr_chop(hourly, level, cutoff, signal_daily_open, direction, *,
                          level_bounds=None):
    """Freeze the unresolved episode at D1 close, then await its ending bar.

    A whole H1 on either side ends the older episode. In particular, an
    earlier full breakout-side confirmation cannot be forgotten when price
    returns to the level later. Every historical ATR is frozen before its
    own H1; a larger ATR at D1 cannot undo an already observed achievement.
    """
    if (type(cutoff) is not int or type(signal_daily_open) is not int
            or cutoff % HOUR or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY or direction not in ('long', 'short')):
        raise ValueError('invalid_prior_ATR_time_or_direction')
    if (isinstance(level, bool) or not isinstance(level, (int, float))
            or not math.isfinite(level) or level <= 0):
        raise ValueError('invalid_prior_ATR_level')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or any(isinstance(v, bool) or not isinstance(v, (int, float))
                   or not math.isfinite(v) or v <= 0 for v in bounds)
            or not bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_prior_ATR_level_bounds')
    daily_close = signal_daily_open + DAY
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    for b in h:
        if (any(isinstance(b[k], bool) or not isinstance(b[k], (int, float))
                or not math.isfinite(b[k]) or b[k] <= 0
                for k in ('open', 'high', 'low', 'close'))
                or b['low'] > min(b['open'], b['close'])
                or b['high'] < max(b['open'], b['close'])):
            raise ValueError('invalid_prior_ATR_closed_OHLC')
    permission = closed_prefix(h, daily_close, HOUR, limit=len(h))
    sign = 1 if direction == 'long' else -1

    def full_side(b):
        if b['high'] < bounds[0]:
            return 'incoming' if sign == 1 else 'outgoing'
        if b['low'] > bounds[1]:
            return 'outgoing' if sign == 1 else 'incoming'
        return None

    result = dict(rule_version=RULE_VERSION, direction=direction,
        daily_close_time_ms=daily_close, decision_time_ms=cutoff,
        applies=False, block_ATR_entry=False, episode_start_ms=None,
        approach=None, prior_ATR_hits=[], prior_ATR_reached=False,
        unresolved_chop_at_D1=False, extended_approach=False,
        released_at_ms=None, release_side=None,
        level_bounds=list(bounds), context_frozen_at_D1=True,
        previous_ATR_recalculated_with_later_value=False,
        episode_boundary_is_research_convention=True,
        exact_intrabar_hit_time_known=False, automatic_order_execution_allowed=False)
    boundary = next(((i, full_side(b)) for i, b in reversed(list(enumerate(permission)))
                     if full_side(b) is not None), None)
    if boundary is None:
        return {**result, 'status': 'no_bounded_incoming_episode'}
    index, side = boundary
    result['episode_boundary'] = dict(bar_open_time_ms=permission[index]['open_time_ms'],
        known_at_ms=permission[index]['close_time_ms'], side=side)
    if side == 'outgoing':
        return {**result, 'status': 'earlier_full_H1_already_discharged_approach'}
    if index == len(permission)-1:
        return {**result, 'status': 'whole_H1_on_approach_side_ended_episode'}
    start = permission[index+1]['open_time_ms']
    # Reuse the saved approach-body rule, changing only the start of this
    # bounded observation interval rather than altering frozen model inputs.
    approach = replay_breakout_state(permission, level, daily_close, start,
                                     direction, pullback_measure='body')
    first = approach['first_contact']
    result.update(episode_start_ms=start, approach=approach,
                  unresolved_chop_at_D1=approach['chop_active'],
                  extended_approach=bool(first and first['skipped']))
    if first is None:
        return {**result, 'status': 'no_first_contact_in_bounded_episode'}
    hits = []
    for b in permission[index+1:]:
        if b['open_time_ms'] < first['bar_open_time_ms']:
            continue
        atr = closed_hourly_atr(permission, b['open_time_ms'])['value']
        extreme = b['high'] if direction == 'long' else b['low']
        distance = sign*(extreme-level)
        if distance >= atr or math.isclose(distance, atr, rel_tol=1e-12):
            hits.append(dict(bar_open_time_ms=b['open_time_ms'],
                known_at_ms=b['close_time_ms'], atr_at_bar_open=atr,
                threshold_price=level+sign*atr, observed_extreme=extreme,
                excursion_atr=distance/atr, exact_intrabar_time_unknown=True))
    applies = (result['extended_approach'] and approach['chop_active']
               and approach['blocked'] and approach['qualifying_pullback'] is None
               and bool(hits))
    result.update(prior_ATR_hits=hits, prior_ATR_reached=bool(hits), applies=applies)
    if not applies:
        return {**result, 'status': 'no_extended_unresolved_chop_with_prior_ATR'}
    release = next((b for b in h if b['open_time_ms'] >= daily_close
                    and full_side(b) is not None), None)
    if release is not None:
        return {**result, 'released_at_ms': release['close_time_ms'],
                'release_side': full_side(release), 'status': 'whole_H1_ended_prior_ATR_chop'}
    return {**result, 'block_ATR_entry': True,
            'status': 'wait_full_H1_after_prior_ATR_and_chop'}


def apply_prior_atr_chop(base, hourly, level, cutoff, signal_daily_open, *,
                          level_bounds=None, price_event=None):
    """Restrict only the preserved D1-continuation ATR arm; retain its cycle."""
    _event(price_event, cutoff)
    if base['selected_setup'] != 'daily_breakout_continuation':
        return {**base, 'prior_atr_chop': None, 'prior_atr_chop_candidate': True}
    rule = assess_prior_atr_chop(hourly, level, cutoff, signal_daily_open,
                                base['predicted_direction'], level_bounds=level_bounds)
    result = {**base, 'prior_atr_chop': rule, 'prior_atr_chop_candidate': True}
    if not rule['block_ATR_entry']:
        return result
    old = base.get('execution_condition') or {}
    # A correctly selected complete H1 always ends this restriction. Retain
    # this safeguard even if a caller presents a precomputed confirmation.
    if old.get('trigger') == 'full_closed_H1':
        return result
    condition = {**old, 'execution_signal': False, 'trigger': None,
                 'status': rule['status'], 'one_ATR_entry_permitted': False,
                 'prior_ATR_chop': rule}
    return {**result, 'action': 'wait', 'predicts_entry': False,
            'execution_signal': False, 'reason': rule['status'],
            'execution_condition': condition}


def predict_with_prior_atr_chop(daily, hourly, level, cutoff, signal_daily_open, model, *,
                                level_bounds=None, price_event=None, daily_scale_method='legacy_prior_TR14'):
    base = predict_observed_entry(daily, hourly, level, cutoff, signal_daily_open, model,
                                 level_bounds=level_bounds, price_event=price_event, daily_scale_method=daily_scale_method)
    return apply_prior_atr_chop(base, hourly, level, cutoff, signal_daily_open,
                               level_bounds=level_bounds, price_event=price_event)
