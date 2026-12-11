"""Restore a selected full-H1 confirmation ending chop begun before D1.

This candidate only changes execution of an already model-selected full-bar
family. It does not choose a new direction or override D1 false-breakout and
prior-ATR policies. The preserved baseline modules remain unchanged.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_breakout_state import replay_breakout_state
from .scenario_entry_execution import _event
from .scenario_prior_atr_chop import assess_prior_atr_chop


RULE_VERSION = 'selected_full_H1_ending_bounded_pre_D1_chop_v1'


def assess_pre_daily_chop_confirmation(hourly, level, cutoff, signal_daily_open, direction, *,
                                       level_bounds=None):
    """Find the first whole post-D1 H1 ending an unresolved pre-D1 episode."""
    if (type(cutoff) is not int or type(signal_daily_open) is not int
            or cutoff % HOUR or signal_daily_open % DAY or cutoff < signal_daily_open+DAY):
        raise ValueError('invalid_pre_daily_chop_time')
    daily_close = signal_daily_open+DAY
    # Reuse the independently tested episode boundary and closed pre-D1
    # approach replay; prior ATR achievement is not required by this family.
    context = assess_prior_atr_chop(hourly, level, daily_close, signal_daily_open,
                                   direction, level_bounds=level_bounds)
    result = dict(rule_version=RULE_VERSION, direction=direction,
        decision_time_ms=cutoff, daily_close_time_ms=daily_close,
        execution_signal=False, trigger=None, pre_D1_context=context,
        first_whole_post_D1_bar=None, confirmation_known_at_ms=None,
        episode_boundary_is_research_convention=True, automatic_order_execution_allowed=False)
    if not context['unresolved_chop_at_D1'] or context['episode_start_ms'] is None:
        return {**result, 'status': 'no_unresolved_bounded_pre_D1_chop'}
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    post = [b for b in h if b['open_time_ms'] >= daily_close]
    for b in post:
        if (any(isinstance(b[k], bool) or not isinstance(b[k], (int, float))
                or not math.isfinite(b[k]) or b[k] <= 0 for k in ('open', 'high', 'low', 'close'))
                or b['high'] < max(b['open'], b['close']) or b['low'] > min(b['open'], b['close'])):
            raise ValueError('invalid_pre_daily_chop_closed_OHLC')
    lower, upper = context['level_bounds']
    first = next((b for b in post if b['high'] < lower or b['low'] > upper), None)
    if first is None:
        return {**result, 'status': 'pre_D1_chop_still_waiting_for_whole_H1'}
    outgoing = first['low'] > upper if direction == 'long' else first['high'] < lower
    result.update(first_whole_post_D1_bar=first, confirmation_known_at_ms=first['close_time_ms'])
    if not outgoing:
        return {**result, 'status': 'whole_incoming_H1_already_ended_old_chop'}
    if first['close_time_ms'] != cutoff:
        return {**result, 'status': 'old_chop_confirmation_is_not_a_new_close'}
    replay = replay_breakout_state(h, level, cutoff, context['episode_start_ms'], direction,
                                   pullback_measure='body')
    if replay['full_bar_confirmation_time_ms'] != cutoff:
        return {**result, 'status': 'bounded_chop_replay_does_not_confirm_current_H1',
                'replayed_approach': replay}
    return {**result, 'execution_signal': True, 'trigger': 'full_closed_H1_ending_pre_D1_chop',
            'status': 'closed_full_H1_ended_pre_D1_chop', 'observed_close': first['close'],
            'replayed_approach': replay}


def apply_pre_daily_chop_confirmation(base, hourly, level, cutoff, signal_daily_open, *,
                                       level_bounds=None, price_event=None):
    """Enter on the current close of an already selected full-bar family.

    A later quote cannot mint this immediate-close signal. The existing cycle
    is retained, so consume_once can suppress subsequent proximity quotes.
    """
    event = _event(price_event, cutoff)
    result = {**base, 'pre_daily_chop_confirmation': None,
              'pre_daily_chop_confirmation_candidate': True}
    prior_atr = base.get('prior_atr_chop') or {}
    daily_lp = base.get('daily_false_breakout') or {}
    if (base['selected_setup'] != 'full_bar_confirmation'
            or prior_atr.get('block_ATR_entry') or daily_lp.get('applies')):
        return result
    selected_direction = base['predicted_direction']
    if (base.get('model_readiness') or {}).get('predicted_direction') != selected_direction:
        return result
    old_condition = base.get('execution_condition') or {}
    if old_condition.get('confirmation_known_at_ms') != cutoff:
        return result
    rule = assess_pre_daily_chop_confirmation(hourly, level, cutoff, signal_daily_open,
                                              selected_direction, level_bounds=level_bounds)
    result['pre_daily_chop_confirmation'] = rule
    at_close = event is None or event['observed_at_ms'] == cutoff
    if not rule['execution_signal'] or not at_close:
        return result
    price = rule['observed_close'] if event is None else event['price']
    lower, upper = rule['pre_D1_context']['level_bounds']
    if not (price > upper if selected_direction == 'long' else price < lower):
        return result
    rule = {**rule, 'observed_price': price, 'observed_at_ms': cutoff, 'exact_fill_assumed': False}
    return {**result, 'action': selected_direction, 'predicts_entry': True,
            'execution_signal': True, 'setup_ready': True, 'execution_supported': True,
            'selected_setup': 'pre_daily_chop_full_bar_confirmation',
            'reason': rule['status'], 'execution_condition': rule,
            'pre_daily_chop_confirmation': rule}
