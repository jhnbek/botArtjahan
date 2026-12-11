"""Independent pre-2024 Bybit histories for the five non-BTC markets in the user's six-coin universe."""
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
import argparse
from recent_turns import HERE,TRAINING,DAY,Bar,BybitHistoryClient,raw_windows,inspect_window,digest,read,save,utc
from interval_neighbor_fast import one

MARKETS=('ETHUSDT','SOLUSDT','ZECUSDT','NEARUSDT','XRPUSDT')
def millis(y):return int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000)
START,END=millis(2020),millis(2024)
FOLDER=HERE/'early_turns'

def file(m):return HERE/'market'/f'bybit_linear_{m}_1d_{START}_{END}.json'

def screen(m):
    f=file(m);r=read(f);identity=r['identity']
    assert (identity['category'],identity['interval'],identity['symbol'])==('linear','1d',m)
    segments=[];last=None
    for b in r['bars']:
        assert START<=b['open_time_ms'] and b['close_time_ms']<=min(END,r['exchange_snapshot_ms'])
        if b['open_time_ms']!=last:segments.append([])
        segments[-1].append(Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.0))
        last=b['close_time_ms']
    jobs=[];counts=Counter()
    for bars in segments:
        windows=raw_windows(bars);counts['observed_days']+=len(bars)
        for end in range(365,len(bars)+1):
            counts['full_365D_windows']+=1
            if end not in windows:continue
            counts['exact_windows']+=1
            targets=inspect_window(bars,end-365,end,windows[end],counts)
            if targets:
                at=bars[end-1].open_time+DAY
                jobs.append(dict(key=m+'_'+utc(at)[:10],at=at,subjects=targets))
    source=dict(symbol=m,source=f.relative_to(TRAINING.parent).as_posix(),source_sha256=digest(f))
    save(FOLDER/(m+'_plan.json'),dict(market=m,source=source,source_code_sha256=digest(Path(__file__)),
         segments=[(utc(s[0].open_time),utc(s[-1].open_time+DAY)) for s in segments],counts=counts,jobs=jobs))
    print(m,counts['full_365D_windows'],len(jobs),flush=True)


def replay(m):
    plan=FOLDER/(m+'_plan.json');s=read(plan)
    out=FOLDER/(m+'_native.json');cfg=digest(plan)
    current=read(out) if out.exists() else dict(plan_sha256=cfg,rows=[])
    assert current['plan_sha256']==cfg
    done={r['key'] for r in current['rows']}
    for j in s['jobs']:
        if j['key'] in done:continue
        row=one(s['source'],j)
        current['rows'].append(row);save(out,current)
    save(out,current)
    print(m,len(current['rows']),flush=True)

def summary():
    counts=Counter();phases=Counter();positives=[];sources={}
    for m in MARKETS:
        plan=FOLDER/(m+'_plan.json');a=read(plan);f=FOLDER/(m+'_native.json');r=read(f)
        assert r['plan_sha256']==digest(plan) and {q['key'] for q in a['jobs']}=={q['key'] for q in r['rows']}
        counts.update(a['counts']);sources[m]=dict(plan_sha256=digest(plan),replay_sha256=digest(f),ranges=a['segments'])
        for j in r['rows']:
            phases[j['phase']]+=1
            positives.extend(dict(clock=j['key'],**v) for v in j['target_or_positive_pairs'] if v['verdict'])
    save(HERE/'early_turns.json',dict(markets=sources,counts=counts,phases=phases,actual_overrides=positives))
    print(counts,phases,len(positives))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('fetch','screen','replay','summary'));a=p.parse_args();FOLDER.mkdir(exist_ok=True)
    if a.mode=='fetch':
        c=BybitHistoryClient(cache_dir=HERE/'market',timeout=15,retries=2)
        for m in MARKETS:print(m,len(c.fetch_range(m,'1d',START,END,category='linear')['bars']),flush=True)
    elif a.mode=='summary':summary()
    else:
        for m in MARKETS:(screen if a.mode=='screen' else replay)(m)
