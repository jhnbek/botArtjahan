"""Explicit execution choice after H1 confirmation; no inferred policy selector.

The author may choose immediate confirmation or an observed 0.2--0.3% return.
That choice is an input policy, not a scenario ID or a model prediction. The
existing candidate and its default decisions remain reproducible. The new
policy never treats readiness, a future candle low, or an ATR quote as a fill.
"""
from __future__ import annotations

import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_entry_execution import _event
from .scenario_entry_revision import predict_entry_revision
from .scenario_setup_expiry import apply_setup_expiry


POLICIES = ('at_confirmation', 'after_full_H1_zone')
ZONE_MIN = 0.002
ZONE_MAX = 0.003


def _apply_confirmation_zone_policy(base, hourly, level, cutoff, signal_daily_open, *,
                                   entry_policy='at_confirmation', level_bounds=None,
                                   price_event=None):
    """Execute a selected D1 continuation according to an explicit policy.

    The zone choice requires a closed complete H1 first, then a current price
    inside the signed zone. Subsequent closed-D1-branch invalidation is retained
    from the existing candidate; this wrapper cannot revive a cancelled branch.
    A caller selecting another setup keeps that setup's existing execution.
    """
    if entry_policy not in POLICIES:
        raise ValueError('invalid_confirmation_entry_policy')
    event = _event(price_event, cutoff)
    policy = dict(version='explicit_closed_H1_zone_execution_v1',
                  entry_policy=entry_policy, applies=False,
                  automatic_policy_selection_validated=False,
                  policy_source='explicit_caller_choice',
                  exact_fill_assumed=False, automatic_order_execution_allowed=False)
    result = {**base, 'confirmation_zone_policy': policy,
              'automatic_order_execution_allowed': False}
    if entry_policy == 'at_confirmation':
        return result
    condition = base.get('execution_condition') or {}
    if (base.get('selected_setup') != 'daily_breakout_continuation'
            or not condition.get('applies') or not condition.get('setup_ready')):
        return result
    side = base['predicted_direction']
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY or side not in ('long', 'short')):
        raise ValueError('invalid_confirmation_zone_time_or_direction')
    if (isinstance(level, bool) or not isinstance(level, (int, float))
            or not math.isfinite(level) or level <= 0):
        raise ValueError('invalid_confirmation_zone_level')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or any(isinstance(x, bool) or not isinstance(x, (int, float))
                   or not math.isfinite(x) or x <= 0 for x in bounds)
            or not bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_confirmation_zone_bounds')
    sign = 1 if side == 'long' else -1
    zone = sorted((level * (1 + sign * ZONE_MIN), level * (1 + sign * ZONE_MAX)))
    known_at = condition.get('full_H1_known_at_ms')
    policy.update(applies=True, direction=side, zone=zone,
                  zone_fraction=[ZONE_MIN, ZONE_MAX], confirmation_known_at_ms=known_at,
                  qualifying_half_ATR_body_required=False, execution_signal=False,
                  trigger=None, status='wait_closed_full_H1_before_zone')

    def decision(signal):
        return {**result, 'action': side if signal else 'wait',
                'execution_signal': signal, 'predicts_entry': signal,
                'selected_setup': 'confirmed_H1_zone_entry',
                'reason': policy['status'], 'execution_condition': dict(policy)}

    if known_at is None:
        return decision(False)
    if (type(known_at) is not int or known_at % HOUR
            or not signal_daily_open + DAY <= known_at <= cutoff):
        raise ValueError('invalid_confirmation_zone_known_at')
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    bar = next((b for b in h if b['close_time_ms'] == known_at), None)
    if bar is None:
        raise ValueError('confirmation_zone_closed_H1_missing')
    if (any(isinstance(bar[k], bool) or not isinstance(bar[k], (int, float))
            or not math.isfinite(bar[k]) or bar[k] <= 0
            for k in ('open', 'high', 'low', 'close'))
            or bar['low'] > min(bar['open'], bar['close'])
            or bar['high'] < max(bar['open'], bar['close'])):
        raise ValueError('invalid_confirmation_zone_closed_OHLC')
    if not (bar['low'] > bounds[1] if side == 'long' else bar['high'] < bounds[0]):
        raise ValueError('confirmation_zone_H1_not_fully_beyond_level')
    # At a boundary, the last closed H1 close is an available observation.
    # Inside the next H1 only the supplied quote may authorize execution.
    price = h[-1]['close'] if event is None else event['price']
    observed_at = cutoff if event is None else event['observed_at_ms']
    distance = sign * (price / level - 1)
    inside = ((distance >= ZONE_MIN or math.isclose(distance, ZONE_MIN, abs_tol=1e-12))
              and (distance <= ZONE_MAX or math.isclose(distance, ZONE_MAX, abs_tol=1e-12)))
    policy.update(observed_price=price, observed_at_ms=observed_at,
                  distance_fraction=distance, execution_signal=inside,
                  status='observed_zone_after_closed_full_H1' if inside else 'wait_observed_zone_after_full_H1',
                  trigger='observed_zone_after_closed_full_H1' if inside else None)
    return decision(inside)


def apply_confirmation_zone_policy(base, hourly, level, cutoff, signal_daily_open, *,
                                   entry_policy='at_confirmation', level_bounds=None,
                                   price_event=None):
    """Apply execution preference and the shared D1 scenario lifetime.

    D1 scenarios form at the signal candle's close. H1 confirmation, proximity
    and ATR observations cannot move that timestamp or extend its deadline.
    """
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY):
        raise ValueError('invalid_confirmation_policy_scenario_time')
    event = _event(price_event, cutoff)
    result = _apply_confirmation_zone_policy(base, hourly, level, cutoff, signal_daily_open,
        entry_policy=entry_policy, level_bounds=level_bounds, price_event=price_event)
    return apply_setup_expiry(result, setup_known_at_ms=signal_daily_open+DAY,
        observed_at_ms=cutoff if event is None else event['observed_at_ms'])


def predict_with_confirmation_zone_policy(daily, hourly, level, cutoff, signal_daily_open,
                                          model, *, entry_policy='at_confirmation',
                                          level_bounds=None, price_event=None, daily_scale_method='legacy_prior_TR14'):
    base = predict_entry_revision(daily, hourly, level, cutoff, signal_daily_open, model,
                                 level_bounds=level_bounds, price_event=price_event, daily_scale_method=daily_scale_method)
    return apply_confirmation_zone_policy(base, hourly, level, cutoff, signal_daily_open,
        entry_policy=entry_policy, level_bounds=level_bounds, price_event=price_event)
