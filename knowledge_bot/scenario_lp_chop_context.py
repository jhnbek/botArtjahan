"""Closed-market LP/chop observations, not an automatic entry-family selector.

The candidate is the opposite of the unique original D1 false-breakout SIDE.
Several LP events supporting that same side do not make it ambiguous. The
existing return-side cancellation and chop detector are measured separately;
neither proves no reaction, a nearby retest, or permission to reverse.

No scenario identity, annotation, review, model prediction or chosen direction
is accepted. Callers must separately resolve D1 direction and all entry-policy
obligations. In particular a discharged prior-ATR/chop restriction can still
have an outstanding confirmation-zone obligation. Nothing here clears it.
"""
from __future__ import annotations

from copy import deepcopy
import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_author_atr import METHOD as AUTHOR_ATR_METHOD, closed_author_atr
from .scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from .scenario_breakout_state import replay_breakout_state
from .scenario_entry_execution import _event
from .scenario_prior_atr_chop import assess_prior_atr_chop
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS


SCHEMA = 'closed_market_LP_chop_context_v1'
QUOTE_SCHEMA = 'observed_quote_against_closed_H1_author_ATR_v1'
_OHLC = ('open', 'high', 'low', 'close')
_LP_CODES = ('false_breakout', 'false_breakout_two_bar')


def _time(value):
    return type(value) is int and value >= 0


def _price(value):
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def _closed(bars, cutoff, interval, *, limit=None):
    """Exclude future bars before accessing their open timestamp or OHLC."""
    observed = []
    for bar in bars:
        if not isinstance(bar, dict) or not _time(bar.get('close_time_ms')):
            raise ValueError('LP_chop_invalid_close_timestamp')
        if bar['close_time_ms'] > cutoff:
            continue
        observed.append(bar)
    if limit is not None:
        observed = observed[-limit:]
    for bar in observed:
        if (not _time(bar.get('open_time_ms')) or bar['open_time_ms'] % interval
                or bar['close_time_ms'] != bar['open_time_ms']+interval
                or not all(_price(bar.get(key)) for key in _OHLC)
                or bar['high'] < max(bar['open'], bar['close'])
                or bar['low'] > min(bar['open'], bar['close'])):
            raise ValueError('LP_chop_invalid_closed_bar')
    return [{key: bar[key] for key in ('open_time_ms', 'close_time_ms', *_OHLC)}
            for bar in closed_prefix(observed, cutoff, interval, limit=len(observed))]


def _expiry(permission, observed_at):
    deadline = permission+SCENARIO_LIFETIME_MS
    return dict(setup_known_at_ms=permission, deadline_ms=deadline,
        lifetime_ms=SCENARIO_LIFETIME_MS, observed_at_ms=observed_at,
        expired=observed_at >= deadline, remaining_ms=max(0, deadline-observed_at),
        informational_only=True, clock_reset=False)


def _observation(bar, **extra):
    return dict(bar_open_time_ms=bar['open_time_ms'], known_at_ms=bar['close_time_ms'],
                close=bar['close'], **extra)


