"""Apply the frozen level study to all remaining archived scenarios. Reuse shared cutoffs."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'dated_level_validation_20261204'
sys.path.insert(0,str(OLD))
import replay
from replay import TRAINING, date_of, digest, read, save, source_cases
from own_rebound_price import choices, history
from chart_evaluation import analyse
from apply_chart_answers import indexed_rows


def cohort():
    previous = read(OLD/'combined_plan.json')
    reviewed = {a['scenario'] for a in previous['assignments']}
    previous_jobs = {j['key']:j for j in previous['jobs']}
    jobs, assignments = {}, []
    for c in sorted(source_cases(),key=lambda r:(r['market_symbol'],r['signal_d1_open_time_ms'],r['scenario_id'])):
        if c['scenario_id'] in reviewed:
            continue
        at = c['signal_d1_open_time_ms']
        symbol = c['market_symbol']
        key = symbol+'_'+date_of(at)
        jobs.setdefault(key,dict(key=key,at=at,symbol=symbol,source=c['source_daily_cache'],
                     source_sha256=c['source_daily_cache_sha256'],phase='previously_unexamined'))
        if key in previous_jobs:
            assert all(jobs[key][k]==previous_jobs[key][k] for k in ('at','symbol','source','source_sha256'))
        assignments.append(dict(key=key,scenario=c['scenario_id'],split=c['split']))
    assert len(reviewed)==203 and len(assignments)==201
    assert {a['scenario'] for a in assignments}.isdisjoint(reviewed)
    return dict(preceding_plan_sha256=digest(OLD/'combined_plan.json'),snapshot_code=replay.code_digest(),
                fixed_rebound_rule=digest(OLD/'own_rebound_price.py'),jobs=list(jobs.values()),
                shared_keys=sorted(jobs.keys() & previous_jobs.keys()),assignments=assignments)


def compute(args):
    replay.FOLDER = HERE/'frames'
    return replay.run_job(args)


def run(workers):
    data=cohort()
    (HERE/'frames').mkdir(exist_ok=True)
    save(HERE/'plan.json',data)
    pending=[(j,data['snapshot_code']) for j in data['jobs'] if j['key'] not in data['shared_keys']]
    print('new scenarios',len(data['assignments']),'new cutoffs',len(pending),'shared',len(data['shared_keys']),flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(compute,args) for args in pending]
        for i, done in enumerate(as_completed(futures),1):
            key,elapsed=done.result()
            if i%10==0 or i==len(pending):
                print(i,len(pending),key,elapsed,flush=True)
    evaluate()


def get_frame(key,shared_keys=()):
    replay.FOLDER = OLD/'frames' if key in shared_keys else HERE/'frames'
    return replay.frame(key)


def evaluate():
    data=read(HERE/'plan.json')
    assert data==cohort()
    by_id={c['scenario_id']:c for c in source_cases()}
    assignments=defaultdict(list)
    for a in data['assignments']: assignments[a['key']].append(a)
    refs=read(HERE.parent/'level_checks_100plus/blue_working_levels.json')['charts']
    charts={(r['scenario'],r['timeframe']):r for r in refs}
    align={tf:indexed_rows(TRAINING/f'market_{kind}_alignment.jsonl') for tf,kind in [('1D','daily'),('1H','hourly')]}
    by_scope=defaultdict(Counter)
    changes,frames,unpriced=[],[],[]
    for job in data['jobs']:
        key=job['key']
        f=get_frame(key,data['shared_keys'])
        assert f['version']==data['snapshot_code'] and all(job[k]==f['job'][k] for k in ('at','symbol','source','source_sha256'))
        assert all(r['origin']<date_of(job['at']) for r in f['rows'])
        market=history(job['source'])
        after,moved,comparisons=choices(f['rows'],market)
        assert all(row[field][1]<date_of(job['at']) for row in comparisons for field in ('native_best','candidate_best'))
        native=set(f['variants']['native'])
        frames.append(dict(key=key,changes=sorted(moved.items()),compared_pairs=comparisons))
        for a in assignments[key]:
            c=by_id[a['scenario']]
            for tf in ('1D','1H'):
                chart=charts[c['scenario_id'],tf]
                aa=align[tf][c['scenario_id']]
                if not aa['accepted']:
                    unpriced.append(dict(scenario=c['scenario_id'],tf=tf))
                    continue
                for row in analyse(chart,aa,f,c):
                    lo,hi=row['pixel_band']
                    includes=lambda values:any(lo<=x<=hi for x in values)
                    old,new=includes(native),includes(after)
                    scopes=[tf]+(['H1_trading'] if row['matches_reference_entry_level'] else [])
                    for scope in scopes:
                        for name in (scope,scope+'_'+c['market_symbol']):
                            count=by_scope[name]
                            count['lines']+=1
                            count['native']+=old
                            count['trial']+=new
                            count['gain']+=new and not old
                            count['loss']+=old and not new
                            count['any_candidate']+=bool(row['raw']['matches'])
                    if old!=new:
                        changes.append(dict(market=c['market_symbol'],scenario=c['scenario_id'],tf=tf,scope=scopes,
                          center=row['center'],band=[lo,hi],native=old,trial=new,changes=sorted(moved.items()),clock=key))
    for count in by_scope.values():assert count['trial']-count['native']==count['gain']-count['loss']
    save(HERE/'coverage.json',dict(remaining_scenarios=len(data['assignments']),cutoffs=len(frames),
         markets=len({j['symbol'] for j in data['jobs']}),splits=dict(Counter(a['split'] for a in data['assignments'])),
         counts=by_scope,changed_lines=changes,unpriced=unpriced,frames=frames,
         scope='All original scenarios outside the prior 203-case level panel. Original model train/validation/test designations retained; '
               'split is new to this level comparison, not a held-out test of the trained entry model.'))
    print({k:dict(by_scope[k]) for k in ('1D','1H','H1_trading')},flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--evaluate-only',action='store_true')
    args=parser.parse_args()
    if args.evaluate_only:evaluate()
    else:run(args.workers)
