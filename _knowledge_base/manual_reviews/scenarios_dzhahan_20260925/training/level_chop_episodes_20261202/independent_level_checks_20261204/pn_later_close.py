"""Stratify the isolated PN experiment by observed continuation on a later completed daily bar."""
from collections import Counter,defaultdict
from entry_cases import HERE,digest,read,save
from level_entry_panel import market_cache
from levels import get_frame
from frames import PARAMS


def evidence(record):
    job=record['configuration']['item']['job'];key=job['key']
    frame=get_frame(key,[key] if record['configuration']['item']['shared'] else [])
    pool={r['price']:r for r in frame['rows']};raw=market_cache(job['source'],job['source_sha256'])
    known=[b for b in raw if b['close_time_ms']<=job['at']]
    idx={b['open_time'][:10]:i for i,b in enumerate(known)}
    proof={}
    for r in record['candidates']:
        price=r['price'];i=idx[r['origin']];kind=r['wick'];sign=1 if kind=='L' else -1
        events={e[0] for e in pool[price]['events'] if e[0]>r['origin']}
        first=idx[r['departure']['known']];origin_close=known[i]['close']
        assert i<=first<len(known)
        confirmed=None
        for j in range(i+1,min(len(known),i+PARAMS.reaction_bars+1)):
            b=known[j];day=b['open_time'][:10]
            if day in events or b['low']<=price<=b['high']:break
            if j>=first and sign*(b['close']-origin_close)>0:
                confirmed=dict(day=day,close=b['close'],origin_close=origin_close)
                break
        proof[price]=dict(origin=r['origin'],price=price,first_native_departure=r['departure']['known'],
            original_day_closed_at=origin_close,later_continuation=confirmed)
    return proof


def main(panel):
    native=read(HERE/('pn_population_results_'+panel+'.json'))
    changes={r['clock']:r for r in native['changes']}
    groups=defaultdict(Counter);origins=defaultdict(set);gained=defaultdict(list);rows=[]
    for clock,change in changes.items():
        rec=read(HERE/'pn_admission'/(clock+'.json'));ev=evidence(rec)
        for p in change['added']:
            assert p in ev
            item=ev[p];label='later_close_continued' if item['later_continuation'] else 'no_later_close_continuation'
            role=(rec['configuration']['item']['job']['symbol'],item['origin'],p)
            origins[label].add(role);groups[label]['added_price_days']+=1
            plotted=[]
            for line in rec['chart_lines']:
                lo,hi=line['pixel_band']
                if lo<=p<=hi:
                    plotted.append(dict(scenario=line['scenario'],timeframe=line['timeframe'],center=line['center']))
                    if not line['native']:
                        group='D1' if line['timeframe']=='1D' else ('H1_entry' if line['matches_reference_entry_level'] else 'H1_other')
                        gained[label,group].append((line['scenario'],line['center']))
            rows.append(dict(clock=clock,group=label,plotted=plotted,**item))
    for k in groups:
        groups[k]['distinct_origins']=len(origins[k])
        for time in ['D1','H1_entry']:groups[k]['new_'+time+'_lines']=len(set(gained[k,time]))
    signals=read(HERE/('pn_trade_results_'+panel+'.json'))
    lookup={(r['clock'],r['price']):r['group'] for r in rows}
    for r in signals['events']:
        if 'added' not in r['methods']:continue
        g=groups[lookup[r['clock'],r['level']]]
        g['D1_LPs_at_scenario_dates']+=1;g['minute_observed_entries']+=bool(r['signal'])
        if r['signal']:
            for b in r['exit_checks']['last_level_interaction']['barriers']:
                if b['multiple_R']==3:g['3R_'+b['result']]+=1
    assert sum(c['added_price_days'] for c in groups.values())==native['counts']['added_line_days']
    save(HERE/('pn_later_close_'+panel+'.json'),dict(groups=groups,rows=rows,
        primary_context_sha256=digest(HERE/'pn_primary_context.json'),
        scope='Descriptive stratification of already published prices. A later closed D1 must extend beyond the origin close '
              'in departure direction within the existing reaction horizon and before another visit. The ordinary held '
              'departure must already be known. The split was inspected after the original LDO result, so it is not an '
              'independent test of an author rule and does not change admission or rerank the neighbors.'))
    print({k:dict(v) for k,v in groups.items()})


if __name__=='__main__':
    import sys
    assert sys.argv[1] in ('original_203','additional_201')
    main(sys.argv[1])
