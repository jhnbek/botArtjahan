"""Aggregate independent research outcomes with explicit clocks and denominators."""
from collections import Counter,defaultdict
from pathlib import Path
from candidate_validation import HERE, version
from review_data import read,save,digest,TRAIN
from departure_study import jobs

def metrics(files,keys,kind):
    counts=Counter()
    bands=defaultdict(Counter)
    changes=[]
    markets=Counter()
    dates=set()
    distinct_changes=set()
    for path in sorted(files):
        r=read(path)
        key=r['configuration']['key']
        assert key==path.stem and key not in dates
        dates.add(key)
        market=key.split('_')[0]
        markets[market]+=1
        counts['market_dates']+=1
        if kind=='candidate':
            assert r['configuration']['code']==version()
            fresh,old=r['added'],r['removed']
            pub_new,pub_old=r['public_added'],r['public_removed']
            counted=sum(bool(item['proof']) for item in r['affected'])
            counts['corroborated_origin_date_observations']+=counted
            lines=r['lines']
        else:
            fresh,old=r['proposed_added'],r['proposed_removed']
            pub_new,pub_old=[],[]
            lines=r['lines']
            counts['linked_origin_date_observations']+=r['linked_origins']
        counts['changed_selection_dates']+=bool(fresh or old)
        counts['added_price_dates']+=len(fresh)
        counts['removed_price_dates']+=len(old)
        counts['changed_display_dates']+=bool(pub_new or pub_old)
        if fresh or old:
            changes.append(dict(key=key,add=fresh,remove=old,display_add=pub_new,display_remove=pub_old))
            distinct_changes.update((market,p,'added') for p in fresh)
            distinct_changes.update((market,p,'removed') for p in old)
        for b in lines:
            after=b['after'] if kind=='candidate' else b['proposed']
            for split in (b['case_split'],'all'):
                for label in ([b['timeframe'],'entry_reference'] if b['matches_reference_entry_level'] else [b['timeframe']]):
                    stats=bands[split+'_'+label]
                    stats.update(lines=1,before=b['before'],after=after,gained=after and not b['before'],lost=b['before'] and not after)
                    if kind=='candidate':
                        stats.update(public_before=b['public_before'],public_after=b['public_after'],
                            public_gained=b['public_after'] and not b['public_before'],public_lost=b['public_before'] and not b['public_after'])
    for stats in bands.values():
        assert stats['gained']-stats['lost']==stats['after']-stats['before']
    return dict(target_dates=len(keys),completed=len(dates),complete=dates==keys,market_counts=markets,counts=counts,chart_bands=bands,
                changed_dates=changes,distinct_price_changes=sorted(distinct_changes),missing=sorted(keys-dates))

def main():
    keys=set(jobs())
    compared=metrics((HERE/'published_pairs').glob('*.json'),keys,'proposals')
    received=metrics((HERE/'candidate_panel').glob('*.json'),keys,'candidate')
    named={}
    for path in sorted((HERE/'comparisons').glob('*.json')):
        r=read(path)
        key=r['market']+'_'+r['clock']
        named.setdefault(key,{})[r['mode']]={price:dict(decision=v['decision'],representative=v['representative'],stronger=v['stronger']) for price,v in r['details'].items()}
    assert len(named)==5 and all(len(v)==3 for v in named.values())
    result=dict(candidate=received,published_peer_screen=compared,named_ordering_ablations=named,
        scope='Original panel through the opening of the signal D1. Kept selection and returned price window counted separately. '
              'A drawn line matches only within its original price pixel. A suggested peer replacement is a counterfactual until replayed through downstream gates.')
    for folder,label in [('anchored_trials','origin_reacted_without_sequence'),('chain_trials','before_at_after_origin')]:
        result[label]=[]
        for path in sorted((HERE/folder).glob('*.json')):
            r=read(path);changes=r.get('changes',r)
            result[label].append(dict(key=path.stem,native_added=changes['added'],native_removed=changes['removed'],named=r['named'],direct_comparisons=len(r['moves'])))
    if (HERE/'known_trade_quality.json').exists():
        q=read(HERE/'known_trade_quality.json')
        result['known_trade_quality']=dict(distinct_signals=q['signals'],generating_cycles=q['cycle_observations'],market_dates=q['market_dates'],
                    selected=sum(v['selected'] for v in q['positions']),returned=sum(v['public'] for v in q['positions']),
                    link='known_trade_quality.json')
    save(HERE/'comparison_summary.json',result)
    print(received['counts'],compared['counts'],flush=True)
if __name__=='__main__':
    main()
