"""Extend existing continuation observation to a prior wick crossing.

Engineering hypothesis, not a new author rule. Do not veto negative arrival.
"""
from prepare import *
def main():
    p=OUT/'candidate/engine/continuation_context.py'
    text=(BASE/'candidate_typed/engine/continuation_context.py').read_text(encoding='utf8')
    insert='''def prior_wick_continuation(bars, index, kind, price):
    """Previous wick crossed, bodies already returned, close/extreme continue.

    Uses the existing author piercing boundary. No new ATR/lookback limit.
    It observes continuation only; existing own LP and clean-hold guards apply.
    """
    if kind not in ("H", "L") or type(index) is not int or not 0 < index < len(bars):
        return False
    from ..author_scale import piercing
    direction = 1 if kind == "L" else -1
    previous, current = bars[index-1], bars[index]
    wick = "low" if kind == "L" else "high"
    return (
        piercing(price, _field(previous, wick), "short" if kind == "L" else "long")
        and direction * (_field(previous, "open") - price) >= 0
        and direction * (_field(previous, "close") - price) > 0
        and direction * (_field(current, "open") - price) >= 0
        and direction * (_field(current, "close") - _field(current, "open")) > 0
        and direction * (_field(current, "close") - _field(previous, "close")) > 0
        and direction * (_field(current, wick) - _field(previous, wick)) > 0
    )


'''
    needle='def separate_continuation_tail_contexts('
    assert text.count(needle)==1;text=text.replace(needle,insert+needle)
    old='        if not body_cross_continuation(bars, index, kind, price):\n'
    new='''        body_cross = body_cross_continuation(bars, index, kind, price)
        wick_continuation = prior_wick_continuation(bars, index, kind, price)
        if not (body_cross or wick_continuation):
'''
    assert text.count(old)==1;text=text.replace(old,new)
    text=text.replace('"reason": "ordinary_body_breakout_then_continuation",',
        '"reason": ("ordinary_body_breakout_then_continuation" if body_cross\n'
        '                           else "prior_wick_cross_then_continuation"),')
    p.write_text(text,encoding='utf8')
    print('Built bounded prior-wick continuation hypothesis; active candidate untouched.')
if __name__=='__main__':main()
