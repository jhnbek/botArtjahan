# SPDX-License-Identifier: MPL-2.0
# Derived from the ATR Pine v4 script, Copyright (c) dmdman.
# This Source Code Form is subject to the terms of the Mozilla Public License,
# v. 2.0. If a copy of the MPL was not distributed with this file, You can
# obtain one at https://mozilla.org/MPL/2.0/.
"""Causal port of the author's supplied ATR: five High-Low ranges, 50–150% filter.

The value belongs to the LAST CLOSED bar, as in the existing project H1 API.
It is not the live indicator value on the next unfinished bar. Prices and
timestamps of unfinished bars cannot contribute to the calculation. No stop
multiplier, trading threshold, rounding or order execution is included.

Ten consecutive closed positive-range bars make the Pine rolling means and
prior-slot filters independent of earlier ``var``/``na`` initialization.
Shorter histories and zero ranges explicitly abstain; the original stateful
zero-range/startup behavior is not replaced with an invented fallback.
"""
from __future__ import annotations

import math


METHOD = 'author_pine_5_150_50_last_closed_bar_v1'
SOURCE_PATH = ('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/'
               'context_and_signal_resume_20261008/author_ATR_Tradingview.txt')
SOURCE_SHA256 = 'ffad76a1d327e0d4e19f44f4b304f05cac88ff844cde1e9eef8e479da4d01512'
REQUIRED_CLOSED_BARS = 10


def _integer_time(value):
    return type(value) is int and value >= 0


def _valid_price(value):
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def closed_author_atr(bars, cutoff, *, interval_ms):
    """Evaluate the supplied Pine defaults at the bar closing exactly at cutoff.

    ``bars`` is an ordered iterable of OHLC dictionaries with integer epoch-ms
    open/close timestamps. The last ten eligible bars must be consecutive and
    have ``interval_ms`` duration. Extra older bars need not be loaded. Future
    rows need a valid close timestamp for exclusion; their OHLC is not read.
    Returned slots retain repeated source bars exactly as the Pine loop does.

    Raises ValueError for insufficient or invalid closed history, a non-bar
    boundary, zero ranges or nonfinite calculation. Inputs are never modified.
    """
    if not _integer_time(cutoff):
        raise ValueError('author_ATR_invalid_cutoff')
    if type(interval_ms) is not int or interval_ms <= 0:
        raise ValueError('author_ATR_invalid_interval')
    history = []
    for bar in bars:
        if not isinstance(bar, dict) or not _integer_time(bar.get('close_time_ms')):
            raise ValueError('author_ATR_invalid_close_timestamp')
        if bar['close_time_ms'] <= cutoff:
            history.append(bar)
    history = history[-REQUIRED_CLOSED_BARS:]
    if len(history) != REQUIRED_CLOSED_BARS or history[-1]['close_time_ms'] != cutoff:
        raise ValueError('author_ATR_requires_ten_closed_bars_ending_at_cutoff')
    if any(not _integer_time(bar.get('open_time_ms'))
           or bar['close_time_ms'] != bar['open_time_ms'] + interval_ms for bar in history):
        raise ValueError('author_ATR_interval_mismatch')
    if any(left['close_time_ms'] != right['open_time_ms'] for left, right in zip(history, history[1:])):
        raise ValueError('author_ATR_history_gap_or_order')
    ranges = []
    for bar in history:
        if any(not _valid_price(bar.get(key)) for key in ('open', 'high', 'low', 'close')):
            raise ValueError('author_ATR_invalid_closed_price')
        if bar['low'] > min(bar['open'], bar['close']) or bar['high'] < max(bar['open'], bar['close']):
            raise ValueError('author_ATR_invalid_closed_OHLC')
        width = bar['high'] - bar['low']
        if width <= 0:
            raise ValueError('author_ATR_zero_range_requires_stateful_Pine_startup')
        ranges.append(width)
    raw = {i: sum(ranges[i - 4:i + 1]) / 5 for i in range(4, 10)}
    if not all(math.isfinite(value) and value > 0 for value in raw.values()):
        raise ValueError('author_ATR_nonfinite_calculation')
    passing = {i: .5 * raw[i] <= ranges[i] <= 1.5 * raw[i] for i in range(4, 10)}
    if not passing[8]:
        # Pine leaves atr1 equal to the inclusive sum1 when cdn1[1] fails.
        nominal = selected = list(range(5, 10))
        branch = 'previous_filter_failed_use_current_raw_mean'
    else:
        nominal = list(range(8, 3, -1))
        # Pine offset i2 descends toward 1: chronologically search newer bars.
        selected = [next(j for j in range(i, 9) if passing[j]) for i in nominal]
        branch = 'previous_filter_passed_use_prior_slots_with_replacement'
    value = sum(ranges[i] for i in selected) / 5
    if not math.isfinite(value) or value <= 0:
        raise ValueError('author_ATR_nonfinite_calculation')
    slots = [dict(slot=number, nominal_bar_open_time_ms=history[nom]['open_time_ms'],
                  selected_bar_open_time_ms=history[chosen]['open_time_ms'],
                  selected_bar_close_time_ms=history[chosen]['close_time_ms'],
                  range=ranges[chosen], replacement=chosen != nom,
                  selected_bar_filter_passed=passing[chosen])
             for number, (nom, chosen) in enumerate(zip(nominal, selected), 1)]
    return dict(method=METHOD, value=value, interval_ms=interval_ms,
        timeframe={3_600_000: '1H', 86_400_000: '1D'}.get(interval_ms, f'{interval_ms}ms'),
        as_of_close_time_ms=cutoff, evaluated_bar_open_time_ms=history[-1]['open_time_ms'],
        evaluation='last_closed_bar_not_next_unfinished_bar',
        period=5, filter_lower=.5, filter_upper=1.5, filter_enabled=True,
        branch=branch, raw_last_five_mean=raw[9], slots=slots,
        selected_bar_open_times_ms=[history[i]['open_time_ms'] for i in selected],
        selected_bar_ranges=[ranges[i] for i in selected],
        source_history_open_times_ms=[bar['open_time_ms'] for bar in history],
        filter_observations=[dict(bar_open_time_ms=history[i]['open_time_ms'],
            range=ranges[i], own_five_range_mean=raw[i], passed=passing[i]) for i in range(4, 10)],
        source=dict(path=SOURCE_PATH, sha256=SOURCE_SHA256, author='dmdman',
                    license='MPL-2.0', kind='author_supplied_Pine_v4_defaults'),
        positive_warmup=dict(required_closed_bars=REQUIRED_CLOSED_BARS, used_closed_bars=len(history),
            consecutive=True, all_ranges_positive=True, startup_or_zero_range_fallback_supported=False),
        unrounded_value=True, stop_multiplier_applied=False)
