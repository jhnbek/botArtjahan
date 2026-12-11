"""Compare shadow entries only when both exact quotes were discoverable on the same closed D1 prefix."""
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, market_input, get_frame, market_source, digest
from review_data import DAY,END,utc,stamp,read,save
from d1_review import REVIEW as COMPARISON_DAYS
from transfer_witnesses import discover_author_daily_levels
from candidate.engine import level_selection

REVIEW=HERE.parent/'author_replies_20261208'
LEVELS={'BTCUSDT':[85211.1,86148.4],'LDOUSDT':[.3331,.3421],
        'VIRTUALUSDT':[.6724,.678,.6642,.6603,.6374]}

def load_signals():
    by_id={};cycles=defaultdict(set)
    for row in read(REVIEW/'entry_results.json')['signals']:
        signal=row['signal']
        key=(signal['market'],signal['level'],signal['utc'],signal['direction'],signal['entry'])
        by_id[key]=row['exits']
    for row in read(HERE/'virtual_entries.json')['signals']:
        key=('VIRTUALUSDT',row['price'],row['utc'],row['direction'],row['entry'])
        if key not in by_id:
            by_id[key]=row['exits']
    for folder in (REVIEW/'signals',HERE/'virtual_cycles'):
        for file in folder.glob('*.json'):
            result=read(file)
            s=result['first_signal']
            if s:
                key=(s['market'],s['level'],s['utc'],s['direction'],s['entry'])
                assert key in by_id and result['permission']==s['permission_ms']
                cycles[key].add(result['permission'])
    assert cycles.keys()==by_id.keys()
    return by_id,cycles

class Captured(Exception):
    pass

def collect(key):
    market,day=key.split('_')
    raw,clock,item,refs=market_input(key)
    raw=raw[-365:]
    dest=HERE/'cycle_raw'
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    config=dict(key=key,date=clock,source=refs[0]['sha256'],additional_sources=refs[1:],code=digest(Path(__file__)))
    if file.exists() and read(file)['configuration']==config:
        return key
    if item:
        frame=get_frame(key,[key] if item['shared'] else [])
        assert frame['closed_days']==len(raw) and frame['history_start']==raw[0]['open_time'][:10]
        rows=[[r['price'],r['origin']] for r in frame['rows']]
        mode='archived_raw'
    else:
        def capture(bars,levels,params,*args,**kwargs):
            assert len(bars)==len(raw) and bars[-1].open_time+DAY==clock
            raise Captured([[v.price,v.bsu_time[:10]] for v in levels])
        with patch.object(level_selection,'select_working_levels',capture):
            try:
                discover_author_daily_levels(raw,clock)
            except Captured as proof:
                rows=proof.args[0]
            else:
                raise RuntimeError('No native preselection stage')
        mode='fresh_raw'
    assert len({p for p,origin in rows})==len(rows)
    view={p:o for p,o in rows}
    previous=HERE/'availability'/(key+'.json')
    if previous.is_file():
        for p,v in read(previous)['prices'].items():
            assert (float(p) in view)==(v['decision']!='absent')
    save(file,dict(configuration=config,mode=mode,price_origins=sorted(rows)))
    return key

def main():
    outcomes,cycles=load_signals()
    dates=sorted({ident[0]+'_'+utc(c)[:10] for ident,cs in cycles.items() for c in cs
                  if stamp(ident[2])<stamp(COMPARISON_DAYS[ident[0]])})
    with ProcessPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(collect,key) for key in dates]
        for i,future in enumerate(as_completed(futures),1):
            print(i,future.result(),flush=True)
    available={k:{p:day for p,day in read(HERE/'cycle_raw'/(k+'.json'))['price_origins']} for k in dates}
    reports=[]
    for market,prices in LEVELS.items():
        cutoff=stamp(COMPARISON_DAYS[market])
        first=prices[0]
        for other in prices[1:]:
            comparison={};checks=[]
            for key,exits in outcomes.items():
                m,level,at,side,entry=key
                if m!=market or level not in (first,other) or stamp(at)>=cutoff:
                    continue
                ps={p:[] for p in (first,other)}
                common=[]
                for c in sorted(cycles[key]):
                    date=m+'_'+utc(c)[:10]
                    if first in available[date] and other in available[date]:
                        common.append(utc(c))
                    for p in ps:
                        if p in available[date]:
                            ps[p].append(utc(c))
                checks.append(dict(level=level,at=at,side=side,entry=entry,
                                   generating_cycles=[utc(c) for c in sorted(cycles[key])],
                                   both_raw_in_cycles=common,raw_cycles_by_price=ps))
                for variant,e in exits.items():
                    known=e.get('known_utc')
                    state=e['result']
                    if state=='open' or (known and stamp(known)>cutoff):
                        state='unresolved'
                    for measure,allowed in (('all_fixed',True),('both_raw',bool(common))):
                        bucket=comparison.setdefault(variant,{}).setdefault(measure,{}).setdefault(str(level),Counter())
                        if allowed:bucket[state]+=1
            reports.append(dict(market=market,cutoff=utc(cutoff),level=first,neighbor=other,outcomes=comparison,signals=checks))
    save(HERE/'matched_raw_outcomes.json',dict(daily_clocks=len(dates),reports=reports,
        source_prices='Independently discovered exact D1 quotes. Common original cycle required for the conditional comparison. '
        'Shadow trades give equal permissions; neither price has to win working selection to be evaluated as an alternative. '
        'Outcome populations count one signal per distinct instrument, quote, time, direction and entry.'))
    print('compared pairs',len(reports),flush=True)

if __name__=='__main__':
    main()
