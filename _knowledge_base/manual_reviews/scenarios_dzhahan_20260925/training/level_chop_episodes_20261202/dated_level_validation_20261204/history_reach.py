"""Distinguish a 365-day cutoff from a signal-day match and from no matching D1 wick in the archive."""
from collections import Counter, defaultdict
from functools import lru_cache

from replay import DAY, HERE, TRAINING, read, save


@lru_cache(maxsize=4)
def load_history(relative):
    return read(TRAINING.parent/relative)['bars']


def endpoints(bars,low,high):
    return [dict(date=b['open_time'][:10],side=side,price=b[side])
            for b in bars for side in ('high','low') if low<=b[side]<=high]


def run():
    plan=read(HERE/'combined_plan.json')
    jobs={j['key']:j for j in plan['jobs']}
    lines=read(HERE/'chart_lines.json')
    by_line={(r['scenario'],'D1' if r['timeframe']=='1D' else 'H1_trading',r['center']):r for r in lines}
    counts=defaultdict(Counter)
    detail=[]
    for item in sorted(read(HERE/'selection_bounds.json')['detail'],key=lambda r:r['clock']):
        scope=item['scope']
        if item['observed_wicks_in_band']:
            counts[scope]['wick_within_input_window']+=1
            continue
        line=by_line[item['scenario'],scope,item['center']]
        lo,hi=line['pixel_band']
        j=jobs[item['clock']]
        history=load_history(j['source'])
        older=[b for b in history if b['open_time_ms']<j['at']-365*DAY]
        signal=[b for b in history if b['open_time_ms']==j['at']]
        assert len(signal)==1 and signal[0]['open_time'][:10]==line['date']
        earlier_hits=endpoints(older,lo,hi)
        signal_hits=endpoints(signal,lo,hi)
        counts[scope]['without_input_wick']+=1
        if older:counts[scope]['older_history_available']+=1
        if earlier_hits:counts[scope]['older_wick_found']+=1
        if signal_hits:counts[scope]['signal_day_wick_found']+=1
        if earlier_hits and signal_hits:counts[scope]['both']+=1
        if not earlier_hits and not signal_hits:counts[scope]['neither_in_recorded_source']+=1
        detail.append(dict(scenario=item['scenario'],clock=item['clock'],scope=scope,center=item['center'],
                           prior_window_absence=item['stage'],prior_archive_start=history[0]['open_time'][:10],
                           older_days=len(older),older_matching_wicks=earlier_hits,signal_day_wicks=signal_hits))
    for table in counts.values():
        assert table['without_input_wick']==table['older_wick_found']+table['signal_day_wick_found']-table['both']+table['neither_in_recorded_source']
    save(HERE/'history_reach.json',dict(counts=counts,rows=detail,
        scope='Only the archived case D1 source from 2024 onward or listing. Older matches are possible geometric origins, not author labels. '
              'Signal-day wicks are shown for diagnosis only and were unavailable at the selection clock.'))
    print({k:dict(v) for k,v in counts.items()})


if __name__=='__main__':
    run()
