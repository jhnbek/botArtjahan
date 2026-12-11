"""Author's pre-pattern context. Callers supply closed chronological bars.

Crossing uses the existing author's 0.03% price-piercing rule. An exact touch
or allowed wick luft is not a crossing. An absent prior bar proves nothing.
No inference of new entry permission, origin selection or contact strength.
"""
try:
    from .scenario_author_piercing import classify_level_piercing
except ImportError:
    from scenario_author_piercing import classify_level_piercing


def level_piercing_confirmed(price, extreme, direction):
    return classify_level_piercing(price,extreme,direction)['breakout_confirmed']
def value(bar, key):
    return bar[key] if isinstance(bar, dict) else getattr(bar, key)


def spans_level(bar, price):
    """Observed penetration through the level from the bar's starting side."""
    if not value(bar,'low') < price < value(bar,'high'):
        return False
    side=value(bar,'open')-price
    if side == 0:
        side=value(bar,'close')-price
    if side > 0:
        return level_piercing_confirmed(price,value(bar,'low'),'short')
    if side < 0:
        return level_piercing_confirmed(price,value(bar,'high'),'long')
    return (level_piercing_confirmed(price,value(bar,'low'),'short')
            and level_piercing_confirmed(price,value(bar,'high'),'long'))


def separated_prebar(bars, first, price):
    return first > 0 and not spans_level(bars[first-1], price)


def continues_crossing(bars, index, price):
    return index > 0 and spans_level(bars[index-1], price) and spans_level(bars[index], price)


def qualifying_two_bar_return(bars, first, price, upper, end=None):
    stop=len(bars) if end is None else min(end,len(bars))
    if first < 0 or first+1 >= stop or not separated_prebar(bars, first, price):
        return False
    sign=1 if upper else -1
    return (sign*(value(bars[first],'open')-price)<0
            and sign*(value(bars[first],'close')-price)>0
            and sign*(value(bars[first+1],'close')-price)<0)
