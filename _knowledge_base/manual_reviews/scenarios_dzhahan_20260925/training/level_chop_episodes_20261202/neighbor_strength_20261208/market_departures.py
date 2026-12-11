"""Find independent large daily departures beyond the manually reviewed scenario dates."""
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from importlib import import_module
from pathlib import Path
from candidate_validation import HERE,candidate,version,jobs,market_source
from review_data import DAY,stamp,utc,digest,read,save
from d1_review import geometry,discovery,OWN

def sources():
    out=defaultdict(list)
    for it in jobs().values():
        j=it['job']; pair=j['source'],j['source_sha256']
        if pair not in out[j['symbol']]:out[j['symbol']].append(pair)
    return {m:items for m,items in out.items()}

def scan(spec):
    market,inputs=spec
    dest=HERE/'market_departures'
    dest.mkdir(exist_ok=True)
    file=dest/(market+'.json')
    config=dict(market=market,sources=inputs,code=digest(Path(__file__)),candidate=version())
    candidate()
    mod=import_module('closed_departure_candidate.engine.corroborated_departure')
    sel=import_module('closed_departure_candidate.engine.level_selection')
    d=import_module('closed_departure_candidate.engine.level_discovery')
    history=import_module('closed_departure_candidate.engine.level_history')
    if file.exists() and read(file)['configuration']==config:return market,'cached'
    by_time={}
    for path,sha in inputs:
        for b in market_source(path,sha):
            if b['close_time_ms']>stamp('2026-09-27'):
                continue
            t=b['open_time_ms']
            if t in by_time:
                assert all(by_time[t][k]==b[k] for k in ('open','high','low','close'))
            by_time[t]=b
    raw=[by_time[k] for k in sorted(by_time)]
    assert all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(raw,raw[1:]))
    bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    atrs=d.author_atr_series(bars)
    params=d.DiscoveryParams()
    counts=Counter()
    witnesses=[]
    for i,bar in enumerate(bars):
        atr=atrs[i]
        if i<2 or not atr or not geometry.paranormal_bar(bars,i,atr):
            continue
        counts['PN_days']+=1
        for kind,price,sign in [('H',bar.high,-1),('L',bar.low,1)]:
            if (sign*(bar.close-price)<OWN.strong_reaction_atr*atr or sign*(bars[i-1].close-price)<0
                    or abs(price-bar.open)>min(OWN.touch_atr*atr,OWN.touch_price_fraction*price)
                    or not sel.previous_wick_passed_level(bars,i,price,kind)):
                continue
            counts['PN_exact_near_open_previous_wick_crossed']+=1
            date=bar.open_time+DAY
            loc,meta=history.daily_level_history(bars[:i+1],interval='1d',as_of_ms=date)
            independent={}
            for name,recent in [('panel_365',bars[max(0,i-364):i+1]),('native_18_month',loc)]:
                idx=len(recent)-1
                scales=d.author_atr_series(recent)
                proof=mod.prior_departure_at_origin(recent,idx,kind,price,scales[idx],params)
                if proof:
                    independent[name]=dict(prior=utc(recent[proof['prior_index']].open_time)[:10],
                        known=utc(recent[proof['prior_departure_known_index']].open_time+DAY),
                        start=utc(recent[0].open_time)[:10],move_ATR=proof['prior_distance_atr'])
            if independent:
                witnesses.append(dict(market=market,price=price,kind=kind,day=utc(bar.open_time)[:10],
                        known=utc(date),range_ATR=(bar.high-bar.low)/atr,departure_ATR=sign*(bar.close-price)/atr,history=independent))
    save(file,dict(configuration=config,closed_days=len(raw),from_utc=raw[0]['open_time'],through=raw[-1]['close_time'],counts=counts,origins=witnesses))
    return market,len(raw),len(witnesses)

def main():
    all_sources=sources()
    with ProcessPoolExecutor(max_workers=1) as pool:
        for result in pool.map(scan,sorted(all_sources.items())):
            print(*result,flush=True)
    docs=[read(HERE/'market_departures'/(m+'.json')) for m in sorted(all_sources)]
    orig=[x for r in docs for x in r['origins']]
    checks=read(HERE/'prior_reactions.json')['by_date']
    old={(k.split('_')[0],r['origin'],r['price']) for k,records in checks.items() for r in records if r['matched_prior']}
    catalog=[r for r in orig if (r['market'],r['day'],r['price']) not in old]
    save(HERE/'market_departure_scan.json',dict(price_histories=len(docs),closed_market_days=sum(r['closed_days'] for r in docs),origins=len(orig),
        existing_origin_ids=sorted(old),additional_origins=catalog,control='Known development origin LDO 2026-06-02 0.3331',
        scope='Native/365-day point-in-time input. Only D1 physical conditions; qualification as a raw price and publication require subsequent native replay.'))
    assert any(r['market']=='LDOUSDT' and r['day']=='2026-06-02' and r['price']==.3331 for r in orig)
    print('scanned',len(docs),'markets;',len(orig),'origins,',len(catalog),'other',flush=True)
if __name__=='__main__':
    main()
