"""One missing alternative-candidate prefix; never replay the full701PN."""
from dataclasses import asdict
import importlib,json
from pathlib import Path
from types import SimpleNamespace
from run import common,HERE,T,PREVIOUS,read,save,sha,rel,params_from

assert not (HERE/'closed_459_guarded_frame.json').exists()
name='_historical_crossing459';modules=common.package(PREVIOUS/'candidate',name)
d=modules['engine.level_discovery'];lm=importlib.import_module(name+'.engine.late_contact_attribution')
pn=importlib.import_module(name+'.engine.historical_PN_context')
snapshot=read(PREVIOUS/'public_result/snapshot.json')
rows=[r for r in read(common.MARKET)['bars'] if r['open_time_ms']+common.DAY<=snapshot['as_of_ms']]
bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
p=params_from(d,read(T/'own_strength_selection_20261120/selector_input.json')['params'])
late=lm.LateContactAttribution(SimpleNamespace(full=bars,rows=rows,offset=0,lookup={},refused={}),p)
original=pn.build_historical_PN_context
def capture(full,local,history,params):
    assert len(full)==len(local)==459
    value=original(full,local,history,params)
    save(HERE/'closed_459_PN.json',value)
    return value
pn.build_historical_PN_context=capture
frame=late.guarded_prefix(459)
assert frame is not None
save(HERE/'closed_459_guarded_frame.json',dict(source_market_sha256=sha(common.MARKET),closed_count=459,
    params=asdict(late.guarded_discovery_params[459]),fresh_closed_prefix=True,
    source_hashes={rel(q):sha(q) for q in [Path(__file__),common.MARKET,*(PREVIOUS/'candidate').rglob('*.py')]}))
print(json.dumps(late.stats))
