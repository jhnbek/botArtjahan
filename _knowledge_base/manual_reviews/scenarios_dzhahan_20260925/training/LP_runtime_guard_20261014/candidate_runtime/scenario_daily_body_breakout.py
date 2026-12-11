"""A completed D1 body crosses the supplied level and closes beyond it.

This is one direction premise, not an entry. It does not count mere continued
location beyond the level, gaps whose whole body is beyond, or a returned LP
as another independent close vote. No scenario IDs or labels are inspected.
"""
from math import isfinite


def assess_daily_body_breakout(bar, level, *, false_breakout_events=()):
    if isinstance(level, bool) or not isinstance(level, (int, float)) or not isfinite(level):
        raise ValueError('daily_breakout_requires_finite_level')
    for key in ('open', 'high', 'low', 'close'):
        if type(bar[key]) not in (float, int) or not isfinite(bar[key]):
            raise ValueError('daily_breakout_requires_finite_OHLC')
    if bar['high'] < max(bar['open'], bar['close']) or bar['low'] > min(bar['open'], bar['close']):
        raise ValueError('daily_breakout_invalid_OHLC_order')
    direction = ('long' if bar['open'] <= level < bar['close'] else
                 'short' if bar['close'] < level <= bar['open'] else None)
    returned = any(e['code'] in ('false_breakout', 'false_breakout_two_bar')
                   for e in false_breakout_events)
    confirmed = direction is not None and not returned
    return dict(direction=direction, confirmed=confirmed, level=level,
        open=bar['open'], close=bar['close'],
        body_crosses_level=direction is not None, returned_false_breakout=returned,
        reason=('returned_LP_is_already_one_distinct_premise' if returned else
                'closed_body_beyond_level' if confirmed else 'no_closed_body_crossing'),
        counts_mere_close_side=False, is_entry_permission=False)
