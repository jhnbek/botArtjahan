"""One source-bound D1 rounding premise, without a numerical shape detector.

The twenty closed bars bind the reviewed market context. Twenty is an
engineering identity window, not an author-defined detection threshold.
Source bytes/quote must be verified by the caller, as for compression reviews.
No scenario identifier, action, model feature, or entry permission is inferred.
"""
from copy import deepcopy
from math import isfinite
import re

from .prepare_market_training import DAY


SCHEMA = 'author_D1_rounding_context_v1'
BINDING_BAR_COUNT = 20
FACT_ID = 'D1.parabolic_rounding'


def _number(value):
    try:
        return type(value) in (int, float) and isfinite(value) and value > 0
    except OverflowError:
        return False


def _bar(bar, opening):
    if (not isinstance(bar, dict) or
            type(bar.get('open_time_ms')) is not int or
            type(bar.get('close_time_ms')) is not int or
            bar['open_time_ms'] != opening or
            bar['close_time_ms'] != opening + DAY):
        raise ValueError('rounding_review_D1_identity_mismatch')
    values = [bar.get(key) for key in ('open', 'high', 'low', 'close')]
    if not all(_number(value) for value in values):
        raise ValueError('rounding_review_requires_finite_positive_OHLC')
    op, high, low, close = values
    if high < max(op, close) or low > min(op, close):
        raise ValueError('rounding_review_invalid_OHLC_order')
    return values


def reviewed_rounding_fact(review, bars, level, signal_daily_open, cutoff, *,
                           market_symbol=None, market_category=None):
    """Return one explicitly reviewed rounding fact or None without a review.

    ``bars`` is the closed signal-day prefix. Its last twenty exact OHLC bars
    must match the immutable review; an entry-day or later bar is rejected.
    Invalid supervision raises ValueError, never a guessed directional vote.
    Rounding may be distinct from compression when the author lists both;
    count_prerequisites deduplicates repeated FACT_ID records into one vote.
    """
    if review is None:
        return None
    if not isinstance(review, dict) or review.get('schema') != SCHEMA:
        raise ValueError('invalid_rounding_review_schema')
    if (review.get('confirmed') is not True or
            review.get('explicit_author_supervision') is not True):
        raise ValueError('rounding_review_requires_explicit_author_confirmation')
    if (not isinstance(market_symbol, str) or not market_symbol.strip() or
            not isinstance(market_category, str) or not market_category.strip() or
            review.get('market_symbol') != market_symbol or
            review.get('market_category') != market_category):
        raise ValueError('rounding_review_market_identity_mismatch')
    if (type(signal_daily_open) is not int or
            signal_daily_open < (BINDING_BAR_COUNT - 1) * DAY or
            signal_daily_open % DAY or type(cutoff) is not int or
            cutoff < signal_daily_open + DAY):
        raise ValueError('rounding_review_requires_closed_signal_D1')
    known = signal_daily_open + DAY
    if type(review.get('known_at_ms')) is not int or review['known_at_ms'] != known:
        raise ValueError('rounding_review_must_be_known_at_D1_close')
    if not _number(level) or not _number(review.get('level')) or review['level'] != level:
        raise ValueError('rounding_review_level_mismatch')
    source, digest, quote = (review.get(k) for k in
                             ('source_ref', 'source_sha256', 'source_quote'))
    if (not isinstance(source, str) or not source.strip() or
            not isinstance(digest, str) or re.fullmatch(r'[0-9a-fA-F]{64}', digest) is None or
            not isinstance(quote, str) or not quote.strip()):
        raise ValueError('rounding_review_requires_source_reference_SHA256_and_quote')
    side = review.get('supports_direction')
    if side not in ('long', 'short'):
        raise ValueError('rounding_review_invalid_direction')
    observed = review.get('binding_daily_bars')
    if (type(review.get('binding_bar_count')) is not int or
            review['binding_bar_count'] != BINDING_BAR_COUNT or
            not isinstance(observed, list) or len(observed) != BINDING_BAR_COUNT or
            not isinstance(bars, (list, tuple)) or len(bars) < BINDING_BAR_COUNT):
        raise ValueError('rounding_review_requires_twenty_bound_D1_bars')
    # Inspect prefix timestamps, not future OHLC: this is a closed-prefix API.
    previous = None
    for bar in bars:
        if not isinstance(bar, dict):
            raise ValueError('rounding_review_invalid_closed_prefix')
        opening, closing = bar.get('open_time_ms'), bar.get('close_time_ms')
        if (type(opening) is not int or type(closing) is not int or opening < 0 or
                opening % DAY or closing != opening + DAY or closing > known or
                (previous is not None and opening <= previous)):
            raise ValueError('rounding_review_invalid_closed_prefix')
        previous = opening
    for offset, (bar, expected) in enumerate(zip(bars[-BINDING_BAR_COUNT:], observed)):
        opening = signal_daily_open - (BINDING_BAR_COUNT - 1 - offset) * DAY
        if _bar(bar, opening) != _bar(expected, opening):
            raise ValueError('rounding_review_D1_OHLC_mismatch')
    if _bar(review.get('signal_daily_bar'), signal_daily_open) != _bar(bars[-1], signal_daily_open):
        raise ValueError('rounding_review_signal_D1_OHLC_mismatch')
    return dict(prerequisite_id=FACT_ID, direction=side, confirmed=True,
        known_at_ms=known, timeframe='D1', explicit_author_supervision=True,
        evidence=dict(review=deepcopy(review),
            scope='exact_reviewed_market_twenty_closed_D1_and_level',
            binding_window_is_identity_only=True,
            automatic_rounding_detector_implemented=False,
            numeric_curvature_threshold_created=False,
            distinct_from_compression_when_explicitly_reviewed=True,
            source_bytes_verification_required_by_caller=True,
            confirmation_does_not_grant_entry=True))
