"""Separate pre-second-crossing comparison of the earlier physical identity."""
from dataclasses import asdict
import importlib,json
from pathlib import Path
from types import SimpleNamespace
from diagnose import common,HERE,T,PREVIOUS,read,save,sha,rel,params_from

name='_episode_second_crossing';modules=common.package(PREVIOUS/'candidate',name)
d=modules['engine.level_discovery'];g=importlib.import_module(name+'.engine.level_structure')
lm=importlib.import_module(name+'.engine.late_contact_attribution')
rows=read(common.MARKET)['bars'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
frames=read(PREVIOUS/'public_result/guarded_frames.json')
assert frames['source_market_sha256']==sha(common.MARKET)
gp=params_from(d,next(f['params'] for f in frames['frames'] if f['closed_count']==464))
base=params_from(d,read(T/'own_strength_selection_20261120/selector_input.json')['params'])
late=lm.LateContactAttribution(SimpleNamespace(full=bars,rows=rows,offset=0,lookup={},refused={}),base)
late.guarded_discovery_params[464]=gp
atrs=g.atr_series(bars[:464],gp.atr_period);late.prefixes[464]=(d.structure_params(gp),atrs)
identity=dict(origin_index=456,kind='H',price=bars[456].high)
seeds=late.screen(463,'H',identity['price'],atrs[463]);certs=late.certificates(464,seeds)
comparisons=[dict(certificate=b,comparison=late.priority.compare(identity,b,cutoff=464,guarded_params=gp)) for b in certs]
result=dict(schema='historical_physical_identity_second_crossing_priority_v1',cutoff=464,
    subject=identity,comparisons=comparisons,no_future_group_identity_used=True,consumer_connected=False,
    causal_attribution_authorized=False,
    source_hashes={rel(p):sha(p) for p in [Path(__file__),common.MARKET,PREVIOUS/'public_result/guarded_frames.json',T/'own_strength_selection_20261120/selector_input.json',*(PREVIOUS/'candidate').rglob('*.py')]})
save(HERE/'second_crossing_result.json',result)
print(json.dumps([dict(price=b['certificate']['price'],supported=b['comparison']['supported'],subject_score=b['comparison'].get('subject',{}).get('score'),boundary_score=b['comparison'].get('boundary',{}).get('score')) for b in comparisons],ensure_ascii=False))
