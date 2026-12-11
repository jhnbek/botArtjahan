"""Join closed D1 confirmations and already resolved entry outcomes at each reviewed cutoff."""
from collections import Counter
from pathlib import Path
from review_data import HERE, PREVIOUS, TRAIN, read, save, digest, daily, stamp
from d1_review import geometry, discovery, ORIGINS, REVIEW

def main():
    verified=read(HERE/'verification.json')
    found={}
    for m,prices in ORIGINS.items():
        doc=read(HERE/(m+'_D1.json'));view=next(iter(doc['views'].values()))
        days=[d for d in daily(m)[0] if d['close_time_ms']<=stamp(REVIEW[m])][-365:]
        bars=[discovery.Bar(d['open_time_ms'],d['open'],d['high'],d['low'],d['close'],0) for d in days]
        atrs=discovery.author_atr_series(bars);rows={}
        for price in prices:
            key=str(price);level=view['levels'][key]
            pn=[d['open_time'][:10] for i,d in enumerate(days) if d['low']<=price<=d['high'] and atrs[i] and geometry.paranormal_bar(bars,i,atrs[i])]
            rows[key]=dict(ordinary_contact_days=level['distinct_contact_days'],by_side=level['ordinary_by_side'],
                limit=level['limit_by_repeated_same_side'],mirror=level['mirror_pair'],ordinary_PN=level['ordinary_PN_days'],
                all_PN_ranges_containing_price=pn,distinct_ordinary_departures=level['distinct_ordinary_departures'],
                one_day_close_reversals=level['close_reversals'],native=view['native_by_price'][key],
                then_known_entry_results={v:x['known_at_review'] for v,x in verified['historical_views'][m][key].items()})
        found[m]=dict(as_of=REVIEW[m],rows=rows)
    root=TRAIN.parents[3]
    sources=[]
    for prefix,name,line in [('0e9adc','source_unit-0003.md',169),('21d38b','source_unit-0001.md',47),('96180d','source_unit-0004.md',487),
                             ('f6ee8f','source_unit-0002.md',101)]:
        path=next((root/'knowledge/catalog/lectures').glob(prefix+'*/'+name))
        sources.append(dict(file=path.relative_to(root).as_posix(),sha256=digest(path),line=line))
    sources.extend(read(PREVIOUS/'primary_sources.json')[-2:])
    save(HERE/'asof_level_evidence.json',dict(markets=found,sources=sources,
        scope='D1 level by D1 bars only. Nearby wick confirmations and a PN bar simply spanning the price have separate records. Entry results require a known exit by the decision date.'))
if __name__=='__main__':main()
