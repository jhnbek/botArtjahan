"""The shared author formula with existing prior/exclude-subject timing."""
from functools import lru_cache
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_author_piercing import classify_level_piercing

DAY=86_400_000


def piercing(price, value, direction):
    return classify_level_piercing(price,value,direction)['breakout_confirmed']


@lru_cache(maxsize=20000)
def _prior(window, cutoff):
    rows=[dict(open_time_ms=x[0],close_time_ms=x[0]+DAY,
               open=x[1],high=x[2],low=x[3],close=x[4]) for x in window]
    return closed_author_atr(rows,cutoff,interval_ms=DAY)['value']


def author_atr_at(bars, index):
    if index < 10:
        return None
    subject=bars[index]
    window=tuple((b.open_time,b.open,b.high,b.low,b.close) for b in bars[index-10:index])
    return _prior(window,subject.open_time)


def author_atr_series(bars):
    return [author_atr_at(bars,i) for i in range(len(bars))]


def last_closed_daily_atr(bars):
    """Spacing for the next session, using the supplied closed daily history."""
    if len(bars) < 10:
        return None
    window = tuple((b.open_time, b.open, b.high, b.low, b.close) for b in bars[-10:])
    return _prior(window, bars[-1].open_time + DAY)
