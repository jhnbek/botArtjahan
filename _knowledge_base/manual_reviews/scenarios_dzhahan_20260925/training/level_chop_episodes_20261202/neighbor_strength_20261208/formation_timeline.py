"""Trace author-named D1 wick prices through native discovery, eligibility, and publication at closed cutoffs."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, market_input, read, save, digest, get_frame, public_filter
from transfer_witnesses import discover_author_daily_levels
from candidate.engine import level_selection as selector, level_discovery as discovery, level_structure as geometry
from candidate.engine.independent_mirror_certificate import own_geometry_params

CASES={
    'BTCUSDT': (85211.1,'2025-11-24',['2025-11-25','2025-12-04','2025-12-17','2025-12-18','2025-12-19']),
    'ADAUSDT': (.2681,'2026-01-31',['2026-02-01','2026-02-03','2026-02-19','2026-02-23','2026-03-03',
                                    '2026-03-12','2026-03-17','2026-04-18','2026-04-19','2026-06-22']),
    'LINKUSDT': (10.865,'2026-05-10',['2026-05-11','2026-05-12','2026-05-13','2026-05-15','2026-06-15'])
}

def run(spec):
    key,scope=spec
    market,day=key.split('_')
    price,origin,_=CASES[market]
    raw,clock,item,refs=market_input(key)
    if scope=='panel':
        raw=raw[-365:]
    dest=HERE/('formations_'+scope)
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    config=dict(key=key,price=price,origin=origin,sources=refs,code=digest(Path(__file__)),days=len(raw),scope=scope)
    if file.exists() and read(file)['configuration']==config:
        return key,'cached'
    evidence={}
    original=selector.select_working_levels
    def capture(bars,levels,params,*args,**kwargs):
        assert not evidence and bars[-1].open_time+86400000==clock
        days={b.open_time:r['open_time'][:10] for b,r in zip(bars,raw[-len(bars):])}
        assert len(days)==len(bars) and all(t==r['open_time_ms'] for t,r in zip(days,raw[-len(bars):]))
        indices={days[b.open_time]:i for i,b in enumerate(bars)}
        idx=indices[origin]
        kind='H' if bars[idx].high==price else 'L'
        assert (bars[idx].high if kind=='H' else bars[idx].low)==price
        atrs=geometry.atr_series(bars,params.atr_period)
        p=discovery.structure_params(params)
        row=next((v for v in levels if v.price==price),None)
        profiles={}
        for name,policy in [('own',own_geometry_params(p)),('native',p)]:
            pf=geometry.level_profile(bars,price,idx,kind,policy,atrs)
            proofs=[]
            for e in pf['events']:
                if not e.get('confirms_level'):
                    continue
                i=e['index']
                dep=geometry.ordinary_held_departure(bars,i,price,e['kind'],policy,atrs)
                proofs.append(dict(day=days[bars[i].open_time],kind=e['kind'],wick=e['price'],role=e['role'],
                    known=days[bars[e['known_index']].open_time],departure=dep is not None,
                    departure_known=days[bars[dep['known_index']].open_time] if dep else None,
                    departure_atr=dep['ordinary_reaction_atr'] if dep else None))
            profiles[name]=dict(strong=pf['strong'],basis=pf['basis_tags'],failures=pf.get('failures'),
                                exact_days=pf['exact_price_contact_count'],contacts=proofs)
        suppressed=[]
        own={(e['day'],e['kind']) for e in profiles['own']['contacts']}
        retained={(e['day'],e['kind']) for e in profiles['native']['contacts']}
        for event in p.automatic_origin_events:
            for c in event.get('suppressed_contacts',[]):
                t=c['timestamp'];k=c['kind']
                if t not in days:continue
                i=indices[days[t]]
                if (days[t],k) in own-retained and abs(c['price']-price)<=p.merge_atr*atrs[i]:
                    suppressed.append(dict(contact=days[t],kind=k,source_day=event.get('origin_time','')[:10],
                        source_price=event.get('origin_price'),source_role=event.get('role'),
                        source_known=days[bars[event['known_index']].open_time]))
        evidence.update(working_days=len(bars),raw_count=len(levels),origin_day=origin,side=kind,
            as_of=day,profiles=profiles,suppressed=suppressed,raw_origin=(row.bsu_time[:10] if row else None),
            raw_native_basis=row.basis_tags if row else [],origin_is_swing=(idx,kind) in discovery.swing_pivots(bars,params.pivot_wing))
        if row is None:
            raise NoRaw()
        return original(bars,levels,params,*args,**kwargs)
    try:
        with patch.object(selector,'select_working_levels',capture):
            snap=discover_author_daily_levels(raw,clock)
    except NoRaw:
        evidence.update(selected=False,returned=False,reasons=['exact_price_absent_before_working_selection'])
    else:
        assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
        row=next(r for r in snap['selection_audit'] if r['price']==price)
        evidence.update(selected=row['decision']=='kept',reasons=row['reasons'],
            returned=any(r['price']==price for r in snap['levels']),working_origin=row['bsu_time'][:10],
            representative=row.get('representative_price'),stronger=row.get('stronger_price'),
            native_episode_count=len(row['reaction_episodes']),own_episode_count=len(row['independent_strength']['reaction_episodes']))
    if scope=='panel' and item:
        frame=get_frame(key,[key] if item['shared'] else [])
        assert frame['closed_days']==len(raw) and frame['history_start']==raw[0]['open_time'][:10]
        observed=next((r for r in frame['rows'] if r['price']==price),None)
        assert bool(observed)==bool(evidence['raw_origin'])
        assert evidence['selected']==(observed is not None and observed['decision']=='kept')
    save(file,dict(configuration=config,**evidence))
    return key,evidence['raw_origin'],evidence['selected'],evidence['reasons']

class NoRaw(Exception):
    pass

if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('keys',nargs='*')
    parser.add_argument('--scope',choices=('panel','full'),default='panel')
    parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args()
    keys=args.keys or [m+'_'+day for m,(_,_,days) in CASES.items() for day in days]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,result in enumerate(pool.map(run,[(k,args.scope) for k in keys]),1):
            print(i,*result,flush=True)
