"""Search the newly available closed history for the existing turn-over-mirror comparison."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime,timezone
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
STUDY=HERE.parent/'independent_level_checks_20261204'
sys.path.insert(0,str(STUDY))
from monthly_turn_sources import sources
from entry_cases import DAY, TRAINING, digest, read, save, utc
from exact_turn_windows import raw_windows, inspect_window
from transfer_witnesses import source, discover_author_daily_levels, confirmed_turn_neighbor
from candidate.engine.level_discovery import Bar
from knowledge_bot.scenario_bybit_history import BybitHistoryClient

END=int(datetime(2026,12,7,tzinfo=timezone.utc).timestamp()*1000)


def saved_sources(item):
    old=source(item['source'],item['source_sha256'])
    start=old[-1]['close_time_ms']
    file=HERE/'market'/f"bybit_linear_{item['symbol']}_1d_{start}_{END}.json"
    payload=read(file)
    assert payload['identity']['category']=='linear' and payload['identity']['symbol']==item['symbol']
    assert all(b['close_time_ms']<=payload['exchange_snapshot_ms'] for b in payload['bars'])
    return old,file,payload['bars']


def fetch():
    client=BybitHistoryClient(cache_dir=HERE/'market',timeout=15,retries=2)
    for item in sources():
        old=source(item['source'],item['source_sha256'])
        start=old[-1]['close_time_ms']
        data=client.fetch_range(item['symbol'],'1d',start,END,category='linear')
        print(item['symbol'],len(data['bars']),flush=True)


def replay(raw,at,targets):
    positive=[]
    calls=0
    original=confirmed_turn_neighbor.prefer_confirmed_turn_group
    def record(challenger,incumbent,records,bars):
        nonlocal calls
        verdict=original(challenger,incumbent,records,bars)
        if bars[-1].open_time+DAY==at:
            calls+=1
            if verdict:
                positive.append(dict(preferred=challenger.price,origin=challenger.bsu_time,
                    incumbent=incumbent.price,rival_origin=incumbent.bsu_time,verdict=verdict))
        return verdict
    with patch.object(confirmed_turn_neighbor,'prefer_confirmed_turn_group',record):
        report=discover_author_daily_levels(raw,at)
    keys={(s['origin'],s['price']) for s in targets}
    rows=[dict(origin=a['bsu_time'][:10],price=a['price'],decision=a['decision'],reasons=a['reasons'])
          for a in report['selection_audit'] if (a['bsu_time'][:10],a['price']) in keys]
    return dict(at=utc(at),targets=targets,rows=rows,positive=positive,calls=calls)


def scan(item):
    old,file,new=saved_sources(item)
    full=old[-364:]+new
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.0) for b in full]
    expected=list(range(old[-1]['close_time_ms'],END,DAY))
    seen={b['open_time_ms'] for b in new}
    missing=[utc(i)[:10] for i in expected if i not in seen]
    jumps=[i for i in range(1,len(bars)) if bars[i].open_time-bars[i-1].open_time!=DAY]
    assert all(i>=len(full)-len(new) for i in jumps)
    windows=raw_windows(bars);counts=Counter();trials=[]
    for end in range(len(full)-len(new)+1,len(full)+1):
        start=max(0,end-365)
        if end-start<365 or any(start<i<end for i in jumps):
            counts['not_full_contiguous_window']+=1
            continue
        if end not in windows:
            counts['no_wick_group']+=1
            continue
        counts['exact_window']+=1
        subjects=inspect_window(bars,start,end,windows[end],counts)
        if subjects:
            at=bars[end-1].open_time+DAY
            trials.append(replay(full[start:end],at,subjects))
    output=dict(market=item['symbol'],old_source=item,new_source=file.name,new_source_sha256=digest(file),
        start=utc(expected[0]),end_exclusive=utc(END),expected_days=len(expected),
        received_days=len(new),missing_days=missing,counts=counts,trials=trials)
    save(HERE/'recent_turns'/(item['symbol']+'.json'),output)
    return item['symbol'],len(new),len(trials)


def summary():
    rows=[read(HERE/'recent_turns'/(m['symbol']+'.json')) for m in sources()]
    counts=Counter()
    for r in rows:counts.update(r['counts'])
    trials=[(r['market'],j) for r in rows for j in r['trials']]
    result=dict(markets=len(rows),received_days=sum(r['received_days'] for r in rows),
        missing_days={r['market']:r['missing_days'] for r in rows if r['missing_days']},counts=counts,
        replay_clocks=len(trials),direct_comparisons=sum(j['calls'] for _,j in trials),
        overrides=[dict(market=m,clock=j['at'],**o) for m,j in trials for o in j['positive']],
        controls=read(STUDY/'exact_turn_window_results.json')['controls'])
    save(HERE/'recent_turns.json',result)
    print(result['markets'],result['received_days'],result['replay_clocks'],len(result['overrides']))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('fetch','scan','summary'));args=parser.parse_args()
    if args.mode=='fetch':fetch()
    elif args.mode=='summary':summary()
    else:
        (HERE/'recent_turns').mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=3) as executor:
            for job in as_completed([executor.submit(scan,j) for j in sources()]):
                print(*job.result(),flush=True)
