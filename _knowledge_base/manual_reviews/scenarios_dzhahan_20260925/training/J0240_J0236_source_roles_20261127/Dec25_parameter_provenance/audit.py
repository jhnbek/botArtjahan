"""Static provenance audit only. Does not import or execute discovery/PN/selection."""
from pathlib import Path
import ast, hashlib, json, subprocess

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_90422_rejection_20261123/candidate'
OLD=T/'level_group_coverage_20261123/historical_availability/2025-12-25'
sources={}
def rel(p):return p.relative_to(ROOT).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    sources[rel(p)]=sha(p)
    return json.loads(p.read_text(encoding='utf-8-sig'))
def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def text(p):
    sources[rel(p)]=sha(p)
    return p.read_text(encoding='utf-8-sig')

OUT.mkdir(parents=True,exist_ok=True)
verification=read(OLD/'verification.json')
snapshot=read(OLD/'snapshot.json')
raw=read(OLD/'preselection.json')
frozen_status={p:sha(ROOT/p)==h for p,h in verification['source_hashes'].items()}
assert all(frozen_status.values())
sources.update(verification['source_hashes'])
producer=T/'level_group_coverage_20261123/replay_level_availability.py'
producer_text=text(producer)
snapshot_api=BASE/'snapshot.py';api_text=text(snapshot_api)
discovery=BASE/'engine/level_discovery.py';discovery_text=text(discovery)
tree=ast.parse(discovery_text)
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='DiscoveryParams')
fields={n.target.id:{'source_line':n.lineno,'initial_value':ast.literal_eval(n.value)}
    for n in cls.body if isinstance(n,ast.AnnAssign)}
dynamic={'automatic_origin_events','automatic_origin_exclusions','research_PN_lineage_origins','own_current_leg_evidence'}
static={k:v for k,v in fields.items() if k not in dynamic}
save('static_parameter_provenance.json',{
    'scope':'Source-bound initial values only, NOT recovered complete selector params',
    'parameter_field_count':len(fields),'static_field_count':len(static),
    'dynamic_fields_not_replaced_by_initial_empty_values':sorted(dynamic),
    'producer_call':'snapshot.discover_author_daily_levels(bars, asof)',
    'producer_no_other_keyword_arguments':True,
    'snapshot_constructor':'DiscoveryParams(working_selection=not raw), raw=False',
    'frozen_source':rel(discovery),'fields':static})

args=['rg','--files','--hidden','-g','!**/__pycache__/**','-g','!**/.git/**',str(T)]
done=subprocess.run(args,cwd=ROOT,capture_output=True,encoding='utf-8',check=True)
all_paths=[Path(p) for p in done.stdout.splitlines() if 'J0240_J0236_source_roles_20261127' not in p]
parameter_paths=[p for p in all_paths if p.name=='selection_params.json']
date_paths=[p for p in all_paths if '2025-12-25' in str(p)]
saved_params=[]
for p in parameter_paths:
    data=read(p)
    saved_params.append({'path':rel(p),'working_offset':data.get('working_offset'),
                         'field_count':len(data.get('params',{})),'direct_Dec25_binding':'2025-12-25' in p.parts})
dec17=read(T/'channel_boundary_strength_20261123/experiments/candidate_own_compare/2025-12-17/selection_params.json')
static_dec17_matches={k:dec17['params'].get(k)==v['initial_value'] or (isinstance(v['initial_value'],tuple) and dec17['params'].get(k)==list(v['initial_value'])) for k,v in static.items()}
frames=read(T/'author_90422_rejection_20261123/public_result/guarded_frames.json')
save('saved_parameter_inventory.json',{'paths':saved_params,'date_artifacts':[rel(p) for p in date_paths],
    'static_values_match_existing_Dec17_control':static_dec17_matches,
    'control_is_not_Dec25_parameter_substitution':True})

search_args=['rg','-l','--glob','*.py','--glob','*.md','--glob','*.log','--glob','*.txt',
             '2025-12-25|1766620800000',str(T)]
