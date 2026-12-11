from pathlib import Path
import sys, json, importlib.util, importlib
from dataclasses import replace
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent.parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
name='_delayed_lp2_bounded'
spec=importlib.util.spec_from_file_location(name,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod)
d=importlib.import_module(name+'.engine.level_discovery')
g=importlib.import_module(name+'.engine.level_structure')
m=importlib.import_module(name+'.engine.independent_mirror_certificate')
x=importlib.import_module(name+'.engine.delayed_mirror_lp2')
f=importlib.import_module(name+'.engine.mirror_group_admission')
def read(p):return json.loads(p.read_text('utf-8-sig'))
market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
folder=T/'J0234_january_admission_20261124/prefixes/2026-01-14'
config=read(folder/'selection_params.json')
asof=read(folder/'snapshot.json')['as_of_ms']
bars=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in market if r['open_time_ms']+86400000<=asof]
p=d.structure_params(d.DiscoveryParams(**config['params']))
a=g.atr_series(bars,p.atr_period)
if __name__=='__main__':
    old,why=m.certificate_for_seed(bars,162,'H',p,a,geometry=g,other_index=393)
    print('OLD',bool(old),why,flush=True)
    cert,why=x.delayed_certificate_for_seed(bars,162,'H',p,a,geometry=g)
    print('NEW',bool(cert),why,flush=True)
    if cert:
        (OUT/'implementation_review/probe_certificate.json').write_text(json.dumps(cert,ensure_ascii=False,indent=2),'utf-8')
        print('PAIR',cert['formation_group'],flush=True)
        scoped=f.pair_params(p,cert,bars)
        print('SCOPES',len(scoped.delayed_mirror_endpoint_scopes),flush=True)
        prof=g.level_profile(bars,88560.1,162,'H',scoped,a)
        print('EVENTS',[(e['index'],e['kind'],e['role'],e['known_index']) for e in prof['events'] if e['index'] in [161,162,393,399,409,411]],flush=True)
