"""Research whether the most precise subsequent confirmed rebound can choose between same-area mirror prices."""
from collections import Counter,defaultdict
from decimal import Decimal
from functools import lru_cache

from replay import HERE, TRAINING, choose, frame, read, rebound_keys, save
from frames import load_frames


@lru_cache(maxsize=4)
def history(path):
    return {b['open_time'][:10]:b for b in read(TRAINING.parent/path)['bars']}


def nearest_rebound(row,prices):
    price=Decimal(str(row['price']))
    later=[(abs(Decimal(str(prices[day]['high' if side=='H' else 'low']))-price),day,side)
           for day,side in rebound_keys(row) if day>row['origin']]
    return min(later) if later else None


def choices(rows,prices):
    working={r['price']:r for r in rows if r['decision']=='kept'}
    proposed=defaultdict(set)
    observations=[]
    for r in rows:
        incumbent=working.get(r['representative'])
        if 'same_area_qualified_origin' not in r['reasons'] or not incumbent or not (r['mirror_pair'] and incumbent['mirror_pair']):
            continue
        a,b=nearest_rebound(incumbent,prices),nearest_rebound(r,prices)
        if a is None or b is None:
            continue
        old,new=incumbent['price'],r['price']
        if b[0]<a[0]:proposed[old].add(new)
        observations.append(dict(native=old,candidate=new,native_best=[str(a[0]),a[1],a[2]],
                                 candidate_best=[str(b[0]),b[1],b[2]],smaller_candidate_gap=b[0]<a[0]))
    moved=choose(proposed)
    after=(working.keys()-moved.keys())|set(moved.values())
    assert len(after)==len(working)
    return after,moved,observations


def run():
    plan=read(HERE/'combined_plan.json')
    all_lines=read(HERE/'chart_lines.json')
    assert len({r['scenario'] for r in all_lines})==len(plan['assignments'])
    by_frame=defaultdict(list)
    for r in all_lines:
        by_frame[f"{r['instrument']}_{r['date']}"].append(r)
    summary=defaultdict(Counter)
    details=[]
    changes=[]
    positive=None
    for j in plan['jobs']:
        f=frame(j['key'])
        after,moved,compared=choices(f['rows'],history(j['source']))
        previous=f['variants']['native']
        details.append(dict(clock=j['key'],comparisons=len(compared),moves=sorted(moved.items())))
        if j['key']=='1000PEPEUSDT_2026-05-14':
            positive=dict(native=previous,published=sorted(after),comparison=next(x for x in compared if x['candidate']==.003952))
        for r in by_frame[j['key']]:
            if r['timeframe']=='1D':scope='D1'
            elif r['matches_reference_entry_level']:scope='H1_trading'
            else:continue
            lo,hi=r['pixel_band']
            native=any(lo<=v<=hi for v in previous)
            alt=any(lo<=v<=hi for v in after)
            for group in ('all',r['case_split']):
                c=summary[scope+'_'+group]
                c['lines']+=1
                c['native']+=native
                c['trial']+=alt
                c['gains']+=alt and not native
                c['losses']+=native and not alt
            if native!=alt:
                changes.append(dict(scenario=r['scenario'],scope=scope,split=r['case_split'],clock=j['key'],price_band=[lo,hi],
                                    center=r['center'],native=native,trial=alt,substitutions=sorted(moved.items())))
    assert positive is not None
    for c in summary.values():assert c['trial']-c['native']==c['gains']-c['losses']
    previous_controls=[]
    for f in load_frames():
        if f['tag']=='WLD':
            market,targets='WLDUSDT',[2.145,2.460]
        elif f['tag']=='final_current':
            market,targets='BTCUSDT',[65770.]
        else:
            continue
        path=TRAINING/f'bybit_history/bybit_linear_{market}_1d_1704067200000_1790467200000.json'
        after,moved,_=choices(f['rows'],history(path.relative_to(TRAINING.parent).as_posix()))
        before={r['price'] for r in f['rows'] if r['decision']=='kept'}
        previous_controls.extend(dict(clock=f['cutoff'],market=market,target=v,native=v in before,trial=v in after,
                                      substitutions=sorted(moved.items())) for v in targets)
    save(HERE/'own_rebound_price.json',dict(summary=summary,frames=details,changed_lines=changes,PEPE_218=positive,
         earlier_author_choices=previous_controls,
         scope='Exploratory rule developed after seeing the author choice on PEPE 218. Only explicit same-area representatives, '
               'both mirror foundations and a later confirmed ordinary rebound on each price are compared. '
               'Equal quoted-price errors or ambiguous substitutions retain the native selection. No training or deployment.'))
    print({k:dict(v) for k,v in summary.items() if k.endswith('_all')},positive['comparison'])


if __name__=='__main__':run()
