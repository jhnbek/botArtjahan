"""Symmetric, causal approach / pullback / post-chop retouch observations.

The 2026-09-29 author clarification permits an opposite-colour H1 >= .5 ATR
after an extended approach, or a new contact after chop ended on the approach
side. An armed trigger is not an execution. H1 ranges never locate an intrabar
fill or order a touch and pullback inside the same hour.
"""
from __future__ import annotations

import math

from .prepare_market_training import HOUR, closed_prefix
from .scenario_hourly_atr import closed_hourly_atr

RULE_VERSION = 'symmetric_half_atr_pullback_and_post_chop_touch_v1'


def replay_breakout_state(bars, level, cutoff, daily_close, direction, *, pullback_measure):
    if direction not in ('long', 'short') or pullback_measure not in ('range', 'body'):
        raise ValueError('invalid_breakout_side_or_pullback_measure')
    if isinstance(level, bool) or not isinstance(level, (int, float)) or not math.isfinite(level) or level <= 0:
        raise ValueError('invalid_breakout_level')
    if type(daily_close) is not int or type(cutoff) is not int or cutoff < daily_close:
        raise ValueError('invalid_breakout_confirmation_time')
    h = closed_prefix(bars, cutoff, HOUR, limit=len(bars))
    closed_hourly_atr(h, cutoff)  # validate the last closed OHLC, too
    sign = 1 if direction == 'long' else -1
    origin = None
    peak = None
    first = None
    extended = False
    pullback = None
    chop = False
    chop_end = None
    full_confirmation = None
    repeat_armed = False
    last_contact = None
    events = []
    for i in range(10, len(h)):
        b, previous = h[i], h[i-1]
        atr = closed_hourly_atr(h[max(0, i-10):i], b['open_time_ms'])['value']
        if origin is None and sign*(previous['close']-level) < 0:
            # Observable anchor, not a hindsight rectangle or claimed exact
            # accumulation boundary. Its uncertainty is explicit in the output.
            origin = dict(price=previous['close'], time_ms=previous['close_time_ms'], atr=atr,
                          established_by='available_closed_price')
            peak = sign*previous['close']
        incoming = (b['high'] < level if sign == 1 else b['low'] > level)
        contact = b['low'] <= level <= b['high']
        cross_from_incoming = sign*(previous['close']-level) < 0 and (
            b['high'] >= level if sign == 1 else b['low'] <= level)
        active = b['open_time_ms'] >= daily_close
        prior_distance = sign*(level-origin['price'])/origin['atr'] if origin else None
        prior_progress = (peak-sign*origin['price'])/origin['atr'] if origin else 0.
        opposite = sign*(b['close']-b['open']) < 0
        magnitude = (b['high']-b['low']) if pullback_measure == 'range' else abs(b['close']-b['open'])
        qualifies = opposite and (magnitude >= .5*atr or math.isclose(magnitude, .5*atr, rel_tol=1e-12))
        if incoming:
            full_confirmation = None

        # A bar's completed pullback cannot authorize its own earlier touch.
        # Save eligibility using only the state preceding this whole bar.
        if active and cross_from_incoming:
            eligible = (pullback is not None or repeat_armed) and (not chop or pullback is not None)
            if first is None:
                extended = prior_distance is not None and prior_distance >= 1.
                first = dict(bar_open_time_ms=b['open_time_ms'], known_at_ms=b['close_time_ms'],
                             origin=dict(origin) if origin else None,
                             initial_distance_atr=prior_distance,
                             skipped=extended and not eligible)
                events.append(dict(event='first_contact_observed', **first))
            else:
                events.append(dict(event='later_contact_observed', bar_open_time_ms=b['open_time_ms'],
                                   known_at_ms=b['close_time_ms'], qualified_before_bar=eligible,
                                   exact_intrabar_time_unknown=True))
            last_contact = b['close_time_ms']
            repeat_armed = False

        if active and first is not None and b['open_time_ms'] > first['bar_open_time_ms']:
            if contact:
                chop = True
                repeat_armed = False
                chop_end = None
                pullback = None
                full_confirmation = None
            elif incoming and chop:
                chop = False
                repeat_armed = True
                chop_end = b['close_time_ms']
                events.append(dict(event='chop_ended_on_approach_side', known_at_ms=chop_end))
            elif not contact and chop:
                # Existing KB/author full-bar confirmation (including #311).
                # This is a different allowed setup from retouch from the
                # approach side. Merely following a PN first break with an
                # above-level bar, without a chop, does not activate it.
                full_confirmation = b['close_time_ms']
                events.append(dict(event='chop_ended_with_full_bar_confirmation',
                                   known_at_ms=full_confirmation))
                chop = False

        if qualifies:
            if active and (extended or (prior_distance is not None and prior_distance >= 1. and prior_progress >= 1.)):
                pullback = dict(known_at_ms=b['close_time_ms'], bar_open_time_ms=b['open_time_ms'],
                                magnitude_atr=magnitude/atr, atr_at_bar_open=atr,
                                measure=pullback_measure)
                if active:
                    events.append(dict(event='qualifying_opposite_bar', **pullback))
            if first is None and sign*(b['close']-level) < 0:
                # A new approach anchor cannot inherit a pullback belonging
                # to an older run. Keep permission only when this very bar
                # qualified after enough progress from the previous anchor.
                if pullback is not None and pullback['known_at_ms'] != b['close_time_ms']:
                    pullback = None
                origin = dict(price=b['close'], time_ms=b['close_time_ms'],
                              atr=closed_hourly_atr(h[max(0, i-9):i+1], b['close_time_ms'])['value'],
                              established_by='opposite_bar_half_atr')
                peak = sign*b['close']
        elif first is None and origin and sign*(b['close']-origin['price']) < 0:
            # Moving the anchor farther from the level cannot manufacture the
            # forbidden small residual. A small counterbar toward the origin
            # never resets an advancing approach to a later, nearer price.
            pullback = None
            origin = dict(price=b['close'], time_ms=b['close_time_ms'],
                          atr=closed_hourly_atr(h[max(0, i-9):i+1], b['close_time_ms'])['value'],
                          established_by='new_observed_approach_extreme')
            peak = sign*b['close']
        if origin:
            peak = max(peak, sign*b['close'])

    distance = sign*(level-origin['price'])/origin['atr'] if origin else None
    incoming_now = sign*(h[-1]['close']-level) < 0
    extended_pending = (extended if first is not None else incoming_now and distance is not None and distance >= 1.)
    released = pullback is not None or repeat_armed or full_confirmation is not None
    blocked = (chop and pullback is None) or (extended_pending and not released)
    status = ('waiting_for_chop_end' if chop and pullback is None else
              'repeat_touch_armed' if repeat_armed and incoming_now else
              'pullback_breakout_armed' if pullback is not None and incoming_now else
              'closed_full_bar_confirmation' if full_confirmation is not None else
              'skip_extended_first_breakout' if blocked else
              'author_interval_unspecified' if distance is not None and .5 <= distance < 1. else
              'no_extended_approach_restriction')
    return dict(rule_version=RULE_VERSION, direction=direction, level=level,
                decision_time_ms=cutoff, blocked=blocked, status=status,
                approach_origin=origin, initial_distance_atr=distance,
                first_contact=first, qualifying_pullback=pullback,
                chop_active=chop, chop_end_time_ms=chop_end,
                full_bar_confirmation_time_ms=full_confirmation,
                repeat_touch_armed=repeat_armed and incoming_now,
                trigger_armed=incoming_now and not blocked,
                last_contact_known_at_ms=last_contact, events=events,
                pullback_measure=pullback_measure, pullback_threshold_atr=.5,
                extended_threshold_atr=1., origin_is_exact_author_accumulation_boundary=False,
                exact_intrabar_execution_known=False)


def observe_trigger(state, *, previous_price, price, observed_at_ms):
    """Observe an actual chronological price event, not an unfinished H1 high."""
    if (type(observed_at_ms) is not int or not state['decision_time_ms'] <= observed_at_ms < state['decision_time_ms']+HOUR
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0
                   for v in (previous_price, price))):
        raise ValueError('invalid_causal_price_event')
    sign = 1 if state['direction'] == 'long' else -1
    touched = sign*(previous_price-state['level']) < 0 <= sign*(price-state['level'])
    return dict(trigger_met=state['trigger_armed'] and touched,
                observed_at_ms=observed_at_ms, observed_price=price,
                exact_level_fill_assumed=False, automatic_order_execution_allowed=False)
