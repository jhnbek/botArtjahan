"""Paired native replays for the already established level hit by a PN bar before reversal."""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE,candidate,market_input,jobs,get_frame,chart_bands,compact,read,save,digest,version,SENTINELS,public_filter
from transfer_witnesses import discover_author_daily_levels
from preexisting_retest import retest_preference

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
    moves=[]
    def select(bars,levels,params,*args,**kwargs):
        config=geometry_params(disc.structure_params(params))
        atrs=geom.atr_series(bars,params.atr_period)
        def prefer(candidate,incumbent,profiles,records,params,cutoff):
            proof=retest_preference(bars,profiles,candidate.price,incumbent.price,config,atrs,geom)
            if proof:
                moves.append(proof)
                return proof
            return original_prefer(candidate,incumbent,profiles,records,params,cutoff)
        with patch.object(own,'prefer_own_evidence',prefer):
            return original_select(bars,levels,params,*args,**kwargs)
    with patch.object(selection,'select_working_levels',select):
        snap=normal(raw,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    return snap,moves

def run(spec):
    key,scope=spec
    raw,clock,item,refs=market_input(key)
    if scope=='panel':
        raw=raw[-365:]
    dest=HERE/('pn_retest_'+scope)
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    config=dict(key=key,clock=clock,code=digest(Path(__file__)),policy=digest(HERE/'preexisting_retest.py'),candidate=version(),sources=refs)
    if file.exists() and read(file)['configuration']==config:return key,'cached'
    frame=get_frame(key,[key] if item['shared'] else []) if item else None
    if frame and scope=='panel':
        assert frame['closed_days']==len(raw) and frame['history_start']==raw[0]['open_time'][:10]
        native=set(frame['variants']['native']);pub_before=set(public_filter(raw,native))
    elif (HERE/'history_scope'/(key+'.json')).is_file():
        arm=read(HERE/'history_scope'/(key+'.json'))['short' if scope=='panel' else 'full']
        native=set(arm['selector_kept']);pub_before=set(arm['public'])
    else:
        original=discover_author_daily_levels(raw,clock)
        native={r['price'] for r in original['selection_audit'] if r['decision']=='kept'}
        pub_before={r['price'] for r in original['levels']}
        del original
    snap,moves=instrumented(raw,clock)
    rows=snap['selection_audit']
    result={r['price'] for r in rows if r['decision']=='kept'}
    public={r['price'] for r in snap['levels']}
    prices=SENTINELS.get(key,[])
    if key.startswith('1000PEPEUSDT_2026-05'):
        prices=[.003952,.003984]
    bands=[]
    if frame:
        for line in chart_bands(frame,item['labels']):
            lo,hi=line['pixel_band']
            bands.append(dict(**line,before=any(lo<=p<=hi for p in native),after=any(lo<=p<=hi for p in result),
                          public_before=any(lo<=p<=hi for p in pub_before),public_after=any(lo<=p<=hi for p in public)))
    save(file,dict(configuration=config,moves=moves,added=sorted(result-native),removed=sorted(native-result),
          public_added=sorted(public-pub_before),public_removed=sorted(pub_before-public),named=compact(rows,prices,public),bands=bands))
    return key,len(moves),sorted(result-native),sorted(native-result)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('keys',nargs='*')
    parser.add_argument('--scope',choices=('panel','full'),default='panel')
    parser.add_argument('--screen',action='store_true')
    parser.add_argument('--workers',type=int,default=2)
    a=parser.parse_args()
    if a.screen:
        keys=list(read(HERE/'retest_reachability.json')['possible_dates'])
    else:
        keys=a.keys or ['1000PEPEUSDT_2026-05-14','1000PEPEUSDT_2026-05-15']
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(run,(k,a.scope)) for k in keys]
        for i,future in enumerate(as_completed(futures),1):
            print(i,*future.result(),flush=True)
