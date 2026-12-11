"""Verify both D1 candidate quotes and actual returned quotes on every generating entry cycle."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from candidate_validation import HERE, market_input, jobs, get_frame, public_filter, compact, read, save, digest
from matched_raw_outcomes import load_signals, LEVELS
from december_selection import run as december_snapshot, algorithm
from transfer_witnesses import discover_author_daily_levels
from review_data import stamp, utc, DAY, END
from d1_review import REVIEW as COMPARISON

PRICES={m:tuple(ps) for m,ps in LEVELS.items()}
PRICES['VIRTUALUSDT']+= (.6637,.6726)
ORIGINAL=HERE.parent/'author_replies_20261208'


def all_signals():
    outcomes,cycles=load_signals()
    extra=read(HERE/'virtual_exact_wick_entries.json')
    for s in extra['signals']:
        key=('VIRTUALUSDT',s['price'],s['utc'],s['direction'],s['entry'])
        assert key not in outcomes and s['cycles'] and stamp(s['utc'])<stamp(extra['cutoff'])
        outcomes[key]=s['exits']
        cycles[key]=set(s['cycles'])
    return outcomes,cycles


def historical_scope(spec):
    key,scope=spec
    market=key.split('_')[0]
    dest=HERE/('entry_scope_'+scope)
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    arm='trial'
    december_snapshot((key,scope,arm))
    input_path=HERE/('december_'+scope)/arm/(key+'.json')
    r=read(input_path)
    assert r['configuration']['code']==algorithm(arm)[1]
    view={str(p):r['named'][str(p)] for p in PRICES[market]}
    config=dict(key=key,scope=scope,prices=list(PRICES[market]),version=algorithm(arm)[1],
                daily_selection=input_path.relative_to(HERE).as_posix(),input_sha256=digest(input_path))
    if file.exists() and read(file)['configuration']==config:return key,'cached'
    save(file,dict(configuration=config,source='normal_December_candidate_D1_discovery_and_selection',
                   raw_count=r['raw_count'],prices=view))
    return key,sum(r['returned'] for r in view.values())


def counting(scopes,records,outcomes,cycles):
    reports=[]
    for scope in scopes:
        for market,prices in PRICES.items():
            first=prices[0]
            for other in prices[1:]:
                # Newly added VIRTUAL alternatives were replayed only up to the original comparison.
                for name,cutoff in [('comparison',stamp(COMPARISON[market])),('through_review',END)]:
                    if name=='through_review' and market=='VIRTUALUSDT' and other in (.6603,.6374,.6637,.6726):
                        continue
                    counts={}
                    signals=[]
                    for ident,exits in outcomes.items():
                        m,p,at,direction,entry=ident
                        if m!=market or p not in (first,other) or stamp(at)>=cutoff:continue
                        observations=[]
                        for c in sorted(cycles[ident]):
                            clock=utc(c)[:10]
                            assert c<=stamp(at)<c+30*3600000
                            prices_at=records[scope][m+'_'+clock]['prices']
                            a,b=[prices_at[str(x)] for x in (first,other)]
                            own=prices_at[str(p)]
                            observations.append(dict(clock=clock,both_raw=all(r['decision']!='absent' for r in (a,b)),
                                both_working=all(r['decision']=='kept' for r in (a,b)),
                                own_raw=own['decision']!='absent',own_selected=own['decision']=='kept',own_public=own['returned']))
                        signals.append(dict(price=p,utc=at,direction=direction,entry=entry,states=observations))
                        for variant,e in exits.items():
                            state=e['result']
                            if state=='open' or (e.get('known_utc') and stamp(e['known_utc'])>cutoff):
                                state='unresolved'
                            categories=['all_fixed',*[k for k in ('both_raw','both_working','own_raw','own_selected','own_public')
                                                       if any(x[k] for x in observations)]]
                            for tag in categories:
                                bucket=counts.setdefault(variant,{}).setdefault(tag,{}).setdefault(str(p),Counter())
                                bucket[state]+=1
                    reports.append(dict(scope=scope,market=market,cutoff=utc(cutoff),date_basis=name,first=first,other=other,
                                        signals=signals,outcomes=counts))
    return reports


def main(args):
    outcomes,cycles=all_signals()
    keys=sorted({ident[0]+'_'+utc(c)[:10] for ident,cs in cycles.items() for c in cs})
    if args.keys:
        assert set(args.keys)<=set(keys)
        keys=args.keys
    scopes=args.scope or ['panel','full']
    if not args.summary:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for i,result in enumerate(pool.map(historical_scope,[(k,s) for s in scopes for k in keys]),1):
                print(i,*result,flush=True)
        return
    records={s:{k:read(HERE/('entry_scope_'+s)/(k+'.json')) for k in keys} for s in scopes}
    assert not args.keys
    result=counting(scopes,records,outcomes,cycles)
    save(HERE/'entry_level_scope_summary.json',dict(signals=len(outcomes),clock_keys=keys,scopes=scopes,comparisons=result,
         scope='All fixed study prices were replayed with the same alternative permissions. Exact price observation, native working selection, and actual public return are separate. No portfolio result is inferred.'))
    print('compared',len(result),'pairs/clocks across',len(keys),'market dates',flush=True)

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--scope',action='append',choices=('panel','full'))
    p.add_argument('--keys',nargs='*')
    p.add_argument('--workers',type=int,default=1)
    p.add_argument('--summary',action='store_true')
    main(p.parse_args())
