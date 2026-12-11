"""Reproduce current mirror producer without rerunning full PN; separate clocks."""
from copy import deepcopy
from dataclasses import replace
import importlib,json
from pathlib import Path
from diagnose import common,HERE,T,PREVIOUS,read,save,sha,rel,params_from

name='_episode_availability';modules=common.package(PREVIOUS/'candidate',name)
d=modules['engine.level_discovery'];g=importlib.import_module(name+'.engine.level_structure')
h=importlib.import_module(name+'.engine.level_history');c=importlib.import_module(name+'.engine.independent_mirror_certificate')
rows=read(common.MARKET)['bars'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
snapshot=read(PREVIOUS/'public_result/snapshot.json');pn=read(PREVIOUS/'public_result/historical_PN_context.json')
bars=[b for b in bars if b.open_time+86400000<=snapshot['as_of_ms']]
assert len(bars)==701
base=params_from(d,read(T/'own_strength_selection_20261120/selector_input.json')['params'])
fresh_history={}
for count in (460,464,701):
    local,history=h.daily_level_history(bars[:count],interval='1d',as_of_ms=bars[count-1].open_time+86400000)
    fresh_history[str(count)]=history
local,history=h.daily_level_history(bars,interval='1d',as_of_ms=snapshot['as_of_ms'])
offset=history['start_index'];assert offset==152 and len(local)==549
sp=d.structure_params(base);atrs=g.atr_series(local,base.atr_period)
anchors=d.inflection_anchors(local,replace(base,current_leg_inflection=False))
origins=d.pending_reversal_origins(local,base,sp,
    lambda i,k,a:d.inflection_context(local,i,k,a,base),
    lambda i,k,a:d.historical_mirror_confirmation(local,i,k,a,base),anchors,atrs)
constraints,events=d.prior_origin_false_breakouts(local,origins,sp,atrs)
full_params=replace(base,research_PN_lineage_origins=tuple(pn['retained_origins']),
    automatic_origin_exclusions=tuple(sorted(set(constraints)|set(map(tuple,pn['constraints'])))),
    automatic_origin_events=tuple([*events,*pn['events']]))
local_cert,reason=c.certify_mirror_pair(local,463-offset,'H',439-offset,d.structure_params(full_params),atrs,geometry=g)
global_cert=h.rebase_bar_indices(local_cert,offset) if local_cert else None
original=next(r for r in snapshot['selection_audit'] if r['price']==90597.)['independent_mirror_formation']
fresh=read(HERE/'producer_diagnostic.json')['results']['464']
retained=pn['full_history_resolution']['retained_origins']
full_old=[o for o in retained if o['index'] in (44,127,405)]
projected=[dict(index=o['index']+offset,kind=o['kind'],price=o['price'],known_index=o['known_index']+offset) for o in pn['retained_origins'] if o['index']+offset in (44,127,405)]
clocks=dict(physical_contact=456,physical_crossing=460,physical_reclaim=462,
    current_group_geometrical_formation=463,
    current_group_full_engine_available_at_463_verified=False,
    current_group_exists_in_supplied701_frame=local_cert is not None,
    earliest_full_engine_availability=None,
    historical_quality_evaluation_at701_is_not_itself_an_early_trade=True)
checks=dict(prefix464_normal_calendar_window_still_offset0=fresh_history['464']['start_index']==0,
    current701_window_offset152=offset==152,
    full_current_certificate_reproduced=global_cert==original,
    current_prefix_refusal_reproduced=fresh['native'] is None and fresh['independent'] is None,
    current_full_certificate_does_not_claim_earliest_engine_availability=original.get('earliest_full_engine_availability_claimed') is False,
    parent127_retained_in_full_history_but_not_local_projected=any(o['index']==127 for o in full_old) and not any(o['index']==127 for o in projected),
    existing_current_admission_not_declared_invalid=True,
    no_701PN_replayed=True)
result=dict(schema='mirror_geometry_admission_window_clock_diagnostic_v1',checks=checks,all_checks_passed=all(checks.values()),
    window_metadata=fresh_history,current_window=history,clocks=clocks,
    full_current_certificate=global_cert,certificate_reproduction_refusal=reason,
    full_history_older_retained=full_old,projected_older_retained=projected,
    fresh464_refusal=fresh['independent_refusal'],
    producer_flow=[
        'daily_level_history chooses the actual 18-calendar-month evaluation window.',
        'historical_PN_context.project_retained_origins intentionally omits out-of-window PN owners; their roles do not become new local vetoes.',
        'certificate_for_seed.closed_params filters already supplied owners by known_index but does not reconstruct omitted owners from an earlier evaluation window.',
        'certificate formation_group.known_index is the geometric pair-completion clock. earliest_full_engine_availability_claimed is explicitly False.',
        'mirror_group_admission retimes historical ordinary contacts with max(own_geometry_known_index, geometric formation clock). That clock alone is not a reproduced historical discovery-admission clock.',
        'A later historical-quality calculation may inspect earlier physical bars, but must not use a future price identity for a strength comparison performed before that identity existed.'],
    source_hashes={rel(p):sha(p) for p in [Path(__file__),common.MARKET,T/'own_strength_selection_20261120/selector_input.json',HERE/'producer_diagnostic.json',PREVIOUS/'public_result/snapshot.json',PREVIOUS/'public_result/historical_PN_context.json',*(PREVIOUS/'candidate').rglob('*.py')]})
save(HERE/'availability_result.json',result)
print(json.dumps(dict(checks=checks,clocks=clocks,retained=[dict(index=o['index'],price=o['price']) for o in full_old],projected=projected),ensure_ascii=False))
