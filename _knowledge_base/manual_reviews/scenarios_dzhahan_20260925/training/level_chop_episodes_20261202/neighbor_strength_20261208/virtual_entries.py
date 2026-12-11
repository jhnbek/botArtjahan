"""Like-for-like pre-comparison shadow outcomes on the newly encountered VIRTUAL neighbors."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/'author_replies_20261208'
sys.path.insert(0,str(REVIEW))
import entry_comparison as replay
import review_data as data
from review_data import stamp,utc,DAY,MINUTE,HOUR,read,save,digest,TRAIN
from entry_availability import history as daily_sources
from level_entry_summary import dated_structural_stop

MARKET='VIRTUALUSDT'
PRICES=(.6603,.6374,.6724)
FIRST=stamp('2026-07-17')
END=stamp('2026-09-28')
CACHE=HERE/'market'
RUNS=HERE/'virtual_cycles'
ORIGINAL_HISTORY=data.history

def set_inputs():
    CACHE.mkdir(exist_ok=True)
    RUNS.mkdir(exist_ok=True)
    data.CACHE=CACHE
    replay.RUNS=RUNS
    replay.END=END
    def closed_daily(market):
        rows,refs=daily_sources(market)
        return [r for r in rows if r['close_time_ms']<=END],refs
    replay.daily=closed_daily

def jobs():
    rows=daily_sources(MARKET)[0]
    clocks=set()
    windows=set()
    for lv in PRICES:
        p=Decimal(str(lv))
        for bar in rows:
            at=bar['open_time_ms']
            if FIRST<=at<END and (Decimal(str(bar['high']))>=p*Decimal('.997')
                                   and Decimal(str(bar['low']))<=p*Decimal('1.003')):
                windows.add((at-MINUTE,at+DAY))
                for clock in (at-DAY,at):
                    if FIRST<=clock<END:
                        clocks.add((MARKET,lv,clock))
    return sorted(clocks),sorted(windows)

def covers(a,b,spans):
    end=a
    for start,stop,path in sorted(spans):
        if stop<=end:
            continue
        if start>end:
            break
        end=stop
        if end>=b:
            return True
    return False

@lru_cache(maxsize=64)
def exact_minutes(market,tf,start,end):
    if tf!='1m':
        return ORIGINAL_HISTORY(market,tf,start,end)
    exact=CACHE/f'bybit_linear_{market}_{tf}_{start}_{end}.json'
    if exact.is_file():
        return ORIGINAL_HISTORY(market,tf,start,end)
    spans=data.inventory()[market,tf]
    if any(a<=start and end<=b for a,b,path in spans):
        return ORIGINAL_HISTORY(market,tf,start,end)
    hits=[(a,b,path) for a,b,path in spans if start<b and a<end]
    if not covers(start,end,hits):
        return ORIGINAL_HISTORY(market,tf,start,end)
    # Join only when the union proves coverage, then verify every actual minute.
    by_time={}
    for a,b,path in hits:
        for r in read(path)['bars']:
            t=r['open_time_ms']
            if start<=t and r['close_time_ms']<=end:
                if t in by_time:
                    assert [by_time[t][k] for k in ('open','high','low','close')]==[r[k] for k in ('open','high','low','close')]
                by_time[t]=r
    assert sorted(by_time)==list(range(start,end,MINUTE))
    ref_file=CACHE/f'joined_{market}_{tf}_{start}_{end}.json'
    refs=[dict(file=path.relative_to(TRAIN.parent).as_posix(),sha256=digest(path)) for a,b,path in hits]
    save(ref_file,dict(source_parts=refs,start=start,end=end))
    return [by_time[t] for t in sorted(by_time)],dict(file=ref_file.relative_to(TRAIN.parent).as_posix(),sha256=digest(ref_file))

def setup():
    set_inputs()
    replay.history=exact_minutes

def plan():
    set_inputs()
    clocks,windows=jobs()
    spans=data.inventory()[MARKET,'1m']
    absent=[(utc(a),utc(b)) for a,b in windows if not covers(a,b,spans)]
    save(HERE/'virtual_entries_plan.json',dict(market=MARKET,prices=PRICES,first=utc(FIRST),cutoff=utc(END),
        clocks=len(clocks),minute_dates=len(windows),missing_local_windows=absent))
    print(len(clocks),'cycles,',len(windows),'minute days, missing:',absent,flush=True)

def fetch():
    setup()
    for a,b in jobs()[1]:
        rows,_=exact_minutes(MARKET,'1m',a,b)
        assert len(rows)==1441
    print('minute dates complete',flush=True)

def run(job):
    setup()
    replay.run(job)
    return job

def evaluate():
    setup()
    signals={}
    for j in jobs()[0]:
        r=read(replay.path_for(j))
        s=r['first_signal']
        if s:
            ident=s['level'],s['observed_at_ms'],s['direction'],s['entry']
            signals.setdefault(ident,s)
    specs=read(data.STUDY/'level_tick_sources.json')['instruments'][MARKET]
    hs=replay.hours(MARKET)[0]
    d1=replay.daily(MARKET)[0]
    rows=[]
    for key,s in sorted(signals.items()):
        exits={}
        for variant in replay.STOP_VARIANTS:
            sources={}
            stop,proof=dated_structural_stop(dict(market=MARKET),s,hs,d1,float(specs['tick']),variant,sources,False)
            exits[variant]=(replay.exit_for(s,Decimal(str(stop)),MARKET) if stop is not None else dict(result='no_causal_stop'))
            exits[variant]['stop_proof']=proof
            if exits[variant].get('known_utc'):
                assert stamp(exits[variant]['known_utc'])<=END
        rows.append(dict(price=s['level'],utc=s['utc'],direction=s['direction'],entry=s['entry'],exits=exits))
    counts={str(p):{v:Counter(r['exits'][v]['result'] for r in rows if r['price']==p) for v in replay.STOP_VARIANTS} for p in PRICES}
    old=read(REVIEW/'entry_results.json')['signals']
    reference=[r for r in old if r['signal']['level']==.6724 and r['signal']['observed_at_ms']<END]
    present={r['utc']:r for r in rows if r['price']==.6724}
    assert set(present)=={r['signal']['utc'] for r in reference}
    for r in reference:
        for v,e in r['exits'].items():
            res=e['result'] if e.get('known_utc') is None or stamp(e['known_utc'])<=END else 'open'
            assert present[r['signal']['utc']]['exits'][v]['result']==res
    save(HERE/'virtual_entries.json',dict(cutoff=utc(END),from_utc=utc(FIRST),cycles=len(jobs()[0]),counts=counts,
        signals=rows,equal_fixed_price_permissions=True,original_06724_signals_and_both_stops_reproduced=len(reference)))
    print(counts,flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('plan','fetch','run','evaluate'))
    parser.add_argument('--workers',type=int,default=2)
    a=parser.parse_args()
    if a.mode=='plan':
        plan()
    elif a.mode=='fetch':
        fetch()
    elif a.mode=='evaluate':
        evaluate()
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as pool:
            list(pool.map(run,jobs()[0]))
