"""Link resolved shadow signals to the status the D1 selector knew at cycle start."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from functools import lru_cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent / 'author_replies_20261208'
sys.path[:0] = [str(REVIEW), str(HERE.parent / 'level_completion_20261207')]
from departure_study import jobs
from levels import get_frame
from review_data import DAY, TRAIN, digest, read, save, utc
from transfer_witnesses import discover_author_daily_levels

@lru_cache(maxsize=3)
def history(market):
    refs = read(REVIEW/'plan.json')['daily'][market]
    rows = []
    for ref in refs:
        path = TRAIN.parent / ref['file']
        if digest(path) != ref['sha256']:
            raise ValueError(f'Changed source {path.name}')
        rows.extend(read(path)['bars'])
    assert all(r['close_time_ms'] == s['open_time_ms'] for r,s in zip(rows, rows[1:]))
    return rows, refs

@lru_cache(maxsize=1)
def archive():
    return jobs()

def collect(spec):
    (market,clock), prices = spec
    key = market+'_'+utc(clock)[:10]
    cache = HERE/'availability'
    cache.mkdir(exist_ok=True)
    file = cache/(key+'.json')
    item = archive().get(key)
    bars, refs = history(market)
    raw = [b for b in bars if clock-365*DAY <= b['open_time_ms'] and b['close_time_ms']<=clock]
    assert raw and raw[-1]['close_time_ms']==clock and all(b['close_time_ms']<=clock for b in raw)
    identity = dict(key=key, clock=clock, prices=sorted(prices), history_start=raw[0]['open_time'][:10],
                    days=len(raw), sources=refs, audit_sha256=digest(Path(__file__)))
    if file.exists() and read(file)['identity'] == identity:
        return key
    if item:
        fr = get_frame(key,[key] if item['shared'] else [])
        assert fr['job']['source_sha256']==refs[0]['sha256'] and fr['history_start']==identity['history_start'] and fr['closed_days']==len(raw)
        rows = {r['price']:dict(origin=r['origin'], decision=r['decision'], reasons=r['reasons']) for r in fr['rows']}
        method = 'archived_same_source_normal_selector'
    else:
        snap = discover_author_daily_levels(raw, clock)
        assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw) and snap['as_of_ms']==clock
        rows = {r['price']:dict(origin=r['bsu_time'][:10],decision=r['decision'],reasons=r['reasons']) for r in snap['selection_audit']}
        method = 'replayed_normal_selector'
    answer = {str(p):rows.get(p,dict(origin=None,decision='absent',reasons=[])) for p in prices}
    save(file,dict(identity=identity,method=method,prices=answer))
    return key

def main(workers):
    source = REVIEW/'entry_results.json'
    signals = read(source)['signals']
    dates = defaultdict(set)
    for row in signals:
        signal = row['signal']
        assert signal['permission_ms'] <= signal['observed_at_ms']
        dates[signal['market'],signal['permission_ms']].add(signal['level'])
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,k in enumerate(pool.map(collect,sorted(dates.items())),1):
            print(i, k, flush=True)
    facts = []
    for row in signals:
        s = row['signal']
        key=s['market']+'_'+utc(s['permission_ms'])[:10]
        r=read(HERE/'availability'/(key+'.json'))['prices'][str(s['level'])]
        exits={v:dict(result=e['result'],available=e.get('known_utc')) for v,e in row['exits'].items()}
        for e in exits.values():
            if e['result'] in ('target','stop'):
                assert int(datetime.fromisoformat(e['available']).timestamp()*1000)>s['observed_at_ms']
        facts.append(dict(market=s['market'],price=s['level'],cycle_start=utc(s['permission_ms']),observed=s['utc'],**r,exits=exits))
    counts = defaultdict(Counter)
    for r in facts:
        counts[r['market']][r['decision']]+=1
    save(HERE/'entry_availability.json',dict(signals=len(facts),cycle_clocks=len(dates),
        source_sha256=digest(source),by_market=counts,facts=facts,
        interpretation='This preliminary table examines the recorded permission clock only. Raw means the price entered discovery. Kept means the native selector retained it before filtering for distance from the market. Public display and overlapping permission cycles are verified in known_trade_quality.json.'))
    print(dict(counts),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=2)
    main(parser.parse_args().workers)
