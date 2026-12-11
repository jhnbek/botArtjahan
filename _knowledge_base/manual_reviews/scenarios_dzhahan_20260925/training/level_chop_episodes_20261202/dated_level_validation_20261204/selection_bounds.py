"""Localize misses and calculate an optimistic one-to-one bound for representative-only changes."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from replay import HERE, TRAINING, frame, read, save


def reachable(price, by_price, include_spacing):
    visited=set()
    pending=[price]
    slots=set()
    while pending:
        price=pending.pop()
        if price in visited or price not in by_price:
            continue
        visited.add(price)
        row=by_price[price]
        if row['decision']=='kept':
            slots.add(price)
            continue
        pending.append(row['representative'])
        if include_spacing:
            pending.append(row['stronger'])
    return slots


def maximum_matching(edges):
    assigned={}
    def place(line,seen):
        for slot in sorted(edges[line]):
            if slot in seen:continue
            seen.add(slot)
            if slot not in assigned or place(assigned[slot],seen):
                assigned[slot]=line
                return True
        return False
    for line in sorted(edges,key=lambda i:len(edges[i])):
        place(line,set())
    return len(assigned)


def run():
    input_rows=read(HERE/'chart_lines.json')
    by_clock=defaultdict(list)
    for r in input_rows:
        by_clock[f"{r['instrument']}_{r['date']}"].append(r)
    history={}
    counts=defaultdict(Counter)
    charts=defaultdict(lambda: {'same_area':{},'spacing':{}})
    detail=[]
    for key,rows in by_clock.items():
        snap=frame(key)
        j=snap['job']
        if j['source'] not in history:
            history[j['source']]=read(TRAINING.parent/j['source'])['bars']
        bars=[b for b in history[j['source']] if snap['history_start']<=b['open_time'][:10] and b['close_time_ms']<=j['at']]
        assert len(bars)==snap['closed_days']
        prices={r['price']:r for r in snap['rows']}
        wicks=sorted(b[k] for b in bars for k in ('high','low'))
        for r in rows:
            if r['timeframe']=='1D':scope='D1'
            elif r['matches_reference_entry_level']:scope='H1_trading'
            else:continue
            lo,hi=r['pixel_band']
            found=r['raw']['matches']
            left,right=bisect_left(wicks,lo),bisect_right(wicks,hi)
            if r['choices']['native']['matches']:stage='selected'
            elif found:stage='generated_but_not_selected'
            elif left<right:stage='wick_present_but_not_a_candidate'
            elif lo>wicks[-1] or hi<wicks[0]:stage='outside_visible_market_range'
            else:stage='inside_range_no_wick_in_pixel_band'
            group=(r['scenario'],scope)
            context={}
            for name,closer in [('same_area',False),('spacing',True)]:
                slots={slot for q in found for slot in reachable(q,prices,closer)}
                charts[group][name][r['pixel_y']]=slots
                context[name]=sorted(slots)
            counts[scope][stage]+=1
            detail.append(dict(scenario=r['scenario'],market=j['symbol'],clock=key,scope=scope,center=r['center'],
                stage=stage,observed_wicks_in_band=right-left,raw_candidates=found,reachable_working_slots=context))
    upper=defaultdict(Counter)
    for (_,scope),modes in charts.items():
        for name,edges in modes.items():upper[scope][name]+=maximum_matching(edges)
    for scope,c in counts.items():assert c['selected']<=upper[scope]['same_area']<=upper[scope]['spacing']<=c['selected']+c['generated_but_not_selected']
    save(HERE/'selection_bounds.json',dict(counts={k:dict(v) for k,v in counts.items()},
        optimistic_slots={k:dict(v) for k,v in upper.items()},detail=detail,
        scope='One selected slot can cover at most one non-overlapping drawn band on a chart. '
              'Edges are native representative links, optionally extended by explicit stronger-neighbor links. '
              'Chart prices used only for evaluation. This is a retrospective upper bound, not a predictor.'))
    print(dict(counts),dict(upper))


if __name__=='__main__':run()
