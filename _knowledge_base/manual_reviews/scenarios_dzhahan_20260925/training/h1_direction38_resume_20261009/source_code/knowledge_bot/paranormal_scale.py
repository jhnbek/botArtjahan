"""Author ATR for PN only; legacy structural/risk scales are not substituted.

Ten consecutive bars strictly before the assessed bar are required. A missing
or invalid prefix returns an explicit unknown observation, never legacy ATR.
Both package imports and the project's standalone CLI imports are supported.
"""
from datetime import datetime, timezone
from functools import lru_cache

try:
    from .scenario_author_atr import closed_author_atr
except ImportError:
    from scenario_author_atr import closed_author_atr


def _field(bar, key):
    return bar.get(key) if isinstance(bar, dict) else getattr(bar, key, None)


def _opening(bar):
    for name in ('open_time_ms', 'open_time', 'time'):
        value = _field(bar, name)
        if value is None:
            continue
        if type(value) is int:
            return value if value >= 0 else None
        if isinstance(value, str):
            if value.isdigit():
                return int(value)
            try:
                parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
                if parsed.tzinfo is None:
                    return None
                return int(parsed.timestamp() * 1000)
            except (ValueError, OverflowError):
                return None
        return None
    return None


@lru_cache(maxsize=16384)
def _evaluate(window, cutoff, interval):
    rows = [dict(open_time_ms=t, close_time_ms=t+interval,
                 open=o, high=h, low=l, close=c) for t,o,h,l,c in window]
    return closed_author_atr(rows, cutoff, interval_ms=interval)['value']


def _consecutive_calendar_months(times):
    try:
        dates=[datetime.fromtimestamp(t/1000,timezone.utc) for t in times]
    except (ValueError,OverflowError,OSError):
        return False
    return (all(d.day==1 and (d.hour,d.minute,d.second,d.microsecond)==(0,0,0,0) for d in dates)
        and all(b.year*12+b.month==a.year*12+a.month+1 for a,b in zip(dates,dates[1:])))


def prior_author_atr_observation(bars, index, *, interval_ms=None):
    """Return the PN denominator and causal provenance, or status=unknown.

    The interval may be provided or inferred from the assessed bar's open and
    the last prior open. All ten preceding spacings must match it; a gap cannot
    be filled by a larger inferred timeframe. The assessed bar's OHLC and all
    later bars are excluded from the ATR computation.
    """
    result = dict(method='author_prior_closed_ATR5_for_PN', status='unknown', value=None,
        subject_bar_excluded=True, legacy_ATR_fallback_used=False)
    if type(index) is not int or not 0 <= index < len(bars) or index < 10:
        return {**result, 'reason':'requires_ten_prior_bars'}
    cutoff = _opening(bars[index])
    prior = bars[index-10:index]
    times = [_opening(bar) for bar in prior]
    if cutoff is None or any(t is None for t in times):
        return {**result, 'reason':'requires_observed_bar_open_timestamps'}
    interval = interval_ms if interval_ms is not None else cutoff-times[-1]
    calendar_month = interval_ms is None and _consecutive_calendar_months(times+[cutoff])
    if (not calendar_month and (type(interval) is not int or interval <= 0 or
            times != [cutoff-(10-i)*interval for i in range(10)])):
        return {**result, 'reason':'requires_ten_contiguous_prior_bars'}
    window = tuple((t, *(_field(bar, key) for key in ('open','high','low','close')))
                   for t,bar in zip(times,prior))
    try:
        if calendar_month:
            # Pine range/slot arithmetic depends on bar order, not month length.
            # Normalize only the formula coordinates, never reported source times.
            normalized = tuple((i,*row[1:]) for i,row in enumerate(window))
            value = _evaluate(normalized,10,1)
        else:
            value = _evaluate(window,cutoff,interval)
    except (ValueError, TypeError, OverflowError) as exc:
        return {**result, 'reason':'author_ATR_unavailable', 'detail':str(exc)}
    return {**result, 'status':'known', 'value':value, 'known_at_ms':cutoff,
            'subject_open_time_ms':cutoff, 'interval_ms':None if calendar_month else interval,
            'source_open_times_ms':times,'source_close_times_ms':times[1:]+[cutoff],
            'cadence':'calendar_month_UTC' if calendar_month else 'fixed_interval',
            'phase_ms':None if calendar_month else cutoff % interval,
            'formula_time_coordinates_normalized':calendar_month,
            'formula_coordinate_note':('Only bar indices0..9/cutoff10 are used for the formula; actual observed month times retained.'
                                       if calendar_month else 'Actual source timestamps used; epoch phase is not constrained.')}


def prior_author_atr_for_bar(bars, index, *, interval_ms=None):
    return prior_author_atr_observation(bars,index,interval_ms=interval_ms)['value']
