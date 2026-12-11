"""Check the remaining dense VIRTUAL windows with the previously calibrated necessary native role gates."""
from pathlib import Path
from collections import Counter
from recent_turns import HERE,TRAINING,DAY,Bar,raw_windows,inspect_window,read,save,digest,sources,saved_sources,utc,END
from interval_neighbor_fast import one

def main():
    cfg=next(j for j in sources() if j['symbol']=='VIRTUALUSDT');old,file,new=saved_sources(cfg)
    full=old[-364:]+new
    assert all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(full,full[1:]))
    assert full[-1]['close_time_ms']==END
    payload=HERE/'market'/'VIRTUALUSDT_contiguous_365D_input.json'
    save(payload,dict(bars=full,component_digests=[cfg['source_sha256'],digest(file)]))
    merged=dict(symbol=cfg['symbol'],source=payload.relative_to(TRAINING.parent).as_posix(),source_sha256=digest(payload))
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in full]
    windows=raw_windows(bars);counts=Counter();jobs=[]
    for end in range(365,len(full)+1):
        if end not in windows:
            counts['no_wick_group']+=1
            continue
        counts['exact_window']+=1
        eligible=inspect_window(bars,end-365,end,windows[end],counts)
        if eligible:
            at=full[end-1]['close_time_ms'];jobs.append(dict(key=cfg['symbol']+'_'+utc(at)[:10],at=at,subjects=eligible))
    save(HERE/'recent_VIRTUAL_plan.json',dict(source=merged,counts=counts,jobs=jobs,received=len(new)))
    out=HERE/'recent_VIRTUAL_native.json'
    state=read(out) if out.exists() else dict(source=merged,rows=[])
    assert state['source']==merged
    saved={r['key'] for r in state['rows']}
    for j in jobs:
        if j['key'] not in saved:
            r=one(merged,j);state['rows'].append(r);save(out,state)
    assert len(state['rows'])==len(jobs)
    print(len(jobs),Counter(r['phase'] for r in state['rows']),flush=True)

if __name__=='__main__':main()
