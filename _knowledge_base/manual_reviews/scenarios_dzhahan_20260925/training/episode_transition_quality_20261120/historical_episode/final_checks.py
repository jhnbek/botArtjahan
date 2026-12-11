"""Research-only bridge diagnostics, explicit negative early-admission result."""
from copy import deepcopy
import json
from pathlib import Path
from diagnose import common,HERE,T,PREVIOUS,read,save,sha,rel
from check_bridge import rebase
from prototype import observe_reclaimed_boundary

rows=read(common.MARKET)['bars'];diag=read(HERE/'diagnostic.json');producer=read(HERE/'producer_diagnostic.json')
availability=read(HERE/'availability_result.json');snapshot=read(PREVIOUS/'public_result/snapshot.json')
raw=read(PREVIOUS/'public_result/preselection.json');offset=snapshot['breakout_attribution']['working_offset']
item=next(r for r in raw if r['price']==90597.)
event=rebase(next(e for e in item['structure']['events'] if e['index']==456-offset and e['kind']=='H'),offset)
historical=producer['results']['460']['native'];current=availability['full_current_certificate']
proof=next(c for c in diag['comparisons'] if c['comparison']['supported'])
base=(event,current,historical,proof['certificate'],proof['comparison'])
def run(args,through=466,source_rows=rows):return observe_reclaimed_boundary(source_rows,*args,through_index=through)
diagnostic={str(i):run(base,i) for i in (461,462,463,466)}
actual_closed464=list(deepcopy(base));actual_closed464[1]=producer['results']['464']['independent']
early_refusal=run(actual_closed464)
controls={}
def refuse(name,change):
    value=list(deepcopy(base));change(value);controls[name]=run(value)
refuse('future_price_identity_before_physical_cross',lambda a:a[4]['subject']['identity'].update(origin_index=463,price=90597.))
refuse('first_found_mirror_has_no_shared_anchor',lambda a:a.__setitem__(2,diag['historical_native_mirror']))
refuse('unverified_historical_mirror',lambda a:a[2].update(fresh_prefix_validated=False))
refuse('boundary_was_not_yet_known',lambda a:a[3].update(known_index=463))
refuse('late_comparison_cannot_rewrite_crossing_past',lambda a:a[4].update(cutoff=464))
refuse('LP_cannot_become_ordinary_contact',lambda a:a[0].update(role='false_breakout',entry_context_only=True))
refuse('different_shared_endpoint',lambda a:a[1]['formation_group']['contacts'][0].update(price=90000.))
accepted=[]
for price in (71805.2,104203.9,74900.,117896.7,88560.1,85211.1):
    audit=next((r for r in snapshot['selection_audit'] if r['price']==price),None)
    if audit is None:accepted.append(dict(price=price,status='no_exact_quote_in_snapshot'));continue
    value=list(deepcopy(base));value[1]=audit.get('independent_mirror_formation',{})
    accepted.append(dict(price=price,current_decision=audit['decision'],unrelated_identity_transfer=run(value)))
# Reflect the entire observer input, including physical OHLC and both identities.
# This checks direction algebra, not a claim that a synthetic market was replayed.
ceiling=200000.
def mirror(value,key=''):
    if isinstance(value,dict):return {k:mirror(v,k) for k,v in value.items()}
    if isinstance(value,list):return [mirror(v,key) for v in value]
    if key in ('kind','origin_kind'):return {'H':'L','L':'H'}.get(value,value)
    if key=='price' and type(value) in (int,float):return ceiling-value
    return value
mirrored_rows=[dict(r,open=ceiling-r['open'],high=ceiling-r['low'],low=ceiling-r['high'],close=ceiling-r['close']) for r in rows]
mirrored=run([mirror(x) for x in base],source_rows=mirrored_rows)
checks=dict(historical_mirror439456_reverified=historical['indices']==[439,456] and historical['fresh_prefix_validated'],
    historical_mirror_known_before_first_cross=historical['known_index']==456<proof['comparison']['cutoff'],
    actual_closed464_cannot_supply_current_group=not early_refusal['supported'],
    current701_group_reproduced_without_701PN=availability['all_checks_passed'],
    old_episode_cross460_and_reclaim462_observed=diagnostic['466'].get('physical_crossing_index')==460 and diagnostic['466'].get('physical_reclaim_index')==462,
    diagnostic_does_not_act_before_geometric_group=not diagnostic['462']['supported'],
    diagnostic463_is_explicitly_not_proven_engine_admission=diagnostic['463']['supported'] and availability['clocks']['current_group_full_engine_available_at_463_verified'] is False,
    all_invalid_identity_clock_and_role_controls_refused=all(not r['supported'] for r in controls.values()),
    accepted_other_mirrors_not_reassigned=all(not a.get('unrelated_identity_transfer',{}).get('supported',False) for a in accepted),
    mirrored_direction_same_physical_clocks=mirrored.get('physical_crossing_index')==460 and mirrored.get('physical_reclaim_index')==462 and mirrored['supported'],
    production_consumer_not_connected=True,own_contact_and_group_unchanged=base==(event,current,historical,proof['certificate'],proof['comparison']),
    no_full_accepted_episode_regression_claimed=True)
result=dict(schema='historical_episode_transition_research_checks_v1',all_checks_passed=all(checks.values()),checks=checks,
    diagnostic_only_current701_geometry=diagnostic,actual_closed464_transfer_refusal=early_refusal,
    invalid_transfer_controls=controls,accepted_identity_controls=accepted,mirrored_algebra_control=mirrored,
    prototype_status='diagnostic_only_NOT_eligible_native_clock_or_exclusive_attribution_proof',
    actual_accepted_episode_regressions_run=False,selection_or_contact_changes=False,
    source_hashes={rel(p):sha(p) for p in [Path(__file__),HERE/'prototype.py',HERE/'diagnostic.json',HERE/'producer_diagnostic.json',HERE/'availability_result.json',common.MARKET,PREVIOUS/'public_result/preselection.json',PREVIOUS/'public_result/snapshot.json']})
save(HERE/'checks.json',result)
print(json.dumps(dict(checks=checks,diagnostic=diagnostic['466'],refusal=early_refusal,mirrored=mirrored['supported']),ensure_ascii=False))
