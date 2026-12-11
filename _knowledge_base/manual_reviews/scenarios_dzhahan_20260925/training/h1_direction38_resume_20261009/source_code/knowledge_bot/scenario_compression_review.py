"""Source-bound selection of two closed D1 bars for author compression.

The ordinary four-bar observation is unchanged. This API validates one
explicitly reviewed market/bar pair and runs the existing geometric rule
with its reviewed window. It does not infer a universal two-bar minimum.
Source bytes must be verified by the caller, as for other author reviews.
"""
from copy import deepcopy
from math import isfinite
import re

from .prepare_market_training import DAY
from .scenario_author_compression import analyze_author_compression


SCHEMA = 'author_D1_two_bar_compression_review_v1'


def _number(value):
    try:
        return type(value) in (int, float) and isfinite(value) and value > 0
    except OverflowError:
        return False


def reviewed_compression_fact(review, bars, level, signal_daily_open, cutoff, *,
                              market_symbol=None, market_category=None):
    """Validate explicit two-bar supervision and return one D1 fact.

    ``bars`` must be the already closed signal-day prefix, ending at the
    reviewed signal day. Later bars cannot be substituted for this pair.
    The helper opens no source file and never accepts a scenario identifier.
    """
    if review is None:
        return None
    if not isinstance(review, dict) or review.get('schema') != SCHEMA:
        raise ValueError('invalid_compression_review_schema')
    if (review.get('confirmed') is not True or
            review.get('explicit_author_supervision') is not True):
        raise ValueError('compression_review_requires_explicit_author_confirmation')
    if (type(review.get('observation_window')) is not int or
            review['observation_window'] != 2):
        raise ValueError('compression_review_requires_explicit_two_bar_window')
    if (not isinstance(market_symbol, str) or not market_symbol.strip() or
            not isinstance(market_category, str) or not market_category.strip() or
            review.get('market_symbol') != market_symbol or
            review.get('market_category') != market_category):
        raise ValueError('compression_review_market_identity_mismatch')
    if (type(signal_daily_open) is not int or signal_daily_open < DAY or
            signal_daily_open % DAY or type(cutoff) is not int or
            cutoff < signal_daily_open + DAY):
        raise ValueError('compression_review_requires_closed_signal_D1')
    known = signal_daily_open + DAY
    if type(review.get('known_at_ms')) is not int or review['known_at_ms'] != known:
        raise ValueError('compression_review_must_be_known_at_D1_close')
    if not _number(level) or not _number(review.get('level')) or review['level'] != level:
        raise ValueError('compression_review_level_mismatch')
    source, digest, quote = (review.get(k) for k in ('source_ref', 'source_sha256', 'source_quote'))
    if (not isinstance(source, str) or not source.strip() or
            not isinstance(digest, str) or re.fullmatch(r'[0-9a-fA-F]{64}', digest) is None or
            not isinstance(quote, str) or not quote.strip()):
        raise ValueError('compression_review_requires_source_reference_SHA256_and_quote')
    side = review.get('supports_direction')
    if side not in ('long', 'short'):
        raise ValueError('compression_review_invalid_direction')
    reviewed = review.get('observed_daily_bars')
    if (not isinstance(bars, (list, tuple)) or len(bars) < 2 or
            not isinstance(reviewed, list) or len(reviewed) != 2):
        raise ValueError('compression_review_requires_exact_two_D1_bars')
    for offset, (bar, expected) in enumerate(zip(bars[-2:], reviewed)):
        opening = signal_daily_open - DAY + offset * DAY
        if not isinstance(bar, dict) or not isinstance(expected, dict):
            raise ValueError('compression_review_invalid_D1_bar')
        for candidate in (bar, expected):
            if (type(candidate.get('open_time_ms')) is not int or
                    type(candidate.get('close_time_ms')) is not int or
                    candidate['open_time_ms'] != opening or
                    candidate['close_time_ms'] != opening + DAY):
                raise ValueError('compression_review_D1_identity_mismatch')
            values = {key: candidate.get(key) for key in ('open', 'high', 'low', 'close')}
            if not all(_number(value) for value in values.values()):
                raise ValueError('compression_review_requires_finite_positive_OHLC')
            if (values['high'] < max(values['open'], values['close']) or
                    values['low'] > min(values['open'], values['close'])):
                raise ValueError('compression_review_invalid_OHLC_order')
        if any(expected[key] != bar[key] for key in ('open', 'high', 'low', 'close')):
            raise ValueError('compression_review_D1_OHLC_mismatch')
    geometry = analyze_author_compression(bars, level, observation_window=2)
    if not geometry['sides'][side]['confirmed']:
        raise ValueError('compression_review_direction_geometry_not_confirmed')
    return dict(prerequisite_id='D1.compression', direction=side, confirmed=True,
        known_at_ms=known, timeframe='D1', explicit_author_supervision=True,
        evidence=dict(review=deepcopy(review), observed_geometry=geometry,
            scope='exact_reviewed_market_two_closed_D1_and_level',
            observation_window_selected_by_author=True,
            universal_observation_window_changed=False,
            source_bytes_verification_required_by_caller=True,
            confirmation_does_not_grant_entry=True))
