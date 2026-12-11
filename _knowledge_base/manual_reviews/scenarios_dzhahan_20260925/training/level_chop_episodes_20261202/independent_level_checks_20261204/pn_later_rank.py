"""Re-rank mixed PN candidate sets; reuse exact native or full-trial selections when inputs coincide."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
from unittest.mock import patch
from entry_cases import HERE,digest,read,save
from panels import panels
from pn_later_close import evidence
import pn_admission_trial

FOLDER=HERE/'pn_later_rank'


def prepare(panel):
    full=read(HERE/('pn_population_plan_'+panel+'.json'))
    methods=Counter();rows=[]
    for item in full['runs']:
        key=item['job']['key'];f=HERE/'pn_admission'/(key+'.json')
        rec=read(f);assert rec['configuration']['item']==item
        ev=evidence(rec)
        approved=sorted([v['origin'],price] for price,v in ev.items() if v['later_continuation'])
        if not approved:method='native'
        elif len(approved)==len(ev):method='all_eligible'
        else:method='mixed'
        methods[method]+=1
        rows.append(dict(key=key,base_sha256=digest(f),method=method,approved=approved,item=item))
    save(HERE/('pn_later_rank_plan_'+panel+'.json'),dict(counts=methods,rows=rows,proof_sha256=digest(HERE/'pn_later_close.py'),
        scope='Exploratory. The original group was inspected before defining the additional closed-bar condition.'))
    print(methods)


def rerank(row):
    assert row['method']=='mixed'
    allowed={tuple(x) for x in row['approved']};native=pn_admission_trial.screen
    item=dict(row['item'],selection='later_continuation_on_a_closed_D1',approved=row['approved'],base_sha256=row['base_sha256'],
              corroboration_sha256=digest(HERE/'pn_later_close.py'))
    def screened(frame,raw):
        eligible=[r for r in native(frame,raw) if r['departure'] and (r['origin'],r['price']) in allowed]
        assert {(r['origin'],r['price']) for r in eligible}==allowed
        return eligible
    with patch.object(pn_admission_trial,'FOLDER',FOLDER),patch.object(pn_admission_trial,'screen',screened):
        return pn_admission_trial.run(item)


def summary(panel):
    plan=read(HERE/('pn_later_rank_plan_'+panel+'.json'))
    plan_by={r['key']:r for r in plan['rows']}
    earlier=read(HERE/('pn_population_results_'+panel+'.json'))
    counts=Counter();bands=defaultdict(Counter);edits=[];new_beyond=[];moved=[]
    for j,frame,chart in panels(panel):
        key=j['key'];native=set(frame['variants']['native']);pool=native;expanded=native
        if key in plan_by:
            row=plan_by[key];f=HERE/'pn_admission'/(key+'.json');assert digest(f)==row['base_sha256']
            full=read(f);expanded=set(full['selected']);assert native==set(full['original'])
            if row['method']=='all_eligible':pool=expanded
            elif row['method']=='mixed':
                mixed=read(FOLDER/(key+'.json'))
                assert mixed['configuration']['item']['approved']==row['approved']
                assert set(mixed['original'])==native
                pool=set(mixed['selected'])
        counts.update(cutoffs=1,changed_cutoffs=int(pool!=native),added_line_days=len(pool-native),
                      lost_line_days=len(native-pool),different_from_broader_trial=int(pool!=expanded))
        if pool!=native:edits.append(dict(clock=key,added=sorted(pool-native),removed=sorted(native-pool)))
        if pool-expanded:
            new_beyond.append(dict(clock=key,prices=sorted(pool-expanded)))
        for line in chart:
            lo,hi=line['pixel_band']
            n,b,a=[any(lo<=price<=hi for price in set_) for set_ in (native,expanded,pool)]
            metrics=[line['timeframe']]+(['H1_trading'] if line['matches_reference_entry_level'] and line['timeframe']=='1H' else [])
            for m in metrics:
                bands[m].update(lines=1,native=n,all_PN_departures=b,later_D1_close=a)
            if a!=n:moved.append(dict(clock=key,scenario=line['scenario'],tf=line['timeframe'],center=line['center'],before=n,after=a))
    assert bands['1D']['all_PN_departures']==earlier['chart']['1D']['trial']
    assert bands['H1_trading']['native']==earlier['chart']['1H']['reference_native']
    save(HERE/('pn_later_rank_results_'+panel+'.json'),dict(counts=counts,chart=bands,changes=edits,
        added_vs_broader_trial=new_beyond,changed_chart_bands=moved,
        scope='Mixed eligible sets were evaluated by the whole native selector. When every source qualified or none did, '
              'the identical cached broader selection or exact native list was used. This is not a change to the live selector.'))
    print(counts,dict(bands))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=('original_203','additional_201'))
    p.add_argument('mode',choices=('plan','run','summary'));p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    if a.mode=='plan':prepare(a.panel)
    elif a.mode=='summary':summary(a.panel)
    else:
        jobs=[r for r in read(HERE/('pn_later_rank_plan_'+a.panel+'.json'))['rows'] if r['method']=='mixed']
        FOLDER.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for f in as_completed([ex.submit(rerank,j) for j in jobs]):print(*f.result(),flush=True)
