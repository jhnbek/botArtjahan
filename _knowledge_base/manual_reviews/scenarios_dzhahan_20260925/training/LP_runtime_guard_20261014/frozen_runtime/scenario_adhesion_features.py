"""Causal, relative OHLC descriptions for researching H1 level adhesion.

These features are not an adhesion detector. Two to 24 selected H1 bars and
the preceding 8/24-bar references are observation conventions, not author
thresholds. No entry, direction, accumulation or adhesion label is inferred.
"""
from collections.abc import Mapping
from math import isfinite
from statistics import mean, median

from .prepare_market_training import HOUR


SCHEMA = 'causal_h1_adhesion_features_v1'
_OHLC = ('open', 'high', 'low', 'close')


def _positive_number(value):
    try:
        return (not isinstance(value, bool) and isinstance(value, (int, float))
                and isfinite(value) and value > 0)
    except OverflowError:
        return False


def describe_adhesion_window(hourly, level, start_ms, end_ms, *, cutoff=None):
    """Describe one exact closed H1 window and its preceding 24 H1 bars.

    Input order need not be chronological. Duplicate timestamps, missing bars
    and invalid OHLC in the required interval raise ValueError. Rows outside
    that interval are excluded by their opening timestamp before their OHLC
    or closing timestamp is inspected. A later cutoff never exposes later bars.

    Zero denominators return None, with paths in ``missing_features``. Adjacent
    overlap uses the smaller bar range; its mean includes defined pairs only,
    and the number of unavailable pairs is reported separately. The away wick
    is upper for a body wholly above the level, lower for one wholly below,
    and the larger wick for a body crossing or touching the level. This is a
    symmetric descriptive convention, not a rule about acceptable wicks.
    """
    if (type(start_ms) is not int or type(end_ms) is not int
            or start_ms < 24 * HOUR or start_ms % HOUR or end_ms % HOUR
            or not 2 <= (end_ms - start_ms) // HOUR <= 24):
        raise ValueError('adhesion_features_require_exact_2_to_24_H1_window')
    cutoff = end_ms if cutoff is None else cutoff
    if type(cutoff) is not int or cutoff < end_ms:
        raise ValueError('adhesion_features_require_closed_window')
    if not _positive_number(level):
        raise ValueError('adhesion_features_invalid_level')

    required_start = start_ms - 24 * HOUR
    by_open = {}
    for bar in hourly:
        if not isinstance(bar, Mapping) or type(bar.get('open_time_ms')) is not int:
            raise ValueError('adhesion_features_invalid_open_timestamp')
        opened = bar['open_time_ms']
        # This filter must precede all price and close-time access.
        if opened < required_start or opened >= end_ms:
            continue
        if opened % HOUR or type(bar.get('close_time_ms')) is not int:
            raise ValueError('adhesion_features_require_exact_H1_boundaries')
        if bar['close_time_ms'] != opened + HOUR:
            raise ValueError('adhesion_features_require_exact_H1_boundaries')
        if opened in by_open:
            raise ValueError('adhesion_features_duplicate_H1')
        if 'closed' in bar and bar['closed'] is not True:
            raise ValueError('adhesion_features_unclosed_H1')
        if any(not _positive_number(bar.get(key)) for key in _OHLC):
            raise ValueError('adhesion_features_invalid_OHLC')
        if not bar['low'] <= min(bar['open'], bar['close']) <= max(bar['open'], bar['close']) <= bar['high']:
            raise ValueError('adhesion_features_invalid_OHLC')
        # Copy only evidence actually consumed. Unrelated feed metadata is not
        # a feature, and changes to it must not alter these descriptions.
        by_open[opened] = dict(open_time_ms=opened, close_time_ms=opened + HOUR,
                               **{key: bar[key] for key in _OHLC}, closed=True)
    expected = list(range(required_start, end_ms, HOUR))
    if set(by_open) != set(expected):
        raise ValueError('adhesion_features_require_contiguous_prior24_and_window')
    history = [by_open[opened] for opened in expected]
    past, selected = history[:24], history[24:]
    missing = []

    def ratio(numerator, denominator, path):
        if denominator == 0:
            missing.append(path)
            return None
        result = numerator / denominator
        if not isfinite(result):
            missing.append(path)
            return None
        return result

    reference = {
        str(n): dict(median_range=median(b['high'] - b['low'] for b in past[-n:]),
                     median_body=median(abs(b['close'] - b['open']) for b in past[-n:]))
        for n in (8, 24)
    }
    r24, b24 = reference['24']['median_range'], reference['24']['median_body']
    prior8_span = max(b['high'] for b in past[-8:]) - min(b['low'] for b in past[-8:])
    ranges = [b['high'] - b['low'] for b in selected]
    bodies = [abs(b['close'] - b['open']) for b in selected]
    rows = []
    for index, (bar, width, body) in enumerate(zip(selected, ranges, bodies)):
        body_low, body_high = min(bar['open'], bar['close']), max(bar['open'], bar['close'])
        upper, lower = bar['high'] - body_high, body_low - bar['low']
        away = upper if body_low > level else lower if body_high < level else max(upper, lower)
        prefix = f'selected_bars[{index}].'
        rows.append(dict(**bar, range=width, body=body,
            range_over_prior24_median=ratio(width, r24, prefix + 'range_over_prior24_median'),
            body_over_prior24_median=ratio(body, b24, prefix + 'body_over_prior24_median'),
            body_fraction_of_range=ratio(body, width, prefix + 'body_fraction_of_range'),
            upper_wick=upper, lower_wick=lower, max_wick=max(upper, lower), away_wick=away,
            upper_wick_over_prior24_range=ratio(upper, r24, prefix + 'upper_wick_over_prior24_range'),
            lower_wick_over_prior24_range=ratio(lower, r24, prefix + 'lower_wick_over_prior24_range'),
            max_wick_over_prior24_range=ratio(max(upper, lower), r24, prefix + 'max_wick_over_prior24_range'),
            away_wick_over_prior24_range=ratio(away, r24, prefix + 'away_wick_over_prior24_range'),
            close_distance_percent=ratio(abs(bar['close'] - level) * 100, level,
                                         prefix + 'close_distance_percent'),
            close_distance_over_prior24_range=ratio(abs(bar['close'] - level), r24,
                                                     prefix + 'close_distance_over_prior24_range'),
            level_contact=bar['low'] <= level <= bar['high'],
            upper_wick_false_breakout_geometry=bar['open'] < level < bar['high'] and bar['close'] < level,
            lower_wick_false_breakout_geometry=bar['open'] > level > bar['low'] and bar['close'] > level))

    overlaps = [ratio(max(0., min(a['high'], b['high']) - max(a['low'], b['low'])),
                      min(a['high'] - a['low'], b['high'] - b['low']),
                      f'adjacent_overlap_fractions[{index}]')
                for index, (a, b) in enumerate(zip(selected, selected[1:]))]
    valid_overlaps = [value for value in overlaps if value is not None]
    consecutive = [ratio(current, previous, f'consecutive_range_ratios[{index}]')
                   for index, (previous, current) in enumerate(zip(ranges, ranges[1:]))]
    valid_consecutive = [value for value in consecutive if value is not None]
    span = max(b['high'] for b in selected) - min(b['low'] for b in selected)
    body_span = max(max(b['open'], b['close']) for b in selected) - min(min(b['open'], b['close']) for b in selected)
    numeric = dict(
        median_range_over_prior24=(median(ranges), r24),
        median_body_over_prior24=(median(bodies), b24),
        max_range_over_prior24=(max(ranges), r24),
        max_body_over_prior24=(max(bodies), b24),
        range_span_over_prior24=(span, r24),
        body_envelope_over_prior24_range=(body_span, r24),
        close_span_over_prior24_range=(max(b['close'] for b in selected) - min(b['close'] for b in selected), r24),
        absolute_net_displacement_over_prior24_range=(abs(selected[-1]['close'] - selected[0]['open']), r24),
        range_span_over_prior8_span=(span, prior8_span),
        body_envelope_over_prior8_span=(body_span, prior8_span),
        max_close_distance_over_prior24_range=(max(abs(b['close'] - level) for b in selected), r24),
        max_away_wick_over_prior24_range=(max(b['away_wick'] for b in rows), r24),
        max_wick_over_prior24_range=(max(b['max_wick'] for b in rows), r24),
        max_range_over_window_median=(max(ranges), median(ranges)),
        last_range_over_previous_window_median=(ranges[-1], median(ranges[:-1])),
        max_close_distance_percent=(max(abs(b['close'] - level) for b in selected) * 100, level))
    stats = {key: ratio(a, b, 'statistics.' + key) for key, (a, b) in numeric.items()}
    stats['mean_adjacent_overlap_fraction'] = mean(valid_overlaps) if valid_overlaps else None
    if not valid_overlaps:
        missing.append('statistics.mean_adjacent_overlap_fraction')
    stats['max_consecutive_range_ratio'] = max(valid_consecutive) if valid_consecutive else None
    if not valid_consecutive:
        missing.append('statistics.max_consecutive_range_ratio')
    stats['contact_count'] = sum(bar['level_contact'] for bar in rows)
    return dict(schema=SCHEMA, start_ms=start_ms, known_at_ms=end_ms, level=level,
        selected_bar_count=len(rows), reference_windows=reference,
        prior24_bars=past, selected_bars=rows, statistics=stats,
        adjacent_overlap_fractions=overlaps, zero_range_adjacent_pairs=sum(v is None for v in overlaps),
        consecutive_range_ratios=consecutive,
        zero_range_previous_bars=sum(value is None for value in consecutive),
        missing_features=sorted(set(missing)), research_only=True, adhesion_confirmed=None,
        automatic_order_execution_allowed=False,
        references_are_observation_conventions_not_author_thresholds=True,
        overlap_mean_convention='mean_of_defined_pairs; zero_range_pairs_are_reported_missing',
        consecutive_range_convention='next_range_divided_by_previous_range; max_of_defined_pairs',
        away_wick_convention='upper_if_entire_body_above_level; lower_if_below; max_if_body_touches_or_crosses',
        reason='descriptive_features_only_detector_not_validated')
