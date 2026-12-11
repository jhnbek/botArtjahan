"""Only closed daily OHLC supplies every level, level role, and anchor date in this review."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
from review_data import HERE, TRAIN, STUDY, PREVIOUS, DAY, END, stamp, read, save, digest, daily, utc
from exact_turn_windows import OWN, geometry, discovery
from transfer_witnesses import discover_author_daily_levels

ORIGINS={
 'BTCUSDT': {85211.1:'2025-11-24',86148.4:'2025-12-02'},
 'LDOUSDT': {.3331:'2026-06-02',.3421:'2026-02-11'},
 'VIRTUALUSDT': {.6724:'2026-06-15',.6642:'2026-07-16',.678:'2026-03-30'},
}
REVIEW={'BTCUSDT':'2025-12-04','LDOUSDT':'2026-06-04','VIRTUALUSDT':'2026-09-28'}

def profile(raw,level,origin):
    bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    atrs=discovery.author_atr_series(bars)
    index=next((i for i,b in enumerate(raw) if b['open_time'][:10]==origin),None)
    kind='H' if index is not None and raw[index]['high']==level else 'L'
    if index is not None:assert raw[index]['high' if kind=='H' else 'low']==level
    # The window may no longer include the original wick. The later view still counts
    # contacts of the supplied line; do not invent an anchor to build a new profile.
    events=geometry.level_events(bars,level,OWN,atrs)
    observed=geometry.level_profile(bars,level,index,kind,OWN,atrs) if index is not None else None
    ordinary=[e for e in events if e['confirms_level']]
    result=[];intervals=[]
    for e in ordinary:
        i=e['index'];sgn=-1 if e['kind']=='H' else 1
        future=raw[i+1:i+4]
        dep=geometry.ordinary_held_departure(bars,i,level,e['kind'],OWN,atrs)
        if dep:intervals.append((i,dep['known_index']))
        result.append(dict(date=raw[i]['open_time'][:10],side=e['kind'],wick=e['price'],role=e['role'],known_at=raw[e['known_index']]['close_time'],
            PN=geometry.paranormal_bar(bars,i,atrs[i]),body_close=raw[i]['close'],
            range_prior_ATR=round((raw[i]['high']-raw[i]['low'])/atrs[i],3),
            next_closes=[r['close'] for r in future],
            next_close_reverses_prior_close_move=(sgn*(raw[i]['close']-raw[i-1]['close'])<0 and sgn*(future[0]['close']-raw[i]['close'])>0) if i and future else None,
            ordinary_departure=dep and dict(known_at=raw[dep['known_index']]['close_time'],prior_ATR=dep['ordinary_reaction_atr'])))
    groups=[]
    for i,k in sorted(intervals):
        if not groups or i>groups[-1][1]:groups.append([i,k])
        else:groups[-1][1]=max(k,groups[-1][1])
    lp=[dict(day=raw[e['index']]['open_time'][:10],role=e['role'],known_at=raw[e['known_index']]['close_time']) for e in events if e.get('entry_context_only') and 'false_breakout' in e['role']]
    return dict(first_bar=raw[0]['open_time'],last_closed=raw[-1]['close_time'],anchor_date=origin,anchor_in_window=index is not None,
        distinct_contact_days=len({r['date'] for r in result}),ordinary_by_side=Counter(r['side'] for r in result),
        ordinary_PN_days=sorted({r['date'] for r in result if r['PN']}),mirror_pair=[raw[i]['open_time'][:10] for i in observed['mirror_pair']] if observed and observed['mirror_pair'] else None,
        limit_by_repeated_same_side=any(n>=2 for n in Counter(r['side'] for r in result).values()),
        ordinary_contacts=result,close_reversals=sum(r['next_close_reverses_prior_close_move'] is True for r in result),
        distinct_ordinary_departures=[(raw[i]['open_time'][:10],raw[k]['open_time'][:10]) for i,k in groups],LP_patterns=lp)

def pair(market):
    days,src=daily(market);views={}
    for clock in (stamp(REVIEW[market]),END):
        tail=[r for r in days if r['close_time_ms']<=clock][-365:]
        views[utc(clock)]=dict(levels={str(lv):profile(tail,lv,origin) for lv,origin in ORIGINS[market].items()})
        if clock==stamp(REVIEW[market]):
            selection=discover_author_daily_levels(tail,clock)['selection_audit']
            views[utc(clock)]['native_by_price']={str(lv):[dict(day=r['bsu_time'][:10],decision=r['decision'],reasons=r['reasons'],
                stronger=r.get('stronger_price'),representative=r.get('representative_price'))
                for r in selection if r['price']==lv] for lv in ORIGINS[market]}
    save(HERE/(market+'_D1.json'),dict(views=views,sources=src,clock='closed D1 only'))

def anchors():
    rows=[];old=read(PREVIOUS/'authored_prices.json')['references']
    for sid,origin,wick in ((96,'2026-02-23','low'),(99,'2026-04-15','high'),(251,'2026-05-10','high'),(218,'2025-11-21','low')):
        v=next(r for r in old if r['scenario']==sid);ref=v['public_market']['daily']
        f=TRAIN.parent/ref['path'];assert digest(f)==ref['sha256']
        raw=read(f)['bars'];b=next(b for b in raw if b['open_time'][:10]==origin)
        decision=stamp(v['scenario_decision'])
        rows.append(dict(scenario=sid,market=v['instrument'],price=v['price'],chart_timeframe=v['tf'],formation_timeframe='1D',
            author_date=origin,wick=wick,exchange_price=b[wick],distance_pct=float(100*abs(Decimal(str(b[wick]))/Decimal(str(v['price']))-1)),
            first_available_after_close=b['close_time'],original_decision=v['scenario_decision'],
            available_at_original_decision=b['close_time_ms']<=decision,source=ref))
        if sid==218:
            bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
            atrs=discovery.author_atr_series(bars)
            rows[-1]['December_reaction']=[dict(day=b['open_time'][:10],open=b['open'],high=b['high'],low=b['low'],close=b['close'],
                prior_author_ATR=atrs[i],range_ATR=(b['high']-b['low'])/atrs[i],PN=geometry.paranormal_bar(bars,i,atrs[i])) for i,b in enumerate(raw) if b['open_time'][:10] in ('2025-12-01','2025-12-02')]
    save(HERE/'D1_anchors.json',rows)
    assert [r['available_at_original_decision'] for r in rows]==[False,False,True,True]

if __name__=='__main__':
    anchors()
    for market in ORIGINS:pair(market)
