"""Screen both proposed rules on every physical H/L inside each actual decision window, before discovery."""
from argparse import ArgumentParser
from bisect import bisect_left,bisect_right,insort
from collections import Counter,defaultdict
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from december_selection import algorithm, NAMED
from candidate_validation import HERE,market_input,jobs,read,save,digest

@lru_cache(maxsize=1)
def modules():
    fn,version,_=algorithm('trial')
    root=fn.__module__.split('.')[0]+'.engine.'
    return tuple(import_module(root+n) for n in ('level_discovery','level_structure','independent_mirror_certificate',
                                                  'level_selection','corroborated_departure','level_history'))

def inspect_window(raw):
    d,g,m,selector,c,_=modules()
    bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    atrs=g.atr_series(bars,d.DiscoveryParams().atr_period)
    params=d.DiscoveryParams()
    own=m.own_geometry_params(d.structure_params(params))
    lows=[];highs=[];admission=[];retests=[]
    for j,b in enumerate(bars):
        if atrs[j] and g.paranormal_bar(bars,j,atrs[j]):
            for side,p in [('L',b.low),('H',b.high)]:
                if selector.previous_wick_passed_level(bars,j,p,side):
                    proof=c.prior_departure_at_origin(bars,j,side,p,atrs[j],params)
                    if proof:
                        admission.append(dict(price=p,side=side,day=raw[j]['open_time'][:10]))
        k=j-1
        if k>0 and atrs[k] and g.paranormal_bar(bars,k,atrs[k]):
            prior=bars[k]
            if prior.close<prior.open and b.close>b.open and b.close>=prior.open and prior.low<b.low:
                side='L';later=b.low;earlier_list=lows
            elif prior.close>prior.open and b.close<b.open and b.close<=prior.open and prior.high>b.high:
                side='H';later=b.high;earlier_list=highs
            else:
                earlier_list=None
            if earlier_list is not None:
                # Any admissible same-area width is at most merge_atr times the largest formation ATR.
                # All supplied wick/formation ATRs come from this same trailing closed window.
                width=own.merge_atr*max(a for a in atrs if a)
                lower=bisect_left(earlier_list,(later-width,-1))
                upper=bisect_right(earlier_list,(later+width,len(bars)))
                closed=bars[:j+1];before=bars[:k]
                for early,i in earlier_list[lower:upper]:
                    if i>=k or (early>=later if side=='L' else early<=later):
                        continue
                    if g.confirming_contact(closed,k,early,side,own,atrs[:j+1]) is None:continue
                    if not any(e['index']==k and e['kind']==side and e.get('confirms_level')
                               for e in g.level_events(closed,early,own,atrs[:j+1])):continue
                    reaction=g.ordinary_held_departure(closed,k,early,side,own,atrs[:j+1])
                    if not reaction or reaction['known_index']!=j:continue
                    if not any(e['index']==i and e['kind']==side and e.get('confirms_level')
                               for e in g.level_events(before,early,own,atrs[:k])):continue
                    if not g.ordinary_held_departure(before,i,early,side,own,atrs[:k]):continue
                    rival=g.level_events(before,later,own,atrs[:k])
                    if any(e.get('confirms_level') and g.ordinary_held_departure(before,e['index'],later,e['kind'],own,atrs[:k]) for e in rival):
                        continue
                    retests.append(dict(earlier=early,later=later,origin=raw[i]['open_time'][:10],pn=raw[k]['open_time'][:10],
                                        reversal=raw[j]['open_time'][:10],side=side))
        insort(lows,(b.low,j));insort(highs,(b.high,j))
    return dict(days=len(raw),start=raw[0]['open_time'][:10],physical_wicks=2*len(raw),admission=admission,retests=retests)

def run(key,scope):
    raw,clock,item,refs=market_input(key)
    _,_,_,_,_,history=modules()
    if scope=='panel':
        raw=raw[-365:]
    else:
        raw,meta=history.daily_level_history(raw,interval='1d',as_of_ms=clock)
    dest=HERE/('physical_'+scope)
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    config=dict(key=key,scope=scope,code=digest(Path(__file__)),candidate=algorithm('trial')[1],sources=refs)
    if file.exists() and read(file)['configuration']==config:return read(file)
    result=dict(configuration=config,**inspect_window(raw))
    save(file,result)
    return result

def main(args):
    keys=args.keys or sorted(set(jobs())|set(NAMED))
    counts=Counter();possible={};with_retest={}
    for i,k in enumerate(keys,1):
        p=run(k,args.scope);counts.update(dates=1,physical_wicks=p['physical_wicks'])
        if p['admission'] or p['retests']:
            possible[k]=dict(admission=len(p['admission']),retests=len(p['retests']))
        if p['retests']:with_retest[k]=p['retests']
        if i%50==0:print(i,len(possible),flush=True)
    if not args.keys:
        save(HERE/('physical_'+args.scope+'_summary.json'),dict(scope=args.scope,counts=counts,possible=possible,PN_retest=with_retest,
              method='Necessary conditions over all physical wicks, including origins excluded during discovery. An outcome requires a paired replay. Multiple snapshots may share one dated price.'))
    print(dict(counts), 'possible',len(possible),'with retest',len(with_retest),flush=True)
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--scope',choices=('panel','full'),default='panel')
    p.add_argument('keys',nargs='*')
    main(p.parse_args())
