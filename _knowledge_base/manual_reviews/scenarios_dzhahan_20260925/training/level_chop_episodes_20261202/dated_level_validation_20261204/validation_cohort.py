"""Add every archived validation/test scenario to the predeclared market-stratified panel."""
from concurrent.futures import ProcessPoolExecutor
import sys
from replay import HERE, FOLDER, code_digest, date_of, read, run_job, save, source_cases


def combined():
    panel = read(HERE/'plan.json')
    assigned = {a['scenario'] for a in panel['assignments']}
    jobs = {j['key']:j for j in panel['jobs']}
    for case in sorted(source_cases(),key=lambda c:(c['market_symbol'],c['signal_d1_open_time_ms'],c['scenario_id'])):
        if case['split'] not in ('test','validation') or case['scenario_id'] in assigned:
            continue
        at=case['signal_d1_open_time_ms']
        key=f"{case['market_symbol']}_{date_of(at)}"
        jobs.setdefault(key,dict(key=key,symbol=case['market_symbol'],at=at,source=case['source_daily_cache'],
                                 source_sha256=case['source_daily_cache_sha256'],phase='remaining_validation_test'))
        panel['assignments'].append(dict(key=key,scenario=case['scenario_id'],phase='remaining_validation_test',
                                         split=case['split']))
        assigned.add(case['scenario_id'])
    panel['jobs']=list(jobs.values())
    panel['selection']+=' Include every archived validation and test case as a second cohort.'
    return panel


if __name__=='__main__':
    panel=combined()
    if sys.argv[1]=='plan':
        save(HERE/'combined_plan.json',panel)
        print(len(panel['jobs']),len(panel['assignments']))
    else:
        assert panel==read(HERE/'combined_plan.json')
        jobs=[j for j in panel['jobs'] if j['phase']=='remaining_validation_test']
        version=code_digest()
        with ProcessPoolExecutor(max_workers=int(sys.argv[1])) as pool:
            for result in pool.map(run_job,[(j,version) for j in jobs]):
                print(*result,flush=True)
