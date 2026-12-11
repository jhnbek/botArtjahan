"""Screen every archived raw D1 origin inside a drawn level band for the dated mirror/foreign-LP2 reaction trial."""
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
from candidate_validation import HERE, get_frame, jobs, read, digest
from independent_contact_density import market_frame
from own_contact_cycles import describe
from december_selection import publish_record

def candidates(raw,bars,geometry,params,i,q,side):
    if i<2 or i+1>=len(bars):return []
    # The protected line is itself an earlier wick; compare all such prices
    # without imposing an author-selected level, origin tag or strength score.
    foreign={getattr(b,field) for b in bars[:i] for field in ('high','low')}
    return sorted(p for p in foreign if p!=q and geometry.qualifying_two_bar_return(bars,i,p,side=='H',i+2))

def inspect(raw,bars,g,params,row):
    i=bisect_left([b['open_time'][:10] for b in raw],row['origin'])
    assert i<len(raw) and row['origin']==raw[i]['open_time'][:10]
    q=row['price']
    sides=[side for side,field in [('H','high'),('L','low')] if raw[i][field]==q]
    if not sides:return 'not_an_exact_wick',None
    potential={s:candidates(raw,bars,g,params,i,q,s) for s in sides}
    potential={s:p for s,p in potential.items() if p}
    if not potential:return 'no_foreign_LP2_geometry',None
    prev=describe(raw[:i],q) if i else None
    if not prev or len(prev['early_movements'])<2:return 'fewer_than_two_prior_independent_departures',None
    potential={s:p for s,p in potential.items() if any(d['side']!=s for d in prev['dates'])}
    if not potential:return 'no_opposite_ordinary_mirror_witness',None
    return 'native_verification_required',dict(price=q,origin=row['origin'],sides=list(potential),
        foreign_wick_prices=potential,known_after=raw[i+1]['close_time'],earlier=prev['early_movements'],baseline_reasons=row['reasons'])

def main():
    source=HERE/'daily_chart_price_coverage.json'
    lines=defaultdict(list)
    for l in read(source)['lines']:lines[l['key']].append(l)
    universe=jobs();counts=Counter();possible=[];clock_results={}
    for key,j in sorted(universe.items()):
        frame=get_frame(key,[key] if j['shared'] else [])
        raw,bars,g,params,_,refs=market_frame(key,'panel')
        assert len(raw)==frame['closed_days'] and frame['job']['source_sha256']==refs[0]['sha256']
        results=[]
        for row in frame['rows']:
            bands=[l for l in lines[key] if l['band'][0]<=row['price']<=l['band'][1]]
            if not bands:continue
            category,data=inspect(raw,bars,g,params,row)
            counts[category]+=1;counts['raw_price_date_rows_tested']+=1
            if data:
                targets=[dict(scenario=l['scenario'],split=l['split'],band=l['band']) for l in bands]
                possible.append(dict(key=key,**data,targets=targets))
            results.append([row['price'],row['origin'],category])
        clock_results[key]=results
    assert len(clock_results)==403 and sum(len(v) for v in lines.values())==833
    publish_record(HERE/'mirror_reaction_chart_transfer.json',dict(study=digest(Path(__file__)),target_register=digest(source),
        dated_charts=len(clock_results),counts=counts,possible=possible,checked=clock_results,
        scope='Measured on the exact origins and prices present in the archived discovery frame and contained in an original one-pixel daily band. Earlier ordinary moves must be complete before the origin and before another intersection. A physical foreign LP2 price is not proof of an admitted parent. Newly discovered or changed source dates and the unlabelled price population are outside this screen.'))
    print(dict(counts),[(p['key'],p['price']) for p in possible][:25],flush=True)

if __name__=='__main__':main()
