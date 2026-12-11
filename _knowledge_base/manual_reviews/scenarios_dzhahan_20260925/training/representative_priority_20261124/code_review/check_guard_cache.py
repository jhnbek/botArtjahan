"""Independent bounded PN cache proof after comparator-only edit; no discovery run."""
from pathlib import Path
from dataclasses import asdict
from types import SimpleNamespace
import hashlib,importlib,importlib.util,json,sys,time
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PRIOR=T/'author_88560_group_20261124/cache_review/review.py'
sp=importlib.util.spec_from_file_location('_guard_review_prior',PRIOR)
review=importlib.util.module_from_spec(sp);sp.loader.exec_module(review)
CACHE=T/'author_90422_rejection_20261123/public_result/guarded_frames.json'
ADAPTER=T/'author_90422_rejection_20261123/params_adapter.py'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
read=review.read;sha=review.sha
bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),PRIOR,CACHE,ADAPTER,MARKET,*sorted((STAGE/'candidate').rglob('*.py'))]}
saved=read(CACHE);frames={v['closed_count']:v['params'] for v in saved['frames']}
mods=review.load(STAGE/'candidate','_priority_guard_review')
d=mods['level_discovery'];g=mods['level_structure'];late=mods['late_contact_attribution']
sp=importlib.util.spec_from_file_location('_priority_guard_adapter',ADAPTER)
adapter=importlib.util.module_from_spec(sp);sp.loader.exec_module(adapter)
params=late.clean_params(adapter.params_from_dict(d,frames[180]))
checks={'exact_market_hash':saved['source_market_sha256']==sha(MARKET),'all_cached_frames_same_clean_configuration':all(asdict(late.clean_params(adapter.params_from_dict(d,v)))==asdict(params) for v in frames.values())}
calls={'profile_priority_default':0,'profile_priority_comparison_override':0,'working_selection':0,'full_discovery':0}
priority=g.profile_priority
def audited_priority(profile,*,comparison_strength=None):
    calls['profile_priority_default' if comparison_strength is None else 'profile_priority_comparison_override']+=1
    if comparison_strength is not None:raise AssertionError('PN guard must not request working comparison order')
    return priority(profile)
g.profile_priority=audited_priority;d.profile_priority=audited_priority
def forbid_working(*args,**kwargs):
    calls['working_selection']+=1;raise AssertionError('PN guard must not run working selection')
def forbid_discovery(*args,**kwargs):
    calls['full_discovery']+=1;raise AssertionError('bounded guard audit must not run full discovery')
selection=importlib.import_module('_priority_guard_review.engine.level_selection')
selection.select_working_levels=forbid_working;d.discover_levels=forbid_discovery
bars=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in read(MARKET)['bars']]
results=[]
for count in [180,394]:
    owner=late.LateContactAttribution(SimpleNamespace(full=bars,offset=152),params)
    started=time.perf_counter();result=owner.guarded_prefix(count);elapsed=time.perf_counter()-started
    if result is None:raise RuntimeError(owner.refused)
    actual=review.canonical(asdict(owner.guarded_discovery_params[count]))
    expected=frames[count]
    checks[f'fresh_{count}_params_exact_cache']=actual==expected
    checks[f'fresh_{count}_structure_exact_cache']=asdict(result[0])==asdict(d.structure_params(adapter.params_from_dict(d,expected)))
    checks[f'fresh_{count}_clocks_closed']=all(type(e['known_index']) is int and e['known_index']<count for e in actual['automatic_origin_events']) and all(a['known_index']<count for a in actual['research_PN_lineage_origins'])
    resultrow=dict(closed_count=count,seconds=elapsed,fresh_params_sha256=review.digest(actual),cached_params_sha256=review.digest(expected),events=len(actual['automatic_origin_events']),constraints=len(actual['automatic_origin_exclusions']),retained_PN=len(actual['research_PN_lineage_origins']))
    results.append(resultrow);print(json.dumps(resultrow),flush=True)
checks['no_working_order_or_selection_or_full_discovery_called']=all(calls[k]==0 for k in ['profile_priority_comparison_override','working_selection','full_discovery'])
checks['bound_files_unchanged']=all(sha(ROOT/p)==h for p,h in bindings.items())
report=dict(schema='comparator_change_PN_guard_cache_review_v1',checks=checks,all_checks_passed=all(checks.values()),call_counts=calls,representative_frames=results,source_hashes=bindings,limitations=['Two fresh guards are smoke comparisons, not all136 cached frames rerun.','PN guard path does not enter working selection; current comparison branch is unreachable in this producer.','Reused artifacts are only PN guard parameters/derived structure and causal ATR; raw levels, own profiles, scores and selection must still be freshly evaluated.'])
with (OUT/'guard_cache_report.json').open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'all_checks_passed':report['all_checks_passed'],'call_counts':calls}),flush=True)
assert report['all_checks_passed']
