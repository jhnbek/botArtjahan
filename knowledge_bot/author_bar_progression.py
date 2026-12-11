"""Author-defined bar progression, measured by closes rather than wick lows."""

from math import isfinite


def updates_lows(previous_close: int | float, current_close: int | float) -> bool:
    """Return whether the current close is strictly below the previous close.

    The caller must supply consecutive, completed bars. Scalar close values
    cannot establish either completion or adjacency. Wick lows are irrelevant
    to this author-defined comparison, and equal closes return False.

    Accept finite built-in int/float values; reject bool and implicit coercion.
    This comparison alone does not establish a reversal or authorize a trade.
    """
    for name, value in (("previous_close", previous_close),
                        ("current_close", current_close)):
        if type(value) not in (int, float):
            raise TypeError(f"{name} must be a finite int or float")
        # Python integers are finite without conversion to a bounded float.
        if type(value) is float and not isfinite(value):
            raise ValueError(f"{name} must be finite")
    return current_close < previous_close
