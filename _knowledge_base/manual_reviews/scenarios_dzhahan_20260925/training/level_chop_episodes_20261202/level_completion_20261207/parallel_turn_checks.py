"""Run unexamined early native clocks independently and reconcile identical proofs from overlapping workers."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from early_turns import FOLDER,one,read,save,digest

def part(m,shard,total=2):
    plan=FOLDER/(m+'_plan.json');cfg=read(plan)
    dest=FOLDER/(m+'_part_'+str(shard)+'.json');native=FOLDER/(m+'_native.json')
    out=read(dest) if dest.exists() else dict(plan_sha256=digest(plan),rows=[])
    assert out['plan_sha256']==digest(plan)
    known={q['key'] for q in out['rows']}
    if native.exists():
        base=read(native);assert base['plan_sha256']==out['plan_sha256']
        known.update(q['key'] for q in base['rows'])
    for j in cfg['jobs'][shard::total]:
        if j['key'] not in known:
            out['rows'].append(one(cfg['source'],j));save(dest,out)
    save(dest,out);return len(out['rows'])

def reconcile(m):
    p=FOLDER/(m+'_plan.json');cfg=read(p);records={}
    for file in [FOLDER/(m+'_native.json'),*sorted(FOLDER.glob(m+'_part_*.json'))]:
        r=read(file);assert r['plan_sha256']==digest(p)
        for v in r['rows']:
            if v['key'] in records:assert records[v['key']]==v
            records[v['key']]=v
    assert set(records)=={q['key'] for q in cfg['jobs']}
    result=dict(plan_sha256=digest(p),rows=[records[j['key']] for j in cfg['jobs']])
    save(FOLDER/(m+'_parallel_verified.json'),result)
    return len(records)

if __name__=='__main__':
    import sys
    m=sys.argv[1]
    with ProcessPoolExecutor(max_workers=2) as ex:
        for f in as_completed([ex.submit(part,m,i) for i in range(2)]):print(f.result(),flush=True)
    print('verified',reconcile(m))
