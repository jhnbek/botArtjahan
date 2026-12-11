"""Attribution of LINK #251 using only D1 information available at the original decision."""
from datetime import datetime
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/'author_replies_20261208'
sys.path.insert(0,str(REVIEW))
from review_data import DAY, TRAIN, digest, read, save, stamp, utc
from d1_review import geometry, discovery, OWN

def inspect(raw,price):
    bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    atrs=discovery.author_atr_series(bars)
    events=geometry.level_events(bars,price,OWN,atrs)
    contacts=[]
    for e in events:
        if not e.get('confirms_level'):
            continue
        i=e['index']
        dep=geometry.ordinary_held_departure(bars,i,price,e['kind'],OWN,atrs)
        contacts.append(dict(day=raw[i]['open_time'][:10],side=e['kind'],wick=e['price'],known=raw[e['known_index']]['close_time'],
                       departure_known=raw[dep['known_index']]['close_time'] if dep else None))
    i=len(bars)-1
    return dict(days=len(raw),first=raw[0]['open_time'],last=raw[-1]['close_time'],contacts=contacts,
        last_bar_role=[dict(role=e['role'],side=e['kind'],known_at=raw[e['known_index']]['close_time']) for e in events if i in e.get('indices',[e['index']])],
        last_range_ATR=(bars[i].high-bars[i].low)/atrs[i],prior_ATR=atrs[i],
        PN=geometry.paranormal_bar(bars,i,atrs[i]),
        last_bar={k:raw[-1][k] for k in ('open_time','open','high','low','close')})

def main():
    ref=next(r for r in read(REVIEW/'D1_anchors.json') if r['scenario']==251)
    price=ref['price']
    f=TRAIN.parent/ref['source']['path']
    assert digest(f)==ref['source']['sha256']
    clock=stamp(ref['original_decision'])
    raw=[r for r in read(f)['bars'] if r['close_time_ms']<=clock]
    assert raw[-1]['close_time_ms']==clock and all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(raw,raw[1:]))
    before=raw[:-1]
    result=dict(source=ref['source'],date=utc(clock),author_level=price,
        one_year=inspect(raw[-365:],price),whole_available=inspect(raw,price),
        whole_before_origin=inspect(before,price))
    result['older_exact_wicks']=[r['open_time'][:10] for r in before if price in (r['high'],r['low'])]
    save(HERE/'LINK_251_origin.json',result)
    for k in ('one_year','whole_available'):
        print(k,result[k]['last_bar_role'],[(r['day'],r['side']) for r in result[k]['contacts']],flush=True)
if __name__=='__main__':
    main()
