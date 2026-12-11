"""Replay closed Bybit histories. Chart labels enter only in the separate evaluation."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'level_checks_100plus'))
from frames import DAY, ENGINE, PARAMS, TRAINING, compact, date_of, discover_author_daily_levels, read, same_price_zone, save
from price_check import compare, contact_keys, rebound_keys
from coverage_check import choose

WINDOW = 365
FOLDER = HERE/'frames'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def code_digest():
    files = [Path(__file__), *sorted((ENGINE/'candidate').rglob('*.py'))]
    files += [HERE.parent/'level_checks_100plus'/f for f in ('frames.py','price_check.py','coverage_check.py')]
    return sha256(''.join(digest(f) for f in files).encode()).hexdigest()


def source_cases():
    return [json.loads(s) for s in (TRAINING/'market_v2/cases.jsonl').read_text('utf-8-sig').splitlines()]


def plan():
    by_market = defaultdict(list)
    for case in source_cases():
        by_market[case['market_symbol']].append(case)
    jobs = {}
    assignments = []
    for symbol, items in sorted(by_market.items()):
        items.sort(key=lambda c:(c['signal_d1_open_time_ms'],c['scenario_id']))
        seen = set()
        for phase, fractions in [('primary', (1/3,2/3)), ('extension',(1/6,5/6))]:
            for fraction in fractions:
                c = items[int((len(items)-1)*fraction+0.5)]
                if c['scenario_id'] in seen:
                    continue
                seen.add(c['scenario_id'])
                at = c['signal_d1_open_time_ms']
                key = f'{symbol}_{date_of(at)}'
                jobs.setdefault(key,dict(key=key,symbol=symbol,at=at,source=c['source_daily_cache'],
                                         source_sha256=c['source_daily_cache_sha256'],phase=phase))
                assignments.append(dict(key=key,scenario=c['scenario_id'],phase=phase,split=c['split']))
    return dict(window_days=WINDOW, clock='UTC opening of signal D1; exclude the entire signal day',
                selection='Per market, chronological nearest ranks at thirds, then sixths, no chart prices or results used.',
                jobs=list(jobs.values()),assignments=assignments)


def run_job(args):
    job, version = args
    path = FOLDER/(job['key']+'.json.gz')
    if path.exists():
        saved = json.loads(gzip.decompress(path.read_bytes()))
        if saved['version']==version and saved['job']==job:
            return job['key'], 'cached'
    market = TRAINING.parent/job['source']
    assert digest(market)==job['source_sha256']
    doc = read(market)
    assert doc['identity']['symbol']==job['symbol'] and doc['identity']['category']=='linear'
    at = job['at']
    bars = [b for b in doc['bars'] if at-WINDOW*DAY<=b['open_time_ms'] and b['open_time_ms']+DAY<=at]
    assert bars and bars[-1]['open_time_ms']+DAY==at and len(bars)<=WINDOW
    started = time.perf_counter()
    snap = discover_author_daily_levels(bars,at)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars) and snap['as_of_ms']==at
    rows = [compact(r,bars) for r in snap['selection_audit']]
    working = {r['price']:r for r in rows if r['decision']=='kept'}
    history = {b['open_time'][:10]:b for b in bars}
    rules = {rule:defaultdict(set) for rule in ('common','count','rebounds')}
    pairs = 0
    winners = []
    for old, incumbent in working.items():
        for challenger in rows:
            new = challenger['price']
            if new in working or not same_price_zone(challenger['zone'],incumbent['zone'],PARAMS):
                continue
            pairs += 1
            info = compare(challenger,incumbent,history)
            if info['preferred']!=new:
                continue
            rules['common'][old].add(new)
            if len(contact_keys(challenger))>=len(contact_keys(incumbent)):
                rules['count'][old].add(new)
            if rebound_keys(incumbent)<=rebound_keys(challenger):
                rules['rebounds'][old].add(new)
            winners.append(dict(native=old,candidate=new,comparison=info))
    variants = {'native':sorted(working)}
    for rule,suggestions in rules.items():
        moves = choose(suggestions)
        trial = sorted((working.keys()-moves.keys())|set(moves.values()))
        assert len(trial)==len(working)
        variants[rule]=trial
    # Store causal evidence for follow-up audits, without the much larger native debug structures.
    payload = dict(job=job,version=version,closed_days=len(bars),history_start=bars[0]['open_time'][:10],
                   pairs=pairs,variants=variants,winners=winners,rows=rows)
    temp = path.with_suffix('.tmp')
    temp.write_bytes(gzip.compress(json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode(),mtime=0))
    temp.replace(path)
    return job['key'], round(time.perf_counter()-started,1)


def frame(key):
    return json.loads(gzip.decompress((FOLDER/(key+'.json.gz')).read_bytes()))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('phase',choices=['primary','extension','plan'])
    parser.add_argument('--workers',type=int,default=3)
    options=parser.parse_args()
    FOLDER.mkdir(exist_ok=True)
    study=plan()
    if options.phase=='plan':
        save(HERE/'plan.json',study)
        print(len(study['jobs']),len(study['assignments']))
    else:
        assert study==read(HERE/'plan.json')
        version=code_digest()
        jobs=[job for job in study['jobs'] if job['phase']==options.phase]
        with ProcessPoolExecutor(max_workers=options.workers) as pool:
            for result in pool.map(run_job,[(job,version) for job in jobs]):
                print(*result,flush=True)
