"""Find additional real comparisons between monthly observation dates using closed daily geometry."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from levels import HERE, OLD, date_of, digest, read, save
from frames import PARAMS
from monthly_turn_sources import sources
from transfer_witnesses import source, run
from candidate.engine.level_discovery import Bar, DiscoveryParams, author_atr_series, inflection_anchors
from candidate.engine.level_structure import level_events

FOLDER=HERE/'daily_turn_screen'


def other_clocks():
    result={j['key'] for a in (read(OLD/'combined_plan.json'),read(HERE/'plan.json')) for j in a['jobs']}
    for fn in ('transfer_plan_original_203.json','transfer_plan_additional_201.json','monthly_transfer_plan.json'):
        result.update(j['key'] for j in read(HERE/fn)['jobs'])
    return result


def possible(bars,kind,i,atrs,p):
    high=kind=='H';b=bars[i];price=b.high if high else b.low
    prev=bars[i-p.paranormal_lookback:i]
    if (high and price<=max(x.high for x in prev)) or (not high and price>=min(x.low for x in prev)):
        return False
    if (high and bars[i+1].close>b.close) or (not high and bars[i+1].close<b.close):
        return False
    earlier=min(x.close for x in prev) if high else max(x.close for x in prev)
    return bool(atrs[i]) and abs(price-earlier)>=p.inflection_move_atr*atrs[i]


def opportunity(raw,bars,atrs,i,kind):
    price=bars[i].high if kind=='H' else bars[i].low
    start=max(0,i-364);stop=min(len(bars),i+365)
    cap=price*max(PARAMS.touch_price_fraction,PARAMS.confirmed_near_price_fraction)
    def nearby(j):
        b=bars[j]
        return (max(b.open,b.close)<=price and abs(b.high-price)<=cap if kind=='H'
                else min(b.open,b.close)>=price and abs(b.low-price)<=cap)
    if not any(nearby(j) for j in range(start,i)) or not any(nearby(j) for j in range(i+1,stop)):
        return None
    # Generic profile events only choose replay dates. The complete selector
    # later rebuilds origin constraints and all own/foreign attribution.
    ev=level_events(bars[start:stop],price,PARAMS,atrs[start:stop])
    ordinary=[e for e in ev if e['kind']==kind and e['role'] in ('touch','near_touch') and e['confirms_level']]
    pre=[start+e['index'] for e in ordinary if start+e['known_index']<i]
    post=[(start+e['index'],start+e['known_index']) for e in ordinary if start+e['index']>i]
    lp=[start+e['index'] for e in ev if e['role'] in ('false_breakout','false_breakout_two_bar') and start+e['known_index']<i]
    if not pre or not post or not lp:return None
    first=min(k for j,k in post)+1
    # Both an older ordinary test and an older LP must still fit in the 365 closed bars.
    last=min(len(bars),max(pre)+365,max(lp)+365)
    if first>last:return None
    return dict(origin=raw[i]['open_time'][:10],kind=kind,price=price,pre=pre,post=post,lp=lp,
                first_clock_index=first,last_clock_index=last)


def scan(job):
    file=FOLDER/(job['symbol']+'.json')
    signature=digest(Path(__file__))
    if file.exists() and read(file)['script_sha256']==signature:return job['symbol'],'cached'
    raw=source(job['source'],job['source_sha256'])
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in raw]
    params=DiscoveryParams();base=replace(params,current_leg_inflection=False)
    atrs=author_atr_series(bars);windows=defaultdict(list);evidence={};counts=Counter()
    for i in range(max(params.paranormal_lookback,params.atr_period+1),len(bars)-params.pivot_wing):
        for kind in ('H','L'):
            if not possible(bars,kind,i,atrs,params):continue
            counts['candidate_extremes']+=1
            d=opportunity(raw,bars,atrs,i,kind)
            if d is None:continue
            identity=i,kind;evidence[identity]=d
            for end in range(d['first_clock_index'],d['last_clock_index']+1):
                windows[end].append(identity)
    found=defaultdict(list);earlier=other_clocks()
    for end,keys in sorted(windows.items()):
        start=max(0,end-365);part=bars[start:end]
        at=raw[end-1]['close_time_ms']
        key=job['symbol']+'_'+date_of(at)
        if key in earlier:continue
        counts['new_full_daily_prefixes_tested']+=1
        proposal=inflection_anchors(part,params)
        available=[(i,k,proposal[i-start,k]) for i,k in keys if (i-start,k) in proposal
                   and proposal[i-start,k].get('current_leg_reaction') and proposal[i-start,k].get('status')=='confirmed']
        if not available:continue
        base_anchors=inflection_anchors(part,base)
        for i,k,r in available:
            c=r['context'];parent=base_anchors.get((c['parent_index'],c['parent_kind']))
            if parent is None or parent['confirmation_index']>=i-start:continue
            origin=evidence[i,k]
            confirmation=start+r['confirmation_index']
            if not any(post>confirmation and known<end for post,known in origin['post']):continue
            found[i,k].append(dict(key=key,at=at,known_turn_bar=raw[confirmation]['open_time'][:10]))
    targets=[]
    for ident,clocks in sorted(found.items()):
        d=evidence[ident];picks=sorted({0,len(clocks)//2,len(clocks)-1})
        targets.append(dict(origin=d['origin'],price=d['price'],kind=d['kind'],compatible_new_cutoffs=len(clocks),
                            selected=[clocks[j] for j in picks]))
    counts['possible_turn_with_full_three_contact_and_LP_window']=len(evidence)
    counts['distinct_supported_raw_turns']=len(targets)
    save(file,dict(source=job,script_sha256=signature,available_D1=len(raw),counts=counts,selection=targets))
    return job['symbol'],dict(counts)


def make_plan():
    jobs=defaultdict(list);counts=Counter()
    for j in sources():
        d=read(FOLDER/(j['symbol']+'.json'));counts.update(d['counts'])
        for r in d['selection']:
            for clock in r['selected']:
                jobs[clock['key']].append(dict(job=dict(**j,key=clock['key'],at=clock['at']),
                    origin={k:r[k] for k in ('origin','price','kind')},contact=dict(known_turn_bar=clock['known_turn_bar'])))
    planned=[dict(**g[0]['job'],witnesses=[dict(origin=r['origin'],contact=r['contact']) for r in g])
             for _,g in sorted(jobs.items())]
    save(HERE/'daily_transfer_plan.json',dict(counts=counts,jobs=planned,
        scope='All saved non-BTC D1 histories. Search also between month ends for a 20-bar price extreme with native '
              'incoming movement, no next closing extension, a same-side ordinary contact before and after and a prior LP '
              'within 365 bars. The generic ordinary-contact clock screen may differ from the fully contextual selector. '
              'For qualifying daily prefixes identify raw structural turns with retained parents. Replay the whole selector '
              'on earliest, median and latest still-unchecked candidate dates per distinct origin.'))
    print(counts,'new full replays',len(planned))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('scan','plan','run'));p.add_argument('--workers',type=int,default=1)
    a=p.parse_args()
    if a.mode=='plan':make_plan()
    else:
        FOLDER.mkdir(exist_ok=True);(HERE/'transfer_witnesses').mkdir(exist_ok=True)
        jobs=sources() if a.mode=='scan' else read(HERE/'daily_transfer_plan.json')['jobs']
        with ProcessPoolExecutor(max_workers=a.workers) as exe:
            for f in as_completed([exe.submit(scan if a.mode=='scan' else run,j) for j in jobs]):print(*f.result(),flush=True)