def observe_lp_chop_context(daily, hourly, level, cutoff, signal_daily_open, *,
                            level_bounds=None):
    """Measure an original closed D1 and every available closed H1 through cutoff.

    Daily geometry uses the same last-80-D1 prefix as the existing D1 rule,
    frozen at the original daily close. The H1 sequence must include that
    boundary and every following closed hour. Future OHLC is never inspected.

    The first post-D1 contact comes from the existing breakout-state replay.
    That replay never resets its first contact: its first later range contact
    is exactly the first closed-prefix observation of chop. We retain this
    event even after a whole H1 ends chop. Only an event strictly before the
    original 30h deadline gets the within-lifetime latch. Later observations
    remain measurements and cannot extend the lifetime or authorize an entry.
    """
    if (not _time(cutoff) or cutoff % HOUR or not _time(signal_daily_open)
            or signal_daily_open % DAY or cutoff < signal_daily_open+DAY):
        raise ValueError('LP_chop_requires_original_closed_D1_and_H1_boundary')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _price(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_price(value) for value in bounds)
            or not bounds[0] <= level <= bounds[1]):
        raise ValueError('LP_chop_invalid_level_or_bounds')
    permission = signal_daily_open+DAY
    d = _closed(daily, permission, DAY, limit=80)
    h = _closed(hourly, cutoff, HOUR)
    if d[-1]['open_time_ms'] != signal_daily_open:
        raise ValueError('LP_chop_original_D1_unavailable')
    # The observed sequence and ATR must also exist at the original D1 close;
    # merely supplying sufficient bars shortly before a later cutoff is not enough.
    closed_prefix(h, permission, HOUR, limit=len(h))
    post = [bar for bar in h if bar['open_time_ms'] >= permission]
    geometry = analyze_prerequisites_with_author_atr(d, level)
    events = {side: [deepcopy(event) for event in geometry['evidence'][side]
                     if event['code'] in _LP_CODES] for side in ('long', 'short')}
    sides = [side for side in ('long', 'short') if events[side]]
    atr = closed_author_atr(h, cutoff, interval_ms=HOUR)
    result = dict(schema=SCHEMA, status='no_unique_closed_D1_LP_side',
        level=level, level_bounds=list(bounds), cutoff_ms=cutoff,
        signal_daily_open_time_ms=signal_daily_open, original_D1_close_time_ms=permission,
        signal_daily_bar=deepcopy(d[-1]), observed_closed_H1_count=len(post),
        D1_geometry=dict(frozen_at_ms=permission, **deepcopy(geometry)),
        D1_LP_events=events, D1_LP_sides=sides,
        original_LP_direction=None, opposite_breakout_direction=None,
        original_LP_return_lost=None, first_return_side_loss=None,
        first_equal_close_at_level=None, first_strict_close_beyond_line=None,
        first_strict_close_beyond_band=None, first_contact=None,
        first_post_D1_chop=None, first_post_D1_chop_known_at_ms=None,
        chop_latched_within_original_D1_lifetime=False, current_breakout_state=None,
        current_closed_H1_author_ATR=atr, prior_ATR_chop=None,
        expiry_information=_expiry(permission, cutoff),
        no_reaction_classification='UNKNOWN', nearby_retest_classification='UNKNOWN',
        measurement_only=True, authorizes_entry=False, adds_direction_votes=False,
        original_LP_return_loss_is_research_cancellation_not_no_reaction_proof=True,
        preserves_all_external_direction_and_entry_policy_obligations=True,
        automatic_order_execution_allowed=False, intrabar_event_time_or_fill_inferred=False)
    if len(sides) != 1:
        return result

    original = sides[0]
    candidate = 'short' if original == 'long' else 'long'
    sign = 1 if original == 'long' else -1
    edge = bounds[0] if candidate == 'short' else bounds[1]
    result.update(status='observed_unique_D1_LP_side', original_LP_direction=original,
                  opposite_breakout_direction=candidate, original_LP_return_lost=False)
    for bar in post:
        signed_close = sign*(bar['close']-level)
        if signed_close <= 0 and result['first_return_side_loss'] is None:
            result['original_LP_return_lost'] = True
            result['first_return_side_loss'] = _observation(bar,
                at_level_equality=signed_close == 0,
                criterion='LP_sign_times_closed_price_minus_level_lte_zero')
        for condition, key in (
                (signed_close == 0, 'first_equal_close_at_level'),
                (signed_close < 0, 'first_strict_close_beyond_line'),
                (-sign*(bar['close']-edge) > 0, 'first_strict_close_beyond_band')):
            if condition and result[key] is None:
                result[key] = _observation(bar)

    state = replay_breakout_state(h, level, cutoff, permission, candidate, pullback_measure='body')
    first = state['first_contact']
    result.update(first_contact=deepcopy(first), current_breakout_state=state,
        prior_ATR_chop=assess_prior_atr_chop(h, level, cutoff, signal_daily_open,
                                            candidate, level_bounds=bounds))
    later_contact = next((bar for bar in post if first is not None
        and bar['open_time_ms'] > first['bar_open_time_ms']
        and bar['low'] <= level <= bar['high']), None)
    if later_contact is not None:
        known = later_contact['close_time_ms']
        latched = known < permission+SCENARIO_LIFETIME_MS
        result.update(first_post_D1_chop_known_at_ms=known,
            chop_latched_within_original_D1_lifetime=latched,
            first_post_D1_chop=_observation(later_contact, first_contact=deepcopy(first),
                criterion='existing_first_contact_then_later_closed_range_contact',
                range_low=later_contact['low'], range_high=later_contact['high'],
                latched_within_original_D1_lifetime=latched,
                exact_intrabar_time_unknown=True))
    return result


