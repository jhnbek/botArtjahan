"""Evaluate line changes against archived chart bands, exact author prices, and historical labelled robot origins separately."""
from collections import Counter,defaultdict
from local_pair import HERE,STUDY,read,save,digest
from departure_study import jobs,get_frame

def main():
    labels=read(HERE/'authored_prices.json')['references']
    exact=defaultdict(list)
    for a in labels:
        if a['scope']=='original_chart_line':exact[a['scenario']].append(a['price'])
    prior=STUDY.parent/'level_checks_100plus/author_cases.json'
    refs=defaultdict(list)
    for row in read(prior)['cases']:
        refs[(row['origin'],row['price'])].append(dict(kind=row['kind'],ids=[r['id'] for r in row['records']]))
    splits={};named=[];changes=[];old_hits=Counter();new_hits=Counter()
    for key,item in jobs().items():
        rec=read(HERE/'departure_trials'/(key+'.json'))
        frame=get_frame(key,[key] if item['shared'] else [])
        assert rec['configuration']['clock']==frame['job']['at']
        before=set(frame['variants']['native']);after=(before-set(rec['removed']))|set(rec['added'])
        by_price={r['price']:r for r in frame['rows']}
        assert before|after<=by_price.keys()
        if item['job']['symbol']=='BTCUSDT':
            for p in before|after:
                classified=refs.get((by_price[p]['origin'],p),[])
                for v in classified:
                    if p in before:old_hits[v['kind']]+=1
                    if p in after:new_hits[v['kind']]+=1
        def roles(p):
            origin=by_price[p]['origin']
            return dict(price=p,origin=origin,historical_author_labels=refs.get((origin,p),[]) if rec['market']=='BTCUSDT' else [])
        if rec['added'] or rec['removed']:
            changes.append(dict(clock=key,added=[roles(p) for p in rec['added']],removed=[roles(p) for p in rec['removed']]))
        assignment={v['scenario']:v['split'] for v in item['labels']}
        for row in rec['lines']:
            k=assignment[row['scenario']]+'/'+row['tf']
            group=splits.setdefault(k,Counter())
            group.update(occurrences=1,before=row['before'],after=row['after'],gain=row['after'] and not row['before'],loss=row['before'] and not row['after'])
        for sid in assignment:
            for p in exact[sid]:named.append(dict(scenario=sid,price=p,clock=key,before=p in before,after=p in after))
    save(HERE/'departure_effect.json',dict(archive_sha256=digest(prior),dated_snapshot_changes=changes,
        historical_BTC_label_clock_counts=dict(before=old_hits,after=new_hits),original_chart_bands=splits,exact_author_prices=named,
        interpretation='Historical price and dated origin must both coincide. An unlabelled newly published price is unknown. '
                       'A matching old removal is reported independently of whether the replacement was labelled. '
                       'Later local and restored statuses retain their recorded scope. Counts are line/cutoff observations, not distinct trades.'))
    print(len(changes),old_hits,new_hits)
if __name__=='__main__':main()
