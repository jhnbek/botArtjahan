"""Author-confirmed 0.03% piercing boundary relative to the level price.

The author first classified the reviewed ~0.026% example as luft and ~0.039%
as breakout, then explicitly confirmed a 0.03% boundary. Positive depth below
that boundary is luft; depth at or above it is breakout. The original examples
are preserved as historical calibration, not as current decision thresholds.

This is a depth classifier, not a complete false-breakout, limit, direction or
entry detector. It imposes no ATR, timeframe or neighbouring-bar condition.
``direction`` describes the piercing: long above the level, short below it.
"""
from __future__ import annotations

import math
import sys


METHOD = 'author_level_fraction_piercing_003percent_v2'
AUTHOR_BREAKOUT_FRACTION = 0.0003
_LUFT_REFERENCE = (59081.4, 59065.8)
_BREAKOUT_REFERENCE = (633.6455279478943, 633.4)
# Compatibility exports for the two original examples. These are historical
# observed depths, NOT the current maximum/minimum classification thresholds.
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
    """Classify observed price depth at the author's exact 0.03% boundary.

    Returns ``status``: no_piercing, luft or breakout. Positive depth below
    0.03% is luft; equality and larger depth are breakout. Only machine float
    comparison tolerance is applied, to absorb subtraction round-off.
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
    boundary_equal = math.isclose(fraction, AUTHOR_BREAKOUT_FRACTION, rel_tol=0,
                              abs_tol=_MACHINE_FRACTION_TOLERANCE)
    if fraction <= 0:
        status = 'no_piercing'
    elif fraction >= AUTHOR_BREAKOUT_FRACTION or boundary_equal:
        status = 'breakout'
    else:
        status = 'luft'
    return dict(method=METHOD, status=status, direction=direction, level=level,
        extreme=extreme, signed_distance=distance, signed_fraction=fraction,
        penetration_fraction=max(0., fraction), penetration_percent=max(0., fraction) * 100,
        breakout_confirmed=status == 'breakout', luft_confirmed=status == 'luft',
        author_breakout_fraction=AUTHOR_BREAKOUT_FRACTION,
        author_breakout_percent=AUTHOR_BREAKOUT_FRACTION * 100,
        threshold_source='explicit_author_confirmation_of_0_03_percent_boundary',
        bounds=dict(luft_max_fraction=AUTHOR_BREAKOUT_FRACTION,
                    breakout_min_fraction=AUTHOR_BREAKOUT_FRACTION,
                    lower_inclusive=False, upper_inclusive=True,
                    intermediate_interval=None),
        calibration=dict(
            luft=dict(level=_LUFT_REFERENCE[0], extreme=_LUFT_REFERENCE[1],
                piercing_direction='short', original_fraction=LUFT_MAX_FRACTION,
                author_rounded_percent=.026),
            breakout=dict(level=_BREAKOUT_REFERENCE[0], extreme=_BREAKOUT_REFERENCE[1],
                piercing_direction='short', original_fraction=BREAKOUT_MIN_FRACTION,
                author_rounded_percent=.039),
            source='historical_explicit_author_contrast_of_two_reviewed_price_examples',
            historical_examples_only=True,
            bound_prices_used_instead_of_rounded_percentages=False),
        machine_comparison_absolute_fraction_tolerance=_MACHINE_FRACTION_TOLERANCE,
        intermediate_threshold_invented=False, ATR_used=False,
        complete_false_breakout_or_entry_classification=False)
