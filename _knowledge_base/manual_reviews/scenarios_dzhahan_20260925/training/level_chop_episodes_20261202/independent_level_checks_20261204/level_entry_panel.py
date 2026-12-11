"""Test D1 false-breakout opportunities at independently selected, already published price levels."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
from functools import lru_cache
from pathlib import Path
import runpy
from entry_cases import HERE, OLD, DAY, HOUR, MINUTE, TRAINING, inputs, digest, read, save, utc
from entry_scan import run_job, SCAN_PATH
from levels import get_frame,source_cases
from price_candidates import evaluate_prices
from own_rebound_price import history
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr

ARMS=('native','qualified_combined')
FOLDER=HERE/'level_entries'


@lru_cache(maxsize=4)
def market_cache(path,checksum):
    f=TRAINING.parent/path
    assert digest(f)==checksum
    return read(f)['bars']


def plan(panel):
    old=panel=='original_203'
    cfg=read(OLD/'combined_plan.json') if old else read(HERE/'plan.json')
    cases={c['scenario_id']:c for c in source_cases()}
    for_market=defaultdict(list)
    for r in cfg['assignments']:for_market[r['key']].append(cases[r['scenario']])
    counts=defaultdict(Counter);events=[];windows=[];moved=[]
    for j in cfg['jobs']:
        key=j['key']
        f=get_frame(key,[key] if old else cfg['shared_keys'])
        known=j['at']
        c=min(for_market[key],key=lambda c:c['scenario_id'])
        assert c['signal_d1_open_time_ms']==known
        daily=market_cache(j['source'],j['source_sha256'])
        prefix=[b for b in daily if b['close_time_ms']<=known+DAY]
        assert prefix[-1]['open_time_ms']==known and prefix[-1]['close_time_ms']==known+DAY
        levels,maps=evaluate_prices(f['rows'],f['winners'],history(j['source']))
        assert all(r['origin']<utc(known)[:10] for r in f['rows'])
        original={r['price']:r for r in f['rows']}
        across=set.union(*(levels[name] for name in ARMS))
        passing=[]
        for price in sorted(across):
            arms=[name for name in ARMS if price in levels[name]]
            for name in arms:counts[name]['working_price_days']+=1
            reached=any(b['low']<=price<=b['high'] for b in prefix[-2:])
            if not reached:continue
            for name in arms:counts[name]['in_last_two_D1_ranges']+=1
            evidence=analyze_prerequisites_with_author_atr(prefix,price)['evidence']
            for side,facts in evidence.items():
                if not facts:continue
                assert all(x['code'] in ('false_breakout','false_breakout_two_bar') and x['known_at_ms']==known+DAY for x in facts)
                for name in arms:counts[name]['confirmed_D1_LPs']+=1
                signal_day=utc(known)[:10]
                tag=f"{j['symbol']}_{signal_day}_{price}_{side}"
                record=dict(key=tag,local=False,role='autonomous_working_price_after_D1_LP',market=j['symbol'],level=price,
                       side=side,permission=known+DAY,start=known+DAY,end=known+DAY+30*HOUR,
                       daily=j['source'],daily_digest=j['source_sha256'],hourly=c['source_hourly_cache'],hourly_digest=c['source_hourly_cache_sha256'],
                       clock=key,scenario_ids=sorted(o['scenario_id'] for o in for_market[key]),origin=original[price]['origin'],
                       methods=arms,day=signal_day,D1_evidence=[dict(code=x['code'],dates=[prefix[i]['open_time'][:10] for i in x['bar_indices']]) for x in facts])
                events.append(record);passing.append(tag)
        if passing:windows.append(key)
        if maps['qualified_combined']:
            moved.append(dict(clock=key,moves=sorted(maps['qualified_combined'].items()),LPs=passing))
    assert len(events)==len({j['key'] for j in events})
    return dict(panel=panel,cutoffs=len(cfg['jobs']),windows_with_LP=windows,counts=counts,jobs=events,direct_substitutions=moved,
        price_choice_code_sha256=digest(HERE/'price_candidates.py'),
        inclusion='Every ordinary working price published at the opening of the chart signal day. At that day close classify D1 LP '
                  'under the agreed immediate-prebar rule at each native and alternative price. Replay the next 30 hours only '
                  'for confirmed D1 LPs. Chart level, direction and outcome never enter selection. Market dates are the historical '
                  'scenario dates and are not an unselected trading period. One shared window is loaded once per source and price-specific decisions remain separate.')


def load(panel):
    return read(HERE/('level_entry_plan_'+panel+'.json'))


def sources(panel,fetch):
    jobs=load(panel)['jobs']
    seen=set();sources=[]
    for j in jobs:
        if j['clock'] in seen:continue
        seen.add(j['clock'])
        _,_,minute,refs=inputs(j,fetch)
        sources.append(dict(clock=j['clock'],observations=len(minute)-1,sources=refs))
        print(j['clock'],flush=True)
    save(HERE/f'level_entry_sources_{panel}.json',dict(windows=sources))


@lru_cache(maxsize=1)
def engine():
    scan=runpy.run_path(str(SCAN_PATH))
    return scan,scan['load_active_model']()


def run_first(j):
    path=FOLDER/(j['key']+'.json')
    if path.exists() and read(path)['job']==j:return j['key'],'cached'
    # Stop at the first executable direction. Each line/date is one original
    # setup, so a later opposite quote cannot become an additional first trade.
    from entry_scan import run_job
    out=run_job(j,*engine(),first_only=True)
    save(path,out)
    return j['key'],(out['first_signal'] or {}).get('utc')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('panel',choices=('original_203','additional_201'))
    p.add_argument('mode',choices=('plan','verify','fetch','run'))
    p.add_argument('--workers',type=int,default=1)
    args=p.parse_args()
    if args.mode=='plan':
        data=plan(args.panel);save(HERE/('level_entry_plan_'+args.panel+'.json'),data)
        print(data['counts'],'windows',len(data['windows_with_LP']),flush=True)
    elif args.mode in ('verify','fetch'):sources(args.panel,args.mode=='fetch')
    else:
        FOLDER.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for f in as_completed([pool.submit(run_first,j) for j in load(args.panel)['jobs']]):print(*f.result(),flush=True)


if __name__=='__main__':main()
