"""Reconstruct returns to the questioned ADA and PEPE prices back to contract listing."""
from collections import Counter
from itertools import groupby

from price_effect import observation
from replay import DAY, HERE, TRAINING, digest, read, save, source_cases
from knowledge_bot.scenario_bybit_history import _hash


def visits(bars,price,at):
    closes={b['open_time_ms']:b for b in bars}
    groups=[list(g) for touches,g in groupby(bars,key=lambda b:b['low']<=price<=b['high']) if touches]
    episodes=[]
    totals=Counter()
    for group in groups:
        first,last=group[0],group[-1]
        pre=closes.get(first['open_time_ms']-DAY)
        after=closes.get(last['open_time_ms']+DAY)
        assert all(b is None or b['high']<price or b['low']>price for b in (pre,after))
        dates=[]
        for b in group:
            if b['open_time_ms']-bars[0]['open_time_ms']<10*DAY:
                result=None
            else:
                result=observation(bars,price,b['close_time_ms'])
                assert result['range_touch'] and b['close_time_ms']<=at
                totals['closes_with_LP']+=bool(result['daily_false_breakouts'])
                totals['closes_in_chop']+=result['active_daily_chop']
            totals['exact_wick_days']+=b['high']==price or b['low']==price
            dates.append(dict(day=b['open_time'][:10],low=b['low'],high=b['high'],close=b['close'],
                exact_wicks=[side for side in ('high','low') if b[side]==price],closed_D1_geometry=result))
        episodes.append(dict(first=dates[0]['day'],last=dates[-1]['day'],bars=len(dates),days=dates,
            first_whole_bar_after=after['open_time'][:10] if after else None,
            next_bar_side=('above' if after['low']>price else 'below') if after else None))
    return dict(price=price,episodes=episodes,totals=dict(totals,range_intersections=sum(len(g) for g in groups),
                                                          distinct_range_visits=len(groups)))


def run():
    cases={r['scenario_id']:r for r in source_cases()}
    early={r['scenario']:r for r in read(HERE/'early_contacts.json')['rows']}
    results=[]
    for sid,levels in [(198,[.2681]),(218,[.003952,.003984])]:
        case=cases[sid]
        old=HERE/early[sid]['cache_file']
        newer=TRAINING.parent/case['source_daily_cache']
        archive_doc=read(old)
        expected=archive_doc.pop('cache_sha256')
        assert digest(newer)==case['source_daily_cache_sha256'] and _hash(archive_doc)==expected==early[sid]['cache_sha256']
        archive=archive_doc['bars']+read(newer)['bars']
        at=case['signal_d1_open_time_ms']
        bars=[b for b in archive if b['close_time_ms']<=at]
        assert bars[-1]['close_time_ms']==at and all(b['close_time_ms']==c['open_time_ms'] for b,c in zip(bars,bars[1:]))
        rows=[visits(bars,level,at) for level in levels]
        results.append(dict(scenario=sid,market=case['market_symbol'],first=bars[0]['open_time'][:10],
                            last=bars[-1]['open_time'][:10],bar_count=len(bars),levels=rows))
        print(sid,[(r['price'],r['totals']) for r in rows],flush=True)
    save(HERE/'origin_visits.json',dict(cases=results,
        scope='A visit is an uninterrupted run of D1 ranges containing the price. Range intersections include crossings. '
              'False breakouts and chop were re-evaluated at each completed touching bar on the closed prefix only. '
              'These counts do not identify an author origin or a profitable entry.'))


if __name__=='__main__':run()
