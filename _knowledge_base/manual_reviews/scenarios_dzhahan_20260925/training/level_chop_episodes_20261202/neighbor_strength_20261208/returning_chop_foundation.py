"""Research a new exact wick at a previously observed D1 mirror area during chop on a neighboring line."""
from dataclasses import replace
from candidate.engine import level_structure as geometry
from candidate.engine import independent_mirror_certificate as mirror
from candidate.engine.mirror_group_admission import scoped_contacts_params

DAY=86_400_000


def returning_neighbors(bars,index,price,kind,params,atrs):
    # The existing validator checks parent OHLC, completed clocks, explicit exclusions,
    # retained PN provenance and bar/side identities before checking the form of chop.
    _,reason=mirror._foreign_sources(bars,index,price,kind,params,atrs,geometry)
    if reason!='foreign_chop_not_nonreturning_cross':
        return None
    bar=bars[index]
    matching=[tuple(c) for c in params.automatic_origin_exclusions
              if c[0]==bar.open_time and c[1]==kind and abs(price-c[2])<=params.merge_atr*atrs[index]]
    sign=1 if kind=='H' else -1
    owners=[]
    for constraint in matching:
        events=[e for e in params.automatic_origin_events
                if any(mirror._key(c)==constraint for c in e.get('suppressed_contacts',[]))]
        if not events:
            return None
        for e in events:
            one=replace(params,automatic_origin_exclusions=(constraint,),automatic_origin_events=(e,))
            _,why=mirror._foreign_sources(bars,index,price,kind,one,atrs,geometry)
            other=e['origin_price']
            if (why!='foreign_chop_not_nonreturning_cross' or e['role']!='chop'
                    or not geometry.continues_crossing(bars,index,other)
                    or sign*(bar.open-other)>=0 or sign*(bar.close-other)>=0
                    or not geometry.piercing(other,price,'long' if kind=='H' else 'short')):
                return None
            if e not in owners:
                owners.append(e)
    return owners or None


def earlier_mirror(bars,index,price,params,atrs):
    if index<2:
        return None
    prior=bars[:index]
    policy=mirror.closed_params(params,index)
    events=geometry.level_events(prior,price,policy,atrs[:index])
    ordinary,blocked=mirror._ordinary(dict(events=events))
    for j,second in enumerate(ordinary):
        for first in ordinary[:j]:
            if first['kind']==second['kind'] or first['index']>=second['index']:
                continue
            crossing=mirror._crossing(prior,price,first,second,blocked,geometry)
            if crossing is not None:
                return dict(first_index=first['index'],first_kind=first['kind'],first_wick=first['price'],
                            second_index=second['index'],second_kind=second['kind'],second_wick=second['price'],
                            crossing_index=crossing,known_index=second['known_index'])
    return None


def observe(bars,index,kind,params,atrs):
    price=bars[index].high if kind=='H' else bars[index].low
    if not atrs[index]:
        return None
    owners=returning_neighbors(bars,index,price,kind,params,atrs)
    if not owners:
        return None
    earlier=earlier_mirror(bars,index,price,params,atrs)
    if not earlier:
        return None
    prefix=bars[:index+1]
    at_origin=mirror.closed_params(params,index+1)
    then=returning_neighbors(prefix,index,price,kind,at_origin,atrs[:index+1])
    if not then or then!=owners:
        return None
    own=mirror.own_geometry_params(at_origin)
    contacts,_=mirror._ordinary(dict(events=geometry.level_events(prefix,price,own,atrs[:index+1])))
    seed=next((e for e in contacts if e['index']==index and e['kind']==kind and geometry.exact_price(e['price'],price)),None)
    if seed is None:
        return None
    local=scoped_contacts_params(params,[seed],owners,price,bars)
    if geometry.contact_is_excluded(bars[index],price,kind,atrs[index],local):
        return None
    departure=geometry.ordinary_held_departure(bars,index,price,kind,local,atrs)
    if departure is None:
        return None
    ready=max(seed['known_index'],departure['known_index'])
    closed=bars[:ready+1]
    close_policy=mirror.closed_params(params,ready+1)
    close_scope=scoped_contacts_params(close_policy,[seed],then,price,closed)
    fresh=geometry.ordinary_held_departure(closed,index,price,kind,close_scope,atrs[:ready+1])
    if fresh is None or fresh['known_index']!=departure['known_index']:
        return None
    fresh_profile=geometry.level_profile(closed,price,index,kind,close_scope,atrs[:ready+1])
    if not fresh_profile['strong']:
        return None
    profile=geometry.level_profile(bars,price,index,kind,local,atrs)
    if not profile['strong']:
        return None
    proof=dict(price=price,kind=kind,index=index,origin_known_index=index,prior_mirror=earlier,
               departure_known_index=ready,known_at_ms=bars[ready].open_time+DAY,distance_ATR=fresh['ordinary_reaction_atr'],
               other_prices=[e['origin_price'] for e in owners],foreign_roles=[e['role'] for e in owners],
               prior_exact_price_publication_assumed=False,working_eligibility_assessed_separately=True)
    profile['returning_chop_own_wick_review']=proof
    return profile,proof


def additions(bars,params,atrs,reserved):
    by_time={b.open_time:i for i,b in enumerate(bars)}
    seeds={(by_time[c[0]],c[1]) for c in params.automatic_origin_exclusions if c[0] in by_time}
    result=[]
    occupied=set(reserved)
    for i,kind in sorted(seeds):
        p=bars[i].high if kind=='H' else bars[i].low
        if p in occupied:
            continue
        observed=observe(bars,i,kind,params,atrs)
        if observed:
            result.append(observed)
            occupied.add(p)
    return result
