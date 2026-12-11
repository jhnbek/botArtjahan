"""Preserve producer refusal before any observer consumer is proposed."""
from copy import deepcopy
import importlib,json
from pathlib import Path
from diagnose import common,HERE,PREVIOUS,read,save,sha,rel,params_from

name='_inspect_episode_bridge';modules=common.package(PREVIOUS/'candidate',name)
d=modules['engine.level_discovery'];g=importlib.import_module(name+'.engine.level_structure')
cert=importlib.import_module(name+'.engine.independent_mirror_certificate')
from own_mirror_foundation import find_own_mirror
rows=read(common.MARKET)['bars'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
gp460=params_from(d,read(HERE/'closed_460_guarded_frame.json')['params'])
frames=read(PREVIOUS/'public_result/guarded_frames.json')
gp464=params_from(d,next(f['params'] for f in frames['frames'] if f['closed_count']==464))
results={}
for count,origin,params in ((460,456,gp460),(464,463,gp464)):
    p=d.structure_params(params);atrs=g.atr_series(bars[:count],params.atr_period)
    profile=g.level_profile(bars[:count],bars[origin].high,origin,'H',p,atrs)
    proposal=deepcopy(profile)
    proposal['events']=[e for e in proposal['events'] if not e.get('confirms_level') or e['index'] in (439,origin)]
    native=find_own_mirror(bars[:count],dict(price=bars[origin].high,bsu_index=origin,bsu_time=g.time_of(bars[origin])),proposal,p,atrs)
    independent,reason=cert.certify_mirror_pair(bars[:count],origin,'H',439,p,atrs,geometry=g)
    results[str(count)]=dict(native=native,independent=independent,independent_refusal=reason,events=[e for e in profile['events'] if e['index'] in (439,456,463)])
result=dict(schema='historical_episode_bridge_producer_diagnostic_v1',results=results,
    earlier_harness_failure=dict(path=rel(HERE/'check_bridge.py'),sha256=sha(HERE/'check_bridge.py'),reason='Missing independent current producer was dereferenced by negative-control harness; no result file or consumer output was produced.'),
    source_hashes={rel(p):sha(p) for p in [Path(__file__),common.MARKET,HERE/'closed_460_guarded_frame.json',PREVIOUS/'public_result/guarded_frames.json',*(PREVIOUS/'candidate').rglob('*.py')]})
save(HERE/'producer_diagnostic.json',result)
print(json.dumps(result['results'],ensure_ascii=False))
