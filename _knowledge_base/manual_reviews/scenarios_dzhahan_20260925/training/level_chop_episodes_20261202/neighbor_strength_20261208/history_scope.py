"""Compare the native selector's actual public output with a shorter archived audit."""
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from datetime import datetime
import argparse
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/'author_replies_20261208'
sys.path[:0]=[str(REVIEW),str(HERE.parent/'level_completion_20261207')]
from departure_study import jobs
from levels import get_frame
from panels import chart_bands
from entry_availability import history
from prior_reactions import market_source
from review_data import DAY, digest, read, save, stamp, utc
from transfer_witnesses import discover_author_daily_levels
from candidate.engine.level_history import daily_level_history
from candidate.engine import level_discovery as discovery

SENTINELS={
    'LDOUSDT_2026-06-04':[.3331,.3349,.3421],
    'LDOUSDT_2026-06-05':[.3331,.3349,.3421],
    'VIRTUALUSDT_2026-09-28':[.6724,.6642,.678],
    'BTCUSDT_2025-10-27':[107432.6,108455.1],
    'BTCUSDT_2025-12-04':[85211.1,86148.4],
    'BTCUSDT_2026-01-19':[97963.2],
    'LINKUSDT_2026-05-11':[10.865],
    '1000PEPEUSDT_2026-05-14':[.003952,.003984],
    'ADAUSDT_2026-02-19':[.2681],
    'WLDUSDT_2024-10-30':[2.145],
}

def compact(rows,prices,returned):
    out={}
    for price in prices:
        r=next((v for v in rows if v['price']==price),None)
        out[str(price)]=dict(decision=r['decision'] if r else 'absent', origin=r and (r.get('origin') or r['bsu_time'][:10]),
            reasons=r['reasons'] if r else [], representative=r and (r.get('representative_price') or r.get('representative')),
            stronger=r and (r.get('stronger_price') or r.get('stronger')), returned=price in returned)
    return out

def snapshot(raw,clock,prices):
    snap=discover_author_daily_levels(raw,clock)
    recent,metadata=daily_level_history(raw,interval='1d',as_of_ms=clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    native=sorted(r['price'] for r in snap['selection_audit'] if r['decision']=='kept')
    levels={r['price']:dict(kb_status=r['kb_status'],scope=r['scope']) for r in snap['levels']}
    expected=public_filter(recent,native)
    assert sorted(levels)==expected
    return dict(selector_kept=native,public=sorted(levels),public_details=levels,
                prices=compact(snap['selection_audit'],prices,levels),input_days=len(raw),working_days=len(recent),
                retained_start=recent[0]['open_time'][:10],lookback_months=metadata['months'])

def public_filter(raw,kept):
    bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    params=discovery.DiscoveryParams()
    atr=discovery.atr_at(bars,len(bars)-1,params.atr_period)
    return sorted(p for p in kept if abs(p-bars[-1].close)/atr<=params.nearest_window_atr)

def run(key):
    market,day=key.split('_')
    clock=stamp(day)
    jobs_by_key=jobs()
    item=jobs_by_key.get(key)
    prices=SENTINELS.get(key,[])
    if market in ('BTCUSDT','LDOUSDT','VIRTUALUSDT'):
        source,refs=history(market)
    else:
        identity=(item or next(i for i in jobs_by_key.values() if i['job']['symbol']==market))['job']
        refs=[dict(file=identity['source'],sha256=identity['source_sha256'])]
        source=market_source(identity['source'],identity['source_sha256'])
    raw=[b for b in source if b['close_time_ms']<=clock]
    assert raw and raw[-1]['close_time_ms']==clock
    out=HERE/'history_scope'
    out.mkdir(exist_ok=True)
    file=out/(key+'.json')
    config=dict(key=key,clock=clock,code=digest(Path(__file__)),sources=refs,prices=prices)
    if file.exists() and read(file)['configuration']==config:
        return key,'cached'
    full=snapshot(raw,clock,prices)
    short_raw=raw[-365:]
    frame=get_frame(key,[key] if item['shared'] else []) if item else None
    if frame:
        assert len(short_raw)==frame['closed_days'] and short_raw[0]['open_time'][:10]==frame['history_start']
        assert frame['job']['source_sha256']==refs[0]['sha256']
        native=frame['variants']['native']
        returned=public_filter(short_raw,native)
        short=dict(selector_kept=native,public=returned,prices=compact(frame['rows'],prices,returned),
                   input_days=len(short_raw),retained_start=frame['history_start'],source='prior_archived_audit_and_exact_public_distance_gate')
    else:
        short=snapshot(short_raw,clock,prices)
    lines=[]
    if frame:
        for band in chart_bands(frame,item['labels']):
            lo,hi=band['pixel_band']
            lines.append(dict(**band,selection_short=any(lo<=p<=hi for p in short['selector_kept']),
                public_short=any(lo<=p<=hi for p in short['public']),selection_full=any(lo<=p<=hi for p in full['selector_kept']),
                public_full=any(lo<=p<=hi for p in full['public'])))
    save(file,dict(configuration=config,full=full,short=short,lines=lines))
    return key,len(short['selector_kept']),len(short['public']),len(full['selector_kept']),len(full['public'])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('keys',nargs='*')
    parser.add_argument('--all',action='store_true')
    parser.add_argument('--workers',type=int,default=2)
    opts=parser.parse_args()
    keys=sorted(set(jobs())|set(SENTINELS)) if opts.all else opts.keys or list(SENTINELS)
    with ProcessPoolExecutor(max_workers=opts.workers) as pool:
        for result in pool.map(run,keys):
            print(*result,flush=True)
