"""Count actually recorded pairwise overrides and their dated, independent origins on the whole panel."""
import argparse
from collections import Counter, defaultdict
from levels import HERE, OLD, get_frame, read, save


def main(panel):
    original=panel=='original_203'
    cfg=read(OLD/'combined_plan.json') if original else read(HERE/'plan.json')
    applied=defaultdict(list);counts=Counter();markets=Counter()
    for job in cfg['jobs']:
        k=job['key'];frame=get_frame(k,[k] if original or k in cfg.get('shared_keys',[]) else [])
        rows={r['price']:r for r in frame['rows']}
        counts['cutoffs']+=1
        for r in rows.values():
            if 'nearby_confirmed_turn_group' not in r['reasons']:continue
            other=rows[r['stronger']]
            assert r['decision']!='kept' and other['native_turn']
            identity=(job['symbol'],other['origin'],other['price'],r['origin'],r['price'])
            near=lambda a:dict(ordinary=len(a['touches']),own_LP=sum(e[2] in ('false_breakout','false_breakout_two_bar')
                for e in a['events']),fast_departures=len(a['rebounds']),turn=a['native_turn'])
            applied[identity].append(dict(clock=k,preferred_is_published=other['decision']=='kept',
                                          preferred=near(other),declined=near(r)))
            counts['observable_overrides']+=1
            markets[job['symbol']]+=1
    results=[dict(market=market,preferred_origin=pos,preferred_price=p,other_origin=neg,other_price=n,observations=rows)
             for (market,pos,p,neg,n),rows in sorted(applied.items())]
    counts['distinct_origin_pairs']=len(results)
    save(HERE/('neighbor_coverage_'+panel+'.json'),dict(panel=panel,counts=counts,by_market=markets,pairs=results,
         scope='An explicit native nearby_confirmed_turn_group rejection and its associated winning origin in the '
               'frozen final audit. If an intermediate reason was replaced downstream it cannot be found by this count. '
               'A preference that fires does not guarantee that the winning price survives subsequent general spacing.'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=('original_203','additional_201'));main(p.parse_args().panel)
