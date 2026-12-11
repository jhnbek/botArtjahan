"""Collect every D1 false breakout at the two dated BTC comparators and all twenty deferred archive cases."""
from datetime import datetime, timezone
from functools import lru_cache
from collections import defaultdict
import sys
from levels import HERE, OLD, TRAINING, digest, read, save, source_cases
from frames import ROOT
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_bybit_history import BybitHistoryClient

MINUTE,HOUR,DAY=60000,3600000,86400000
CACHE=HERE/'market'


def stamp(s):
    return int(datetime.fromisoformat(s).timestamp()*1000)


def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()


def plan():
    closes=read(OLD/'runtime_audit.json')['rows']
    inventory={r['scenario_id']:r for r in source_cases()}
    jobs=[]
    for r in closes:
        if not (r['before']['execution_signal'] and r['after']['reason']=='breakout_entry_too_far_from_level'):
            continue
        c=inventory[r['scenario']]
        permission=c['signal_d1_open_time_ms']+DAY
        jobs.append(dict(key='case_'+str(r['scenario']),market=c['market_symbol'],level=c['level'],
            permission=permission,start=r['info_cutoff'],end=permission+30*HOUR,side=r['before']['action'],
            daily=c['source_daily_cache'],hourly=c['source_hourly_cache'],local=False,
            daily_digest=c['source_daily_cache_sha256'],hourly_digest=c['source_hourly_cache_sha256']))
    assert len(jobs)==20
    btc=next(j['source'] for j in read(OLD/'combined_plan.json')['jobs'] if j['symbol']=='BTCUSDT')
    source=TRAINING.parent/btc
    bars=read(source)['bars']
    frame=read(HERE.parent/'level_checks_100plus/BTC_august.json')
    start=frame['cutoff']
    assert utc(start)[:10]=='2025-08-22'
    scope_end=stamp('2026-09-24T00:00:00+00:00')
    prices={114710.:'2025-07-25',116123.:'2025-07-22'}
    for level,origin in prices.items():
        assert any(r['origin']==origin and r['price']==level for r in frame['rows'])
        for i,b in enumerate(bars):
            if not start<=b['open_time_ms']<scope_end:
                continue
            if not any(a['low']<=level<=a['high'] for a in bars[i-1:i+1]):
                continue
            evidence=analyze_prerequisites_with_author_atr(bars[:i+1],level)['evidence']
            for side,facts in evidence.items():
                if not facts:continue
                permission=b['close_time_ms']
                assert all(f['known_at_ms']==permission for f in facts)
                jobs.append(dict(key=f"local_{int(level)}_{b['open_time'][:10]}_{side}",market='BTCUSDT',level=level,local=True,
                    permission=permission,start=permission,end=permission+30*HOUR,side=side,day=b['open_time'][:10],daily=btc,
                    daily_digest=digest(source),role='author_conditional_local' if level==114710 else 'author_rejected_counterfactual',
                    daily_evidence=[dict(code=f['code'],dates=[bars[k]['open_time'][:10] for k in f['bar_indices']]) for f in facts]))
    assert len({j['key'] for j in jobs})==len(jobs)
    return dict(local_start=utc(start),local_end_exclusive=utc(scope_end),local_snapshot=digest(HERE.parent/'level_checks_100plus/BTC_august.json'),
                source_audit_sha256=digest(OLD/'runtime_audit.json'),jobs=jobs)


@lru_cache(maxsize=1)
def available():
    found=defaultdict(list)
    for p in TRAINING.rglob('bybit_linear_*.json'):
        fields=p.stem.split('_')
        if len(fields)!=6 or fields[3] not in ('1m','1h'):continue
        symbol,interval=fields[2:4]
        try:a,b=map(int,fields[-2:])
        except ValueError:continue
        found[symbol,interval].append((a,b,p))
    return found


def market_range(symbol,interval,start,end,fetch=False):
    candidates=[(b-a,str(p),a,b,p) for a,b,p in available()[symbol,interval] if a<=start and end<=b]
    exact=CACHE/f'bybit_linear_{symbol}_{interval}_{start}_{end}.json'
    if exact.is_file():
        a,b,path=start,end,exact
    elif candidates:
        _,_,a,b,path=min(candidates)
    elif fetch:
        a,b,path=start,end,exact
    else:
        raise FileNotFoundError(exact)
    book=BybitHistoryClient(cache_dir=path.parent,timeout=12,retries=2).fetch_range(symbol,interval,a,b,as_of_ms=end)
    if not fetch:assert book['cache_hit']
    data=[bar for bar in book['bars'] if start<=bar['open_time_ms']<end]
    step=HOUR if interval=='1h' else MINUTE
    assert [r['open_time_ms'] for r in data]==list(range(start,end,step)),(symbol,interval,start,end)
    return data,dict(file=path.relative_to(ROOT).as_posix(),sha256=digest(path))


def inputs(job,fetch=False):
    t,end=job['start'],job['end']
    minute,msrc=market_range(job['market'],'1m',t-MINUTE,end,fetch)
    if job['local'] and not job.get('hourly'):
        hourly,hsrc=market_range(job['market'],'1h',job['permission']-15*DAY,end,fetch)
    else:
        hpath=TRAINING.parent/job['hourly']
        assert digest(hpath)==job['hourly_digest']
        hourly=read(hpath)['bars']
        hsrc=dict(file=hpath.relative_to(ROOT).as_posix(),sha256=job['hourly_digest'])
    dpath=TRAINING.parent/job['daily']
    assert digest(dpath)==job['daily_digest']
    daily=read(dpath)['bars']
    ohlc=('open','high','low','close')
    aggregate=lambda span:[span[0]['open'],max(m['high'] for m in span),min(m['low'] for m in span),span[-1]['close']]
    hours={b['open_time_ms']:b for b in hourly}
    for ts in range(t,end,HOUR):
        j=1+(ts-t)//MINUTE
        span=minute[j:j+60]
        assert len(span)==60 and aggregate(span)==[hours[ts][k] for k in ohlc],(job['key'],utc(ts))
    return daily,hourly,minute,dict(minutes=msrc,hourly=hsrc,daily=dict(file=dpath.relative_to(ROOT).as_posix(),sha256=job['daily_digest']))


if __name__=='__main__':
    if sys.argv[1]=='plan':
        data=plan()
        save(HERE/'entry_plan.json',data)
        print([(j['key'],j.get('daily_evidence')) for j in data['jobs'] if j['local']])
    else:
        assert sys.argv[1] in ('fetch','verify')
        jobs=read(HERE/'entry_plan.json')['jobs']
        for j in jobs:
            _,_,m,sources=inputs(j,sys.argv[1]=='fetch')
            print(j['key'],len(m),flush=True)
