"""Run disjoint market batches from the same immutable interval plan and publish complete results atomically."""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
from entry_cases import HERE,read
import interval_neighbor_check as study


def helper(market):
    plan=read(study.PLAN)
    m=next(m for m in plan['markets'] if m['symbol']==market)
    original=HERE/'interval_neighbor_results'/(market+'.json')
    def complete(path):
        if not path.exists():return False
        doc=read(path)
        return doc['planned']==len(doc['results'])==len(m['jobs'])
    if complete(original):return market,'already complete'
    staging=HERE/'interval_neighbor_shards'
    staging.mkdir(exist_ok=True);study.FOLDER=staging
    import interval_neighbor_fast as fast
    controls=read(HERE/'interval_neighbor_fast_controls.json')
    from pathlib import Path
    from entry_cases import digest
    assert controls['source_sha256']==digest(Path(fast.__file__))
    with fast.patch.object(study,'one',fast.one):
        result=study.run(m)
    working=staging/(market+'.json')
    assert complete(working)
    try:
        working.rename(original)
    except FileExistsError:
        # Independent worker may have checkpointed in the meantime. Every shared
        # clock must match. Keep the complete shard available for the final merge.
        compare_existing(original, working)
    return result



def compare_existing(original, working):
    first, second = read(original), read(working)
    assert {k:v for k,v in first.items() if k!='results'} == {k:v for k,v in second.items() if k!='results'}
    by_key = {r['key']:r for r in second['results']}
    for reference in first['results']:
        row = by_key[reference['key']]
        assert row['gate']==reference['gate']
        if row['phase']==reference['phase']:
            assert all(reference[k]==row[k] for k in reference if k!='instrumentation_sha256')
        else:
            assert reference['phase']=='full_selector' and row['phase'] in (
                'no_exact_generated_target','native_or_independent_turn_role_missing')
            assert {(r['origin'],r['price']) for r in row['target_rows']}=={
                (r['origin'],r['price']) for r in reference['target_rows']}
            assert not any(r['verdict'] for r in reference['target_or_positive_pairs'])
    return by_key


def consolidate(market):
    """Call once both workers are finished; retain the unabridged rows wherever available."""
    from entry_cases import save
    original = HERE/'interval_neighbor_results'/(market+'.json')
    working = HERE/'interval_neighbor_shards'/(market+'.json')
    primary = read(original)
    merged = compare_existing(original,working)
    previous = {r['key']:r for r in primary['results']}
    merged.update(previous)
    m = next(m for m in read(study.PLAN)['markets'] if m['symbol']==market)
    keys = [j['key'] for j in m['jobs']]
    assert set(keys)==set(merged) and len(keys)==primary['planned']
    path = original.with_suffix('.merged')
    save(path,{**primary,'results':[merged[k] for k in keys]})
    path.replace(original)
    return len(keys),len(previous)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('markets',nargs='+');p.add_argument('--workers',type=int,default=1)
    a=p.parse_args()
    assert len(a.markets)==len(set(a.markets))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(helper,m) for m in a.markets]):print(*f.result(),flush=True)
