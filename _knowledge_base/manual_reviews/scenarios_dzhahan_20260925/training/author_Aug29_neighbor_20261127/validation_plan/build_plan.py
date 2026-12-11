"""Static runner inventory and coverage audit. No engine, PN or selection runs."""
from pathlib import Path
import ast, hashlib, json
from types import SimpleNamespace

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'J0242_quality_20261125';FROZEN=T/'author_88560_group_20261124'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
SOURCES={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def read(p):
    SOURCES[rel(p)]=sha(p)
    return json.loads(p.read_text(encoding='utf-8-sig'))
def source(p):
    SOURCES[rel(p)]=sha(p)
    return p.read_text(encoding='utf-8-sig')
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
OUT.mkdir(parents=True,exist_ok=True)

cases={
 'current':{'output':BASE/'replays/current','raw':FROZEN/'prefixes/current/preselection.json','params':FROZEN/'prefixes/current/selection_params.json','runner':BASE/'replay_current_cached.py'},
 '2026-01-14':{'output':BASE/'replays/2026-01-14','raw':FROZEN/'prefixes/2026-01-14/preselection.json','params':FROZEN/'prefixes/2026-01-14/selection_params.json','runner':BASE/'replay.py'},
 '2025-12-17':{'output':BASE/'december_selection/2025-12-17/trial','raw':T/'level_group_coverage_20261123/historical_availability/2025-12-17/preselection.json','params':T/'channel_boundary_strength_20261123/experiments/candidate_own_compare/2025-12-17/selection_params.json','runner':BASE/'december_selection/run.py'},
}
cache_path=T/'author_90422_rejection_20261123/public_result/guarded_frames.json'
cache=read(cache_path);frames={r['closed_count']:r for r in cache['frames']}
case_reports={}
for name,v in cases.items():
    raw=read(v['raw']);params=read(v['params']);snap=read(v['output']/'snapshot.json')
    attr=read(v['output']/'attribution.json');source(v['runner'])
    main={p['closed_count'] for p in attr['prefixes']}
    late=set(attr['late_ordinary_contacts']['precontact_prefixes'])
    report={'raw':rel(v['raw']),'params':rel(v['params']),'frozen_output':rel(v['output']),
            'raw_sha256':sha(v['raw']),'params_sha256':sha(v['params']),
            'as_of_ms':snap['as_of_ms'],'closed_D1':snap['closed_D1_count'],
            'working_offset':params['working_offset'],'raw_count':len(raw),
            'frozen_selected_count':sum(x['decision']=='kept' for x in snap['selection_audit']),
            'existing_runner':rel(v['runner']),
            'runner_arguments':['--date',name] if name!='2025-12-17' else ['--variant','trial'],
            'existing_runner_must_not_run_in_place':True,
            'PN_free_full_replay_ready':False,
            'main_attribution_prefixes':sorted(main),'late_attribution_prefixes':sorted(late),
            'cache_missing_main_prefixes':sorted(main-set(frames)),
            'cache_missing_late_prefixes':sorted(late-set(frames)),
            'cache_coverage_does_not_prove_input_params_equivalence':True}
    case_reports[name]=report
save('case_inputs_and_PN_coverage.json',case_reports)

controls=[]
for stem,output in [('check_reinforcement','reinforcement_checks'),('check_clock','clock_checks'),('check_chop_end','chop_end_checks'),('check_preference','preference_checks')]:
    p=BASE/(stem+'.py');text=source(p);r=read(BASE/(output+'.json'))
    controls.append({'source_script':rel(p),'sha256':sha(p),'expected_check_count':len(r['checks']),
        'saved_all_passed':r['all_checks_passed'],
        'trial_preparation':'Copy unchanged script into new STAGE root beside candidate; OUT then resolves to new stage. Never execute frozen path (writes frozen reports).',
        'future_argv':['.\\.venv\\Scripts\\python.exe','-X','utf8','-B',rel(STAGE/(stem+'.py'))],
        'new_report':rel(STAGE/(output+'.json'))})
assert sum(r['expected_check_count'] for r in controls)==106
save('controls_106.json',controls)

# Evaluate only the literal commands expression, never validator top-level code.
validator=BASE/'validate_replays.py';tree=ast.parse(source(validator))
node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='commands' for t in n.targets))
folder=STAGE/'validation_results/current/trial'
namespace=dict(T=T,BASE=FROZEN,folder=folder,snapshot=folder/'snapshot.json',raw=FROZEN/'prefixes/current/preselection.json',
               prefs=FROZEN/'source_preferences_v46.json',offset=152,c=SimpleNamespace(MARKET=MARKET))
