"""Validate proposed replacements against the other line's independent D1 evidence, without ranking level types."""
from collections import Counter, defaultdict
from pathlib import Path
from archived_line_rejections import current_sets
from candidate_validation import HERE, get_frame, jobs, read, digest, public_filter
from combined_daily_validation import algorithm
from confirmed_return_panel import plan
from current_BTC_pair_choices import state
from december_selection import publish_record
from independent_contact_density import market_frame
from all_wick_scope import modules

ARMS=('all_early_departures','at_least_as_many_LP','at_least_as_many_origin_features','both_checks')

def origin_features(row,bars,dates):
    i=dates[row['origin']]
    pn=modules()[0].paranormal_bar(bars,i,None)
    exact={d for d,kind in row['exact']}
    return dict(confirmed_turn=bool(row['own_turn']),mirror=bool(row['mirror_pair']),PN=pn,
                repeated_exact_limits=len(exact)>=2)

def run():
    base=read(HERE/'surviving_spacing_screen.json')
    versions=base['versions']
    assert all(algorithm(k)[1]==v for k,v in versions.items())
    quiet=plan('panel',versions)[2]; universe=jobs()
    chart=defaultdict(list)
    for line in read(HERE/'daily_chart_price_coverage.json')['lines']:chart[line['key']].append(line)
    labels=defaultdict(list)
    for row in read(HERE/'current_BTC_pair_choices.json')['rows']:
        if row['scope']=='panel' and row['calendar']=='original' and 'confirmed_returns' in row['arms']:
            labels[row['key']].append(row)
    summary={a:dict(swaps=0,charts=defaultdict(Counter),BTC=Counter(),BTC_changes=[]) for a in ARMS}
    special=[];folder=HERE/'surviving_spacing_screen'
    for f in sorted(folder.glob('*.json')):
        for key,cached in read(f).items():
            rec=cached['result'];sets=current_sets(key,quiet,versions)
            assert cached['configuration']['working']==sorted(sets['working'])
            choices={a:[] for a in ARMS}
            if rec['swaps']:
                frame=get_frame(key,[key] if universe[key]['shared'] else [])
                original={r['price']:r for r in frame['rows']}
                assert cached['configuration']['frame']==frame['version']
                raw,bars,_,_,_,_=market_frame(key,'panel')
                dates={b['open_time'][:10]:i for i,b in enumerate(raw)}
                for s in rec['swaps']:
                    p,q=s['challenger'],s['previous']
                    if p in original and q in original:
                        features=[origin_features(original[x],bars,dates) for x in (p,q)]
                        origin_ok=sum(features[0].values())>=sum(features[1].values())
                    else:
                        features=None;origin_ok=False
                    a,b=[s[n] for n in ('challenger_evidence','previous_evidence')]
                    lp_ok=a['LP1']+a['LP2']>=b['LP1']+b['LP2']
                    for arm,passed in zip(ARMS,(True,lp_ok,origin_ok,lp_ok and origin_ok)):
                        if passed:choices[arm].append((p,q))
                    if any(lo<=v<=hi for l in chart[key] for lo,hi in [l['band']] for v in (p,q)) or labels[key]:
                        special.append(dict(key=key,prices=[p,q],source_features=features,
                            own_LP_counts=[a['LP1']+a['LP2'],b['LP1']+b['LP2']],origin_check=origin_ok,LP_check=lp_ok))
            for arm,swaps in choices.items():
                summary[arm]['swaps']+=len(swaps)
                new=(sets['working']-{q for p,q in swaps})|{p for p,q in swaps}
                public=set(public_filter(raw,new)) if swaps else sets['public']
                assert len(new)==len(sets['working'])
                for field,after in [('working',new),('public',public)]:
                    for l in chart[key]:
                        lo,hi=l['band']
                        before_hit=any(lo<=x<=hi for x in sets[field])
                        after_hit=any(lo<=x<=hi for x in after)
                        for split in (l['split'],'all'):
                            summary[arm]['charts'][split+'/'+field].update(total=1,before=before_hit,after=after_hit,
                                gained=after_hit and not before_hit,lost=before_hit and not after_hit)
                for l in labels[key]:
                    p,q=l['prices'];old=state(sets['working'],p,q);now=state(new,p,q)
                    summary[arm]['BTC'][now]+=1
                    if old!=now:summary[arm]['BTC_changes'].append(dict(key=key,pair=l['pair'],prices=[p,q],before=old,after=now))
    assert summary[ARMS[0]]['swaps']==base['stats']['swaps']
    assert len(summary[ARMS[0]]['BTC_changes'])==len(base['explicit_BTC_changes'])
    for k,m in summary[ARMS[0]]['charts'].items():
        assert all(m[key]==base['labels'][k][key] for key in ('before','after','gained','lost'))
    for item in summary.values():
        assert sum(item['BTC'].values())==182 and item['charts']['all/working']['total']==833
    publish_record(HERE/'spacing_evidence_balance.json',dict(study=digest(Path(__file__)),
        input=digest(HERE/'surviving_spacing_screen.json'),summary=summary,details=special,
        scope='Screens the same 393 proposed exchanges. Counts of closed own LP1/LP2 events are setup opportunities, not filled entries. The separate sensitivity check counts distinct forms of price support without preferring a specific type: own inflection, own mirror, paranormal origin by author ATR, and ordinary exact contacts on different days. No selector changes.'))
    for name,r in summary.items():print(name,r['swaps'],dict(r['BTC']),r['charts']['all/working'],r['charts']['test/working'],flush=True)

if __name__=='__main__':run()
