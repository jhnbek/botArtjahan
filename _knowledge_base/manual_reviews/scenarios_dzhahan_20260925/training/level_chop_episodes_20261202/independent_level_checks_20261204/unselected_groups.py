"""Locate remaining source-group misses on the 201 new archived scenarios, with the prior study's exact bands."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from entry_cases import DAY, HERE, OLD, digest, read, save
from level_entry_panel import market_cache
from panels import panels
from selection_bounds import maximum_matching, reachable
from history_reach import endpoints

PANEL='additional_201'


def main():
    stages=defaultdict(Counter);origins=defaultdict(Counter);reason_counts=defaultdict(Counter)
    edges=defaultdict(lambda:{'same_area':{},'spacing':{}});lines=[]
    for j,frame,chart in panels(PANEL):
        history=market_cache(j['source'],j['source_sha256'])
        past=[b for b in history if j['at']-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=j['at']]
        old=[b for b in history if b['open_time_ms']<j['at']-365*DAY]
        signal_day=[b for b in history if b['open_time_ms']==j['at']]
        assert len(past)==frame['closed_days'] and len(signal_day)==1
        axis=sorted(b[k] for b in past for k in ('low','high'))
        pool={r['price']:r for r in frame['rows']}
        for r in chart:
            if r['timeframe']=='1D':group='D1'
            elif r['matches_reference_entry_level']:group='H1_trading'
            else:continue
            low,high=r['pixel_band']
            xs=[p for p in pool if low<=p<=high]
            hits=bisect_right(axis,high)-bisect_left(axis,low)
            reasons=sorted({reason for p in xs for reason in pool[p]['reasons']})
            if any(pool[p]['decision']=='kept' for p in xs):stage='selected'
            elif xs:stage='generated_but_not_selected'
            elif hits:stage='wick_present_but_not_a_candidate'
            elif low>axis[-1] or high<axis[0]:stage='outside_visible_market_range'
            else:stage='inside_range_no_wick_in_pixel_band'
            if xs:assert hits,(j['key'],xs)
            stages[group][stage]+=1
            if stage=='generated_but_not_selected':reason_counts[group].update(reasons)
            edge=edges[r['scenario'],group]
            slots={}
            for key,spacing in [('same_area',False),('spacing',True)]:
                slots[key]=sorted({s for p in xs for s in reachable(p,pool,spacing)})
                edge[key][r['center']]=slots[key]
            older=[];later=[]
            if hits:
                origins[group]['wick_within_input_window']+=1
            else:
                older=endpoints(old,low,high);later=endpoints(signal_day,low,high)
                c=origins[group];c['without_input_wick']+=1;c['older_history_available']+=bool(old)
                c['older_wick_found']+=bool(older);c['signal_day_wick_found']+=bool(later)
                c['both']+=bool(older and later);c['neither_in_recorded_source']+=not older and not later
            lines.append(dict(clock=j['key'],scenario=r['scenario'],scope=group,price_band=r['pixel_band'],
                closed_D1_wicks=hits,stage=stage,reasons=reasons,reachable_slots=slots,
                matching_raw=[dict(origin=pool[p]['origin'],price=p,types=pool[p]['native_types'],
                                   decision=pool[p]['decision'],reasons=pool[p]['reasons']) for p in xs],
                pre_window_matches=older,unavailable_signal_day_matches=later))
    bounds=defaultdict(Counter)
    for (_,scope),methods in edges.items():
        for key,graph in methods.items():bounds[scope][key]+=maximum_matching(graph)
    reference=read(HERE/('prices_'+PANEL+'.json'))['measure']
    for scope,data in stages.items():
        assert data['selected']==reference['1D' if scope=='D1' else scope]['native']['hit']
        assert data['selected']<=bounds[scope]['same_area']<=bounds[scope]['spacing']
        assert sum(data.values())==origins[scope]['without_input_wick']+origins[scope]['wick_within_input_window']
    save(HERE/'source_group_coverage_additional_201.json',dict(stages=stages,upper_bound_under_same_working_slots=bounds,
        prior_history_reach=origins,distinct_line_counts_by_candidate_rejection_reason=reason_counts,rows=lines,
        prior_reference_sha256=digest(OLD/'selection_bounds.json'),
        scope='Frozen additional dates only. One-pixel bands measure plotted line correspondence. A prior-year wick '
              'in a band is a possible origin only. A signal-day wick was inaccessible at the observation clock. '
              'The one-to-one bound assigns at most one plotted line per working slot even when bands share it.'))
    print(dict(stages),dict(bounds))


if __name__=='__main__':main()
