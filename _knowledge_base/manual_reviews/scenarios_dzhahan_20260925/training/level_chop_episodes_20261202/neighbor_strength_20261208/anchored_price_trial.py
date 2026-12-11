"""Test a type-neutral comparison of the actual originating wick and separated reactions."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, candidate, market_input, jobs, get_frame, chart_bands, compact, read, save, digest, version, SENTINELS, public_filter

def compare(raw, clock):
    normal=candidate()
    pkg=normal.__module__.split('.')[0]+'.engine.'
    sel=import_module(pkg+'level_selection')
    own=import_module(pkg+'own_evidence_preference')
    geom=import_module(pkg+'level_structure')
    geom_params=import_module(pkg+'independent_mirror_certificate').own_geometry_params
    disc=import_module(pkg+'level_discovery')
    original=own.prefer_own_evidence
    facts={}
    decisions=[]
    records={}
    def observe(bars,levels,params,*args,**kwargs):
        nonlocal facts,records
        own_params=geom_params(disc.structure_params(params))
        atrs=geom.atr_series(bars,params.atr_period)
        @lru_cache(maxsize=None)
        def movements(price):
            row=records[price]
            profile=row['independent_strength']['profile']
            indices=[]
            for e in profile['events']:
                if not e.get('confirms_level'):
                    continue
                i=e['index']
                dep=geom.ordinary_held_departure(bars,i,price,e['kind'],own_params,atrs)
                if dep:
                    indices.append((i,max(e['known_index'],dep['known_index'])))
            groups=[]
            for i,k in sorted(indices):
                if groups and i<=groups[-1][1]:
                    groups[-1][1]=max(k,groups[-1][1])
                else:
                    groups.append([i,k])
            return dict(origin=row['bsu_index'],origin_reacted=any(i==row['bsu_index'] for i,k in indices),episodes=groups)
        def preference(a,b,profiles,rows,params,cutoff):
            nonlocal records
            records=rows
            new,old=movements(a.price),movements(b.price)
            if (new['origin_reacted'] and not old['origin_reacted'] and len(new['episodes'])>=2
                and len(new['episodes'])>len(old['episodes'])):
                proof=dict(stage='same_area',preferred=a.price,other=b.price,
                           preferred_evidence=new,other_evidence=old)
                decisions.append(proof)
                return proof
            return original(a,b,profiles,rows,params,cutoff)
        with patch.object(own,'prefer_own_evidence',preference):
            picked=select(bars,levels,params,*args,**kwargs)
        facts={str(p):movements(p) for p in records if any(p in (v['preferred'],v['other']) for v in decisions)}
        return picked
    select=sel.select_working_levels
    with patch.object(sel,'select_working_levels',observe):
        snap=normal(raw,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    return snap,decisions,facts

def run(key):
    raw,clock,item,refs=market_input(key)
    raw=raw[-365:]
    dest=HERE/'anchored_trials'
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    config=dict(key=key,clock=clock,code=digest(Path(__file__)),candidate=version(),sources=refs)
    if file.exists() and read(file)['configuration']==config:
        return key,'cached'
    frame=get_frame(key,[key] if item['shared'] else []) if item else None
    if frame:
        assert frame['closed_days']==len(raw) and frame['history_start']==raw[0]['open_time'][:10]
        native=set(frame['variants']['native'])
        public_native=set(public_filter(raw,native))
    else:
        baseline=read(HERE/'comparisons'/(key+'_native.json'))
        assert baseline['clock']==key.split('_')[1] and baseline['sources']==refs
        native=set(baseline['working'])
        public_native=set(public_filter(raw,native))
    snap,moves,facts=compare(raw,clock)
    rows=snap['selection_audit']
    result={r['price'] for r in rows if r['decision']=='kept'}
    public={r['price'] for r in snap['levels']}
    bands=[]
    if frame:
        for line in chart_bands(frame,item['labels']):
            lo,hi=line['pixel_band']
            bands.append(dict(**line,before=any(lo<=p<=hi for p in native),after=any(lo<=p<=hi for p in result),
                              public_before=any(lo<=p<=hi for p in public_native),public_after=any(lo<=p<=hi for p in public)))
    save(file,dict(configuration=config,moves=moves,changes=dict(added=sorted(result-native),removed=sorted(native-result)),
        public_added=sorted(public-public_native),public_removed=sorted(public_native-public),
        named=compact(rows,SENTINELS.get(key,[]),public),bands=bands))
    return key,len(moves),sorted(result-native),sorted(native-result)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('keys',nargs='*')
    parser.add_argument('--all',action='store_true')
    parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args()
    keys=sorted(jobs()) if args.all else args.keys or ['VIRTUALUSDT_2026-09-28','LDOUSDT_2026-06-04',
        'BTCUSDT_2025-10-27','1000PEPEUSDT_2026-05-14','ADAUSDT_2026-02-19']
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run,k) for k in keys]
        for i,future in enumerate(as_completed(futures),1):
            result=future.result()
            if len(keys)<30 or i%20==0 or (len(result)>3 and any(result[2:])):
                print(i,*result,flush=True)
