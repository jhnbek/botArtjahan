"""Require an actual preceding body cross, then causal continuation, for the new path."""
from prepare import *
def main():
    dst=OUT/'candidate_chain'
    if dst.exists():raise RuntimeError('Do not overwrite an existing trial')
    shutil.copytree(BASE/'candidate_typed',dst)
    p=dst/'engine/continuation_context.py';text=p.read_text(encoding='utf8')
    helper='''def continuation_cross_index(bars, index, kind, price):
    """Find a closed earlier body-cross joined by continuing closes and wicks.

    No fixed lookback, ATR or price threshold. This is an engineering subset of
    continuation, not a definition of accumulation or a level existence veto.
    """
    if kind not in ("H", "L") or type(index) is not int or not 1 < index < len(bars):
        return None
    sign = 1 if kind == "L" else -1
    wick = "low" if kind == "L" else "high"
    current = bars[index]
    if (sign * (_field(current, "open") - price) < 0
            or sign * (_field(current, "close") - _field(current, "open")) <= 0):
        return None
    for j in range(index-1, -1, -1):
        before, after = bars[j], bars[j+1]
        if (sign * (_field(after, "close") - _field(before, "close")) <= 0
                or sign * (_field(after, wick) - _field(before, wick)) <= 0
                or sign * (_field(after, "open") - price) < 0
                or sign * (_field(before, "close") - price) <= 0):
            return None
        if sign * (_field(before, "open") - price) < 0:
            return j
    return None


'''
    text=text.replace('def separate_continuation_tail_contexts(',helper+'def separate_continuation_tail_contexts(',1)
    old='        if not body_cross_continuation(bars, index, kind, price):\n'
    new='''        old_body_cross = body_cross_continuation(bars, index, kind, price)
        cross_index = index-1 if old_body_cross else continuation_cross_index(bars, index, kind, price)
        if cross_index is None:
'''
    assert old in text;text=text.replace(old,new,1)
    old='or index - 1 not in event.get("indices", [event.get("index")])):'
    new='or not set(range(cross_index, index)).intersection(event.get("indices", [event.get("index")]))):'
    assert old in text;text=text.replace(old,new,1)
    old='"reason": "ordinary_body_breakout_then_continuation",'
    new='"reason": ("ordinary_body_breakout_then_continuation" if old_body_cross\n                           else "earlier_body_cross_then_continuing_closes_and_wicks"),'
    assert old in text;text=text.replace(old,new,1)
    text=text.replace('"prior_index": index - 1,','"prior_index": index - 1,\n                **({"cross_index": cross_index} if not old_body_cross else {}),',1)
    text=text.replace('observation_known_index=index, changed=changed, refusals=refusals,',
        'observation_known_index=index, cross_index=cross_index, changed=changed, refusals=refusals,')
    p.write_text(text,encoding='utf8')
    script=(OUT/'run_experiment.py').read_text(encoding='utf8')
    script=script.replace("OUT/'candidate'","OUT/'candidate_chain'").replace("OUT/'result'","OUT/'result_chain'")
    script=script.replace('helper.prior_wick_continuation','helper.continuation_cross_index')
    script=script.replace('(lambda *a:False)','(lambda *a:None)')
    (OUT/'run_chain.py').write_text(script,encoding='utf8')
    print('Prepared chain trial; own LP/LP2 guards cover the entire chain.')
if __name__=='__main__':main()
