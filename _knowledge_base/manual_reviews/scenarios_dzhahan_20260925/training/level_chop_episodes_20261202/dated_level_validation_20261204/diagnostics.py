"""Separate price precision, candidate generation, final rejection and repeated chart depictions."""
from collections import Counter, defaultdict
from statistics import median
from replay import HERE, TRAINING, choose, contact_keys, frame, read, rebound_keys, save
from chart_evaluation import METHODS
from apply_chart_answers import indexed_rows
from knowledge_bot.scenario_market_match import price_at_y


def unique_pairs(study):
    # The same market, bar and price remain one proposed substitution across clocks.
    changes=defaultdict(list)
    for record in study['frames']:
        snap=frame(record['key'])
        by_price={r['price']:r for r in snap['rows']}
        proposals={method:defaultdict(set) for method in METHODS[1:]}
        for w in snap['winners']:
            old,new=w['native'],w['candidate']
            incumbent,challenger=by_price[old],by_price[new]
            proposals['common'][old].add(new)
            if len(contact_keys(challenger))>=len(contact_keys(incumbent)):
                proposals['count'][old].add(new)
            if rebound_keys(incumbent)<=rebound_keys(challenger):
                proposals['rebounds'][old].add(new)
        moves={m:choose(suggestions) for m,suggestions in proposals.items()}
        for method,substitutions in moves.items():
            native=set(snap['variants']['native'])
            assert (native-substitutions.keys())|set(substitutions.values())==set(snap['variants'][method])
        for w in snap['winners']:
            old,new=w['native'],w['candidate']
            key=(snap['job']['symbol'],old,by_price[old]['origin'],new,by_price[new]['origin'])
            changes[key].append(dict(clock=record['key'],cases=record['examined_scenarios'],
                chosen_by=[m for m in METHODS[1:] if moves[m].get(old)==new]))
    return [dict(market=k[0],native=k[1],native_origin=k[2],candidate=k[3],candidate_origin=k[4],
                 comparisons=v) for k,v in changes.items()]


def main():
    cache={}
    study=read(HERE/'chart_results.json')
    rows=read(HERE/'chart_lines.json')
    aligns={tf:indexed_rows(TRAINING/f'market_{name}_alignment.jsonl') for tf,name in [('1D','daily'),('1H','hourly')]}
    daily=defaultdict(list)
    for r in rows:
        if r['timeframe']=='1D':
            daily[r['scenario']].append(r)
    sensitivity={}
    reasons=defaultdict(Counter)
    strata={'D1':list(r for r in rows if r['timeframe']=='1D'),
            'H1_trading':list(r for r in rows if r['matches_reference_entry_level'])}
    for scope,group in strata.items():
        native_dists=[r['choices']['native']['distance_pct'] for r in group if r['choices']['native']['distance_pct'] is not None]
        raw_dists=[r['raw']['distance_pct'] for r in group if r['raw']['distance_pct'] is not None]
        data=dict(lines=len(group),lines_with_any_native_price=len(native_dists),
                  median_distance_pct_native=median(native_dists) if native_dists else None,
                  median_distance_pct_any_candidate=median(raw_dists) if raw_dists else None)
        for m in METHODS:
            counts=Counter()
            for r in group:
                z=r['choices'][m];nearest=z['nearest']
                # Check both edges in *price* units; nearest alone need not be inside a logarithmic band.
                y=r['pixel_y'];align=aligns[r['timeframe']][r['scenario']]
                key=f"{r['instrument']}_{r['date']}"
                if key not in cache:cache[key]=frame(key)['variants']
                pp=cache[key][m]
                for delta in (1,2):
                    lo,hi=sorted(price_at_y(align,y+d) for d in (-delta,delta))
                    inside=any(lo<=p<=hi for p in pp)
                    if delta==1:assert inside==bool(z['matches'])
                    counts[f'within_{delta}_pixel']+=int(inside)
                for distance in (.1,.3,1.0):
                    counts[f'within_{distance}_percent']+=int(nearest is not None and z['distance_pct']<=distance)
            data[m]=dict(counts)
        sensitivity[scope]=data
        for r in group:
            if not r['choices']['native']['matches'] and r['raw_sources']:
                unique={reason for c in r['raw_sources'] for reason in c['reasons']}
                reasons[scope].update(unique)
    consensus=[]
    for r in strata['H1_trading']:
        hlow,hhigh=r['pixel_band']
        overlap=[d for d in daily[r['scenario']] if max(hlow,d['pixel_band'][0])<=min(hhigh,d['pixel_band'][1])]
        if len(overlap)!=1:continue
        d=overlap[0]
        lo=max(hlow,d['pixel_band'][0]);hi=min(hhigh,d['pixel_band'][1])
        vals=cache[f"{r['instrument']}_{r['date']}"]
        consensus.append(dict(scenario=r['scenario'],symbol=r['instrument'],clock=r['date'],interval=[lo,hi],
            native=any(lo<=p<=hi for p in vals['native']),
            raw=any(lo<=p<=hi for p in r['raw']['matches']),
            variants={m:any(lo<=p<=hi for p in vals[m]) for m in METHODS[1:]}))
    save(HERE/'chart_diagnostics.json',dict(pixel_and_price_sensitivity=sensitivity,
        interpretation='Percentage bands are descriptive sensitivity checks, not author-approved equivalent levels. '
        'Reason counts may overlap for one line. Consensus counts at most one D1/H1 overlap per scenario.',
        rejection_reasons_by_line={s:dict(c.most_common()) for s,c in reasons.items()},
        overlapping_D1_H1_reference=consensus,distinct_preferred_nearby_price_pairs=unique_pairs(study)))
    print('same line visible on both',len(consensus),'native',sum(r['native'] for r in consensus),'raw',sum(r['raw'] for r in consensus))


if __name__=='__main__':
    main()
