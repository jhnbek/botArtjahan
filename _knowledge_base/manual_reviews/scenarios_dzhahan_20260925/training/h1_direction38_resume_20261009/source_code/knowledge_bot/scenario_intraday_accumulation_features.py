"""Causal OHLC descriptions, not an accumulation classifier or author thresholds.

Five/eight-hour windows and prior 14-H1 mean True Range are observation
conventions only. The ATR here is a descriptive scale, not the trading ATR.
Only the completed signal D1 and preceding H1 history are inspected.
"""
from datetime import datetime, timezone
from math import isfinite
from statistics import mean

from .prepare_market_training import DAY, HOUR, closed_prefix


def _utc(value):
    return datetime.fromtimestamp(value / 1000, timezone.utc).isoformat().replace('+00:00', 'Z')


def describe_intraday_accumulation(hourly, signal_daily_open, cutoff, *, window_sizes=(5, 8)):
    if (type(signal_daily_open) is not int or signal_daily_open < 0 or signal_daily_open % DAY
            or type(cutoff) is not int or cutoff < signal_daily_open + DAY):
        raise ValueError('intraday_features_require_closed_D1')
    if (not window_sizes or any(type(n) is not int or not 2 <= n <= 24 for n in window_sizes)
            or len(set(window_sizes)) != len(window_sizes)):
        raise ValueError('invalid_intraday_observation_windows')
    known = signal_daily_open + DAY
    # Filter future bars before reading their OHLC, regardless of later cutoff.
    history = closed_prefix(hourly, known, HOUR, limit=80)
    for bar in history:
        if any(type(bar[k]) is not int or bar[k] % HOUR for k in ('open_time_ms', 'close_time_ms')):
            raise ValueError('intraday_features_require_exact_H1_boundaries')
        if any(isinstance(bar[k], bool) or not isinstance(bar[k], (int, float))
               or not isfinite(bar[k]) or bar[k] <= 0 for k in ('open', 'high', 'low', 'close')):
            raise ValueError('intraday_features_invalid_OHLC')
        if bar['high'] < max(bar['open'], bar['close']) or bar['low'] > min(bar['open'], bar['close']):
            raise ValueError('intraday_features_invalid_OHLC')
    start = next((i for i, b in enumerate(history) if b['open_time_ms'] == signal_daily_open), None)
    if start is None or len(history) - start != 24:
        raise ValueError('intraday_features_require_exactly_24_signal_H1')
    if start < max(15, max(window_sizes)):
        raise ValueError('intraday_features_insufficient_prior_history')
    daily = history[start:]
    change = daily[-1]['close'] - daily[0]['open']
    sign = 1 if change > 0 else -1 if change < 0 else 0
    ranges = [b['high'] - b['low'] for b in history]

    def atr_at(index):
        return mean(max(history[j]['high'] - history[j]['low'],
                        abs(history[j]['high'] - history[j-1]['close']),
                        abs(history[j]['low'] - history[j-1]['close']))
                    for j in range(index-14, index))

    def bounds(bars):
        first, last = bars[0]['open_time_ms'], bars[-1]['close_time_ms']
        return dict(start_ms=first, end_ms_exclusive=last,
                    start_utc=_utc(first), end_utc_exclusive=_utc(last))

    windows = []
    for size in window_sizes:
        for index in range(start, len(history)-size+1):
            bars = history[index:index+size]
            high, low = max(b['high'] for b in bars), min(b['low'] for b in bars)
            span = high-low
            net = bars[-1]['close']-bars[0]['open']
            body_path = sum(abs(b['close']-b['open']) for b in bars)
            overlaps = []
            for a, b in zip(bars, bars[1:]):
                denominator = min(a['high']-a['low'], b['high']-b['low'])
                overlap = max(0., min(a['high'], b['high'])-max(a['low'], b['low']))
                overlaps.append(overlap/denominator if denominator > 0 else None)
            prior = mean(ranges[index-size:index])
            atr = atr_at(index)
            features = dict(
                union_range_over_prior_H1_ATR14=span/atr if atr > 0 else None,
                net_drift_over_range=sign*net/span if span > 0 and sign else None,
                absolute_net_drift_over_range=abs(net)/span if span > 0 else None,
                body_efficiency=abs(net)/body_path if body_path > 0 else None,
                mean_adjacent_overlap_over_smaller_range=(mean(overlaps) if all(v is not None for v in overlaps) else None),
                common_intersection_over_union_range=(max(0., min(b['high'] for b in bars)-max(b['low'] for b in bars))/span if span > 0 else None),
                mean_H1_range_over_mean_prior_N_range=mean(ranges[index:index+size])/prior if prior > 0 else None)
            windows.append(dict(**bounds(bars), size_H1=size, **features,
                missing_features=[key for key, value in features.items() if value is None],
                zero_range_adjacent_pairs=sum(v is None for v in overlaps),
                bullish_bodies=sum(b['close'] > b['open'] for b in bars),
                bearish_bodies=sum(b['close'] < b['open'] for b in bars),
                doji_bodies=sum(b['close'] == b['open'] for b in bars),
                with_D1_direction_bodies=sum(sign*(b['close']-b['open']) > 0 for b in bars),
                against_D1_direction_bodies=sum(sign*(b['close']-b['open']) < 0 for b in bars)))

    suffix_start = len(history)
    while suffix_start > start and sign*(history[suffix_start-1]['close']-history[suffix_start-1]['open']) > 0:
        suffix_start -= 1
    suffix = history[suffix_start:]
    suffix_scale = atr_at(suffix_start) if suffix else None
    movement = sign*(suffix[-1]['close']-suffix[0]['open']) if suffix else None
    scaled_movement = movement/suffix_scale if suffix_scale and suffix_scale > 0 else None
    return dict(schema='intraday_accumulation_descriptions_v1', **bounds(daily),
        known_at_ms=known, complete_closed_H1_count=24,
        daily_direction='long' if sign > 0 else 'short' if sign < 0 else None,
        windows=windows, observation_window_sizes=list(window_sizes),
        window_sizes_are_author_thresholds=False,
        net_drift_convention='positive_in_signal_D1_direction; flat_D1_is_missing',
        ATR_convention='mean_14_prior_H1_true_ranges_excluding_window_or_suffix; descriptive_not_execution_ATR',
        final_directional_body_suffix=dict(**(bounds(suffix) if suffix else {}),
            duration_H1=len(suffix), net_movement_over_prior_ATR14=scaled_movement,
            missing_features=['net_movement_over_prior_ATR14'] if scaled_movement is None else [],
            convention='strict_same_direction_bodies; doji_or_opposite_body_ends_suffix; within_signal_D1_only'),
        accumulation_confirmed=None, reason='detector_not_validated',
        research_only=True, automatic_order_execution_allowed=False)
