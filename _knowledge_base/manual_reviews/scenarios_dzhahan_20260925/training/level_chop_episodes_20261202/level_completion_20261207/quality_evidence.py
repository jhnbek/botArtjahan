"""Compare independently observed, closed trade evidence for labelled local neighbors on equal calendars."""
from collections import Counter
from datetime import datetime,timezone
from local_pair import HERE,STUDY,PLAN,digest,read,save,utc
from knowledge_bot.research_portfolio_report import STOP_VARIANTS

FAMILIES=('all','after_closed_D1_LP','ordinary_breakout_during_D1')
END=int(datetime(2026,9,24,tzinfo=timezone.utc).timestamp()*1000)

def timestamp(v):
    return int(datetime.fromisoformat(v).timestamp()*1000)

def pair_signals():
    signals={}
    def add(level,sig,outputs,family):
        at=timestamp(sig['utc'])
        key=(at,level,sig['direction'],sig['entry'])
        rec=signals.setdefault(key,dict(at=at,level=level,utc=sig['utc'],side=sig['direction'],price=sig['entry'],setup=sig['setup'],families=[],outcomes={}))
        assert family not in rec['families']
        rec['families'].append(family)
        for variant,d in outputs.items():
            by_R=rec['outcomes'].setdefault(variant,{})
            for b in d['barriers']:
                known=b.get('interval_end_utc') or b.get('interval_end_exclusive_utc')
                e={'known_by':timestamp(known) if known else None,**{k:b[k] for k in ('result','stop','target')}}
                rr=str(b['multiple_R'])
                if rr in by_R:
                    old=by_R[rr]
                    assert all(old[k]==e[k] for k in ('result','stop','target'))
                    if old['known_by'] is not None and e['known_by'] is not None:
                        e['known_by']=min(e['known_by'],old['known_by'])
                by_R[rr]=e
    for row in read(HERE/'ordinary_pair_results.json')['episodes']:
        if row['first_ordinary_signal']:
            add(row['level'],row['first_ordinary_signal'],row['exits'],FAMILIES[2])
    for row in read(HERE/'local_pair_results.json')['events']:
        if row['signal']:
            add(row['level'],row['signal'],row['exit_checks'],FAMILIES[1])
    return sorted(signals.values(),key=lambda r:(r['at'],r['level']))

def historical(records):
    return [dict(**r,families=sorted({v['family'] for v in r['occurrences']})) for r in records]

def counts(signals,price,at,family):
    pool=[s for s in signals if s['level']==price and s['at']<at and (family=='all' or family in s['families'])]
    out={}
    for variant in STOP_VARIANTS:
        c=Counter(prior_signals=len(pool))
        for r in pool:
            e=r['outcomes'].get(variant,{}).get('3')
            if not e:result='unusable_stop'
            elif e['known_by'] is None or e['known_by']>at:result='unresolved'
            else:result=e['result']
            c[result]+=1
        out[variant]=c
    return out

def direction(lhs,rhs):
    # Descriptive agreement only. Compare complete evidence with both stop definitions;
    # a sample with no observations, unresolved exits, or incompatible tradeoffs stays indeterminate.
    signs=[]
    for k in STOP_VARIANTS:
        a,b=lhs[k],rhs[k]
        if any(r['prior_signals']==0 or r['prior_signals']!=r['target']+r['stop'] for r in (a,b)):
            return 'insufficient_complete_outcomes'
        if a['target']==b['target'] and a['stop']==b['stop']:signs.append(0)
        elif a['target']>=b['target'] and a['stop']<=b['stop']:signs.append(1)
        elif b['target']>=a['target'] and b['stop']<=a['stop']:signs.append(-1)
        else:return 'tradeoff'
    if min(signs)>=0 and max(signs)>0:return 'first'
    if max(signs)<=0 and min(signs)<0:return 'second'
    return 'tie_or_disagreement'

def compare(prices,signals):
    assert set(s['level'] for s in signals)<=set(prices)
    assert len(signals)==len({(s['level'],s['at'],s['side'],s['price']) for s in signals})
    clocks=sorted({s['at'] for s in signals}|{END})
    frames=[]
    for at in clocks:
        views={}
        for f in FAMILIES:
            a,b=(counts(signals,p,at,f) for p in prices)
            views[f]=dict(first=a,second=b,observable_comparison=direction(a,b))
        frames.append(dict(at=utc(at),new_signals=[s['level'] for s in signals if s['at']==at],families=views))
    return dict(prices=list(prices),distinct_signals=len(signals),timeline=frames)

if __name__=='__main__':
    first=read(STUDY/'local_prospective_evidence.json')
    second=read(STUDY/'local_100688_prospective_evidence.json')
    pair=read(PLAN)['author_pair']
    new=pair_signals()
    catalog={
        '114710_vs_114061':compare((pair['preferred_price'],pair['disfavored_price']),new),
        '114710_vs_116123':compare((114710,116123),historical(first['signals'])),
        '100688_vs_101333':compare((100688,101333),historical(second['views']['all_mechanical_signals']['signals'])),
        '100688_vs_101333_other_dates':compare((100688,101333),historical(second['views']['other_dates_only']['signals']))}
    save(HERE/'quality_evidence.json',dict(catalog=catalog,new_distinct_signals=new,
         evidence_sha256={f.name:digest(f) for f in (STUDY/'local_prospective_evidence.json',STUDY/'local_100688_prospective_evidence.json',
             HERE/'local_pair_results.json',HERE/'ordinary_pair_results.json',PLAN)},
         scope='Two supplied lines per pair. Observed signals strictly before the evaluation time, closed barrier outcomes known by that time. '
               'Both 3R stop definitions compared by counts. This describes dated prior evidence without a trading or automatic removal threshold.'))
    for k,r in catalog.items():print(k,r['distinct_signals'],{f:v['observable_comparison'] for f,v in r['timeline'][-1]['families'].items()})
