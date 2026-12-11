"""Paired validation through the research package's public D1 entry point."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from importlib import import_module, util
from hashlib import sha256
from pathlib import Path
import sys
from history_scope import HERE, SENTINELS, compact, public_filter, jobs, get_frame, chart_bands, history, market_source
from review_data import DAY, TRAIN, digest, read, save, stamp
from frames import ENGINE

CANDIDATE=TRAIN/'author_independent_departures_20261208/candidate'
@lru_cache(maxsize=1)
def candidate():
    name='closed_departure_candidate'
    spec=util.spec_from_file_location(name,CANDIDATE/'__init__.py',submodule_search_locations=[str(CANDIDATE)])
    module=util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return import_module(name+'.snapshot').discover_author_daily_levels

@lru_cache(maxsize=1)
def version():
    return sha256(''.join(f.relative_to(CANDIDATE).as_posix()+digest(f) for f in sorted(CANDIDATE.rglob('*.py'))).encode()).hexdigest()

def market_input(key):
    market,day=key.split('_')
    clock=stamp(day)
    item=jobs().get(key)
    if market in ('BTCUSDT','LDOUSDT','VIRTUALUSDT'):
        source,refs=history(market)
    else:
        identity=(item or next(i for i in jobs().values() if i['job']['symbol']==market))['job']
        refs=[dict(file=identity['source'],sha256=identity['source_sha256'])]
        source=market_source(identity['source'],identity['source_sha256'])
    raw=[b for b in source if b['close_time_ms']<=clock]
    assert raw and raw[-1]['close_time_ms']==clock
    return raw,clock,item,refs

def run(spec):
    key,scope=spec
    dest=HERE/('candidate_'+scope)
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    raw,clock,item,refs=market_input(key)
    if scope=='panel':
        raw=raw[-365:]
    config=dict(key=key,clock=clock,scope=scope,code=version(),evaluator=digest(Path(__file__)),
                sources=refs,days=len(raw),first=raw[0]['open_time'][:10])
    if file.exists() and read(file)['configuration']==config:
        return key,'cached'
    full_baseline=HERE/'history_scope'/(key+'.json')
    frame=get_frame(key,[key] if item['shared'] else []) if item else None
    if frame and scope=='panel':
        assert frame['closed_days']==len(raw) and frame['history_start']==raw[0]['open_time'][:10] and frame['job']['source_sha256']==refs[0]['sha256']
        before=set(frame['variants']['native'])
        public_before=set(public_filter(raw,before))
    elif full_baseline.exists():
        r=read(full_baseline)
        assert r['configuration']['clock']==clock and r['configuration']['sources']==refs
        arm=r['short' if scope=='panel' else 'full']
        before=set(arm['selector_kept'])
        public_before=set(arm['public'])
    else:
        from transfer_witnesses import discover_author_daily_levels
        baseline=discover_author_daily_levels(raw,clock)
        before={r['price'] for r in baseline['selection_audit'] if r['decision']=='kept'}
        public_before={r['price'] for r in baseline['levels']}
        del baseline
    snap=candidate()(raw,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw) and snap['as_of_ms']==clock
    rows=snap['selection_audit']
    after={r['price'] for r in rows if r['decision']=='kept'}
    public={r['price'] for r in snap['levels']}
    assert public<=after
    effect=[]
    for r in rows:
        if r['price'] in (before^after) or r.get('corroborated_origin_departure') or r.get('independent_departure_representative'):
            effect.append(dict(price=r['price'],day=r['bsu_time'][:10],reasons=r['reasons'],
                proof=r.get('corroborated_origin_departure'),same_area=r.get('independent_departure_representative'),
                ATR=r.get('independent_departure_spacing'),before=r['price'] in before,after=r['price'] in after))
    lines=[]
    if frame:
        for line in chart_bands(frame,item['labels']):
            lo,hi=line['pixel_band']
            lines.append(dict(**line,before=any(lo<=p<=hi for p in before),after=any(lo<=p<=hi for p in after),
                        public_before=any(lo<=p<=hi for p in public_before),public_after=any(lo<=p<=hi for p in public)))
    save(file,dict(configuration=config,added=sorted(after-before),removed=sorted(before-after),
        public_added=sorted(public-public_before),public_removed=sorted(public_before-public),affected=effect,
        named=compact(rows,SENTINELS.get(key,[]),public),lines=lines))
    return key,sorted(after-before),sorted(before-after)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('keys',nargs='*')
    parser.add_argument('--scope',choices=('panel','full'),default='panel')
    parser.add_argument('--all',action='store_true')
    parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args()
    defaults=[k for k,rs in read(HERE/'prior_reactions.json')['by_date'].items() if any(r['matched_prior'] for r in rs)]
    keys=sorted(jobs()) if args.all else args.keys or defaults
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run,(k,args.scope)) for k in keys]
        for i,future in enumerate(as_completed(futures),1):
            result=future.result()
            if len(keys)<30 or (len(result)>2 and any(result[1:])) or i%20==0:
                print(i,*result,flush=True)
