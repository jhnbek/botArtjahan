"""Exhaustive reachability of the only new admission condition on archived public D1 inputs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path
from candidate_validation import HERE,CANDIDATE,candidate,market_input,jobs,get_frame,version,read,save,digest
from frames import ENGINE

def run(key):
    candidate()
    d=import_module('closed_departure_candidate.engine.level_discovery')
    s=import_module('closed_departure_candidate.engine.level_selection')
    feature=import_module('closed_departure_candidate.engine.corroborated_departure')
    raw,clock,item,refs=market_input(key)
    raw=raw[-365:]
    frame=get_frame(key,[key] if item['shared'] else [])
    assert len(raw)==frame['closed_days'] and raw[0]['open_time'][:10]==frame['history_start'] and raw[-1]['close_time_ms']==clock
    assert frame['job']['source_sha256']==refs[0]['sha256']
    lookup={b['open_time'][:10]:i for i,b in enumerate(raw)}
    bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    atrs=d.author_atr_series(bars)
    params=d.DiscoveryParams()
    possible=[]
    for row in frame['rows']:
        i=lookup[row['origin']]
        price=row['price']
        for k in ('H','L'):
            if not atrs[i] or not s.previous_wick_passed_level(bars,i,price,k):
                continue
            proof=feature.prior_departure_at_origin(bars,i,k,price,atrs[i],params)
            if proof:
                possible.append(dict(price=price,origin=row['origin'],kind=k,
                        prior=raw[proof['prior_index']]['open_time'][:10],prior_known=raw[proof['prior_departure_known_index']]['close_time']))
    return key,dict(raw_count=len(frame['rows']),possible=possible,history=frame['job']['source_sha256'])

def main():
    before=ENGINE/'candidate'
    current={f.relative_to(CANDIDATE).as_posix():digest(f) for f in CANDIDATE.rglob('*.py')}
    previous={f.relative_to(before).as_posix():digest(f) for f in before.rglob('*.py')}
    changed=sorted(k for k in set(current)|set(previous) if current.get(k)!=previous.get(k))
    assert changed==['engine/corroborated_departure.py','engine/independent_strength.py','engine/level_selection.py']
    records={}
    with ProcessPoolExecutor(max_workers=1) as pool:
        for i,(k,result) in enumerate(pool.map(run,sorted(jobs())),1):
            records[k]=result
            if i%100==0:print(i,k,flush=True)
    by_market=Counter(k.split('_')[0] for k,r in records.items() if r['possible'])
    stats=dict(dates=len(records),all_raw_origin_dates=sum(v['raw_count'] for v in records.values()),
        any_eligible_dates=sum(bool(v['possible']) for v in records.values()),
        physically_possible_origin_dates=sum(len(v['possible']) for v in records.values()))
    save(HERE/'panel_admission_proof.json',dict(measures=stats,markets_with_candidates=by_market,changed_files=changed,candidate=version(),
        tested_on_both_sides=True,framework='The new admission is opt-in only at native and independent working selection. All raw discovery call sites use the default. '
        'If no archived raw origin meets the new condition, same-area and spacing have no new evidence on this cutoff. '
        'Positive necessary checks still require full replay, and positive market responses are not author labels.',by_date=records))
    print(stats,dict(by_market),flush=True)
if __name__=='__main__':
    main()
