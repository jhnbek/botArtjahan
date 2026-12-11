"""Read-only structural March16 trace; no candidate mutation or teacher input."""
from pathlib import Path
import importlib.util
import importlib
import sys
import json
from dataclasses import replace
from datetime import datetime,timezone
from time import monotonic

ROOT=Path(__file__).resolve().parents[6]
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'author_reaction_priority_20261016'
OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014')]
name='_march_boundary_readonly'
spec=importlib.util.spec_from_file_location(name,BASE/'candidate/__init__.py',submodule_search_locations=[str(BASE/'candidate')])
module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
d=importlib.import_module(name+'.engine.level_discovery')
s=importlib.import_module(name+'.engine.level_structure')
raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
raw=json.loads(raw_path.read_text(encoding='utf-8'))['bars']
accepted_asof=json.loads((BASE/'result/snapshot.json').read_text(encoding='utf-8'))['as_of_ms']
bars=[d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0) for x in raw
      if x['open_time_ms']+86400000<=accepted_asof]
offset=152
bars=bars[offset:]
dates=[datetime.fromtimestamp(x.open_time/1000,timezone.utc).date().isoformat() for x in bars]

def compact_profile(row):
    return {key:row.get(key) for key in ('price','bsu_index','bsu_time','kind','qualified_index','qualified_time','strong','basis_tags','channels','mirror_pair','clean_limit_group','strength_score','rejection_reasons')}

def run():
    start=monotonic()
    traces=[]
    for last in ['2026-03-19','2026-04-13','2026-04-29','2026-07-22']:
        end=dates.index(last)+1
        prefix=bars[:end]
        profiles=s.discover_strong_levels(prefix)
        target=next((x for x in profiles if x['price']==74900),None)
        raw_target=s.level_profile(prefix,74900,dates.index('2026-03-16'),'H')
        near=[x for x in profiles if x['channels'] and 58000<=x['price']<=77000]
        traces.append(dict(last_closed_date=last,count=end,
            channel_scope='native structural layer without PN exclusions; diagnostic only',
            target=compact_profile(target or raw_target),
            raw_target_events=[{k:e.get(k) for k in ('index','time','kind','price','role','known_index','confirms_level','reaction_atr')} for e in raw_target['events'] if e['index']>=300],
            nearby_boundaries=[compact_profile(x) for x in near]))
        print(last, len(profiles), 'target',bool(target),'channels',len((target or {}).get('channels',[])),flush=True)
    result=dict(schema='native_channel_prefix_diagnostic_v1',runtime_changed=False,offset=offset,traces=traces,elapsed_seconds=monotonic()-start)
    (OUT/'prefix_trace.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':run()
