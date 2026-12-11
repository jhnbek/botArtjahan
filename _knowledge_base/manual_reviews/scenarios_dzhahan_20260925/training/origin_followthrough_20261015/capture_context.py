"""Capture current causal geometry context before full candidate enumeration."""
import importlib,importlib.util,sys
from prepare import OUT,T,ROOT,BASE,Q,read,sha,write
sys.path[:0]=[str(Q),str(ROOT)]
name='_followthrough_current_geometry'
spec=importlib.util.spec_from_file_location(name,BASE/'candidate/__init__.py',submodule_search_locations=[str(BASE/'candidate')])
pkg=importlib.util.module_from_spec(spec);sys.modules[name]=pkg;spec.loader.exec_module(pkg)
discovery=importlib.import_module(name+'.engine.level_discovery')
geometry=importlib.import_module(name+'.engine.level_structure')

def main():
    raw=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    cutoff=read(BASE/'snapshot.json')['as_of_ms']
    closed=[r for r in raw if r['open_time_ms']+86400000<=cutoff]
    full=[discovery.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in closed]
    bars,history=discovery.daily_level_history(full,interval='1d',as_of_ms=cutoff)
    original=discovery.structure_params
    class Captured(Exception):pass
    saved={}
    def capture(p):
        if p.research_PN_lineage_origins and p.automatic_origin_events:
            saved.update(context_events=list(p.automatic_origin_events),independent_confirmed_PN_origins=list(p.research_PN_lineage_origins),
                automatic_origin_exclusions=list(p.automatic_origin_exclusions))
            raise Captured()
        return original(p)
    discovery.structure_params=capture
    try:
        try:discovery._discover_levels_in_window(bars,discovery.DiscoveryParams())
        except Captured:pass
    finally:discovery.structure_params=original
    assert saved
    offset=history['start_index']
    write('current_context_inputs.json',dict(schema='current_geometry_prefix_context_v1',
        as_of_ms=cutoff,history_start_index=offset,history_start_time=bars[0].open_time,
        daily=closed[offset:],**saved,
        limitations='Retrospective candidate-context proposal set, gated separately on each closed prefix; complete streaming discovery not claimed.',
        source_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in
            [BASE/'snapshot.json',BASE/'candidate/engine/level_structure.py',BASE/'candidate/engine/level_discovery.py']}))
    print('Captured context only:',len(bars),'bars;',len(saved['context_events']),'events;',len(saved['independent_confirmed_PN_origins']),'PN origins. Full candidate selection not run.',flush=True)
if __name__=='__main__':main()
