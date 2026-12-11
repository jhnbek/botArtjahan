"""Author's 10%-of-body wick prerequisite with optional scoped PN reviews.

Caller provides a closed D1 and the author's prior closed ATR (excluding that
D1). A paranormal High-Low range requires confirmed gradual H1 movement with
accumulation inside that D1. The separate wick test still uses the real body.
The automatic detector remains undefined. A bound explicit author review can
confirm or reject accumulation; otherwise the PN exception stays unknown.
This does not reject other independent prerequisites on the same bar.
"""
from copy import deepcopy
from math import isclose, isfinite
import re

from .detector_prototype import PARANORMAL_RANGE_ATR, is_paranormal_range


def _validate_accumulation_review(review, bar, values, direction,
                                  market_symbol, market_category):
    """Validate a caller-verified author label bound to one market D1.

    Source bytes and their digest are verified by the caller. This helper
    validates their explicit reference and the reviewed market-data identity.
    """
    if not isinstance(review, dict) or review.get('schema') != 'author_intraday_accumulation_review_v1':
        raise ValueError('invalid_intraday_accumulation_review_schema')
    if (type(review.get('accumulation_present')) is not bool or
            review.get('explicit_author_supervision') is not True):
        raise ValueError('intraday_accumulation_requires_explicit_author_boolean')
    if (not isinstance(market_symbol, str) or not market_symbol.strip() or
            not isinstance(market_category, str) or not market_category.strip() or
            review.get('market_symbol') != market_symbol or
            review.get('market_category') != market_category):
        raise ValueError('intraday_accumulation_market_identity_mismatch')
    opening, closing = bar.get('open_time_ms'), bar.get('close_time_ms')
    if (type(opening) is not int or type(closing) is not int or
            opening % 86400000 or closing != opening + 86400000):
        raise ValueError('intraday_accumulation_requires_exact_D1_boundaries')
    reviewed = review.get('signal_daily_bar')
    if (not isinstance(reviewed, dict) or
            type(reviewed.get('open_time_ms')) is not int or
            type(reviewed.get('close_time_ms')) is not int or
            reviewed['open_time_ms'] != opening or reviewed['close_time_ms'] != closing):
        raise ValueError('intraday_accumulation_D1_identity_mismatch')
    for key, value in values.items():
        observed = reviewed.get(key)
        if (type(observed) not in (int, float) or not isfinite(observed) or
                observed != value):
            raise ValueError('intraday_accumulation_D1_OHLC_mismatch')
    if direction not in ('long', 'short') or review.get('direction') != direction:
        raise ValueError('intraday_accumulation_direction_mismatch')
    window = review.get('evidence_window')
    if (not isinstance(window, dict) or
            type(window.get('start_ms')) is not int or
            type(window.get('end_ms_exclusive')) is not int or
            window['start_ms'] != opening or window['end_ms_exclusive'] != closing or
            type(review.get('known_at_ms')) is not int or review['known_at_ms'] != closing):
        raise ValueError('intraday_accumulation_evidence_must_match_closed_D1')
    source = review.get('source_ref')
    digest = review.get('source_sha256')
    if (not isinstance(source, str) or not source.strip() or
            not isinstance(digest, str) or re.fullmatch(r'[0-9a-fA-F]{64}', digest) is None):
        raise ValueError('intraday_accumulation_requires_source_reference_and_SHA256')
    return deepcopy(review)


def analyze_close_at_extreme(bar, prior_atr, *, intraday_accumulation_review=None,
                             market_symbol=None, market_category=None):
    if any(type(bar[k]) not in (int, float) or not isfinite(bar[k]) or bar[k] <= 0
           for k in ('open', 'high', 'low', 'close')):
        raise ValueError('close_at_extreme_requires_finite_OHLC')
    values = {k: float(bar[k]) for k in ('open', 'high', 'low', 'close')}
    opening, high, low, closing = (values[k] for k in ('open', 'high', 'low', 'close'))
    if high < max(opening, closing) or low > min(opening, closing):
        raise ValueError('close_at_extreme_invalid_OHLC_order')
    if type(prior_atr) not in (int, float) or not isfinite(prior_atr) or prior_atr <= 0:
        raise ValueError('close_at_extreme_requires_positive_prior_ATR')
    body = abs(closing - opening)
    direction = 'long' if closing > opening else 'short' if closing < opening else None
    wick = high - closing if direction == 'long' else closing - low if direction == 'short' else None
    threshold = .1 * body
    qualifies = (direction is not None and
                 (wick <= threshold or isclose(wick, threshold, rel_tol=1e-12, abs_tol=0)))
    width = high-low
    pn = is_paranormal_range(high, low, prior_atr)
    review = None
    if intraday_accumulation_review is not None:
        review = _validate_accumulation_review(intraday_accumulation_review, bar,
            values, direction, market_symbol, market_category)
    confirmed = None if qualifies and pn else bool(qualifies)
    reason = ('zero_body_has_no_direction' if not body else
              'directional_wick_exceeds_ten_percent_body' if not qualifies else
              'PN_requires_intraday_accumulation_review' if pn else
              'directional_wick_within_ten_percent_body')
    applied = bool(qualifies and pn and review is not None)
    if applied:
        confirmed = review['accumulation_present']
        reason = ('PN_accumulation_confirmed_by_author' if confirmed else
                  'PN_accumulation_absent_by_author')
    return dict(rule='directional_wick_ten_percent_real_body_with_range_PN_v2', direction=direction,
        confirmed=confirmed, reason=reason, OHLC=values, body=body,
        directional_wick=wick, wick_body_fraction=wick/body if body else None,
        maximum_wick_body_fraction=.1, boundary_inclusive=True,
        body_wick_qualifies=qualifies, paranormal=pn,
        body_prior_ATR=body/prior_atr, prior_ATR=prior_atr,
        range=width, range_prior_ATR=width/prior_atr,
        paranormal_minimum_range_ATR=PARANORMAL_RANGE_ATR,
        paranormal_criterion='High-Low >= 1.8 prior closed author ATR',
        body_used_for_PN_classification=False,
        prior_ATR_method='caller_supplied_author_prior_closed_ATR',
        intraday_accumulation_required=bool(qualifies and pn),
        intraday_accumulation_confirmed=review['accumulation_present'] if review else None,
        intraday_accumulation_detector_implemented=False,
        intraday_accumulation_review=review,
        author_accumulation_review_applied=applied,
        explicit_author_supervision=review is not None)
