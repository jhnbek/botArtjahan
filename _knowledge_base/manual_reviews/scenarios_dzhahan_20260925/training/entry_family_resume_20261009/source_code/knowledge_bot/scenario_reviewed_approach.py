"""One source-bound author observation of a long uninterrupted D1 approach.

This accepts explicit supervision for a particular market, closed daily bar
and level. It does not infer how long or uninterrupted a movement was. The
caller verifies the referenced source bytes and obtains current false-breakout
events from the D1 geometry, tagging each event with its observed direction.
"""
from copy import deepcopy
from math import isfinite
import re

from .prepare_market_training import DAY


SCHEMA = 'author_uninterrupted_approach_review_v1'


def _number(value):
    return type(value) in (int, float) and isfinite(value) and value > 0


def reviewed_approach_fact(review, bar, level, false_breakout_events, *,
                           market_symbol=None, market_category=None):
    """Return one manually supervised opposite-approach vote, or no review.

    Invalid or mismatched supervision raises ``ValueError`` rather than
    silently transferring a label to another bar. Events must be mappings
    with ``code``, ``direction`` and ``supports_direction=True``; they are
    current D1 observations supplied by the caller, not labels in the review.
    An optional event ``known_at_ms`` must equal this D1's close. No source
    file is opened here, and no scenario identifier is accepted or used.
    """
    if review is None:
        return None
    if not isinstance(review, dict) or review.get('schema') != SCHEMA:
        raise ValueError('invalid_uninterrupted_approach_review_schema')
    if (review.get('confirmed') is not True or
            review.get('explicit_author_supervision') is not True):
        raise ValueError('uninterrupted_approach_requires_explicit_author_confirmation')
    if (not isinstance(market_symbol, str) or not market_symbol.strip() or
            not isinstance(market_category, str) or not market_category.strip() or
            review.get('market_symbol') != market_symbol or
            review.get('market_category') != market_category):
        raise ValueError('uninterrupted_approach_market_identity_mismatch')
    if not isinstance(bar, dict):
        raise ValueError('uninterrupted_approach_requires_D1_bar')
    opening, closing = bar.get('open_time_ms'), bar.get('close_time_ms')
    if (type(opening) is not int or type(closing) is not int or
            opening % DAY or closing != opening + DAY):
        raise ValueError('uninterrupted_approach_requires_exact_D1_boundaries')
    if (type(review.get('known_at_ms')) is not int or
            review['known_at_ms'] != closing):
        raise ValueError('uninterrupted_approach_must_be_known_at_D1_close')
    values = {key: bar.get(key) for key in ('open', 'high', 'low', 'close')}
    if not all(_number(value) for value in values.values()):
        raise ValueError('uninterrupted_approach_requires_finite_positive_OHLC')
    if (values['high'] < max(values['open'], values['close']) or
            values['low'] > min(values['open'], values['close'])):
        raise ValueError('uninterrupted_approach_invalid_OHLC_order')
    reviewed = review.get('signal_daily_bar')
    if (not isinstance(reviewed, dict) or
            type(reviewed.get('open_time_ms')) is not int or
            type(reviewed.get('close_time_ms')) is not int or
            reviewed['open_time_ms'] != opening or reviewed['close_time_ms'] != closing):
        raise ValueError('uninterrupted_approach_D1_identity_mismatch')
    if any(not _number(reviewed.get(key)) or reviewed[key] != value
           for key, value in values.items()):
        raise ValueError('uninterrupted_approach_D1_OHLC_mismatch')
    if not _number(level) or not _number(review.get('level')) or review['level'] != level:
        raise ValueError('uninterrupted_approach_level_mismatch')
    approach, support = review.get('approach_direction'), review.get('supports_direction')
    if (approach, support) not in (('short', 'long'), ('long', 'short')):
        raise ValueError('uninterrupted_approach_requires_opposite_direction_vote')
    sign = 1 if support == 'long' else -1
    if sign * (values['open'] - level) <= 0:
        raise ValueError('uninterrupted_approach_bar_must_open_on_incoming_side')
    if sign * (values['close'] - level) <= 0:
        raise ValueError('uninterrupted_approach_close_must_support_false_breakout')
    source, digest = review.get('source_ref'), review.get('source_sha256')
    if (not isinstance(source, str) or not source.strip() or
            not isinstance(digest, str) or re.fullmatch(r'[0-9a-fA-F]{64}', digest) is None):
        raise ValueError('uninterrupted_approach_requires_source_reference_and_SHA256')
    if not isinstance(false_breakout_events, (list, tuple)):
        raise ValueError('uninterrupted_approach_requires_observed_false_breakout')
    matching = [event for event in false_breakout_events
                if isinstance(event, dict) and
                event.get('code') in ('false_breakout', 'false_breakout_two_bar') and
                event.get('direction') == support and event.get('supports_direction') is True]
    if not matching:
        raise ValueError('uninterrupted_approach_requires_observed_false_breakout')
    for event in matching:
        if ('known_at_ms' in event and
                (type(event['known_at_ms']) is not int or event['known_at_ms'] != closing)):
            raise ValueError('uninterrupted_approach_false_breakout_must_be_current_D1')
    return dict(
        prerequisite_id='D1.long_uninterrupted_approach', direction=support,
        confirmed=True, known_at_ms=closing, timeframe='D1',
        explicit_author_supervision=True,
        evidence=dict(
            review=deepcopy(review), observed_false_breakout_events=deepcopy(matching),
            scope='exact_reviewed_market_D1_and_level',
            approach_direction=approach, supports_direction=support,
            automatic_approach_detector_implemented=False,
            distinct_from_false_breakout_prerequisite=True,
            source_bytes_verification_required_by_caller=True,
            generalization_validated=False,
        ),
    )