searched=subprocess.run(search_args,cwd=ROOT,capture_output=True,encoding='utf-8')
code_matches=[p for p in searched.stdout.splitlines() if 'J0240_J0236_source_roles_20261127' not in p]
save('command_source_search.json',{'command':search_args,'returncode':searched.returncode,
    'matching_paths':code_matches,'stderr':searched.stderr,
    'scope':'Repository saved producer/replay scripts, Markdown and text/log files; no private user/session directories scanned.'})
for p in code_matches:
    sources[rel(Path(p))]=sha(Path(p))

helpers=[]
for folder in ('level_chop_context_20261014','level_causal_lineage_20261014'):
    for p in sorted((T/folder).glob('*.py')):
        helpers.append({'path':rel(p),'current_sha256':sha(p),
            'bound_by_original_Dec25_verification':rel(p) in verification['source_hashes']})
save('external_helper_provenance.json',{
    'producer_sys_path':["repository",'level_chop_context_20261014','level_causal_lineage_20261014'],
    'source':'replay_level_availability.py package()',
    'helper_files':helpers,
    'inventory_is_not_claim_that_every_listed_script_is_imported':True,
    'known_direct_imports':[
        'level_chop_context_20261014/chop_context.py',
        'level_chop_context_20261014/own_mirror_foundation.py',
        'level_chop_context_20261014/pn_causal_lineage.py'],
    'known_transitive_imports_require_binding':[
        'knowledge_bot/scenario_author_piercing.py',
        'level_chop_context_20261014/candidate/engine/level_structure.py and its dependency closure',
        'level_chop_context_20261014/automatic_PN_origins.py',
        'level_chop_context_20261014/historical_protection.py and its dependency closure'],
    'expected_resolution':'Original producer prepends repository, then level_chop_context_20261014, then level_causal_lineage_20261014. Same-name modules in the first helper directory take precedence unless already loaded; future capture must record actual module paths.',
    'historical_binding_needed':'Find a dated immutable source manifest/checkpoint from the Dec25 producer run or its verified parent that binds the actual imported helper dependency closure. A current hash, similar filename or adjacent-date frame is insufficient.',
    'limitation':'Original verification binds candidate sources, producer and market; it does not separately bind these external helper files. Current hashes alone do not prove their historical runtime bytes.'})

