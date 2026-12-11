"""Test the D1 LP family on both members of the independently reviewed second BTC pair."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from entry_cases import DAY, HOUR, HERE, TRAINING, digest, inputs, read, save, utc
from entry_scan import run_job
from level_entry_panel import engine
from level_entry_summary import main as exits
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr

ARMS=('author_conditional_local','rejected_counterfactual')
PLAN=HERE/'local_100688_lp_plan.json'
FOLDER=HERE/'local_100688_lp'


def prepare():
    ordinary_file=HERE/'local_100688_pair_plan.json'
    ordinary=read(ordinary_file)
    base=ordinary['observation_start_job']
    path=TRAINING.parent/base['source']
    assert digest(path)==base['source_sha256']
    daily=read(path)['bars']
    subjects={(j['level'],j['role']) for j in ordinary['jobs']}
    assert len(subjects)==2 and {role for _,role in subjects}==set(ARMS)
    counts={role:Counter() for role in ARMS}
    jobs=[]
    for i,b in enumerate(daily):
        day=b['open_time'][:10]
        if not ordinary['start']<=day<ordinary['end_exclusive']:continue
        for price,role in sorted(subjects):
            counts[role]['working_price_days']+=1
            if not any(a['low']<=price<=a['high'] for a in daily[i-1:i+1]):continue
            counts[role]['in_last_two_D1_ranges']+=1
            facts=analyze_prerequisites_with_author_atr(daily[:i+1],price)['evidence']
            for side,records in facts.items():
                if not records:continue
                permission=b['close_time_ms']
                assert all(e['known_at_ms']==permission and e['code'] in ('false_breakout','false_breakout_two_bar') for e in records)
                counts[role]['confirmed_D1_LPs']+=1
                jobs.append(dict(key=f"BTC_{int(price)}_{day}_{side}",clock='BTCUSDT_'+day,methods=[role],
                    role=role,market='BTCUSDT',level=price,side=side,local=True,day=day,scenario_ids=[],
                    start=permission,permission=permission,end=permission+30*HOUR,daily=base['source'],daily_digest=base['source_sha256'],
                    daily_evidence=[dict(code=e['code'],dates=[daily[k]['open_time'][:10] for k in e['bar_indices']]) for e in records]))
    assert all(c['working_price_days']==ordinary['calendar_days_per_level'] for c in counts.values())
    assert len(jobs)==len({j['key'] for j in jobs})
    return dict(counts=counts,jobs=jobs,pair_plan_sha256=digest(ordinary_file),start=ordinary['start'],
        end_exclusive=ordinary['end_exclusive'],scope='Same two supplied BTC lines, same predeclared calendar as the ordinary study.')


def perform(j):
    dest=FOLDER/(j['key']+'.json')
    if dest.is_file() and read(dest)['job']==j:return j['key'],'cached'
    result=run_job(j,*engine(),first_only=True)
    save(dest,result)
    return j['key'],(result['first_signal'] or {}).get('utc')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('plan','sources','run','summary'))
    p.add_argument('--workers',type=int,default=1);p.add_argument('--fetch',action='store_true');a=p.parse_args()
    if a.mode=='plan':
        d=prepare();save(PLAN,d);print(d['counts'])
    elif a.mode=='sources':
        seen={}
        for j in read(PLAN)['jobs']:
            if j['clock'] not in seen:
                _,_,m,r=inputs(j,a.fetch);seen[j['clock']]=dict(minutes=len(m)-1,sources=r)
        save(HERE/'local_100688_lp_sources.json',dict(windows=seen));print(len(seen))
    elif a.mode=='run':
        FOLDER.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.workers) as pool:
            for f in as_completed([pool.submit(perform,j) for j in read(PLAN)['jobs']]):print(*f.result(),flush=True)
    else:
        exits('second_supplied_BTC_pair_D1_LP',a.fetch,supplied_plan=read(PLAN),folder=FOLDER,arms=ARMS,
              output=HERE/'local_100688_lp_results.json')
