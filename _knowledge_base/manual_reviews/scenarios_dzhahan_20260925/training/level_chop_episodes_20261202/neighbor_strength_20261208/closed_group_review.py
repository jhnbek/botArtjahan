"""Evaluate the same contact associations through discovery and the native held-group gate."""
import argparse
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from december_selection import algorithm
from candidate_validation import HERE,market_input,read,save,digest,compact
from returning_chop_retests import additions
from returning_chop_foundation import returning_neighbors,geometry,mirror,scoped_contacts_params

def run(key,scope='panel'):
    raw,clock,item,refs=market_input(key)
    supplied=raw[-365:] if scope=='panel' else raw
    base,version,_=algorithm('base')
    package=base.__module__.split('.')[0]+'.engine.'
    group=import_module(package+'mirror_group_admission')
    history=import_module(package+'level_history')
    raw,_=history.daily_level_history(supplied,interval='1d',as_of_ms=clock)
    if scope=='panel':assert len(raw)==len(supplied)
    sel=import_module(package+'level_selection')
    price=85211.1 if key.startswith('BTC') else .2681
    old_discover=group.discover_mirror_groups
    old_params=group.params_for_profile
    old_held=sel.independent_held_limit_basis
    rows={}
    native_atr=None
    def discover(bars,params,atrs,*,existing_prices):
        known=old_discover(bars,params,atrs,existing_prices=existing_prices)
        extra=additions(bars,params,atrs,[*existing_prices,*[p['price'] for p in known]])
        return [*known,*[p for p,proof in extra]]
    def scoped_profile_params(params,profile,bars):
        normal=old_params(params,profile,bars)
        proof=profile.get('returning_chop_own_wick_review')
        if not proof:return normal
        p=profile['price']
        assert p==proof['price']
        endpoints=[(proof['index'],proof['kind']),*[(e['index'],e['kind']) for e in proof.get('later_ordinary_contacts',[])]]
        assert proof['known_at_ms']<=bars[-1].open_time+86_400_000
        atrs=geometry.atr_series(bars,params.atr_period)
        own,_=mirror._ordinary(profile)
        accepted=[];owners=[]
        for i,k in endpoints:
            witnesses=[e for e in own if e['index']==i and e['kind']==k]
            scope=returning_neighbors(bars,i,p,k,normal,atrs)
            if len(witnesses)!=1 or not scope:
                return normal
            accepted.append(witnesses[0])
            owners.extend(s for s in scope if s not in owners)
        return scoped_contacts_params(normal,accepted,owners,p,bars)
    def held(bars,profile,contexts,params,atrs):
        nonlocal native_atr
        p=profile['price']
        result=old_held(bars,profile,contexts,params,atrs)
        if p!=price or len(bars)!=len(raw) or bars[-1].open_time+86_400_000!=clock:return result
        native_atr=sel.last_closed_daily_atr(bars)
        proof=profile.get('returning_chop_own_wick_review')
        contacts=[e for e in profile['events'] if e.get('confirms_level')]
        decisions=[]
        for e in contacts:
            i,k=e['index'],e['kind'];ctx=contexts.get((i,k),{})
            dep=geometry.ordinary_held_departure(bars,i,p,k,params,atrs)
            decisions.append(dict(day=raw[i]['open_time'][:10],side=k,kind=e['role'],context=ctx.get('basis'),
                held_indices=ctx.get('hold_indices'),known=ctx.get('known_index'),
                ordinary_distance=dep['ordinary_reaction_atr'] if dep else None,
                known_departure=raw[dep['known_index']]['close_time'] if dep else None))
        name='source_scoped' if proof else 'ordinary'
        facts=dict(clean_limit_group=profile.get('clean_limit_group'),held=result,
                        origin=profile['bsu_index'],contacts=decisions,scoped_retests=proof,closed_through=clock)
        bucket=rows.setdefault(name,[])
        if facts not in bucket:bucket.append(facts)
        return result
    with patch.object(group,'discover_mirror_groups',discover),patch.object(group,'params_for_profile',scoped_profile_params),patch.object(sel,'independent_held_limit_basis',held):
        snap=base(supplied,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(supplied)
    audit=snap['selection_audit']
    target=next((r for r in audit if r['price']==price),None)
    public=[r['price'] for r in snap['levels']]
    result=dict(key=key,scope=scope,clock=clock,code=version,sources=refs,supplied_D1=len(supplied),working_D1=len(raw),working_first=raw[0]['open_time'][:10],closed_author_ATR=native_atr,target=compact(audit,[price],public),
                scoped_research=rows,public=public,working=sorted(r['price'] for r in audit if r['decision']=='kept'),
                competing=next((r['price'] for r in audit if r['price']==(target or {}).get('stronger_price')),None))
    selected_by_price={r['price']:r for r in audit}
    related={price,84244.,84250.,82055.6,86148.4} if key.startswith('BTC') else {price,.2767,.2534,.2886}
    def path(price):
        trail=[]
        while price in selected_by_price and price not in {r['price'] for r in trail}:
            r=selected_by_price[price]
            trail.append(dict(price=price,origin=r['bsu_time'],decision=r['decision'],reasons=r['reasons'],
                              own_score=r['strength_score'],native_score=r['native_admission_strength_score'],
                              ordinary_contacts=r['independent_strength']['touch_entry_evidence']['ordinary_contact_count'],
                              own_episode_count=len(r['independent_strength']['reaction_episodes']),
                              own_episode_dates=[supplied[x['best']['index']]['open_time'][:10] for x in r['independent_strength']['reaction_episodes']],
                              known_at=clock))
            price=r.get('stronger_price') or r.get('representative_price')
        return trail
    result['relations']={str(p):path(p) for p in sorted(related)}
    if target:
        result['native_origin']=target['origin_evidence']
        result['reaction_minimum']={k:target[k] for k in target if k.startswith('reaction_minimum') or k=='reaction_episodes'}
    out=HERE/('closed_group_review' if scope=='panel' else 'closed_group_review_full');out.mkdir(exist_ok=True)
    save(out/(key+'.json'),result)
    print(key,result['target'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('keys',nargs='*')
    p.add_argument('--scope',choices=['panel','full'],default='panel')
    args=p.parse_args()
    for key in args.keys or ['BTCUSDT_2025-12-19','ADAUSDT_2026-03-17','ADAUSDT_2026-04-19']:
        run(key,args.scope)
