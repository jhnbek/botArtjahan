"""Paired, normal D1 snapshots against the December LP, consolidation and last-closed-ATR selector."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from importlib import import_module,util
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import sys
from candidate_validation import HERE,market_input,jobs,get_frame,chart_bands,compact,read,save,digest,TRAIN

ARMS={'base':'level_chop_episodes_20261202','trial':'author_neighbor_comparison_20261208'}
SENTINELS={'LDOUSDT':[.3331,.3349,.3421], '1000PEPEUSDT':[.003952,.003984],
    'VIRTUALUSDT':[.6374,.6603,.6637,.6642,.6724,.6726,.678], 'ADAUSDT':[.2681],
    'LINKUSDT':[10.865],'WLDUSDT':[2.145,2.46], 'BTCUSDT':[71805.2,74900,79388.5,81787,85211.1,
        86148.4,86113.6,88560.1,90025,90597,94000,97963.2,100688,104203.9,107432.6,108455.1,111968,114710,117896.7]}
NAMED=['LDOUSDT_2026-06-04','1000PEPEUSDT_2026-05-14','VIRTUALUSDT_2026-09-28','BTCUSDT_2025-12-04',
       'BTCUSDT_2025-10-27','LDOUSDT_2026-06-05','1000PEPEUSDT_2026-05-15','ADAUSDT_2026-02-19',
       'LINKUSDT_2026-05-11','WLDUSDT_2024-10-30','BTCUSDT_2025-12-25','BTCUSDT_2026-09-23']

def publish_record(path, data):
    # Other dated studies share this cache. Expose a file only after the complete JSON has closed.
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False, suffix=".tmp") as stream:
        temp = Path(stream.name)
        try:
            json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        except Exception:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


@lru_cache(maxsize=2)
def algorithm(arm):
    path=TRAIN/ARMS[arm]/'candidate'
    name='december_d1_'+arm
    spec=util.spec_from_file_location(name,path/'__init__.py',submodule_search_locations=[str(path)])
    m=util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    e=import_module(name+'.engine')
    methods={}
    for prefix,roots in [('',m.__path__),('engine/',e.__path__)]:
        for folder in roots:
            for file in sorted(Path(folder).glob('*.py')):
                methods.setdefault(prefix+file.name,file)
    source={key:dict(path=f.relative_to(TRAIN).as_posix(),sha256=digest(f)) for key,f in sorted(methods.items())}
    fingerprint=sha256(''.join(n+x['sha256'] for n,x in source.items()).encode()).hexdigest()
    public=import_module(name+'.snapshot').discover_author_daily_levels
    native=import_module(name+'.engine.level_selection')
    own=import_module(name+'.engine.independent_strength')
    assert Path(native.__file__)==methods['engine/level_selection.py'] and Path(own.__file__)==methods['engine/independent_strength.py']
    assert hasattr(native,'last_closed_daily_atr') and methods['engine/consolidation_episodes.py'].is_file()
    return public,fingerprint,source


def run(spec):
    key,scope,arm=spec
    m=key.split('_')[0]
    raw,clock,item,refs=market_input(key)
    if scope=='panel':
        raw=raw[-365:]
    dest=HERE/('december_'+scope)/arm
    dest.mkdir(parents=True,exist_ok=True)
    file=dest/(key+'.json')
    fn,version,source=algorithm(arm)
    config=dict(arm=arm,key=key,scope=scope,code=version,first=raw[0]['open_time'][:10],days=len(raw),sources=refs)
    if file.exists() and read(file)['configuration']==config:return key,arm,'cached'
    snap=fn(raw,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw) and snap['as_of_ms']==clock
    rows=snap['selection_audit']
    working=sorted(r['price'] for r in rows if r['decision']=='kept')
    published=sorted(r['price'] for r in snap['levels'])
    assert set(published)<=set(working)
    raw_id=sha256(''.join(f"{r['bsu_index']},{r['bsu_time']},{float(r['price']).hex()}\n" for r in rows).encode()).hexdigest()
    evidence=[]
    for row in rows:
        names=('corroborated_origin_departure','independent_departure_representative','independent_departure_spacing','established_PN_retest_comparison')
        proofs={f:row[f] for f in names if row.get(f)}
        if proofs:evidence.append(dict(price=row['price'],origin=row['bsu_time'],decision=row['decision'],reasons=row['reasons'],proofs=proofs))
    lines=[]
    if item:
        frame=get_frame(key,[key] if item['shared'] else [])
        if scope=='panel':
            assert frame['closed_days']==len(raw) and frame['history_start']==config['first']
        for b in chart_bands(frame,item['labels']):
            lo,hi=b['pixel_band']
            lines.append(dict(**b,selected=any(lo<=p<=hi for p in working),public=any(lo<=p<=hi for p in published)))
    publish_record(file,dict(configuration=config,working=working,public=published,named=compact(rows,SENTINELS.get(m,[]),published),
                   evidence=evidence,chart_lines=lines,complete_raw_identities_sha256=raw_id,raw_count=len(rows),
                   daily_scale=snap['scale'],entry_model_connected=snap['active_model_connected']))
    return key,arm,len(working),len(published)


def main(args):
    keys=args.keys or NAMED
    if args.reachable:
        reach=read(HERE/('physical_'+args.scope+'_summary.json'))
        physical=set(reach['possible'])
        controls={}
        for k in sorted(jobs()):
            if k not in physical:
                controls.setdefault(k.split('_')[0],k)
        plan=dict(possible=sorted(physical),negative_controls=sorted(controls.values()),named=NAMED,
                  universe=sorted(set(jobs())|set(NAMED)),reachable_source='physical_'+args.scope+'_summary.json')
        save(HERE/('december_'+args.scope+'_replay_plan.json'),plan)
        keys=sorted(physical|set(controls.values())|set(NAMED))
    if args.all:
        keys=sorted(jobs())
    specs=[(k,args.scope,arm) for k in keys for arm in ('base','trial')]
    for arm in ARMS:
        _,ver,sources=algorithm(arm)
        save(HERE/('december_'+arm+'_sources.json'),dict(fingerprint=ver,source_files=sources))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run,s) for s in specs]
        for i,future in enumerate(as_completed(futures),1):
            result=future.result()
            if len(keys)<30 or i%20==0:print(i,*result,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('keys',nargs='*')
    p.add_argument('--scope',choices=('panel','full'),default='panel')
    p.add_argument('--all',action='store_true')
    p.add_argument('--reachable',action='store_true')
    p.add_argument('--workers',type=int,default=1)
    main(p.parse_args())
