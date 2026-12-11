"""Author-confirmed bounds for piercing depth as a fraction of the level price.

The author called the reviewed ~0.026% example allowable luft and the reviewed
~0.039% example a breakout. Their ORIGINAL unrounded prices calibrate the
bounds; rounded percentages must not reject the very examples they describe.
The author did not locate a boundary between them: that interval is uncertain.

This is a depth classifier, not a complete false-breakout, limit, direction or
entry detector. It imposes no ATR, timeframe or neighbouring-bar condition.
``direction`` describes the piercing: long above the level, short below it.
"""
from __future__ import annotations

import math
import sys


METHOD = 'author_level_fraction_piercing_bounds_v1'
_LUFT_REFERENCE = (59081.4, 59065.8)
_BREAKOUT_REFERENCE = (633.6455279478943, 633.4)
LUFT_MAX_FRACTION = (_LUFT_REFERENCE[0] - _LUFT_REFERENCE[1]) / _LUFT_REFERENCE[0]
BREAKOUT_MIN_FRACTION = (_BREAKOUT_REFERENCE[0] - _BREAKOUT_REFERENCE[1]) / _BREAKOUT_REFERENCE[0]
# Dimensionless float round-off only: eight machine epsilons around unit price.
# It is about1.8e-15 in fraction, not an extra market/price tolerance.
_MACHINE_FRACTION_TOLERANCE = 8 * sys.float_info.epsilon


def _price(value, name):
    try:
        valid = type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('author_piercing_invalid_' + name)
    return float(value)


def classify_level_piercing(level, extreme, direction):
    """Classify observed price depth without inventing a boundary in the gap.

    Returns ``status``: no_piercing, luft, uncertain or breakout. A value at or
    below the lower positive-depth bound is luft; at or above the upper bound
    it is breakout. Only machine float comparison tolerance is applied.
    No action or fill follows from this result. For LP classification the
    caller still has to establish opening side, return, closure and context.
    """
    level, extreme = _price(level, 'level'), _price(extreme, 'extreme')
    if direction not in ('long', 'short'):
        raise ValueError('author_piercing_invalid_direction')
    sign = 1 if direction == 'long' else -1
    distance = sign * (extreme - level)
    fraction = distance / level
    if not math.isfinite(fraction):
        raise ValueError('author_piercing_nonfinite_fraction')
    lower_equal = math.isclose(fraction, LUFT_MAX_FRACTION, rel_tol=0,
                              abs_tol=_MACHINE_FRACTION_TOLERANCE)
    upper_equal = math.isclose(fraction, BREAKOUT_MIN_FRACTION, rel_tol=0,
                              abs_tol=_MACHINE_FRACTION_TOLERANCE)
    if fraction <= 0:
        status = 'no_piercing'
    elif fraction <= LUFT_MAX_FRACTION or lower_equal:
        status = 'luft'
    elif fraction >= BREAKOUT_MIN_FRACTION or upper_equal:
        status = 'breakout'
    else:
        status = 'uncertain'
    return dict(method=METHOD, status=status, direction=direction, level=level,
        extreme=extreme, signed_distance=distance, signed_fraction=fraction,
        penetration_fraction=max(0., fraction), penetration_percent=max(0., fraction) * 100,
        breakout_confirmed=None if status == 'uncertain' else status == 'breakout',
        luft_confirmed=None if status == 'uncertain' else status == 'luft',
        bounds=dict(luft_max_fraction=LUFT_MAX_FRACTION,
                    breakout_min_fraction=BREAKOUT_MIN_FRACTION,
                    lower_inclusive=True, upper_inclusive=True,
                    intermediate_interval='uncertain'),
        calibration=dict(
            luft=dict(level=_LUFT_REFERENCE[0], extreme=_LUFT_REFERENCE[1],
                piercing_direction='short', original_fraction=LUFT_MAX_FRACTION,
                author_rounded_percent=.026),
            breakout=dict(level=_BREAKOUT_REFERENCE[0], extreme=_BREAKOUT_REFERENCE[1],
                piercing_direction='short', original_fraction=BREAKOUT_MIN_FRACTION,
                author_rounded_percent=.039),
            source='explicit_author_contrast_of_two_reviewed_price_examples',
            bound_prices_used_instead_of_rounded_percentages=True),
        machine_comparison_absolute_fraction_tolerance=_MACHINE_FRACTION_TOLERANCE,
        intermediate_threshold_invented=False, ATR_used=False,
        complete_false_breakout_or_entry_classification=False)