def compare_observed_ATR_quote(context, price_event):
    """Compare a current observed quote with the last CLOSED H1 author ATR.

    These are numerical measurements, not combined eligibility. The threshold
    can be met without chop, against a D1 majority, during a pending zone, or
    after expiry; none authorizes entry. Missing quote/unknown candidate gives
    None rather than an inferred fill from a closed or future bar's extrema.
    """
    if not isinstance(context, dict) or context.get('schema') != SCHEMA:
        raise ValueError('LP_chop_quote_requires_observed_context')
    cutoff = context.get('cutoff_ms')
    permission = context.get('original_D1_close_time_ms')
    signal = context.get('signal_daily_open_time_ms')
    level, bounds = context.get('level'), context.get('level_bounds')
    atr = context.get('current_closed_H1_author_ATR')
    original, candidate = context.get('original_LP_direction'), context.get('opposite_breakout_direction')
    if (not _time(cutoff) or cutoff % HOUR or not _time(signal) or signal % DAY
            or permission != signal+DAY or cutoff < permission
            or not _price(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_price(value) for value in bounds) or not bounds[0] <= level <= bounds[1]
            or not isinstance(atr, dict) or atr.get('method') != AUTHOR_ATR_METHOD
            or atr.get('as_of_close_time_ms') != cutoff or atr.get('interval_ms') != HOUR
            or not _price(atr.get('value'))
            or context.get('measurement_only') is not True or context.get('authorizes_entry') is not False
            or context.get('expiry_information') != _expiry(permission, cutoff)):
        raise ValueError('LP_chop_quote_invalid_context_or_ATR_boundary')
    if (original, candidate) not in ((None, None), ('long', 'short'), ('short', 'long')):
        raise ValueError('LP_chop_quote_invalid_opposite_direction')
    event = _event(price_event, cutoff)
    observed_at = cutoff if event is None else event['observed_at_ms']
    result = dict(schema=QUOTE_SCHEMA,
        status='missing_observed_quote' if event is None else 'unknown_candidate_direction',
        context_schema=SCHEMA, cutoff_ms=cutoff, observed_at_ms=observed_at,
        original_D1_close_time_ms=permission, level=level, level_bounds=list(bounds),
        opposite_breakout_direction=candidate, observed_price=None if event is None else event['price'],
        H1_ATR=atr['value'], H1_ATR_known_at_ms=cutoff, H1_ATR_method=atr['method'],
        signed_distance=None, distance_H1_ATR=None, threshold_price=None,
        threshold_met=None, band_held=None, expiry_information=_expiry(permission, observed_at),
        measurement_only=True, authorizes_entry=False, exact_fill_assumed=False,
        automatic_order_execution_allowed=False)
    if event is None or candidate is None:
        return result
    sign = 1 if candidate == 'long' else -1
    distance = sign*(event['price']-level)
    ratio = distance/atr['value']
    threshold = level+sign*atr['value']
    if not all(math.isfinite(value) for value in (distance, ratio, threshold)):
        raise ValueError('LP_chop_quote_nonfinite_measurement')
    edge = bounds[1] if candidate == 'long' else bounds[0]
    return {**result, 'status': 'observed_quote_compared', 'signed_distance': distance,
        'distance_H1_ATR': ratio, 'threshold_price': threshold,
        'threshold_met': distance >= atr['value'] or math.isclose(distance, atr['value'], rel_tol=1e-12),
        'band_held': sign*(event['price']-edge) > 0}
