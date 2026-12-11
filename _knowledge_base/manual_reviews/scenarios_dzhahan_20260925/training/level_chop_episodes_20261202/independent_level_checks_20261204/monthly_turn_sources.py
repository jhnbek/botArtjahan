"""Search every month of the saved exchange histories for structural evidence outside the scenario archive."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from levels import HERE, OLD, TRAINING, digest, read, save
from entry_cases import DAY
from transfer_witnesses import candidate_calendar, source, run
from candidate.engine.level_discovery import Bar, DiscoveryParams, inflection_anchors

FOLDER=HERE/'monthly_origins'


def sources():
    jobs={}
    for cfg in (read(OLD/'combined_plan.json'),read(HERE/'plan.json')):
        for j in cfg['jobs']:
            if j['symbol']=='BTCUSDT':continue
            if j['symbol'] in jobs:
                assert j['source_sha256']==jobs[j['symbol']]['source_sha256']
            jobs[j['symbol']]={k:j[k] for k in ('symbol','source','source_sha256')}
    return sorted(jobs.values(),key=lambda x:x['symbol'])


def scan(job):
    record=FOLDER/(job['symbol']+'.json')
    stamp=digest(Path(__file__))
    if record.exists() and read(record)['code_sha256']==stamp:return job['symbol'],'cached'
    raw=source(job['source'],job['source_sha256'])
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in raw]
    params=DiscoveryParams();original=replace(params,current_leg_inflection=False)
    clocks=[];identified=defaultdict(list)
    for end in range(1,len(raw)+1):
        if end!=len(raw) and raw[end]['open_time'][8:10]!='01':continue
        part=bars[max(0,end-365):end];offset=end-len(part)
        if len(part)<10:continue
        proposals=inflection_anchors(part,params)
        leg=[(k,r) for k,r in proposals.items() if r.get('current_leg_reaction') and r.get('status')=='confirmed']
        baseline=inflection_anchors(part,original) if leg else {}
        at=raw[end-1]['close_time_ms']
        clocks.append(dict(at=at,closed_days=len(part),proposed=len(leg)))
        for (i,kind),r in leg:
            ctx=r['context'];p=baseline.get((ctx.get('parent_index'),ctx.get('parent_kind')))
            if p is None or p['confirmation_index']>=i:continue
            assert i<r['confirmation_index']<len(part)
            price=r['price'];assert (part[i].low if kind=='L' else part[i].high)==price
            day=raw[offset+i]['open_time'][:10]
            identified[day,price,kind].append(dict(at=at,known_bar=raw[offset+r['confirmation_index']]['open_time'][:10]))
    origins=[dict(market=job['symbol'],origin=day,price=price,kind=kind,witnesses=occ)
             for (day,price,kind),occ in sorted(identified.items())]
    save(record,dict(source=job,code_sha256=stamp,clocks=clocks,origins=origins))
    return job['symbol'],(len(clocks),len(origins))


def prepare():
    chart_keys=set()
    for cfg in (read(OLD/'combined_plan.json'),read(HERE/'plan.json')):
        chart_keys.update(j['key'] for j in cfg['jobs'])
    previously=set()
    for f in HERE.glob('transfer_plan_*.json'):
        previously.update(j['key'] for j in read(f)['jobs'])
    coords=[];chosen=defaultdict(list);per_market={}
    for job in sources():
        r=read(FOLDER/(job['symbol']+'.json'))
        per_market[job['symbol']]=dict(observed_monthly_cutoffs=len(r['clocks']),distinct_proposed_origins=len(r['origins']))
        for o in r['origins']:
            witnesses=[dict(kind=o['kind'],known_bar=w['known_bar']) for w in o['witnesses']]
            ident,options,keys,use=candidate_calendar(dict(**o,occurrences=witnesses),job,chart_keys|previously)
            coords.append(dict(**ident,all_new_contact_clocks=[options[k] for k in keys],tested=use))
            for k in use:
                chosen[k].append(dict(job=dict(**job,key=k,at=options[k]['at']),origin=ident,contact=options[k]))
    jobs=[dict(**g[0]['job'],witnesses=[dict(origin=r['origin'],contact=r['contact']) for r in g])
          for k,g in sorted(chosen.items())]
    save(HERE/'monthly_transfer_plan.json',dict(per_market=per_market,origins=coords,jobs=jobs,
        scope='Supplemental structural proposals on every closed calendar month plus last available date per non-BTC market. '
        'The raw proposed origin must have an independently retained baseline parent. It may still fail native admission. '
        'Dated same-side contacts and a pre-origin LP supply search witnesses; chart labels and later trading outcomes do '
        'not select tests. On the selected witness dates replay the entire genuine native level selector.'))
    print('markets',len(per_market),'distinct proposals',len(coords),'new cutoffs',len(jobs))


def summary():
    q=read(HERE/'monthly_transfer_plan.json')
    allowed=[read(HERE/'transfer_witnesses'/(j['key']+'.json')) for j in q['jobs']]
    direct=[dict(clock=a['job']['key'], **v) for a in allowed for v in a['directed_native_checks']]
    decisions=[r for r in direct if r['outcome']]
    save(HERE/'monthly_transfer_results.json',dict(markets=len(q['per_market']),
        monthly_market_snapshots=sum(r['observed_monthly_cutoffs'] for r in q['per_market'].values()),
        proposed_distinct_origins=len(q['origins']),new_native_cutoffs=len(allowed),
        both_prior_contact_and_LP=sum(bool(r['prior_same_side_contacts'] and r['prior_LPs']) for r in q['origins']),
        new_witness_origins=sum(bool(r['tested']) for r in q['origins']),
        direct_checks=len(direct),actual_overrides=decisions,
        recognized_origin_rows=[dict(clock=a['job']['key'],subjects=a['subjects']) for a in allowed],
        precision='A lack of a successful override in this search is bounded by the monthly origin screen, native '
                  '365-day history and sampled contact clocks. It does not establish absence from all dates or instruments.'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('scan','plan','run','summary'));p.add_argument('--workers',type=int,default=1)
    a=p.parse_args()
    if a.mode in ('scan','run'):
        FOLDER.mkdir(exist_ok=True);(HERE/'transfer_witnesses').mkdir(exist_ok=True)
        jobs=sources() if a.mode=='scan' else read(HERE/'monthly_transfer_plan.json')['jobs']
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for item in as_completed([ex.submit(scan if a.mode=='scan' else run,j) for j in jobs]):
                print(*item.result(),flush=True)
    elif a.mode=='plan':prepare()
    else:summary()
