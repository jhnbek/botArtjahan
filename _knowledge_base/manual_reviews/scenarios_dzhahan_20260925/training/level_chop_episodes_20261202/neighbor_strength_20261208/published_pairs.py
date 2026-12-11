"""Screen direct competitors of retained representatives before rerunning downstream gates."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path
from candidate_validation import HERE, market_input, jobs, get_frame, chart_bands, read, save, digest
from d1_review import geometry, discovery, OWN

LINKED={'same_area_qualified_origin','same_area_dominated_own_evidence','same_area_stronger_current_leg_origin','same_area_more_independent_departures'}

def compare_rows(rows,raw):
    by_price={r['price']:r for r in rows}
    links=[r for r in rows if r.get('representative') in by_price and by_price[r['representative']]['decision']=='kept'
           and set(r['reasons']) & LINKED and any(t[0]==r['origin'] for t in r['touches'])]
    bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    atrs=discovery.author_atr_series(bars)
    indices={b['open_time'][:10]:i for i,b in enumerate(raw)}
    @lru_cache(maxsize=None)
    def evidence(price):
        row=by_price[price]
        origin=indices[row['origin']]
        events=geometry.level_events(bars,price,OWN,atrs)
        days=set();intervals=[];origin_reacted=False
        for e in events:
            if not e.get('confirms_level'):
                continue
            i=e['index']
            days.add(i)
            dep=geometry.ordinary_held_departure(bars,i,price,e['kind'],OWN,atrs)
            if dep:
                intervals.append((i,max(dep['known_index'],e['known_index'])))
                origin_reacted|=i==origin and price==(bars[i].low if e['kind']=='L' else bars[i].high)
        groups=[]
        for i,k in sorted(intervals):
            if groups and i<=groups[-1][1]:
                groups[-1][1]=max(k,groups[-1][1])
            else:
                groups.append([i,k])
        return dict(origin=row['origin'],origin_reacted=origin_reacted,contacts=len(days),
                    patterns=sum(e['role'] in ('false_breakout','false_breakout_two_bar') for e in events),
                    episodes=[(raw[i]['open_time'][:10],raw[k]['close_time']) for i,k in groups])
    possible=defaultdict(list)
    for r in links:
        p,other=r['price'],r['representative']
        first=evidence(p)
        if not first['origin_reacted'] or len(first['episodes'])<2:
            continue
        second=evidence(other)
        if not second['origin_reacted'] and len(first['episodes'])>len(second['episodes']):
            possible[other].append(dict(price=p,independent=first,incumbent=second))
    return dict(possible), len(links)

def run(key):
    raw,clock,item,refs=market_input(key)
    frame=get_frame(key,[key] if item['shared'] else [])
    raw=raw[-365:]
    assert frame['closed_days']==len(raw) and frame['history_start']==raw[0]['open_time'][:10]
    folder=HERE/'published_pairs'
    folder.mkdir(exist_ok=True)
    file=folder/(key+'.json')
    config=dict(key=key,clock=clock,code=digest(Path(__file__)),frame_version=frame['version'],source=frame['job']['source_sha256'])
    if file.exists() and read(file)['configuration']==config:
        return key,'cached'
    possible,links=compare_rows(frame['rows'],raw)
    before=set(frame['variants']['native']);after=before.copy()
    for old,peers in possible.items():
        if len(peers)==1:
            after.remove(old);after.add(peers[0]['price'])
    lines=[]
    for band in chart_bands(frame,item['labels']):
        lo,hi=band['pixel_band']
        lines.append(dict(**band,before=any(lo<=p<=hi for p in before),proposed=any(lo<=p<=hi for p in after)))
    save(file,dict(configuration=config,linked_origins=links,possible=possible,proposed_added=sorted(after-before),
        proposed_removed=sorted(before-after),lines=lines,downstream_replay=False))
    return key,len(possible),len(after-before)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('keys',nargs='*')
    parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args()
    keys=args.keys or sorted(jobs())
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run,k) for k in keys]
        for i,future in enumerate(as_completed(futures),1):
            result=future.result()
            if len(keys)<20 or i%25==0:print(i,*result,flush=True)
