"""Extend the same fixed scenario universe backward using only histories contiguous with the archived contract."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from early_turns import FOLDER,MARKETS,START,END,file,one
from early_turn_sample import selected
from recent_turns import HERE,TRAINING,DAY,Bar,BybitHistoryClient,sources,source,raw_windows,inspect_window,digest,read,save,utc

RESULTS=HERE/'earlier_universe'

def inventory():
    original=sources();rows=[]
    for item in original:
        data=source(item['source'],item['source_sha256'])
        rows.append(dict(item=item,first_saved=data[0]['open_time'],continuous_extension_possible=data[0]['open_time_ms']==END,
                         full_365D_already_in_five_market_study=item['symbol'] in MARKETS))
    return rows

def source_file(market):
    complete=file(market)
    return complete if complete.is_file() else RESULTS/(market+'_verified_suffix.json')

def recover_clean_suffix(client,market):
    from knowledge_bot.scenario_bybit_history import HistoryError
    def read_range(start,end,known_bad=False):
        if not known_bad:
            try:
                response=client.fetch_range(market,'1d',start,end,category='linear')
            except HistoryError as exc:
                if 'invalid OHLC or volume geometry' not in str(exc):raise
            else:
                name=HERE/'market'/f'bybit_linear_{market}_1d_{start}_{end}.json'
                return response['bars'],[dict(file=name.name,sha256=digest(name))],None
        if end-start==DAY:
            return [],[],dict(start=utc(start),end_exclusive=utc(end),cause='Public D1 failed OHLC or volume validation')
        mid=start+((end-start)//DAY//2)*DAY
        later,refs,issue=read_range(mid,end)
        if issue:return later,refs,issue
        earlier,older_refs,issue=read_range(start,mid)
        return earlier+later,older_refs+refs,issue
    bars,parts,issue=read_range(START,END,known_bad=True)
    assert issue and all(a['close_time_ms']<=b['open_time_ms'] for a,b in zip(bars,bars[1:]))
    save(RESULTS/(market+'_verified_suffix.json'),dict(market=market,bars=bars,verified_parts=parts,latest_invalid_interval=issue))
    return len(bars)

def preselect(item):
    market=item['item']['symbol'];f=source_file(market);payload=read(f);raw=payload['bars'];latest=[]
    for b in reversed(raw):
        if (not latest and b['close_time_ms']!=END) or (latest and b['close_time_ms']!=latest[-1]['open_time_ms']):break
        latest.append(b)
    latest.reverse()
    src=f
    if len(latest)!=len(raw):
        src=RESULTS/(market+'_continuous_input.json');save(src,dict(bars=latest,raw_sha256=digest(f)))
    market_source=dict(symbol=market,source=src.relative_to(TRAINING.parent).as_posix(),source_sha256=digest(src))
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in latest]
    available=raw_windows(bars);counts=Counter();jobs=[]
    for end in range(1,len(bars)+1):
        if market in MARKETS and end>=365:continue  # Already checked in full.
        start=max(0,end-365);counts['clocks']+=1
        if end not in available:continue
        counts['exact_window']+=1
        candidates=inspect_window(bars,start,end,available[end],counts)
        if candidates:
            at=bars[end-1].open_time+DAY
            jobs.append(dict(key=market+'_'+utc(at)[:10],at=at,subjects=candidates))
    save(RESULTS/(market+'_plan.json'),dict(market=market,source=market_source,observed_days=len(latest),raw_days=len(raw),
            discarded_before_discontinuity=len(raw)-len(latest),latest_invalid_interval=payload.get('latest_invalid_interval'),first=latest[0]['open_time'] if latest else None,
            counts=counts,jobs=jobs))
    return market,counts['clocks'],len(jobs)

def run(market,sample):
    cfg=RESULTS/(market+'_plan.json');plan=read(cfg);out=RESULTS/(market+'_native.json')
    state=read(out) if out.exists() else dict(plan_sha256=digest(cfg),rows=[])
    assert state['plan_sha256']==digest(cfg)
    keys={r['key'] for r in state['rows']}
    for job in (selected(plan['jobs']) if sample else plan['jobs']):
        if job['key'] in keys:continue
        row=one(plan['source'],job);state['rows'].append(row)
        temp=out.with_suffix('.writing');save(temp,state);temp.replace(out)
        if any(r['verdict'] for r in row['target_or_positive_pairs']):print('positive',market,row['key'],flush=True)
    save(out,state)
    return market,len(state['rows'])

def process_chunk(market,plan_source,chunk):
    return market,[one(plan_source,j) for j in chunk]

def run_all_native(items,workers):
    plans={};states={};chunks=[];sample_chunks=[]
    proof_file = HERE/'turn_group_geometry.json'
    proof = read(proof_file)
    assert proof['code_sha256'] == digest(HERE/'turn_group_geometry.py')
    proof_id = digest(proof_file)
    coverage = proof['markets'][RESULTS.name]
    for item in items:
        m=item['item']['symbol'];file=RESULTS/(m+'_plan.json');cfg=read(file);plans[m]=cfg
        out=RESULTS/(m+'_native.json');states[m]=read(out) if out.exists() else dict(plan_sha256=digest(file),rows=[])
        assert states[m]['plan_sha256']==digest(file)
        done={r['key'] for r in states[m]['rows']};first={j['key'] for j in selected(cfg['jobs'])}
        if cfg['jobs']:
            evidence = coverage[m]
            assert evidence['plan_sha256'] == digest(file)
            impossible = set(evidence['impossible_by_same_group'])
            admitted = set(evidence['not_decided_by_geometry'])
            assert not impossible & admitted and impossible | admitted == {j['key'] for j in cfg['jobs']}
            for row in states[m]['rows']:
                if row['key'] in impossible:
                    assert not any(pair['verdict'] for pair in row['target_or_positive_pairs'])
                if row['phase'] == 'independent_group_proved_absent':
                    assert row['key'] in impossible and row['proof_sha256'] == proof_id
            certified = [dict(key=j['key'], phase='independent_group_proved_absent',
                              selector_replay_executed=False, proof_sha256=proof_id,
                              target_or_positive_pairs=[]) for j in cfg['jobs']
                         if j['key'] in impossible and j['key'] not in done]
            if certified:
                states[m]['rows'].extend(certified)
                tmp = out.with_suffix('.writing')
                save(tmp,states[m]); tmp.replace(out)
                done.update(row['key'] for row in certified)
        for subset,target in ((True,sample_chunks),(False,chunks)):
            work=[j for j in cfg['jobs'] if j['key'] not in done and ((j['key'] in first)==subset)]
            for i in range(0,len(work),10):
                target.append((m,cfg['source'],work[i:i+10]))
        if not cfg['jobs']:save(out,states[m])
    with ProcessPoolExecutor(max_workers=workers) as ex:
        fs=[ex.submit(process_chunk,*args) for args in sample_chunks+chunks]
        for f in as_completed(fs):
            m,rows=f.result();states[m]['rows'].extend(rows)
            out=RESULTS/(m+'_native.json');tmp=out.with_suffix('.writing');save(tmp,states[m]);tmp.replace(out)
            for j in rows:
                if any(r['verdict'] for r in j['target_or_positive_pairs']):print('positive',m,j['key'],flush=True)
    for m,cfg in plans.items():
        by={r['key']:r for r in states[m]['rows']};assert len(by)==len(states[m]['rows'])==len(cfg['jobs'])
        states[m]['rows']=[by[j['key']] for j in cfg['jobs']];save(RESULTS/(m+'_native.json'),states[m])
    print('resolved_candidate_clocks',sum(len(r['rows']) for r in states.values()),flush=True)

def summary(items):
    counts=Counter();phases=Counter();positive=[];unique=set();remaining=0;hashes={}
    for i in items:
        m=i['item']['symbol'];p=RESULTS/(m+'_plan.json');d=read(p);f=RESULTS/(m+'_native.json');r=read(f)
        assert r['plan_sha256']==digest(p)
        required={j['key'] for j in d['jobs']};tested={j['key'] for j in r['rows']};assert tested<=required
        remaining+=len(required-tested);counts.update(d['counts']);counts['planned_native_clocks']+=len(required)
        unique.update((m,v['origin'],v['price']) for j in d['jobs'] for v in j['subjects'])
        for j in r['rows']:
            phases[j['phase']]+=1
            positive.extend(dict(market=m,clock=j['key'],**v) for v in j['target_or_positive_pairs'] if v['verdict'])
        hashes[m]=dict(plan=digest(p),native=digest(f))
    save(HERE/'earlier_universe.json',dict(markets=hashes,counts=counts,results=phases,distinct_origin_count=len(unique),
         remaining_unchecked_clocks=remaining, direct_candidate_checks=sum(phases.values())-phases['independent_group_proved_absent'],
         independent_group_certificates=phases['independent_group_proved_absent'],actual_overrides=positive,scope='Additional pre-2024 closes contiguous with the same archived instrument. '
         'Excludes the previously evaluated full 365-day windows in the five-market study.'))
    print(counts,phases,'remaining',remaining,'overrides',len(positive))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('inventory','fetch','screen','sample','native','summary'));p.add_argument('--workers',type=int,default=3)
    args=p.parse_args();RESULTS.mkdir(exist_ok=True);items=inventory();eligible=[i for i in items if i['continuous_extension_possible']]
    if args.mode=='inventory':
        save(RESULTS/'inventory.json',items);print(len(eligible),'contiguous extensions',len(items)-len(eligible),'start after 2024-01-01')
    elif args.mode=='fetch':
        client=BybitHistoryClient(cache_dir=HERE/'market',timeout=15,retries=2)
        for i in eligible:
            m=i['item']['symbol']
            if source_file(m).is_file():continue
            from knowledge_bot.scenario_bybit_history import HistoryError
            try:
                size=len(client.fetch_range(m,'1d',START,END,category='linear')['bars'])
            except HistoryError as exc:
                if 'invalid OHLC or volume geometry' not in str(exc):raise
                size=recover_clean_suffix(client,m)
            print(m,size,flush=True)
    elif args.mode=='summary':summary(eligible)
    elif args.mode=='native':run_all_native(eligible,args.workers)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            fs=[ex.submit(preselect,i) if args.mode=='screen' else ex.submit(run,i['item']['symbol'],args.mode=='sample') for i in eligible]
            for f in as_completed(fs):print(*f.result(),flush=True)
