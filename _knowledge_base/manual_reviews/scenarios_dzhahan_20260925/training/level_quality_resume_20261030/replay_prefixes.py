"""Audit earlier closed-history cuts without changing code or supplying labels."""
import importlib
import importlib.util
from dataclasses import asdict
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import sys
import time

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
ACTIVE=T/'formation_catalog_20261029/candidate'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_quality_prefix_candidate'
    spec=importlib.util.spec_from_file_location(name,ACTIVE/'__init__.py',submodule_search_locations=[str(ACTIVE)])
    package=importlib.util.module_from_spec(spec)
    sys.modules[name]=package
    spec.loader.exec_module(package)
    api=importlib.import_module(name+'.snapshot')
    selector=importlib.import_module(name+'.engine.level_selection')
    original=selector.select_working_levels
    market=read(MARKET)
    bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [MARKET,Path(__file__),*ACTIVE.rglob('*.py')]}
    records=[]
    for date in ['2025-04-19','2025-12-18']:
        asof=int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
        rows=[r for r in market['bars'] if r['open_time_ms']+86400000<=asof]
        captured={}
        def capture(bars,levels,params,audit=None,**kwargs):
            captured['raw']=[asdict(v) for v in levels]
            captured['local_count']=len(bars)
            return original(bars,levels,params,audit=audit,**kwargs)
        print(f'Replaying closed history before {date}: {len(rows)} D1',flush=True)
        selector.select_working_levels=capture
        started=time.perf_counter()
        try: snapshot=api.discover_author_daily_levels(rows,asof)
        finally: selector.select_working_levels=original
        path=OUT/'prefix_replay'/date
        save(path/'snapshot.json',snapshot)
        save(path/'preselection.json',captured['raw'])
        selected=[r for r in snapshot['selection_audit'] if r['decision']=='kept']
        checks=dict(closed_count=snapshot['closed_D1_count']==len(rows),
            input_ends_at_cutoff=rows[-1]['open_time_ms']+86400000==asof,
            every_selected_origin_available=all(r['bsu_index']<len(rows) for r in selected),
            requested_asof_preserved=snapshot['as_of_ms']==asof,
            trading_not_authorized=snapshot['automatic_orders_allowed'] is False)
        record=dict(date=date,as_of_ms=asof,closed_count=len(rows),local_count=captured['local_count'],
            raw_count=len(captured['raw']),working_count=len(selected),seconds=round(time.perf_counter()-started,2),
            selected_prices=[r['price'] for r in selected],checks=checks,
            inspected_region=[r for r in snapshot['selection_audit'] if 83000<=r['price']<=87000])
        save(path/'summary.json',record)
        records.append({k:v for k,v in record.items() if k!='inspected_region'})
        print({k:v for k,v in record.items() if k not in ('inspected_region','checks')},flush=True)
    unchanged=all(sha(ROOT/p)==h for p,h in bindings.items())
    save(OUT/'prefix_replay/report.json',dict(source_hashes=bindings,source_unchanged=unchanged,
        records=records,all_execution_checks_passed=unchanged and all(all(r['checks'].values()) for r in records),
        algorithm_changed=False,author_target_prices_passed_to_algorithm=False,
        semantic_quality_not_established_by_execution_checks=True))
    assert unchanged and all(all(r['checks'].values()) for r in records)

if __name__=='__main__':main()
