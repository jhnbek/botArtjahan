"""Real-certificate positive and negative controls for delayed reaction clocks."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
import importlib, importlib.util, json

OUT=Path(__file__).resolve().parent;T=OUT.parent;BASE=T/'author_88560_group_20261124'
spec=importlib.util.spec_from_file_location('_check_common',BASE/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
m=c.package(OUT/'candidate','_clock_check')
d=m['engine.level_discovery'];s=m['engine.level_selection']
g=importlib.import_module('_clock_check.engine.level_structure')
clock=importlib.import_module('_clock_check.engine.delayed_mirror_clock')
folder=BASE/'prefixes/2026-01-14';raw=c.read(folder/'preselection.json')
config=c.read(folder/'selection_params.json');saved=c.read(folder/'snapshot.json')
values=config['params']
for k in ('excluded_contacts','automatic_origin_exclusions'):values[k]=tuple(tuple(x) for x in values[k])
p=d.DiscoveryParams(**values);sp=d.structure_params(p)
bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in c.read(c.MARKET)['bars']
      if b['open_time_ms']+c.DAY<=saved['as_of_ms']]
atrs=g.atr_series(bars,p.atr_period)
profile=next(x['structure'] for x in raw if x['price']==88560.1)
original=deepcopy(profile);params_before=deepcopy(sp)
prepared=clock.prepare_profile(profile,bars,sp,atrs)
checks={}
def check(name,condition):
    checks[name]=bool(condition)
    if not condition: print('FAIL',name,flush=True)
def denied(value,bs=bars,ps=sp,ats=atrs):
    result=clock.prepare_profile(value,bs,ps,ats)
    return not result['delayed_mirror_clock_audit']['permitted'] and not any(e.get(clock.MARKER) for e in result['events'])
check('valid_dated_pair_accepted',prepared['delayed_mirror_clock_audit']['permitted'])
check('only_certified_pair_marked',[(e['index'],e['kind']) for e in prepared['events'] if e.get(clock.MARKER)]==[(162,'H'),(393,'L')])
check('input_profile_and_params_unchanged',profile==original and sp==params_before)
check('closed_prefix_before_witness_denied',denied(profile,bars[:393],sp,atrs[:393]))
for name,mutation in [
 ('missing_certificate',lambda q:q.pop('independent_mirror_formation')),
 ('changed_hash',lambda q:q['independent_mirror_formation'].__setitem__('closed_proof_sha256','0'*64)),
 ('changed_price',lambda q:q.__setitem__('price',q['price']+1)),
 ('wrong_known_close',lambda q:q['independent_mirror_formation']['formation_group'].__setitem__('known_at_ms',0)),
 ('wrong_known_index',lambda q:next(e for e in q['events'] if e['index']==162 and e['kind']=='H').__setitem__('known_index',162)),
 ('own_chop_endpoint',lambda q:next(e for e in q['events'] if e['index']==162 and e['kind']=='H').__setitem__('role','chop')),
 ('own_LP_endpoint',lambda q:next(e for e in q['events'] if e['index']==162 and e['kind']=='H').__setitem__('entry_context_only',True)),
 ('changed_ATR',lambda q:next(e for e in q['events'] if e['index']==162 and e['kind']=='H').__setitem__('atr',1.0)),
 ('changed_physical_clock',lambda q:next(e for e in q['events'] if e['index']==162 and e['kind']=='H').__setitem__('own_geometry_known_index',161))]:
    q=deepcopy(profile);mutation(q);check(name+'_denied',denied(q))
manual=replace(sp,excluded_contacts=(*sp.excluded_contacts,(bars[162].open_time,'H',profile['price'])))
check('manual_exclusion_denied',denied(profile,ps=manual))
cert=profile['independent_mirror_formation'];owner=cert['foreign_context_evidence'][0]
without_owner=replace(sp,automatic_origin_events=tuple(e for e in sp.automatic_origin_events if e!=owner))
check('removed_live_owner_denied',denied(profile,ps=without_owner))
first=owner['suppressed_contacts'][0]
constraint=(first['timestamp'],first['kind'],first['price'])
without_constraint=replace(sp,automatic_origin_exclusions=tuple(q for q in sp.automatic_origin_exclusions if tuple(q)!=constraint))
check('removed_LP2_first_constraint_denied',denied(profile,ps=without_constraint))
altered=deepcopy(owner);altered['context_source']='additional_owner'
check('additional_current_owner_denied',denied(profile,ps=replace(sp,automatic_origin_events=(*sp.automatic_origin_events,altered))))
changed_bars=list(bars);changed_bars[162]=replace(bars[162],close=bars[162].close+1)
check('changed_source_OHLC_denied',denied(profile,bs=changed_bars))
stale=deepcopy(prepared);stale.pop('independent_mirror_formation')
check('stale_marker_removed',denied(stale))
event=next(e for e in prepared['events'] if e['index']==162 and e['kind']=='H')
context=dict(basis='rejection_tail',known_index=393)
result=clock.reaction_clock(bars,profile['price'],event,context)
check('physical_and_available_clocks_separate',result==dict(market_ready_index=162,available_index=393,scope='delayed_mirror'))
held=clock.reaction_clock(bars,profile['price'],event,dict(basis='clean_hold',known_index=400))
check('later_clean_hold_not_backdated',held['market_ready_index']==400 and held['available_index']==400)
attr=SimpleNamespace(offset=0,lookup={(162,profile['price'],'H'):{'matched':True}},refused={})
check('matched_attribution_not_bypassed',clock.reaction_clock(bars,profile['price'],event,deepcopy(context),attribution=attr) is None and bool(attr.refused))
legacy=deepcopy(event);legacy.pop(clock.MARKER)
check('unmarked_legacy_contact_unchanged',clock.reaction_clock(bars,profile['price'],legacy,context) is None)
chop=s.interaction_chopping(bars,profile['price'],prepared['events'],atrs,p)
contexts=s.stopping_contexts(bars,profile['price'],prepared['events'],p,chop['runs'],origin_index=162)
episodes=s.ordinary_departures(bars,profile['price'],prepared['events'],p,contexts=contexts)
reaction=next(e['best'] for e in episodes if e['index']==162)
check('April_reaction_available_only_after_November_close',reaction['reaction_end_index']==168 and reaction['known_index']==393 and reaction['known_at_ms']==bars[393].open_time+c.DAY)
check('ended_chop_needs_no_new_contact',not s.unresolved_chopping(prepared,len(bars)-sp.chop_window,bars))
check('existing_LP_roles_unchanged',[(e['index'],e['role'],e['entry_context_only']) for e in prepared['events'] if e['index'] in (409,411)]==[(e['index'],e['role'],e['entry_context_only']) for e in original['events'] if e['index'] in (409,411)])
bindings={c.rel(path):c.sha(path) for path in [Path(__file__),BASE/'common.py',c.MARKET,folder/'preselection.json',folder/'selection_params.json',*sorted((OUT/'candidate').rglob('*.py'))]}
report=dict(checks=checks,all_checks_passed=all(checks.values()),passed=sum(checks.values()),failed=[k for k,v in checks.items() if not v],source_hashes=bindings)
c.save(OUT/'clock_checks.json',report)
print(json.dumps({k:v for k,v in report.items() if k not in ('checks','source_hashes')}))
assert report['all_checks_passed']
