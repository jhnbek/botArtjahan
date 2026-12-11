"""Consolidate the actual final bounded validation without rerunning tests."""
from pathlib import Path
import hashlib,json
OUT=Path(__file__).resolve().parent;STAGE=OUT.parent;T=STAGE.parent
GATES=OUT/'gates_final'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
info=read(OUT/'case_inputs_and_PN_coverage.json');gate=read(GATES/'summary.json')
assert gate['all_required_checks_passed']
assert all(sha(ROOT/p)==h for p,h in gate['source_hashes'].items())
frames={};bindings={};all_checks=True
for case in ('current','2026-01-14','2025-12-17'):
    folder=OUT/('final_'+case);r=read(folder/'report.json');exact=read(folder/'baseline_exact.json')
    assert all(sha(ROOT/p)==h for p,h in r['source_hashes'].items())
    gatefolder=GATES/case
    paths={k:rel(p) for k,p in dict(report=folder/'report.json',baseline_exact=folder/'baseline_exact.json',
        audit=folder/'selection_audit.json',selected=folder/'selected_levels.json',snapshot=gatefolder/'snapshot.json',
        catalogue_refresh=gatefolder/'catalogue_refresh.json',verification=gatefolder/'report.json',gate_verification=gatefolder/'verification.json',manifest=gatefolder/'manifest.json').items()}
    assert all(sha(ROOT/p)==h for p,h in read(gatefolder/'verification.json')['source_hashes'].items())
    frames[case]=dict(paths=paths,raw_count=r['raw_count'],initial_eligible=r['initial_eligible'],
        selected_before=r['working_before'],selected_after=r['working_after'],added=r['added'],removed=r['removed'],
        changed_rows=len(r['changes']),gap_percent_only_changed_prices=[x['price'] for x in r['changes'] if x['changed_fields']==['gap_percent']],
        all_checks_passed=r['all_checks_passed'],exact_full_baseline=exact['all_checks_passed'],
        native_geometry_fallback_count=len(r['native_geometry_fallbacks']),all_own_and_native_upstream_fields_identical=r['checks']['all_upstream_fields_exact'])
    all_checks &= r['all_checks_passed'] and exact['all_checks_passed']
    for path in [*map(lambda x:ROOT/x,paths.values()),ROOT/info[case]['raw'],ROOT/info[case]['params']]:bindings[rel(path)]=sha(path)
    # Per-frame report has the complete original code/input dependency hashes.
checks106=[]
for stem in ('reinforcement','clock','chop_end','preference'):
    p=STAGE/(stem+'_checks.json');v=read(p)
    checks106.append(dict(report=rel(p),count=len(v['checks']),all_checks_passed=v['all_checks_passed']))
    bindings[rel(p)]=sha(p)
assert sum(x['count'] for x in checks106)==106
all_checks &= all(x['all_checks_passed'] for x in checks106)
for p in [Path(__file__),OUT/'run_suffix.py',OUT/'run_gates.py',GATES/'summary.json',
    T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json',
    STAGE/'candidate/engine/confirmed_turn_neighbor.py',STAGE/'candidate/engine/held_boundary_priority.py',STAGE/'candidate/engine/level_selection.py']:
    bindings[rel(p)]=sha(p)
result=dict(schema='Aug29_neighbor_complete_bounded_validation_v1',all_checks_passed=bool(all_checks and gate['all_required_checks_passed']),
    scope=dict(complete_selection_suffix=True,full_pipeline_replay=False,discovery_recomputed=False,
        historical_PN_prefix_recomputed=False,own_strength_recomputed=False,native_admission_recomputed=False,
        full_frozen_raw_and_exact_params=True,all_postfilters_included=True,
        missing_native_geometry='Unchanged local level_profile fallback only where raw.structure was absent; original saved native/own reaction and admission evidence reused.',
        snapshots='Prior diagnostic levels subset retained explicitly; complete selected objects and native catalogue refreshed from full actual selected list.',
        full_replay_scope_expansion_requires_new_user_permission=False),
    frames=frames,legacy_controls=dict(count=106,reports=checks106),
    current_gates=dict(count=9,summary=rel(GATES/'summary.json'),checks=gate['checks'],all_required_checks_passed=gate['all_required_checks_passed']),
    J0218=dict(report=rel(GATES/'current/J0218.json'),status=read(GATES/'current/J0218.json')['status']),
    J0242=dict(current=rel(GATES/'current/group_evaluation.json'),historical={case:rel(GATES/case/'J0242.json') for case in ('2026-01-14','2025-12-17')}),
    old_J0240_J0236_guards='Frozen old passes not used as candidate validation. J0240 old historical branch deliberately requires rejection, so source-role assertions need a separate new contract.',
    collateral='Jan14 105998 loses spacing against107432.6. Other rejected rows may change stronger_price/reason/gap_percent; complete per-row field lists retained in each report. Gap-only floating changes are recorded without claiming semantic change.',
    earlier_attempts=dict(results_current='aborted: missing raw.structure before trial; empty folder',results_current_v2='pre-final-helper current pass, superseded',results_historical='first historical runs failed only source immutability after helper editing; superseded by final_*',gates='Initial derived gate producer omitted sibling verification.json; original failed input validations retained. gates_final uses the exact same bound producer report copied to verification.json and both hashed in manifest; existing gates unchanged.'),
    source_hashes=bindings,full_input_and_code_dependency_hashes='Each frames[case].paths.report source_hashes; all checked again during this consolidation.')
save(OUT/'final_report.json',result)
plan=read(OUT/'plan.json');plan['status']='final_bounded_validation_completed';plan['final_report']='final_report.json'
plan['full_replay_future_requirement']='A complete provenance-bound cache for every main and late prefix plus verified clean params/input compatibility, or expanding the engineering scope to the existing PN recomputation. Existing user authorization covers necessary checks; this is not a new permission requirement.'
save(OUT/'plan.json',plan)
save(OUT/'manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json'})
print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],frames={k:[v['selected_before'],v['selected_after']] for k,v in frames.items()},report=rel(OUT/'final_report.json')),ensure_ascii=False))