save('capture_contract.json',{
    'status':'planned_not_executed_helper_provenance_unresolved',
    'frozen_import_root':rel(BASE),
    'frozen_module':'snapshot.discover_author_daily_levels',
    'source_proven_call':'discover_author_daily_levels(closed_daily, 1766620800000)',
    'closed_daily_source':rel(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'),
    'closed_daily_source_sha256':verification['source_hashes'][rel(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')],
    'closed_filter':'row.open_time_ms + 86400000 <= 1766620800000, retaining original order',
    'closed_count':429,'working_offset':0,
    'intercept':'Patch ONLY the imported engine.level_selection.select_working_levels function in memory; capture args, do not call original; raise private sentinel and restore in finally.',
    'reference_raw':rel(OLD/'preselection.json'),
    'reference_raw_sha256':sha(OLD/'preselection.json'),
    'raw_field':'entire top-level ordered list, 514 Level dataclass dictionaries',
    'exact_raw_equality':'json.loads(json.dumps([asdict(level) for level in intercepted_levels])) == json.loads(reference_preselection.read_text()). Includes every nested field and array order; no sorting, price-only match, field dropping, union or approximate numeric tolerance.',
    'captured_fields':['asdict(params)', 'working_offset', 'all raw Level dictionaries', 'full_bars OHLC and timestamps', 'module paths and hashes'],
    'no_full_selection_before_proof':True,
    'original_runner_must_not_be_run_in_place':'replay_level_availability.py writes frozen folders and calls full selection. A new output-only capture harness must be created after helper binding; no executable capture command is claimed ready now.'})

prior=read(T/'J0242_quality_20261125/december_selection/2025-12-25/report.json')
read(T/'J0242_quality_20261125/next_actions.json')
read(T/'J0242_quality_20261125/source_review/report.json')
report={
 'schema':'Dec25_exact_parameter_static_provenance_v1',
 'status':'no_complete_saved_params_found_producer_path_bound_capture_remaining',
 'full_selection_run':False,'discovery_run':False,'PN_run':False,'frozen_files_modified':False,
 'as_of_ms':snapshot['as_of_ms'],'as_of_UTC':'2025-12-25T00:00:00Z',
 'facts':{'closed_D1_count':snapshot['closed_D1_count'],'raw_count':len(raw),
          'working_count':sum(r['decision']=='kept' for r in snapshot['selection_audit']),
          'working_offset':snapshot['formation_catalog']['local_window_offset'],
          'original_source_hash_count':len(frozen_status),'all_original_bound_sources_match':all(frozen_status.values()),
          'parameter_field_count':len(fields),'source_bound_static_field_count':len(static),
          'all_static_values_match_Dec17_control':all(static_dec17_matches.values())},
 'new_provenance':[
   {'path':rel(producer),'lines':[29,42],'finding':'Producer fixes Dec25, filters closed D1, captures raw only, invokes API without parameter overrides.'},
   {'path':rel(snapshot_api),'lines':[8,34],'finding':'API raw=False; constructor uses frozen DiscoveryParams with working_selection=True. This identifies the static values by historical source, not by current defaults.'},
   {'path':rel(discovery),'lines':[1004,1018],'finding':'Automatic origin constraints/events are assembled from ordinary origin analysis and full historical PN lineage, then injected into params.'},
   {'path':rel(discovery),'lines':[1025,1069],'finding':'own_current_leg_evidence is a calculated, closed-prefix-validated collection; two audit entries alone are not a complete parameter binding.'},
   {'path':rel(discovery),'lines':[1308,1311],'finding':'Exactly formed params enter select_working_levels here. Interception can capture them before full selection.'}
 ],
 'missing_complete_bindings':sorted(dynamic),
 'previous_required_missing_fields':prior['partial_recoverable_evidence']['missing_binding_fields'],
 'no_union_reconstruction':{'previous_Dec17_union_missing_events':prior['candidate_event_union_control']['missing_exact_events'],
                            'Dec25_union_event_count':prior['candidate_event_union_control']['dec25_candidate_union_event_count'],
                            'union_is_not_proof_of_complete_input':True},
 'guarded_frame429_absent':prior['guarded_frame_evidence']['exact_frame_found'] is False,
 'unresolved_external_helpers':'The historical producer imports PN helpers from two external stage folders; original verification did not bind their hashes. A separate stage manifest/history binding, or carefully qualified regenerated evidence, is required.',
 'recommended_next_step':[
   'Validate historical external helper provenance and record all modules/inputs before execution.',
   'In a NEW output directory, call the frozen producer API on exactly 429 closed D1 with the source-proven call signature. Intercept select_working_levels, save asdict(params), full raw and context kwargs, then abort with a private sentinel BEFORE selector execution.',
   'This capture is a discovery/PN recomputation, not a no-compute read-only check; report it as such.',
   'Require exact equality of regenerated full raw to frozen preselection, exact cutoff/offset and unchanged bound sources. Do not fill dynamic arrays from candidate unions or adjacent 426/430 frames.',
   'Only after provenance and capture checks pass decide whether a fresh baseline/trial full selector comparison is justified. Do not call regenerated params a previously saved artifact.'
 ],
 'author_question_needed':False,
 'search_scope_limit':'Bounded repository search, not an assertion that no copy exists anywhere on this PC.'
}
save('report.json',report)
save('source_hashes.json',sources)
assert all(sha(ROOT/p)==h for p,h in sources.items())
save('manifest.json',{p.name:sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json'})
print(json.dumps({'status':report['status'],'facts':report['facts'],'sources':len(sources)},ensure_ascii=False))
