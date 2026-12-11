"""Recognize later ordinary tests of an exact known wick after the independent mirror departure."""
from returning_chop_foundation import (additions as first_additions, returning_neighbors, geometry,
                                      mirror, scoped_contacts_params, DAY)


def additions(bars,params,atrs,reserved):
    items=[]
    for first,original in first_additions(bars,params,atrs,reserved):
        price=first['price']
        i=first['bsu_index']
        side=first['kind']
        qualified=original['departure_known_index']
        own=mirror.own_geometry_params(params)
        ordinary,_=mirror._ordinary(dict(events=geometry.level_events(bars,price,own,atrs)))
        seed=next(e for e in ordinary if e['index']==i and e['kind']==side)
        accepted=[seed]
        sources=returning_neighbors(bars,i,price,side,params,atrs)
        additional=[]
        for e in ordinary:
            j=e['index']
            if j<=qualified:
                continue
            k=e['kind']
            covering=returning_neighbors(bars,j,price,k,params,atrs)
            if not covering:
                continue
            prefix=bars[:j+1]
            closed=mirror.closed_params(params,j+1)
            then=returning_neighbors(prefix,j,price,k,closed,atrs[:j+1])
            if not then or then!=covering:
                continue
            view=scoped_contacts_params(closed,[e],then,price,prefix)
            actual,_=mirror._ordinary(dict(events=geometry.level_events(prefix,price,view,atrs[:j+1])))
            witness=next((v for v in actual if v['index']==j and v['kind']==k and v['price']==e['price']),None)
            if witness is None:
                continue
            accepted.append(witness)
            sources.extend(owner for owner in then if owner not in sources)
            additional.append(dict(index=j,kind=k,wick=witness['price'],known_index=witness['known_index'],
                                   known_at_ms=bars[j].open_time+DAY,other_prices=[o['origin_price'] for o in then]))
        if not additional:
            items.append((first,original))
            continue
        local=scoped_contacts_params(params,accepted,sources,price,bars)
        result=geometry.level_profile(bars,price,i,side,local,atrs)
        current,_=mirror._ordinary(result)
        if not result['strong'] or not all(any(e['index']==a['index'] and e['kind']==a['kind'] for e in current)
                                          for a in accepted):
            items.append((first,original))
            continue
        proof={**original,'later_ordinary_contacts':additional}
        result['returning_chop_own_wick_review']=proof
        items.append((result,proof))
    return items
