"""Validate the captured input using the producer's actual timestamp fields.

Retains original capture report including its two mixed timestamp-format failures.
No producer, discovery, PN, selector or module code is executed here.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def save(name,v):(OUT/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert not (OUT/'verification_final.json').exists(),'completed corrected verification immutable'
capture=read(OUT/'report.json');contract=read(T/'J0240_J0236_source_roles_20261127/Dec25_parameter_provenance/capture_contract.json')
data=read(OUT/'selector_context.json');source=read(OUT/'closed_bars.json');raw=read(OUT/'preselection.json');cfg=read(OUT/'selection_params.json')
assert set(k for k,v in capture['checks'].items() if not v)=={'local_bars_exact','full_bars_exact'}
assert capture['error'] is None
reference=ROOT/contract['reference_raw'];market=ROOT/contract['closed_daily_source']
expected=[r for r in read(market)['bars'] if r['open_time_ms']+86400000<=1766620800000]
assert source==expected
def market_tuple(row):
    assert type(row['open_time_ms']) is int
    assert int(datetime.fromisoformat(row['open_time'].replace('Z','+00:00')).timestamp()*1000)==row['open_time_ms']
    return row['open_time_ms'],row['open'],row['high'],row['low'],row['close']
def bar_tuple(row):
    assert type(row['open_time']) is int
    assert row['volume']==0.0
    return row['open_time'],row['open'],row['high'],row['low'],row['close']
expected_ohlc=list(map(market_tuple,expected))
checks=dict(capture['checks'])
checks['local_bars_exact']=list(map(bar_tuple,data['bars']))==expected_ohlc
checks['full_bars_exact']=list(map(bar_tuple,data['full_bars']))==expected_ohlc
checks['source_rows_exact_market_closed_prefix']=source==expected
checks['source_dates_and_integer_timestamps_agree']=len(expected_ohlc)==429
checks['complete_ordered_raw_exact']=raw==read(reference) and len(raw)==514
checks['reference_file_sha_exact']=sha(reference)==contract['reference_raw_sha256']
checks['market_file_sha_exact']=sha(market)==contract['closed_daily_source_sha256']
checks['all_original_execution_sources_still_unchanged']=all(sha(ROOT/p)==h for p,h in capture['source_hashes'].items())
mods=read(OUT/'actual_modules.json')
checks['actual_module_paths_and_bytes_still_match']=all(sha(ROOT/r['path'])==r['sha256'] for r in mods['modules'])
paths={r['path'] for r in mods['modules']}
checks['runtime_piercing_dependency_recorded']='knowledge_bot/scenario_author_piercing.py' in paths
checks['old_chop_geometry_dependency_recorded']=any('/level_chop_context_20261014/candidate/engine/level_structure.py' in p for p in paths)
resolved_helpers=[r for r in mods['modules'] if r['module'] in ('chop_context','pn_causal_lineage','own_mirror_foundation')]
checks['loaded_helpers_resolve_in_first_helper_directory']=bool(resolved_helpers) and all('/level_chop_context_20261014/' in r['path'] for r in resolved_helpers)
native=dict(params=cfg['params'],raw=raw,selector_context=data)
tuple_meta=read(OUT/'tuple_paths.json')
for path in tuple_meta['paths']:
    value=native
    for component in path:value=value[component]
    assert isinstance(value,list),path
checks['captured_tuple_paths_reference_real_serialized_containers']=True
bindings=dict(capture['source_hashes'])
for path in [Path(__file__),OUT/'report.json',OUT/'actual_modules.json',OUT/'closed_bars.json',OUT/'preselection.json',OUT/'selection_params.json',OUT/'selector_context.json',OUT/'tuple_paths.json',OUT/'helper_provenance/report.json']:
    bindings[rel(path)]=sha(path)
provenance=read(OUT/'helper_provenance/report.json')
checks['bounded_helper_provenance_sources_unchanged']=all(sha(ROOT/p)==h for p,h in provenance['source_hashes'].items())
result=dict(schema='Dec25_capture_corrected_timestamp_verification_v1',
    status='PASS_EXACT_RAW_REGENERATED_PARAMS_QUALIFIED_HELPER_PROVENANCE' if all(checks.values()) else 'FAIL',
    all_checks_passed=all(checks.values()),checks=checks,as_of_ms=capture['as_of_ms'],closed_D1_count=429,
    raw_count=len(raw),parameter_field_count=len(cfg['params']),working_offset=cfg['working_offset'],seconds=capture['seconds'],
    discovery_recomputed=True,historical_PN_recomputed=True,full_selection_executed=False,
    verification_only_no_new_execution=True,
    correction='Original report compared source ISO open_time to Bar integer open_time. This verifier uses the frozen producer field source.open_time_ms and requires ISO representation agreement. Every captured OHLC and timestamp, source row, raw field and order is checked; no data is changed.',
    historical_helper_resolution_proven=False,
    helper_provenance_qualification=capture['helper_provenance_qualification'],parameter_provenance=capture['parameter_provenance'],
    original_capture_report=rel(OUT/'report.json'),actual_modules=rel(OUT/'actual_modules.json'),helper_provenance=rel(OUT/'helper_provenance/report.json'),
    loaded_named_helpers=[dict(module=r['module'],path=r['path'],sha256=r['sha256']) for r in resolved_helpers],
    own_mirror_helper_imported=any(r['module']=='own_mirror_foundation' for r in mods['modules']),
    superseded_technical_checks=dict(report_json='Mixed ISO/integer timestamp comparison only; all captured data preserved.',verification_json='Timestamp checks pass. Initial extra audit incorrectly required own_mirror_foundation to be imported; actual observed closure proves it was not imported on this capture path. Final check validates the helpers actually loaded rather than assuming an unused dependency.'),
    output_paths=capture['output_paths'],dynamic_parameter_counts={k:len(cfg['params'][k]) for k in ('automatic_origin_events','automatic_origin_exclusions','research_PN_lineage_origins','own_current_leg_evidence')},
    original_checks_preserved_in_original_report=True,source_hashes=bindings)
save('verification_final.json',result)
save('final_manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name not in ('manifest.json','final_manifest.json')})
print(json.dumps({k:result[k] for k in ('status','all_checks_passed','raw_count','parameter_field_count','dynamic_parameter_counts')},ensure_ascii=False))
assert result['all_checks_passed']
