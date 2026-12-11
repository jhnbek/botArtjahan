"""Closed Bybit D1 source for level decisions and intraday sources for a fixed-price research replay."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRAIN = HERE.parent.parent
PREVIOUS = HERE.parent / 'level_completion_20261207'
STUDY = HERE.parent / 'independent_level_checks_20261204'
sys.path.insert(0,str(STUDY))
from entry_cases import DAY, HOUR, MINUTE, read, save, digest, utc
from knowledge_bot.scenario_bybit_history import BybitHistoryClient

def stamp(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)

END = stamp('2026-12-08')
START = stamp('2024-01-01')
MARKETS = {
    'BTCUSDT': ('2025-12-03', (85211.1,86148.4)),
    'LDOUSDT': ('2026-06-03', (.3331,.3421)),
    'VIRTUALUSDT': ('2026-07-17', (.6724,.6642,.6780)),
}
CACHE=HERE/'market'
CACHE.mkdir(exist_ok=True)

@lru_cache(maxsize=1)
def inventory():
    rows=defaultdict(list)
    for f in TRAIN.rglob('bybit_linear_*.json'):
        pieces=f.stem.split('_')
        if len(pieces)==6 and pieces[4].isdigit() and pieces[5].isdigit():
            rows[pieces[2],pieces[3]].append((int(pieces[4]),int(pieces[5]),f))
    return rows

@lru_cache(maxsize=64)
def history(market,tf,start,end):
    exact=CACHE/f'bybit_linear_{market}_{tf}_{start}_{end}.json'
    if exact.is_file():
        a,b,file=start,end,exact
    else:
        matches=[(b-a,str(f),a,b,f) for a,b,f in inventory()[market,tf] if a<=start and end<=b]
        if matches:
            _,_,a,b,file=min(matches)
        else:
            a,b,file=start,end,exact
    api=BybitHistoryClient(cache_dir=file.parent,timeout=18,retries=2)
    result=api.fetch_range(market,tf,a,b,as_of_ms=end)
    bars=[r for r in result['bars'] if start<=r['open_time_ms'] and r['close_time_ms']<=end]
    # Some first D1 inputs start at listing, which is checked across the assembled daily series.
    step={'1m':MINUTE,'1h':HOUR,'1d':DAY}[tf]
    if tf!='1d':
        assert [r['open_time_ms'] for r in bars]==list(range(start,end,step)),(market,tf,utc(start),utc(end))
    return bars,dict(file=file.relative_to(TRAIN.parent).as_posix(),sha256=digest(file))

@lru_cache(maxsize=4)
def daily(m):
    split=stamp('2026-09-27'); last=stamp('2026-12-07')
    parts=[history(m,'1d',a,b) for a,b in [(START,split),(split,last),(last,END)]]
    days=[bar for rows,_ in parts for bar in rows]
    assert days[-1]['close_time_ms']==END and all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(days,days[1:]))
    return days,[ref for _,ref in parts]

def prepare():
    from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
    from decimal import Decimal
    jobs=[];hourly={};minute_windows=set();daily_refs={}
    for m,(first,levels) in MARKETS.items():
        days,refs=daily(m);daily_refs[m]=refs
        hourly_start=stamp(first)-31*DAY
        hourly[m]=[hourly_start,END]
        for lv in levels:
            boundaries=tuple(Decimal(str(lv))*f for f in (Decimal('.997'),Decimal('1.003')))
            for i,b in enumerate(days):
                clock=b['open_time_ms']
                if clock<stamp(first):continue
                day=b['open_time'][:10]
                if Decimal(str(b['high']))>=boundaries[0] and Decimal(str(b['low']))<=boundaries[1]:
                    jobs.append(dict(market=m,level=lv,cycle='D1',start=clock,end=clock+DAY,day=day))
                if not any(r['low']<=lv<=r['high'] for r in days[i-1:i+1]):continue
                facts=analyze_prerequisites_with_author_atr(days[:i+1],lv)['evidence']
                if any(facts.values()) and clock+DAY<END:
                    jobs.append(dict(market=m,level=lv,cycle='closed_D1_LP',start=clock+DAY,end=min(clock+DAY+30*HOUR,END),day=day,
                        LP_evidence={side:[r['code'] for r in evidence] for side,evidence in facts.items() if evidence}))
    for j in jobs:
        for clock in range(j['start'],j['end'],DAY):minute_windows.add((j['market'],clock))
    save(HERE/'plan.json',dict(end_exclusive=utc(END),markets=MARKETS,jobs=jobs,hourly=hourly,daily=daily_refs,
        minute_windows=sorted(minute_windows)))
    print('level/cycle jobs',len(jobs),'minute days',len(minute_windows),flush=True)

def fetch():
    plan=read(HERE/'plan.json')
    requests=[(m,'1h',a,b) for m,(a,b) in plan['hourly'].items()]
    requests.extend((m,'1m',ts-MINUTE,ts+DAY) for m,ts in plan['minute_windows'])
    def one(spec):
        _,ref=history(*spec)
        return ref
    with ThreadPoolExecutor(max_workers=3) as pool:
        refs=list(pool.map(one,requests))
    save(HERE/'market_sources.json',refs)
    print('verified market windows',len(refs),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=('plan','fetch'))
    opt=parser.parse_args()
    prepare() if opt.stage=='plan' else fetch()
