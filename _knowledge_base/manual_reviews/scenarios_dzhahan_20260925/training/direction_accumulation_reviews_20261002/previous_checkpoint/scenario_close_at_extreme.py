"""Author's 10%-of-body wick prerequisite, with an unresolved PN exception.

Caller provides a closed D1 and the prior ATR (excluding that D1). A paranormal
body requires confirmed gradual H1 movement with accumulation inside that D1.
Until its detector is defined, that exception is unknown, never assumed true.
This does not reject other independent prerequisites on the same bar.
"""
from math import isclose, isfinite

from .detector_prototype import PARANORMAL_BODY_ATR, is_paranormal_body


def analyze_close_at_extreme(bar, prior_atr):
    values = {k: float(bar[k]) for k in ('open', 'high', 'low', 'close')}
    if not all(isfinite(v) for v in values.values()):
        raise ValueError('close_at_extreme_requires_finite_OHLC')
    opening, high, low, closing = (values[k] for k in ('open', 'high', 'low', 'close'))
    if high < max(opening, closing) or low > min(opening, closing):
        raise ValueError('close_at_extreme_invalid_OHLC_order')
    if not isfinite(prior_atr) or prior_atr <= 0:
        raise ValueError('close_at_extreme_requires_positive_prior_ATR')
    body = abs(closing - opening)
    direction = 'long' if closing > opening else 'short' if closing < opening else None
    wick = high - closing if direction == 'long' else closing - low if direction == 'short' else None
    threshold = .1 * body
    qualifies = (direction is not None and
                 (wick <= threshold or isclose(wick, threshold, rel_tol=1e-12, abs_tol=0)))
    pn = is_paranormal_body(opening, closing, prior_atr)
    confirmed = None if qualifies and pn else bool(qualifies)
    reason = ('zero_body_has_no_direction' if not body else
              'directional_wick_exceeds_ten_percent_body' if not qualifies else
              'PN_requires_intraday_accumulation_review' if pn else
              'directional_wick_within_ten_percent_body')
    return dict(rule='directional_wick_ten_percent_real_body_v1', direction=direction,
        confirmed=confirmed, reason=reason, OHLC=values, body=body,
        directional_wick=wick, wick_body_fraction=wick/body if body else None,
        maximum_wick_body_fraction=.1, boundary_inclusive=True,
        body_wick_qualifies=qualifies, paranormal=pn,
        body_prior_ATR=body/prior_atr, prior_ATR=prior_atr,
        paranormal_minimum_body_ATR=PARANORMAL_BODY_ATR,
        intraday_accumulation_required=bool(qualifies and pn),
        intraday_accumulation_confirmed=None,
        intraday_accumulation_detector_implemented=False)
