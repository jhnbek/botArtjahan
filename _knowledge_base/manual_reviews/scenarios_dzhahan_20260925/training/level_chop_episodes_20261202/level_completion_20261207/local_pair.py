"""Compare full daily LP opportunities for the local BTC pair explicitly judged on entry quality."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
STUDY=HERE.parent/'independent_level_checks_20261204'
sys.path.insert(0,str(STUDY))
import entry_cases
entry_cases.CACHE = HERE / "market"
from entry_cases import DAY,HOUR,TRAINING,digest,inputs,read,save,utc
from entry_scan import run_job
from level_entry_panel import engine
from level_entry_summary import main as exits
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr

PLAN=HERE/'local_pair_plan.json'
FOLDER=HERE/'local_pair'
ARMS=('author_local','author_rejected')


def plan():
    pref=TRAINING/'contact_LP_credit_20261202/source_preferences_v53.json'
    reference=next(r for r in read(pref)['author_relative_strength_selection_reviews']
                   if r['id']=='Q114710_OVER114061_ENTRY_QUALITY')
    previous=read(STUDY/'entry_plan.json')
    base=next(j for j in previous['jobs'] if j['local'])
    file=TRAINING.parent/base['daily'];assert digest(file)==base['daily_digest']
    daily=read(file)['bars']
    clocks=(previous['local_start'][:10],previous['local_end_exclusive'][:10])
    days=[(i,b) for i,b in enumerate(daily) if clocks[0]<=b['open_time'][:10]<clocks[1]]
    assert len(days)==398
    jobs=[];counts={}
    for arm,stem in zip(ARMS,('preferred','disfavored')):
        price=reference[stem+'_price'];identity=reference[stem+'_observed_identity']
        assert identity['price_identity_exact'] and identity['actual_close_time_ms']<=days[0][1]['open_time_ms']
        origin=next(b for b in daily if b['open_time_ms']==identity['open_time_ms'])
        assert origin[identity['wick']]==price
        tally=Counter(working_price_days=len(days))
        for i,bar in days:
            if not any(b['low']<=price<=b['high'] for b in daily[i-1:i+1]):
                continue
            tally['in_last_two_D1_ranges']+=1
            facts=analyze_prerequisites_with_author_atr(daily[:i+1],price)['evidence']
            for side,rows in facts.items():
                if not rows:continue
                at=bar['close_time_ms']
                assert all(r['known_at_ms']==at for r in rows)
                tally['confirmed_D1_LPs']+=1
                day=bar['open_time'][:10]
                jobs.append(dict(key=f'{arm}_{day}_{side}',clock='BTCUSDT_'+day,role=arm,methods=[arm],market='BTCUSDT',
                    level=price,local=True,side=side,day=day,scenario_ids=[],permission=at,start=at,end=at+30*HOUR,
                    daily=base['daily'],daily_digest=base['daily_digest'],
                    evidence=[dict(code=r['code'],dates=[daily[k]['open_time'][:10] for k in r['bar_indices']]) for r in rows]))
        counts[arm]=tally
    save(PLAN,dict(start=clocks[0],end=clocks[1],author_pair=reference,source_sha256=digest(pref),counts=counts,jobs=jobs))
    print(counts)


def run(j):
    out=FOLDER/(j['key']+'.json')
    if out.is_file() and read(out)['job']==j:return j['key'],'cached'
    rec=run_job(j,*engine(),first_only=True)
    save(out,rec)
    return j['key'],(rec['first_signal'] or {}).get('utc')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=('plan','sources','run','results'));p.add_argument('--fetch',action='store_true')
    a=p.parse_args()
    if a.mode=='plan':plan()
    elif a.mode=='sources':
        windows={}
        for j in read(PLAN)['jobs']:
            if j['clock'] not in windows:
                _,_,bars,refs=inputs(j,a.fetch);windows[j['clock']]=dict(count=len(bars)-1,sources=refs)
        save(HERE/'local_pair_sources.json',windows);print(len(windows))
    elif a.mode=='results':
        exits('explicit_BTC_local_entry_quality_pair',a.fetch,supplied_plan=read(PLAN),folder=FOLDER,arms=ARMS,output=HERE/'local_pair_results.json')
    else:
        FOLDER.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=3) as pool:
            for f in as_completed([pool.submit(run,j) for j in read(PLAN)['jobs']]):print(*f.result(),flush=True)
