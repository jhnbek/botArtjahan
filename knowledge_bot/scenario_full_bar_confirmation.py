"""Separate entry setup: closed breakout, then a full H1 beyond the level.

No .5 ATR counterbar, candle colour, or previous chop is required. The setup
must be selected independently; this module does not choose which strategy to
use. A close-time research signal is not an assumed fill or an order.
"""
from __future__ import annotations

import math
from decimal import Decimal

from .prepare_market_training import HOUR, closed_prefix

SETUP = 'closed_h1_confirmation'
MAX_ENTRY_FRACTION = .003


def price_within_breakout_limit(price, level):
    distance = abs(price - level) / level
    if math.isclose(distance, MAX_ENTRY_FRACTION, rel_tol=0., abs_tol=1e-14):
        # Compare quoted decimals at the edge, including the exact 0.3% price.
        line = Decimal(str(level))
        return abs(Decimal(str(price)) - line) <= line * Decimal(str(MAX_ENTRY_FRACTION))
    return distance < MAX_ENTRY_FRACTION


def confirmation_price_in_zone(price, level, sign):
    near_edge = level + sign*level*.002
    return sign*(price-near_edge) >= 0 and price_within_breakout_limit(price, level)


def evaluate_full_bar_confirmation(bars, level, cutoff, daily_close, direction, *, level_bounds=None):
    if direction not in ('long', 'short'):
        raise ValueError('invalid_confirmation_direction')
    if (type(cutoff) is not int or type(daily_close) is not int or cutoff < daily_close
            or cutoff % HOUR or daily_close % HOUR):
        raise ValueError('invalid_confirmation_boundary')
    if isinstance(level, bool) or not isinstance(level, (int, float)) or not math.isfinite(level) or level <= 0:
        raise ValueError('invalid_confirmation_level')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in bounds)
            or not bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_confirmation_level_bounds')
    lower, upper = bounds
    h = closed_prefix(bars, cutoff, HOUR, limit=len(bars))
    for b in h:
        if (any(isinstance(b[k], bool) or not isinstance(b[k], (int, float)) or not math.isfinite(b[k]) or b[k] <= 0
                for k in ('open', 'high', 'low', 'close'))
                or b['high'] < max(b['open'], b['close']) or b['low'] > min(b['open'], b['close'])):
            raise ValueError('invalid_confirmation_closed_OHLC')
    boundary = upper if direction == 'long' else lower
    sign = 1 if direction == 'long' else -1
    pending = None
    active = None
    events = []
    for i in range(1, len(h)):
        b, previous = h[i], h[i-1]
        if b['open_time_ms'] < daily_close:
            continue
        previous_side = sign*(previous['close']-boundary)
        side = sign*(b['close']-boundary)
        crosses = previous_side <= 0 and side > 0
        beyond = b['low'] > upper if direction == 'long' else b['high'] < lower
        if side <= 0:
            # Conservative research invalidation, not a new author-labelled exit.
            active = None
        if crosses:
            # Even a gap bar entirely beyond the line is the breakout bar;
            # confirmation must be a distinct later bar in this setup.
            pending = dict(breakout_bar_open_time_ms=b['open_time_ms'],
                           breakout_known_at_ms=b['close_time_ms'])
        elif pending is not None and side <= 0:
            pending = None
        elif pending is not None and beyond:
            events.append(dict(**pending, confirmation_bar_open_time_ms=b['open_time_ms'],
                               known_at_ms=b['close_time_ms'], observed_close=b['close'],
                               confirming_bar_colour='red' if b['close'] < b['open'] else
                               'green' if b['close'] > b['open'] else 'doji'))
            active = events[-1]
            pending = None
    event = events[-1] if events and events[-1]['known_at_ms'] == cutoff else None
    return dict(entry_setup=SETUP, direction=direction, decision_time_ms=cutoff,
                level=level, level_bounds=[lower, upper],
                blocked=event is None,
                status='closed_full_bar_confirmation_now' if event else
                'waiting_for_full_bar_confirmation' if pending else 'waiting_for_closed_breakout',
                confirmation_event=event, pending_breakout=pending, confirmed_events=events,
                active_confirmation=active,
                waiting_invalidation='closed_H1_returns_to_or_behind_level_band_edge',
                waiting_invalidation_is_research_convention=True,
                raw_model_score_required=False, counterbar_half_ATR_required=False,
                candle_colour_required=False, chop_required=False,
                trigger_kind='closed_h1_confirmation', exact_fill_assumed=False,
                research_only=True, automatic_order_execution_allowed=False)


def evaluate_confirmation_execution(state, *, policy='immediate_close', price_event=None):
    """Separate setup confirmation from an optional observed-price entry.

    The optional proximity band is 0.2--0.3 percent of the supplied level,
    never ATR. A quote in that band establishes a research trigger, not a fill.
    A fresh closed-H1 snapshot is required at each subsequent hour. Waiting
    duration and trading/order lifecycle are intentionally not inferred.
    """
    if policy not in ('immediate_close', 'wait_for_level_proximity'):
        raise ValueError('unknown_confirmation_execution_policy')
    current, active = state['confirmation_event'], state['active_confirmation']
    cutoff = state['decision_time_ms']
    if policy == 'immediate_close':
        if price_event is not None:
            raise ValueError('immediate_confirmation_uses_closed_bar')
        return dict(trigger_met=current is not None, setup_confirmed=current is not None,
                    status='confirmation_close_signal' if current else 'waiting_for_confirmation',
                    confirmation_known_at_ms=current['known_at_ms'] if current else None,
                    observed_price=current['observed_close'] if current else None,
                    observed_at_ms=cutoff if current else None, entry_zone=None,
                    policy=policy, exact_fill_assumed=False, automatic_order_execution_allowed=False)
    sign = 1 if state['direction'] == 'long' else -1
    level = state['level']
    prices = sorted(level*(1+sign*f) for f in (.002, MAX_ENTRY_FRACTION))
    zone = dict(lower=prices[0], upper=prices[1],
                min_distance_fraction=.002, max_distance_fraction=.003)
    if price_event is not None:
        if not isinstance(price_event, dict) or set(price_event) != {'price', 'observed_at_ms'}:
            raise ValueError('invalid_confirmation_price_event_schema')
        price, observed = price_event['price'], price_event['observed_at_ms']
        if (type(observed) is not int or not cutoff <= observed < cutoff+HOUR
                or isinstance(price, bool) or not isinstance(price, (int, float))
                or not math.isfinite(price) or price <= 0):
            raise ValueError('invalid_causal_confirmation_price_event')
        source = 'observed_price_event'
    elif current is not None:
        price, observed, source = current['observed_close'], cutoff, 'confirmed_H1_close'
    else:
        price, observed, source = None, None, None
    hit = active is not None and price is not None and confirmation_price_in_zone(price, level, sign)
    return dict(trigger_met=hit, setup_confirmed=active is not None,
                status='observed_price_in_entry_zone' if hit else
                'waiting_for_level_proximity' if active else 'waiting_for_confirmation',
                confirmation_known_at_ms=active['known_at_ms'] if active else None,
                observed_price=price, observed_at_ms=observed, observation_source=source,
                entry_zone=zone, policy=policy, timeout_rule_specified=False,
                exact_fill_assumed=False, automatic_order_execution_allowed=False)
