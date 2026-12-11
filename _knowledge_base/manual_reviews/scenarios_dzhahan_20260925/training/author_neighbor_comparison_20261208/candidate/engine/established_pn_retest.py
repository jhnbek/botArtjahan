"""Recognize a PN retest of an established quote before the neighboring reversal-bar wick."""
from . import level_structure as geometry


def preferred_established_retest(bars, profiles, earlier, reversal, params, atrs):
    a=profiles[earlier]
    b=profiles[reversal]
    i=a['bsu_index']
    j=b['bsu_index']
    k=j-1
    if not (0<=i<k<j<len(bars)) or not atrs[k]:
        return None
    if not geometry.paranormal_bar(bars,k,atrs[k]):
        return None
    prior=bars[k]
    after=bars[j]
    if earlier<reversal:
        side='L'
        if (after.low!=reversal or prior.low>=after.low or prior.close>=prior.open
                or after.close<=after.open or after.close<=prior.close or after.close<prior.open):
            return None
    else:
        side='H'
        if (earlier==reversal or after.high!=reversal or prior.high<=after.high or prior.close<=prior.open
                or after.close>=after.open or after.close>=prior.close or after.close>prior.open):
            return None
    if earlier!=(bars[i].low if side=='L' else bars[i].high):
        return None
    # Reconstruct the evidence on its actual observation dates. A later return
    # cannot confer pre-existing status on either candidate at the PN retest.
    before=bars[:k]
    older=geometry.level_events(before,earlier,params,atrs[:k])
    if not any(e['index']==i and e['kind']==side and e.get('confirms_level') for e in older):
        return None
    first=geometry.ordinary_held_departure(before,i,earlier,side,params,atrs[:k])
    if not first:
        return None
    closed=bars[:j+1]
    observed=geometry.level_events(closed,earlier,params,atrs[:j+1])
    if not any(e['index']==k and e['kind']==side and e.get('confirms_level') for e in observed):
        return None
    retest=geometry.ordinary_held_departure(closed,k,earlier,side,params,atrs[:j+1])
    if not retest or retest['known_index']!=j:
        return None
    earlier_rival=geometry.level_events(before,reversal,params,atrs[:k])
    if any(e.get('confirms_level') and geometry.ordinary_held_departure(before,e['index'],reversal,e['kind'],params,atrs[:k])
           for e in earlier_rival):
        return None
    def movements(price,profile):
        groups=[]
        for event in sorted(profile['events'],key=lambda x:x['index']):
            if not event.get('confirms_level'):
                continue
            start=event['index']
            dep=geometry.ordinary_held_departure(bars,start,price,event['kind'],params,atrs)
            if not dep:
                continue
            end=max(event['known_index'],dep['known_index'])
            if groups and start<=groups[-1][1]:
                groups[-1][1]=max(groups[-1][1],end)
            else:
                groups.append([start,end])
        return groups
    ea,eb=movements(earlier,a),movements(reversal,b)
    if len(eb)>len(ea):
        return None
    return dict(preferred_price=earlier,other_price=reversal,side=side,origin_index=i,
                first_departure_known_index=first['known_index'],PN_retest_index=k,reversal_index=j,
                retest_known_index=retest['known_index'],preferred_intervals=[dict(index=s, known_index=e) for s,e in ea],
                other_intervals=[dict(index=s, known_index=e) for s,e in eb],
                comparison_known_index=len(bars)-1)
