"""Recover older chart-price evidence for the two queried markets on the same Bybit contract."""
from datetime import datetime,timezone
import sys
from replay import HERE, TRAINING, DAY, read, save, source_cases
from apply_chart_answers import indexed_rows
from knowledge_bot.scenario_bybit_history import BybitHistoryClient
from knowledge_bot.scenario_market_match import price_at_y


START=int(datetime(2020,1,1,tzinfo=timezone.utc).timestamp()*1000)
END=int(datetime(2024,1,1,tzinfo=timezone.utc).timestamp()*1000)


def run(fetch):
    cases={c['scenario_id']:c for c in source_cases()}
    align=indexed_rows(TRAINING/'market_hourly_alignment.jsonl')
    result=[]
    for sid,reference in [(198,.2681),(218,.003952)]:
        c=cases[sid]
        cache=HERE/'market'
        f=cache/f"bybit_linear_{c['market_symbol']}_1d_{START}_{END}.json"
        if not fetch and not f.is_file(): raise FileNotFoundError(f)
        doc=BybitHistoryClient(cache_dir=cache,retries=2,timeout=20).fetch_range(c['market_symbol'],'1d',START,END,
                  category=c['market_category'],as_of_ms=END)
        a=align[sid]
        assert a['accepted'] and a['symbol']==c['market_symbol']
        low,high=sorted(price_at_y(a,c['level_y']+off) for off in (-1,1))
        assert doc['bars'] and doc['bars'][-1]['close_time_ms']==END
        assert all(y['open_time_ms']==x['close_time_ms'] for x,y in zip(doc['bars'],doc['bars'][1:]))
        hits=[dict(day=b['open_time'][:10],side=k,price=b[k],open=b['open'],close=b['close'],
                   exact_reference=b[k]==reference) for b in doc['bars'] for k in ('high','low') if low<=b[k]<=high]
        closest=min(((abs(b[k]-reference),b['open_time'][:10],k,b[k]) for b in doc['bars'] for k in ('low','high')))
        result.append(dict(scenario=sid,market=c['market_symbol'],reference=reference,one_pixel_H1=[low,high],
            available_D1=len(doc['bars']),first_available=doc['bars'][0]['open_time'],last_available=doc['bars'][-1]['open_time'],
            dates_with_extreme_in_band=hits,closest_to_reference=closest,
            range_crossings=sum(b['low']<reference<b['high'] for b in doc['bars']),
            cache_file=f.relative_to(HERE).as_posix(),cache_sha256=doc['source_cache_sha256']))
        print(sid,doc['bar_count'],len(hits),closest,flush=True)
    save(HERE/'early_contacts.json',dict(window='Available Bybit linear D1 in [2020-01-01, 2024-01-01). '
         'Dates before contract data availability are not evidence of absence. Geometric matches do not identify the author origin.',
         rows=result))


if __name__=='__main__': run(sys.argv[-1]=='fetch')
