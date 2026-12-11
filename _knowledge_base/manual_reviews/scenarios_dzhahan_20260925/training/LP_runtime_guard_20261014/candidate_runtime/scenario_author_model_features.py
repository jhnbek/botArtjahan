"""Versioned numerical model descriptors using the supplied author's ATR.

This is a new feature schema for a separate fit, not a replacement for frozen
models, prerequisite votes, compression detection, entry rules or labels.
The descriptor formulas retain their old meaning; prior-TR denominators are
replaced by the author ATR evaluated before the subject bar opens. The suffix
``_atr`` makes that migration visible. LP/chop geometry uses the author's
0.03% piercing boundary and causal prior-ATR scales.

Context D1 follows the latest closed day at the observation cutoff. It is
deliberately distinct from the signal-day-frozen rule ledger. Entry features
canonicalize SHORT prices only AFTER calculating ATR on positive market OHLC.
The thirteen trajectory descriptors keep the existing, already author-formula
H1 ATR conventions (including run-origin scales) without reinterpreting them.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_author_atr import closed_author_atr
from .scenario_author_piercing import classify_level_piercing
from .level_structure import StructureParams, level_events, chopping_runs
from .whole_approach_pipeline import EXTRA_NAMES, trajectory


CONTEXT_FEATURE_SCHEMA = 'closed_D1_H1_author_ATR5_LP_prebar_geometry_v3'
ENTRY_FEATURE_SCHEMA = 'closed_H1_author_ATR5_whole_approach_v3'
_SIDE_NAMES = (
    'false_breakout_one_bar', 'false_breakout_two_bar',
    'close_from_level_atr', 'close_hold_fraction_3', 'full_bar_beyond_level',
    'approach_fraction_4', 'extreme_progress_fraction_4',
    'approach_progress_4_atr', 'trend_8_atr', 'impulse_body_atr', 'rejection_wick_atr',
)
_CONTEXT_NAMES = tuple(f'{side}_{name}' for side in ('long', 'short')
                       for name in _SIDE_NAMES) + ('range_contraction_3_atr', 'current_chop')
CONTEXT_FEATURE_NAMES = tuple(f'{tf}_{name}' for tf in ('d1', 'h1')
                              for name in _CONTEXT_NAMES)
_ENTRY_BASE_NAMES = tuple(f'bar_{age}_{key}_from_level_atr'
                         for age in range(8) for key in ('open', 'high', 'low', 'close')) + (
    'signal_body_atr', 'signal_range_atr', 'signal_upper_wick_atr', 'signal_lower_wick_atr',
    'prior_close_change_3_atr', 'prior_close_change_8_atr', 'prior_mean_body_5_atr',
    'prior_mean_range_5_atr', 'prior_range_contraction', 'prior_wick_touch_fraction',
    'prior_range_cross_fraction', 'prior_body_cross_fraction', 'prior_consecutive_range_crosses',
    'prior_close_above_fraction',
)
ENTRY_FEATURE_NAMES = _ENTRY_BASE_NAMES + EXTRA_NAMES


def _positive(value):
    try:
        valid = type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('author_model_features_require_positive_finite_market_prices')
    return float(value)


def _time(value, interval):
    return type(value) is int and value >= 0 and value % interval == 0


def _history(bars, cutoff, interval, *, limit=80):
    # closed_prefix excludes future payloads before OHLC validation.
    observed = closed_prefix(bars, cutoff, interval, limit=limit)
    for bar in observed:
        if (not _time(bar.get('open_time_ms'), interval)
                or not _time(bar.get('close_time_ms'), interval)):
            raise ValueError('author_model_features_invalid_bar_timestamp')
        o, h, l, c = (_positive(bar.get(k)) for k in ('open', 'high', 'low', 'close'))
        if h < max(o, c) or l > min(o, c):
            raise ValueError('author_model_features_invalid_OHLC')
    return observed


def _checked(values, names):
    if tuple(values) != names:
        raise ValueError('author_model_features_schema_mismatch')
    if any(not math.isfinite(value) for value in values.values()):
        raise ValueError('author_model_features_nonfinite_arithmetic')
    return values


def _context_frame(bars, level, interval):
    # Every structural bar receives a scale known before that bar opens.
    # The first ten bars have no full warmup and cannot supply LP/chop events.
    scales = [None] * 10 + [closed_author_atr(bars[i-10:i], bars[i]['open_time_ms'],
                interval_ms=interval)['value'] for i in range(10, len(bars))]
    scale = scales[-1]
    observed = [SimpleNamespace(**{k: float(b[k]) for k in ('open','high','low','close')},
                                open_time=b['open_time_ms']) for b in bars]
    params = SimpleNamespace(**vars(StructureParams()), wick_piercing_classifier=
        lambda price, extreme, direction: classify_level_piercing(price, extreme, direction)['status'] == 'breakout')
    index = len(observed) - 1
    events = [e for e in level_events(observed, level, params, scales)
              if e['known_index'] == index and e['role'].startswith('false_breakout')]
    chop = any(run['indices'][-1] == index
               for run in chopping_runs(observed, level, params, scales))
    last, recent = observed[-1], observed[-4:]
    features = {}
    for side, sign, kind in (('long', 1, 'L'), ('short', -1, 'H')):
        roles = {e['role'] for e in events if e['kind'] == kind}
        closes = [b.close for b in recent]
        extremes = [b.low if sign == 1 else b.high for b in recent]
        approach = [sign * (value-level) <= 0 for value in closes]
        progress = [sign * (right-left) for left, right in zip(extremes, extremes[1:])]
        values = (
            float('false_breakout' in roles), float('false_breakout_two_bar' in roles),
            sign * (last.close-level) / scale,
            sum(sign * (b.close-level) > 0 for b in observed[-3:]) / 3,
            float(sign * ((last.low if sign == 1 else last.high)-level) > 0),
            sum(approach) / 4, sum(value > 0 for value in progress) / 3,
            sign * (closes[-1]-closes[0]) / scale if all(approach) else 0.,
            sign * (last.close-observed[-9].close) / scale,
            sign * (last.close-last.open) / scale,
            (min(last.open,last.close)-last.low if sign == 1
             else last.high-max(last.open,last.close)) / scale,
        )
        features.update((f'{side}_{name}', float(value)) for name, value in zip(_SIDE_NAMES, values))
    ranges = [b.high-b.low for b in observed]
    features['range_contraction_3_atr'] = (sum(ranges[-6:-3])-sum(ranges[-3:])) / (3*scale)
    features['current_chop'] = float(chop)
    return _checked(features, _CONTEXT_NAMES)


def context_features(daily, hourly, level, cutoff, signal):
    """Return 48 causal D1/H1 descriptors and the two actual closing times."""
    level = _positive(level)
    if not _time(cutoff, HOUR) or not _time(signal, DAY) or cutoff < signal+DAY:
        raise ValueError('context_state_precedes_closed_D1_or_invalid_boundary')
    daily_closed = _history(daily, cutoff//DAY*DAY, DAY)
    hourly_closed = _history(hourly, cutoff, HOUR)
    values = {f'{tf}_{name}': value
              for tf, bars, interval in (('d1', daily_closed, DAY), ('h1', hourly_closed, HOUR))
              for name, value in _context_frame(bars, level, interval).items()}
    return _checked(values, CONTEXT_FEATURE_NAMES), dict(
        daily_close_time_ms=daily_closed[-1]['close_time_ms'],
        hourly_close_time_ms=hourly_closed[-1]['close_time_ms'])


def _entry_base(bars, level, direction):
    source = closed_author_atr(bars[:-1], bars[-1]['open_time_ms'], interval_ms=HOUR)
    scale = source['value']
    # Do not send negative canonical prices to the market ATR validator.
    if direction == 'long':
        canonical = [{k: float(b[k]) for k in ('open','high','low','close')} for b in bars]
    else:
        canonical = [dict(open=-b['open'], high=-b['low'], low=-b['high'], close=-b['close']) for b in bars]
        level = -level
    values = {}
    for age in range(8):
        for key in ('open','high','low','close'):
            values[f'bar_{age}_{key}_from_level_atr'] = (canonical[-1-age][key]-level) / scale
    last = canonical[-1]
    ranges = [b['high']-b['low'] for b in canonical]
    bodies = [abs(b['close']-b['open']) for b in canonical]
    values.update(
        signal_body_atr=bodies[-1]/scale,
        signal_range_atr=ranges[-1]/scale,
        signal_upper_wick_atr=(last['high']-max(last['open'],last['close']))/scale,
        signal_lower_wick_atr=(min(last['open'],last['close'])-last['low'])/scale,
        prior_close_change_3_atr=(canonical[-2]['close']-canonical[-5]['close'])/scale,
        prior_close_change_8_atr=(canonical[-2]['close']-canonical[-9]['close'])/scale,
        prior_mean_body_5_atr=sum(bodies[-6:-1])/(5*scale),
        prior_mean_range_5_atr=sum(ranges[-6:-1])/(5*scale),
        prior_range_contraction=sum(ranges[-4:-1])/(3*scale),
    )
    prior = canonical[-9:-1]
    crosses = [b['high'] > level > b['low'] for b in prior]
    values['prior_wick_touch_fraction'] = sum(
        min(abs(b['high']-level),abs(b['low']-level)) <= .08*scale for b in prior)/8
    values['prior_range_cross_fraction'] = sum(crosses)/8
    values['prior_body_cross_fraction'] = sum(
        (b['open'] < level < b['close']) or (b['close'] < level < b['open']) for b in prior)/8
    run = best = 0
    for crossing in crosses:
        run = run+1 if crossing else 0
        best = max(best, run)
    values['prior_consecutive_range_crosses'] = float(best)
    values['prior_close_above_fraction'] = sum(b['close'] > level for b in prior)/8
    return _checked(values, _ENTRY_BASE_NAMES), source


def entry_features(hourly, level, cutoff, daily_close, direction):
    """Return 46 author-ATR base descriptors plus 13 existing trajectory values."""
    level = _positive(level)
    if direction not in ('long','short'):
        raise ValueError('author_model_features_invalid_entry_direction')
    if not _time(cutoff, HOUR) or not _time(daily_close, HOUR) or cutoff < daily_close:
        raise ValueError('author_model_features_invalid_entry_boundary')
    # Preserve the trajectory's full supplied history; only the base uses80.
    history = _history(hourly, cutoff, HOUR, limit=len(hourly))
    base, atr = _entry_base(history[-80:], level, direction)
    extra, audit = trajectory(history, level, cutoff, daily_close, direction)
    return _checked({**base, **extra}, ENTRY_FEATURE_NAMES), dict(
        **audit, feature_schema=ENTRY_FEATURE_SCHEMA, base_scale=atr,
        base_scale_frozen_before_subject_open_ms=history[-1]['open_time_ms'],
        canonicalization_after_positive_market_ATR=True,
        numerical_descriptors_are_not_prerequisite_votes=True)
