"""Ordinary breakout entry prices use the open session and the last completed D1."""

from .prepare_market_training import DAY
from .scenario_author_piercing import classify_level_piercing
from .scenario_breakout_state import replay_breakout_state
from .scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from .scenario_full_bar_confirmation import MAX_ENTRY_FRACTION, price_within_breakout_limit

BREAKOUT_SETUPS = frozenset({
    'short_approach_first_breakout', 'learned_incoming_breakout', 'breakout_after_half_ATR_body',
    'full_bar_confirmation', 'daily_breakout_continuation', 'confirmed_H1_zone_entry',
    'post_chop_retouch', 'post_chop_full_bar_confirmation', 'pre_daily_chop_full_bar_confirmation',
    'retained_D1_chop_breakout', 'no_reaction_breakout',
    'compressed_D1_breakout_in_chop', 'failed_D1_rejection_then_near_close_beyond_level',
})


def quote_beyond_breakout(price, level, boundary, side):
    beyond_band = price > boundary if side == 'long' else price < boundary
    return beyond_band and classify_level_piercing(level, price, side)['breakout_confirmed']


def apply_intraday_breakout(base, hourly, level, cutoff, signal_open, *, level_bounds=None, price_event=None):
    """Observe a fresh crossing or a return after an already established distant full H1."""
    if base.get('selected_setup') != 'daily_breakout_continuation':
        return apply_observed_intraday_crossing(base, hourly, level, cutoff, signal_open,
            level_bounds=level_bounds, price_event=price_event)
    if (base.get('reason') != 'wait_full_H1_or_one_H1_ATR' or base.get('action') != 'wait'
            or base.get('execution_signal') or base.get('duplicate_signal_suppressed')
            or not (base.get('setup_expiry') or {}).get('active')):
        return base
    condition = base.get('execution_condition') or {}
    known = condition.get('full_H1_known_at_ms')
    if (not condition.get('applies') or not condition.get('setup_ready') or known is None
            or base.get('chosen_direction') not in (None, condition['direction'])):
        return base
    if price_event is not None and not price_within_breakout_limit(price_event['price'], level):
        return base
    confirmation = next(b for b in reversed(hourly) if b['close_time_ms'] == known)
    if price_within_breakout_limit(confirmation['close'], level):
        return base
    returned = apply_confirmation_zone_policy(base, hourly, level, cutoff, signal_open,
        entry_policy='after_full_H1_zone', level_bounds=level_bounds, price_event=price_event)
    if not returned['execution_signal']:
        return base
    for key in ('execution_condition', 'confirmation_zone_policy'):
        returned[key] = {**returned[key], 'policy_source':'author_distant_full_H1_return'}
    return returned


def apply_observed_intraday_crossing(base, hourly, level, cutoff, signal_open, *, level_bounds=None, price_event=None):
    """A ready approach may cross on a quote before an H1 or the current D1 closes."""
    side = base.get('predicted_direction')
    if (base.get('selected_setup') != 'learned_incoming_breakout'
            or base.get('reason') != 'joint_model_entry_readiness' or side not in ('long', 'short')
            or base.get('chosen_direction') not in (None, side)
            or (base.get('prerequisite_majority_guard') or {}).get('blocked_existing_signal')
            or not (base.get('setup_expiry') or {}).get('active') or base.get('duplicate_signal_suppressed')
            or not price_event or 'previous_price' not in price_event):
        return base
    bounds = level_bounds or (level, level)
    boundary = bounds[1] if side == 'long' else bounds[0]
    previous, price = price_event['previous_price'], price_event['price']
    if not quote_beyond_breakout(price, level, boundary, side) or quote_beyond_breakout(previous, level, boundary, side):
        return base
    session = signal_open + DAY
    if cutoff < session:
        return base
    state = replay_breakout_state(hourly, level, cutoff, session, side, pullback_measure='body')
    if state['blocked'] or not state['trigger_armed']:
        return base
    condition = dict(trigger='observed_intraday_breakout', trigger_met=True, execution_signal=True,
                     observed_price=price, observed_at_ms=price_event['observed_at_ms'],
                     previous_price=previous, direction=side, exact_fill_assumed=False)
    return {**base, 'action': side, 'execution_signal': True, 'predicts_entry': True,
            'execution_supported': True, 'reason': condition['trigger'], 'execution_condition': condition}


def apply_breakout_entry_distance(base, hourly, level, cutoff, *, price_event=None):
    """A trigger and an admissible entry price must both be present at the observation."""
    if not base.get('execution_signal') or base.get('selected_setup') not in BREAKOUT_SETUPS:
        return base
    if price_event is not None:
        price, at = price_event['price'], price_event['observed_at_ms']
    else:
        # All earlier layers validate the closed H1 history. A pending quote is
        # never replaced with a future high/low or an older confirmation price.
        price = next(b['close'] for b in reversed(hourly) if b['close_time_ms'] == cutoff)
        at = cutoff
    distance = abs(price - level) / level
    if price_within_breakout_limit(price, level):
        return base
    condition = dict(trigger=None, trigger_met=False, execution_signal=False, setup_confirmed=True,
                     status='breakout_entry_too_far_from_level', direction=base['action'],
                     observed_price=price, observed_at_ms=at, distance_fraction=distance,
                     max_distance_fraction=MAX_ENTRY_FRACTION, confirmed_trigger=base.get('execution_condition'),
                     exact_fill_assumed=False, automatic_order_execution_allowed=False)
    return {**base, 'action': 'wait', 'predicts_entry': False, 'execution_signal': False,
            'reason': condition['status'], 'execution_condition': condition, 'breakout_entry_distance': condition}
