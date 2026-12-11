"""Replay a type-neutral dated-reaction comparison at both native conflict stages."""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, candidate, market_input, jobs, get_frame, chart_bands, compact, read, save, digest, version, SENTINELS, public_filter
from reaction_chain import ReactionChainComparison

def instrumented(raw,clock):
    normal=candidate()
    pkg=normal.__module__.split('.')[0]+'.engine.'
    selection=import_module(pkg+'level_selection')
    own=import_module(pkg+'own_evidence_preference')
    geom=import_module(pkg+'level_structure')
    geometry_params=import_module(pkg+'independent_mirror_certificate').own_geometry_params
    disc=import_module(pkg+'level_discovery')
    original_select=selection.select_working_levels
    original_prefer=own.prefer_own_evidence
    original_spacing=selection.prune_nearby_selected_levels
    decisions=[]
    def select(bars,levels,params,*args,**kwargs):
        comparison=None
        def get(records):
            nonlocal comparison
            if comparison is None:
                comparison=ReactionChainComparison(bars,geometry_params(disc.structure_params(params)),records,geom)
            return comparison
        def prefer(candidate,incumbent,profiles,records,params,cutoff):
            proof=get(records).prefer(candidate.price,incumbent.price,wider_spacing=False)
            if proof:
                decisions.append(proof)
                return proof
            return original_prefer(candidate,incumbent,profiles,records,params,cutoff)
        def spacing(series,selected,records,atr):
            before=original_spacing(series,selected,records,atr)
            # The specialized corroborated-PN comparison still runs after this normal stage.
            result,proofs=get(records).revise_spacing(selected,before,records,atr)
            decisions.extend(proofs)
            return result
        with patch.object(own,'prefer_own_evidence',prefer),patch.object(selection,'prune_nearby_selected_levels',spacing):
            return original_select(bars,levels,params,*args,**kwargs)
    with patch.object(selection,'select_working_levels',select):
        snap=normal(raw,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    return snap,decisions

def run(key):
    raw,clock,item,refs=market_input(key)
    raw=raw[-365:]
    dest=HERE/'chain_trials'
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    config=dict(key=key,clock=clock,code=digest(Path(__file__)),comparison=digest(HERE/'reaction_chain.py'),package=version(),sources=refs)
    if file.exists() and read(file)['configuration']==config:
        return key,'cached'
    frame=get_frame(key,[key] if item['shared'] else []) if item else None
    if frame:
        assert len(raw)==frame['closed_days'] and frame['history_start']==raw[0]['open_time'][:10]
        native=set(frame['variants']['native'])
        public_native=set(public_filter(raw,native))
    else:
        baseline=read(HERE/'comparisons'/(key+'_native.json'))
        assert baseline['clock']==key.split('_')[1] and baseline['sources']==refs
        native=set(baseline['working']);public_native=set(public_filter(raw,native))
    snap,moves=instrumented(raw,clock)
    rows=snap['selection_audit']
    result={r['price'] for r in rows if r['decision']=='kept'}
    public={r['price'] for r in snap['levels']}
    bands=[]
    if frame:
        for line in chart_bands(frame,item['labels']):
            lo,hi=line['pixel_band']
            bands.append(dict(**line,before=any(lo<=p<=hi for p in native),after=any(lo<=p<=hi for p in result),
                public_before=any(lo<=p<=hi for p in public_native),public_after=any(lo<=p<=hi for p in public)))
    save(file,dict(configuration=config,moves=moves,added=sorted(result-native),removed=sorted(native-result),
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
            if len(keys)<20 or i%20==0 or (len(result)>3 and any(result[2:])):
                print(i,*result,flush=True)
