"""Watch the first published isolated PN origins and their contemporaneous native neighbors for 30 D1s."""
from collections import Counter,defaultdict
from functools import lru_cache
from entry_cases import DAY,HERE,TRAINING,digest,read,save,utc
from level_entry_panel import market_cache
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_daily_chop import unresolved_daily_chop


def first_publications():
    by_origin=defaultdict(list)
    for panel in ('original_203','additional_201'):
        source=read(HERE/('pn_population_results_'+panel+'.json'))
        for change in source['changes']:
            key=change['clock'];record=read(HERE/'pn_admission'/(key+'.json'))
            job=record['configuration']['item']['job']
            assert sorted(change['added'])==record['added']
            for price in change['added']:
                rows=[r for r in record['candidates'] if r['price']==price]
                assert len(rows)==1 and rows[0]['final']['decision']=='kept'
                closest=sorted(record['original'],key=lambda p:(abs(p-price),p))
                # Keep an exact tie explicit rather than arbitrarily choosing its lower quote.
                tied=[p for p in closest if abs(abs(p-price)-abs(closest[0]-price))<=1e-12*price] if closest else []
                r=rows[0]
                by_origin[job['symbol'],r['origin'],price].append(dict(job=job,panel=panel,native_neighbors=tied,
                    origin_case_ratio=r['origin_range_ATR'],departure=r['departure'],known_later_LPs=r['later_LP']))
    return {k:sorted(v,key=lambda r:r['job']['at']) for k,v in sorted(by_origin.items())}


@lru_cache(maxsize=5000)
def observe(path,checksum,at,level):
    daily=market_cache(path,checksum)
    start=next(i for i,b in enumerate(daily) if b['open_time_ms']==at)
    future=daily[start:start+30];rows=[]
    for k,b in enumerate(future,start):
        assert daily[k]['open_time_ms']==at+(k-start)*DAY
        touches=b['low']<=level<=b['high']
        previous=daily[k-1]['low']<=level<=daily[k-1]['high'] if k else False
        facts={}
        if touches or previous:
            evidence=analyze_prerequisites_with_author_atr(daily[:k+1],level)['evidence']
            facts={side:[dict(code=x['code'],bars=[daily[j]['open_time'][:10] for j in x['bar_indices']])
                        for x in items] for side,items in evidence.items() if items}
            assert all(x['known_at_ms']==b['close_time_ms'] for items in evidence.values() for x in items)
        choppy=unresolved_daily_chop(daily[:k+1],level,b['close_time_ms'])
        assert not choppy or (touches and previous),(path,utc(at),level,b['open_time'])
        if touches or facts:
            rows.append(dict(day=b['open_time'][:10],known_at=utc(b['close_time_ms']),intersects=touches,
                also_previous_day=previous,chop_at_D1_close=bool(choppy),D1_LP=facts))
    return dict(closed_days=len(future),right_censored=len(future)<30,range_interaction_days=sum(r['intersects'] for r in rows),
        saw_close_with_D1_chop=any(r['chop_at_D1_close'] for r in rows),
        D1_LPs=sum(len(r['D1_LP']) for r in rows),observations=rows)


def main():
    rows=[];counts=defaultdict(Counter);events=set();origin_refs=defaultdict(set);prior_LP=defaultdict(Counter)
    dates=set();paired=Counter()
    for (market,origin,price),values in first_publications().items():
        first=values[0];j=first['job'];at=j['at']
        assert origin<utc(at)[:10]
        subjects={'new_PN_origin':[price],'nearest_original_level':first['native_neighbors']}
        closes=market_cache(j['source'],j['source_sha256'])
        last=next(b['close'] for b in closes if b['close_time_ms']==at)
        result={}
        for role,quotes in subjects.items():
            checks=[]
            for q in quotes:
                obs=observe(j['source'],j['source_sha256'],at,q)
                checks.append(dict(price=q,distance_from_known_close_pct=abs(q-last)/last*100,**obs));t=counts[role]
                t['price_windows']+=1;t['full_30_days']+=not obs['right_censored']
                t['any_range_interaction']+=obs['range_interaction_days']>0
                t['any_closed_D1_LP']+=obs['D1_LPs']>0;t['total_LP_dates_and_sides']+=obs['D1_LPs']
                t['any_confirmed_D1_chop']+=obs['saw_close_with_D1_chop']
                if role=='new_PN_origin':
                    g=prior_LP['prior_LP_observed' if first['known_later_LPs'] else 'no_prior_LP_observed']
                    g['distinct_origins']+=1;g['revisited_in_30D']+=bool(obs['range_interaction_days'])
                    g['closed_D1_LP_in_30D']+=bool(obs['D1_LPs']);g['D1_chop_in_30D']+=obs['saw_close_with_D1_chop']
                for r in obs['observations']:
                    for side in r['D1_LP']:
                        events.add((role,market,q,r['day'],side))
            result[role]=checks
        if len(result['nearest_original_level'])==1:
            a=result['new_PN_origin'][0];b=result['nearest_original_level'][0]
            paired['with_single_comparator']+=1
            if a['range_interaction_days'] and b['range_interaction_days']:
                paired['both_reached_in_followup']+=1
                paired['new_with_LP_when_both_reached']+=bool(a['D1_LPs'])
                paired['nearest_with_LP_when_both_reached']+=bool(b['D1_LPs'])
            elif a['range_interaction_days']:paired['only_new_reached']+=1
            elif b['range_interaction_days']:paired['only_nearest_reached']+=1
            else:paired['neither_reached']+=1
        for v in values:
            dates.add(v['job']['key']);origin_refs[v['panel']].add((market,origin,price))
        rows.append(dict(market=market,origin=origin,price=price,first_saved_publication=j['key'],last_known_close=last,
             occurrences=len(values),panels=sorted({v['panel'] for v in values}),origin_range_ATR=first['origin_case_ratio'],
             ordinary_departure=first['departure'],known_LPs_after_departure_at_publication=first['known_later_LPs'],nearest_native_gap_pct=[round(abs(q-price)/price*100,5) for q in first['native_neighbors']],
             source=j['source'],source_sha256=j['source_sha256'],views=result))
    for role in counts:counts[role]['unique_market_level_LP_day_side']=sum(e[0]==role for e in events)
    save(HERE/'pn_forward_visits.json',dict(distinct_origins=len(rows),original_only=len(origin_refs['original_203']-origin_refs['additional_201']),
        additional_only=len(origin_refs['additional_201']-origin_refs['original_203']),both_panels=len(origin_refs['additional_201']&origin_refs['original_203']),
        distinct_publication_clocks=len(dates),counts=counts,paired_observations=paired,by_prior_LP=prior_LP,rows=rows,
        scope='One earliest frozen observation per analytic origin, supplied unchanged for the next 30 calendar bars or end of archive. '
              'Native nearest-by-price comparator is fixed before reading the follow-up. Later D1 LP and chop observations '
              'are not evidence for original admission, successful trades, or a 30-day trading-rule lifetime. No native comparator '
              'is assumed if none was published; exact distance ties are explicit.'))
    print(len(rows),dict(counts))


if __name__=='__main__':main()
