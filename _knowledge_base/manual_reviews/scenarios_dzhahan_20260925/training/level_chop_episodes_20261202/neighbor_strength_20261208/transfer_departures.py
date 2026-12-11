"""Forward replay of additional physical origins on two preregistered D1 clocks per origin."""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE,candidate,market_input,version
from review_data import DAY,stamp,utc,read,save,digest
from transfer_witnesses import discover_author_daily_levels

class NoMatchingOrigin(Exception):
    pass

def plan():
    origins=read(HERE/'market_departure_scan.json')['additional_origins']
    known=next(r for r in read(HERE/'market_departures/LDOUSDT.json')['origins'] if r['day']=='2026-06-02' and r['price']==.3331)
    specs=[]
    for r in [known,*origins]:
        for delta in (2,4):
            cutoff=stamp(r['day'])+delta*DAY
            if cutoff>stamp('2026-09-27'):
                continue
            specs.append(dict(origin=r['day'],price=r['price'],kind=r['kind'],cutoff=utc(cutoff),
                market=r['market'],development_control=(r is known),short='panel_365' in r['history'],offset_days_from_open=delta))
    return specs

def run(spec):
    key=spec['market']+'_'+spec['cutoff'][:10]
    file=HERE/'transfer_departures'/(key+'.json')
    file.parent.mkdir(exist_ok=True)
    raw,clock,item,refs=market_input(key)
    if spec['short']:
        raw=raw[-365:]
    code=dict(cutoff=clock,spec=spec,sources=refs,algorithm=version(),replay=digest(Path(__file__)))
    if file.exists() and read(file)['configuration']==code:
        return key,'cached'
    normal=candidate()
    sel=import_module(normal.__module__.split('.')[0]+'.engine.level_selection')
    original=sel.select_working_levels
    result={}
    def replay_selection(series,levels,params,*args,**kwargs):
        exact=next((v for v in levels if v.price==spec['price']),None)
        result['raw_prices']=len(levels)
        result['matched_origin']=exact is not None and exact.bsu_time[:10]==spec['origin']
        result['observed_origin']=exact.bsu_time[:10] if exact else None
        if not result['matched_origin']:
            raise NoMatchingOrigin()
        return original(series,levels,params,*args,**kwargs)
    try:
        with patch.object(sel,'select_working_levels',replay_selection):
            snap=normal(raw,clock)
    except NoMatchingOrigin:
        result['reason']='exact_origin_absent_before_selection'
    else:
        def extract(snapshot):
            assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count']==len(raw) and snapshot['as_of_ms']==clock
            audit=snapshot['selection_audit']
            row=next(r for r in audit if r['price']==spec['price'] and r['bsu_time'][:10]==spec['origin'])
            evidence=dict(decision=row['decision'],reasons=row['reasons'],stronger=row.get('stronger_price'),
                representative=row.get('representative_price'),corroborated=row.get('corroborated_origin_departure'))
            identities=[(r['price'],r['bsu_time']) for r in audit]
            return identities,{r['price'] for r in audit if r['decision']=='kept'},{r['price'] for r in snapshot['levels']},evidence
        ids,after,shown,result['after']=extract(snap)
        del snap
        previous,before,old_shown,result['before']=extract(discover_author_daily_levels(raw,clock))
        assert ids==previous and len(ids)==result['raw_prices']
        result.update(added=sorted(after-before),removed=sorted(before-after),public_added=sorted(shown-old_shown),
                      public_removed=sorted(old_shown-shown),target_returned=spec['price'] in shown,
                      both_public_pipelines_rebuilt=True)
    save(file,dict(configuration=code,input_days=len(raw),**result))
    return key,result['matched_origin'],result.get('added',[]),result.get('removed',[])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args()
    specs=plan()
    assert len({(s['market'],s['cutoff']) for s in specs})==len(specs)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run,s) for s in specs]
        for i,future in enumerate(as_completed(futures),1):
            print(i,*future.result(),flush=True)
