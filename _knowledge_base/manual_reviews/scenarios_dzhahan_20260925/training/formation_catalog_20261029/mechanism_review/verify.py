"""Bounded catalog controls. No full PN, discovery or selector replay."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
import ast
import hashlib
import importlib
import importlib.util
import json
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE, T = OUT.parent, OUT.parent.parent
REPO = next(p for p in T.parents if (p/'AGENTS.md').exists())
BASE = T/'own_group_representative_20261029'
CANDIDATE = STAGE/'candidate'
sys.path[:0] = [str(REPO), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


name = '_formation_catalog_controls'
spec = importlib.util.spec_from_file_location(name, CANDIDATE/'__init__.py',
                                            submodule_search_locations=[str(CANDIDATE)])
package = importlib.util.module_from_spec(spec)
sys.modules[name] = package
spec.loader.exec_module(package)
d = importlib.import_module(name+'.engine.level_discovery')
catalog_module = importlib.import_module(name+'.engine.formation_catalog')
history_module = importlib.import_module(name+'.engine.level_history')
snapshot_module = importlib.import_module(name+'.snapshot')
checks = {}


def check(key, condition):
    checks[key] = bool(condition)


inputs_path = T/'author_71805_mirror_20261023/mirror_experiment/inputs.json'
inputs = read(inputs_path)
bars = [d.Bar(**v) for v in inputs['bars']]
atrs, offset = inputs['atrs'], inputs['global_offset']
dp = d.DiscoveryParams()
initial = d.structure_params(dp)
started = time.perf_counter()
anchors = d.inflection_anchors(bars, replace(dp, current_leg_inflection=False))
origins = d.pending_reversal_origins(bars, dp, initial,
    lambda i,k,a: d.inflection_context(bars,i,k,a,dp),
    lambda i,k,a: d.historical_mirror_confirmation(bars,i,k,a,dp), anchors, atrs)
constraints, events = d.prior_origin_false_breakouts(bars, origins, initial, atrs)
pn_path = BASE/'result/historical_PN_context.json'
pn = read(pn_path)
native_dp = replace(dp,
    automatic_origin_exclusions=tuple(sorted(set(constraints)|set(map(tuple,pn['constraints'])))),
    automatic_origin_events=tuple([*events,*pn['events']]),
    research_PN_lineage_origins=tuple(pn['retained_origins']))
params = d.structure_params(native_dp)
setup_seconds = time.perf_counter()-started
snapshot_path, raw_path = BASE/'result/snapshot.json', BASE/'result/preselection.json'
old_snapshot, raw = read(snapshot_path), read(raw_path)
kept = {row['price'] for row in old_snapshot['selection_audit'] if row['decision']=='kept'}
selected = [SimpleNamespace(price=row['price'], bsu_index=row['bsu_index']-offset,
    bsu_time=row['bsu_time'], structure={'kind':row['structure'].get('kind')},
    basis_tags=list(row['basis_tags'])) for row in raw if row['price'] in kept]
returned = [v for v in selected if v.price in {r['price'] for r in old_snapshot['levels']}]
before = deepcopy((bars, atrs, params, native_dp, selected, returned))
started = time.perf_counter()
catalog = catalog_module.build_formation_catalog(bars, params, atrs, native_dp,
    as_of_ms=old_snapshot['as_of_ms'], native_selected=selected, native_returned=returned,
    native_observed_count=len(raw))
proof_seconds = time.perf_counter()-started
write('catalog_local.json', catalog)
check('all_input_objects_unchanged', before == (bars, atrs, params, native_dp, selected, returned))
check('cheap_generic_scan_four_candidates', catalog['enumeration']['automatic_event_count']==320
      and catalog['enumeration']['proposed_seed_count']==4)
check('one_proved_three_explicit_pending', catalog['enumeration']['proved_count']==1
      and catalog['enumeration']['pending_count']==3)
proof = catalog['proved_formation_records'][0]
certificate = proof['certificate']
frozen_evidence = read(T/'author_area_79423_20261029/mechanism_review/initial_diagnostic.json')
check('proof_certificate_exact_frozen_prototype', certificate == frozen_evidence['certificate'])
check('actual_group_contains_all_four_native_contacts', certificate['formation_group']['indices']==[315,316,395,406])
check('group_known_at_May3_close_not_Apr22', certificate['known_index']==406
      and certificate['known_at_ms']==bars[406].open_time+catalog_module.DAY)
check('foreign_proof_known_after_Apr23_close', certificate['foreign_known_index']==396)
check('technical_endpoint_not_author_unique_BSU', certificate['technical_price_endpoint']['author_BSU_assignment'] is False)
check('current_chop_descriptive_not_trade_permission', proof['observed_current_chop'] is True
      and proof['entry_status']=='not_authorized_catalog_only' and not proof['entry_eligibility_evaluated'])
check('proved_record_not_native_selected', proof['native_selected_same_price'] is False)
check('catalog_does_not_export_scoped_profile_or_score', 'profile' not in proof
      and 'strength_score' not in proof and not proof['strength_change_authorized'])
check('all_19_existing_native_working_identities_preserved',
      {r['price'] for r in catalog['native_working_records']}==kept
      and len(catalog['native_working_records'])==19)
check('native_records_distinguish_final_three_proximity_outputs',
      {r['price'] for r in catalog['native_working_records'] if r['returned_in_snapshot_levels']}
      == {r['price'] for r in old_snapshot['levels']})
check('raw_observations_not_declared_proved', catalog['native_observed_count']==687
      and not catalog['complete_formation_catalog_claimed'] and catalog['partial_coverage'])
check('no_catalog_record_has_order_permission', not catalog['automatic_orders_allowed']
      and all(not r['automatic_orders_allowed'] for field in
          ('native_working_records','proved_formation_records','pending_candidates') for r in catalog[field]))
check('pending_refusals_do_not_claim_missing_level_or_author_rejection', all(
    r['formation_status']=='not_proved_by_supported_catalog_route' for r in catalog['pending_candidates']))
raw_catalog = catalog_module.build_formation_catalog(bars, params, atrs, native_dp,
    as_of_ms=old_snapshot['as_of_ms'], native_observed_count=len(raw))
check('raw_mode_keeps_proof_without_fabricated_native_selection',
      raw_catalog['proved_formation_records'][0]['certificate']==certificate
      and raw_catalog['proved_formation_records'][0]['native_selected_same_price'] is None
      and not raw_catalog['native_selection_evaluated'] and raw_catalog['native_working_records']==[])
unclosed = catalog_module.build_formation_catalog(bars, params, atrs, native_dp,
    as_of_ms=bars[-1].open_time+catalog_module.DAY-1, native_selected=selected)
check('unclosed_last_bar_fails_catalog_closed_input_gate', not unclosed['proved_formation_records']
      and unclosed['status']=='unavailable_nonclosed_or_unsupported_daily_input')
non_daily = catalog_module.build_formation_catalog(bars,params,atrs,native_dp,is_daily=False)
check('non_daily_catalog_not_silently_D1', non_daily['status']=='unavailable_nonclosed_or_unsupported_daily_input')
for count in (406,407):
    prefix = catalog_module.build_formation_catalog(bars[:count],params,atrs[:count],native_dp,
        as_of_ms=bars[count-1].open_time+catalog_module.DAY)
    present = any(r['price']==certificate['price'] for r in prefix['proved_formation_records'])
    check('prefix_before_complete_no_proof' if count==406 else 'prefix_complete_can_prove_group',
          present == (count==407))
manual_params = replace(params, excluded_contacts=(*params.excluded_contacts,
    (bars[395].open_time,'H',bars[395].high)))
manual = catalog_module.build_formation_catalog(bars,manual_params,atrs,native_dp)
check('aggregator_preserves_manual_seed_guard', not manual['proved_formation_records']
      and any(r['seed']['index']==395 and r['reason'] in
              ('explicit_manual_constraint','seed_not_current_own_ordinary')
              for r in manual['pending_candidates']))

# Cheap scan controls use native-shaped source records, never substitute the
# actual proof function. H and L are symmetrical endpoint proposals only.
target = next(e for e in events if e['index']==395 and e['known_index']==396 and e['role']=='chop')
def scan_events(es):
    return catalog_module.delayed_chop_seeds(bars,replace(params,automatic_origin_events=tuple(es)),atrs)[0]
check('duplicate_foreign_events_enumerate_one_seed', len(scan_events([target,target]))==1)
low = deepcopy(target);low['kind']='L'
low['suppressed_contacts']=[dict(index=395,timestamp=bars[395].open_time,kind='L',price=bars[395].low)]
check('H_and_L_proposal_contract_symmetric', [(v['index'],v['kind']) for v in scan_events([target,low])]==[(395,'H'),(395,'L')])
for label,updates in [('LP_not_proposed',{'role':'false_breakout'}),
        ('PN_context_not_proposed',{'context_source':'retained_PN'}),
        ('multi_bar_event_not_proposed',{'indices':[395,396]}),
        ('same_bar_known_not_delayed',{'known_index':395}),
        ('future_known_not_proposed',{'known_index':len(bars)}),
        ('boolean_index_not_proposed',{'index':True,'indices':[True]})]:
    row=deepcopy(target);row.update(updates)
    check(label,scan_events([row])==[])
wrong=deepcopy(target);wrong['suppressed_contacts'][0]['price']+=1
check('near_price_not_substituted_for_exact_seed',scan_events([wrong])==[])

# Execute the actual public wrapper and recursive rebase while replacing only
# expensive native discovery/PN calculation with already-saved local fixtures.
# This checks the new integration seam, not a claimed full pipeline replay.
global_catalog = history_module.rebase_bar_indices(catalog,offset)
global_catalog.update(index_coordinates='original_supplied_bar_sequence',local_window_offset=offset)
check('all_certificate_coordinate_fields_rebase',
    global_catalog['proved_formation_records'][0]['certificate']['technical_price_endpoint']['index']==547
    and global_catalog['proved_formation_records'][0]['certificate']['formation_group']['indices']==[467,468,547,558]
    and global_catalog['proved_formation_records'][0]['certificate']['known_index']==558)
global_cert=global_catalog['proved_formation_records'][0]['certificate']
check('closed_counts_do_not_rebase', global_cert['prefix_checks']['closed_count']==407
      and global_cert['prefix_checks']['authoritative_owner_closed_counts']==[397]
      and global_cert['known_at_ms']==certificate['known_at_ms'])
check('record_timestamp_identity_does_not_rebase', global_catalog['proved_formation_records'][0]['record_id']==proof['record_id'])
check('global_count_offset_contract', global_cert['prefix_checks']['closed_count']+offset==global_cert['known_index']+1)
native_history_fn = d.daily_level_history
native_window_fn = d._discover_levels_in_window
pn_module=importlib.import_module(name+'.engine.historical_PN_context')
native_pn_fn=pn_module.build_historical_PN_context
try:
    d.daily_level_history=lambda *a,**k:(bars,dict(start_index=offset,is_daily=True))
    pn_module.build_historical_PN_context=lambda *a,**k:dict(diagnostics={})
    def saved_window(*args,**kwargs):
        kwargs['formation_catalog_audit'].update(deepcopy(catalog))
        return []
    d._discover_levels_in_window=saved_window
    seam={}
    d.discover_levels([],dp,as_of_ms=old_snapshot['as_of_ms'],interval='1d',formation_catalog_audit=seam)
    check('actual_discovery_wrapper_rebases_catalog_once',seam==global_catalog)
finally:
    d.daily_level_history=native_history_fn
    d._discover_levels_in_window=native_window_fn
    pn_module.build_historical_PN_context=native_pn_fn
native_discover=d.discover_levels
calls=[]
try:
    def saved_discovery(observed,params,**kwargs):
        calls.append(params.working_selection)
        kwargs['formation_catalog_audit'].update(deepcopy(global_catalog))
        return []
    d.discover_levels=saved_discovery
    synthetic_daily=[dict(open_time_ms=0,open=100,high=110,low=90,close=101)]
    default=snapshot_module.discover_author_daily_levels(synthetic_daily,catalog_module.DAY)
    raw_result=snapshot_module.discover_author_daily_levels(synthetic_daily,catalog_module.DAY,raw=True)
    check('default_and_raw_snapshot_expose_catalog',default['formation_catalog']==global_catalog
          and raw_result['formation_catalog']==global_catalog and calls==[True,False])
    check('sole_new_snapshot_key_is_catalog',set(default)==set(old_snapshot)|{'formation_catalog'})
    check('catalog_not_converted_to_Level_in_snapshot',default['levels']==[])
finally:
    d.discover_levels=native_discover

code_paths=[CANDIDATE/'engine/formation_catalog.py',CANDIDATE/'engine/level_discovery.py',CANDIDATE/'snapshot.py']
for p in code_paths:
    ast.parse(p.read_text(encoding='utf-8-sig'))
check('all_three_changed_modules_parse',True)
tree=ast.parse(code_paths[0].read_text(encoding='utf-8-sig'))
check('new_producer_has_no_price_or_date_constants',not any(isinstance(n,ast.Constant)
      and type(n.value) in (int,float) and n.value not in (0,1,86400000) for n in ast.walk(tree)))
proof_path=CANDIDATE/'engine/delayed_limit_group.py'
check('proof_module_byte_identical_frozen49control_version',sha(proof_path)==
      sha(T/'author_area_79423_20261029/candidate/engine/delayed_limit_group.py'))
proof_report_path=T/'author_area_79423_20261029/mechanism_review/report.json'
check('unchanged_proof_guard_controls_already_passed',read(proof_report_path)['all_checks_passed'])
consumer_path=T/'author_area_79423_20261029/consumer_review/report.json'
check('consumer_source_scope_review_bound_and_passed',read(consumer_path)['all_checks_passed'])
sources=[*code_paths,proof_path,Path(__file__),inputs_path,pn_path,snapshot_path,raw_path,
         proof_report_path,consumer_path,OUT/'catalog_local.json',
         T/'author_area_79423_20261029/mechanism_review/initial_diagnostic.json']
report=dict(schema='bounded_formation_catalog_implementation_controls_v1',
    all_checks_passed=all(checks.values()),checks=checks,
    source_hashes={p.relative_to(REPO).as_posix():sha(p) for p in sources},
    enumeration=catalog['enumeration'],
    timing_seconds=dict(native_event_setup=setup_seconds,catalog_proofs=proof_seconds),
    scope=dict(full_PN_replayed=False,full_selector_replayed=False,full_public_replayed=False,
               actual_closed_native_owner_producer_used=True,raw_profiles_modified=False,
               proofs_are_Level_instances=False,working_entry_activation=False),
    limitations=[
        'Root independently runs the full 701-bar pipeline and verifies every old snapshot field.',
        'Catalog is partial: existing native working references plus this one proved event family.',
        'Pending means this route has no proof, not that a level cannot exist or was rejected by author.',
        'Ordinary contacts and proof availability do not assign unique author BSU or entry permission.',
        'Proven current chop is displayed as evidence; the entry-readiness router is not implemented.'])
write('report.json',report)
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
    failed=[k for k,v in checks.items() if not v],enumeration=catalog['enumeration'],
    timing_seconds=report['timing_seconds'],report_sha256=sha(OUT/'report.json'))))
if not report['all_checks_passed']:
    raise SystemExit(1)
