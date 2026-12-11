"""A daily level in chop can be released only by a completed daily bar."""
from .false_breakout_context import qualifying_two_bar_return, separated_prebar, spans_level
from .prepare_market_training import DAY
from .scenario_breakout_state import replay_breakout_state
from .scenario_full_bar_confirmation import price_within_breakout_limit


def unresolved_daily_chop(daily, level, cutoff, *, hourly=(), minutes=(), price_event=None):
    """Only consecutive completed daily bars establish or clear daily chop."""
    closed = [b for b in daily if b['close_time_ms'] <= cutoff]
    touch_only = None
    for i in range(len(closed) - 1, -1, -1):
        bar = closed[i]
        if bar['open_time_ms'] % DAY or bar['close_time_ms'] != bar['open_time_ms'] + DAY:
            raise ValueError('invalid_daily_chop_history')
        if bar['low'] > level or bar['high'] < level or i == 0:
            break
        previous = closed[i-1]
        if (previous['close_time_ms'] != bar['open_time_ms']
                or previous['close_time_ms'] != previous['open_time_ms'] + DAY):
            raise ValueError('invalid_daily_chop_history')
        if not spans_level(previous, level):
            continue
        crossed = spans_level(bar, level)
        if crossed and any(qualifying_two_bar_return(closed, i-1, level, upper, end=i+1)
                           for upper in (True, False)):
            continue
        pair = dict(timeframe='D1', level=level,
                    crossing_bar_opens_ms=[previous['open_time_ms'], bar['open_time_ms']],
                    pair_known_at_ms=bar['close_time_ms'], last_checked_D1_close_ms=closed[-1]['close_time_ms'])
        if crossed:
            return pair
        touch_only = pair
    return touch_only


def _independent_breakout(base, daily, hourly, level, cutoff, chop):
    """Keep an existing aligned signal only with separate closed D1 evidence."""
    ledger = base.get('daily_prerequisite_ledger') or {}
    known = ledger.get('context_known_at_ms')
    if known != chop['last_checked_D1_close_ms'] or known != chop['pair_known_at_ms']:
        return None
    side = base['action']
    breakout = ledger.get('daily_body_breakout') or {}
    if not breakout.get('confirmed') or breakout['direction'] != side:
        return None
    closed = [bar for bar in daily if bar['close_time_ms'] <= known]
    if len(closed) < 3 or closed[-3]['close_time_ms'] != closed[-2]['open_time_ms']:
        return None
    first, middle, last = closed[-3:]
    sign = 1 if side == 'long' else -1
    condition = base.get('execution_condition') or {}
    if base['selected_setup'] == 'daily_breakout_continuation' and cutoff == known:
        compression = (ledger.get('compression') or {}).get('sides', {}).get(side, {})
        edge = 'low' if side == 'long' else 'high'
        # This specific uninterrupted approach has advancing extremes and
        # three directional bodies. Other compression patterns keep their own rules.
        if (compression.get('confirmed') and compression.get('terminal_body_breakout')
                and sign*first[edge] < sign*middle[edge] < sign*last[edge]
                and all(sign*(b['close']-b['open']) > 0 for b in (first, middle, last))
                and sign*first['close'] < sign*middle['close'] < sign*level):
            return dict(setup='compressed_D1_breakout_in_chop', direction=side,
                        approach_bar_opens_ms=[b['open_time_ms'] for b in (first, middle, last)],
                        extremes=[b[edge] for b in (first, middle, last)], close=last['close'],
                        known_at_ms=known, elevated_reversal_risk=True)
    distance = (ledger.get('near_level_close') or {}).get('distance_prior_ATR')
    if (distance is not None and 0 <= distance < 0.5
            and separated_prebar(closed, len(closed)-2, level) and spans_level(middle, level)
            and sign*(middle['open']-level) < 0 and sign*(middle['close']-level) < 0):
        confirmation = condition.get('confirmation_known_at_ms')
        current = condition.get('trigger') == 'full_closed_H1_ending_chop' and confirmation == cutoff
        returned = (base['selected_setup'] == 'full_bar_confirmation'
                    and condition.get('status') == 'observed_price_in_entry_zone'
                    and condition.get('trigger_met') is True
                    and type(confirmation) is int and known <= confirmation <= cutoff)
        if returned:
            # A later quote can use this exact H1 while the confirmed approach
            # is still active. A later crossing or a different H1 cannot inherit it.
            bar = next((b for b in hourly if b['close_time_ms'] == confirmation), None)
            returned = (bar is not None and not price_within_breakout_limit(bar['close'], level)
                        and replay_breakout_state(hourly, level, cutoff, known, side,
                            pullback_measure='body')['full_bar_confirmation_time_ms'] == confirmation)
        if current or returned:
            return dict(setup='failed_D1_rejection_then_near_close_beyond_level', direction=side,
                        false_breakout_open_ms=middle['open_time_ms'], next_D1_close=last['close'],
                        distance_prior_ATR=distance, known_at_ms=known)
    return None


def apply_daily_chop_guard(base, daily, level, cutoff, *, hourly=(), minutes=(), price_event=None,
                           conditional_local_level=False):
    chop = unresolved_daily_chop(daily, level, cutoff)
    if chop is None:
        return base
    if not base['execution_signal']:
        return {**base, 'daily_chop_observation': chop}
    independent = _independent_breakout(base, daily, hourly, level, cutoff, chop)
    if independent:
        condition = dict(base['execution_condition'])
        if condition.get('trigger') == 'full_closed_H1_ending_chop':
            condition['trigger'] = 'full_closed_H1'
        elif condition.get('status') == 'observed_price_in_entry_zone':
            condition['trigger'] = 'observed_return_after_full_H1'
        return {**base, 'selected_setup': independent['setup'], 'reason': independent['setup'],
                'daily_chop_guard': {**chop, 'active': True, 'independent_setup': independent},
                'execution_condition': condition}
    reason = 'await_full_D1_after_daily_chop'
    return {**base, 'action': 'wait', 'execution_signal': False, 'predicts_entry': False,
            'setup_ready': False, 'reason': reason,
            'daily_chop_guard': {**chop, 'blocked_setup': base['selected_setup'],
                                 'blocked_reason': base['reason'], 'blocked_direction': base['action']},
            'execution_condition': {**(base.get('execution_condition') or {}),
                                    'execution_signal': False, 'trigger': None, 'trigger_met': False,
                                    'setup_ready': False, 'status': reason}}