commands=eval(compile(ast.Expression(node.value),str(validator),'eval'),{'__builtins__':{'str':str}},namespace)
command_rows=[]
for n,cmd in enumerate(commands):
    source(cmd[0])
    command_rows.append({'number':n+1,'argv':['.\\.venv\\Scripts\\python.exe','-X','utf8','-B',*[str(v) for v in cmd]],
       'baseline_author_preferences':'v46 remains required historical regression; new author answer needs an additional source-bound assertion/preferences run',
       'writes_only_new_output_after_inputs_ready':True})
assert len(command_rows)==9
save('existing_9_current_gates.json',command_rows)

j0218=T/'nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py';source(j0218)
j0240=T/'J0240_J0236_source_roles_20261127/J0240_review/evaluate.py';source(j0240)
j0236=T/'J0240_J0236_source_roles_20261127/J0236_review/evaluate.py';source(j0236)
j0236producer=T/'J0240_J0236_source_roles_20261127/J0236_review/audit.py';source(j0236producer)
source(BASE/'audit_outputs.py');source(BASE/'december_selection/compare.py')
for path in ('engine/level_selection.py','engine/late_contact_attribution.py','engine/breakout_attribution.py'):
    source(BASE/'candidate'/path)

plan={
 'schema':'Aug29_neighbor_validation_plan_v1',
 'status':'prepared_not_executed_candidate_pending',
 'execution':{'selection_runs':0,'PN_runs':0,'discovery_runs':0,'tests_run':0,'engine_imports':0},
 'frozen_baseline':rel(BASE/'candidate'),
 'trial_candidate':rel(STAGE/'candidate'),
 'input_inventory':'case_inputs_and_PN_coverage.json',
 'critical_constraint':'Existing full-selector runners are NOT PN-free. Current caches only LateContactAttribution; main boundary_certificates still calculates PN. Jan14 and Dec17 calculate both. Do not run these commands under a no-PN requirement.',
 'no_PN_path_now':[
   'Keep the complete frozen baseline audit, own profiles, physical reactions, source-defined params and raw pool as inputs.',
   'For a change confined to the relational comparison/selection suffix, construct a bounded suffix harness whose baseline reconstruction exactly reproduces ALL frozen final selections and audit fields before trying the new helper.',
   'Suffix input must represent the actual pre-comparison eligible set, not only previously kept levels; otherwise an accepted Aug29 candidate cannot legitimately replace a former winner. Reconstruct from saved records only if every earlier decision stage is accounted for; do not invent eligibility or silently strip reasons.',
   'Call the actual baseline and trial comparator/suffix on independently deep-copied inputs. Bind code/raw/params/market hashes and preserve source offsets.',
   'Install exception guards on discover_levels, snapshot discovery API, historical_PN_context.build_historical_PN_context and direct PN producer entry points; any call terminates with an explicit unsupported path report. No cache miss may trigger fresh PN.',
   'A suffix result is a bounded selection test, not a new full engine or discovery replay. If baseline exact reproduction cannot be proved, retain direct comparator tests and mark full validation pending.'
 ],
 'full_replay_future_requirement':'A complete provenance-bound cache for every main and late prefix plus verified clean-params/input compatibility, or separate permission/scope change allowing the existing PN recomputation. Existing136-frame late cache is insufficient for all three cases.',
 'baseline_trial_invariants':[
   'Complete ordered raw list and exact complete params identical for baseline and trial; no union/defaults or price-only matches.',
   'Same as_of, closed D1 OHLC, working offset; full tuple identity price/bsu_index/bsu_time and raw array order preserved.',
   'Every independent_strength field identical, including own reaction episodes, source geometry, contacts/LP/chop, PN history, clocks and reinforcement.',
   'Every native reaction_episodes record and strength_score/native_admission_strength_score identical. Classify new relational proof fields separately rather than rewriting own scores.',
   'Compare full audit and selected-object fields, membership AND order. Report all collateral changes; do not assert only intended prices changed before measuring.',
   'Formation proofs, pending records, catalogs and availability unchanged except accurate native-selected flags/records after deriving a new snapshot.',
   'Price origin, reaction clock and delayed mirror availability remain closed by each cutoff; no future Aug29 confirmation may enter earlier inputs.',
   'No numeric thresholds, price/date blacklists, admission waivers or changed LP/PN rules are accepted merely to make the target pass.'
 ],
 'controls':'controls_106.json',
 'current_gates':'existing_9_current_gates.json',
 'J0218':{'script':rel(j0218),'call':"runpy.run_path(script)['evaluate'](new_current_selection_audit_path)",
           'output':'new stage only','required_status':'PASS','CLI_caution':'Do not invoke its old hard-coded output path; call pure evaluate and save into new stage.'},
 'J0242':{'script':rel(T/'author_90597_rejection_20261120/group_review/evaluate.py'),
           'arguments':['--snapshot','NEW_SNAPSHOT','--output','NEW_J0242_RESULT'],
           'cases':['current','2026-01-14','2025-12-17'],
           'expected':'Input checks true and rejected reviewed group not promoted. Preserve local-only115583 and physicalOct26-Nov4 reaction.'},
 'J0240_guard_limit':{
   'source':rel(j0240),'frozen_CLI_not_new_candidate_test':True,
   'load_inputs_binding':'Hard-coded CASES/BASE manifest and v46; CLI cannot read a new candidate output.',
   'assess_limit':'Historical final branch explicitly requires rejection too_close_to_stronger_level. An intended successful historical Aug29 selection makes passes_bounded_audit false even when all source-role checks pass.',
   'adaptation':'Copy/update only input binding and final-status contract in NEW stage. Preserve all original source-role checks, exact dated proof and May27 rejection; assess historical Aug29 selection separately under new author answer. Do not change frozen guard or report its historical rejection condition as a new author rule.'},
 'J0236_guard_limit':{
   'source':rel(j0236),'producer':rel(j0236producer),'frozen_producer_not_new_candidate_test':True,
   'adaptation':'evaluate(bundle) is pure, but audit.py hard-codes BASE outputs. Build a new source-bound bundle from trial raw/audit and unchanged contract, preserve all earlier geometry/Jan18/foreign-role assertions; evaluate this new bundle. Unknown aliases stay unknown.',
   'historical94000':'Old audit checks current94000 selection only; it does not prove historical working admission. Report historical membership separately.'},
 'old_output_audit_limit':'BASE audit_outputs.py expects only115749 removal and current full audit equality against an older baseline; do not copy its target-specific expectations for the new change.',
 'old_snapshot_refresh_limit':'validate_replays.py preserves only prior display-level subset; additions must be represented in complete selected_levels and native catalog. Do not claim refreshed display subset includes a newly added Aug29 line unless rebuilt honestly.',
 'source_hashes':'source_hashes.json'
}
save('plan.json',plan)
save('source_hashes.json',SOURCES)
assert all(sha(ROOT/p)==h for p,h in SOURCES.items())
save('manifest.json',{p.name:sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json'})
print(json.dumps({'status':plan['status'],'controls':106,'gates':9,'cases':{k:v['frozen_selected_count'] for k,v in case_reports.items()},'sources':len(SOURCES)},ensure_ascii=False))
