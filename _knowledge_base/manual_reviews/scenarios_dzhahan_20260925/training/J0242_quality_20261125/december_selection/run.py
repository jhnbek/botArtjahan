"""Fresh full selection on exact frozen inputs; no independent pool discovery.

Run two independent processes: python -B run.py --variant baseline|trial.
Internal historical PN attribution remains enabled and is only observed.
"""
from pathlib import Path
from copy import deepcopy
from dataclasses import asdict, fields
from datetime import datetime, timezone
import argparse, ast, hashlib, importlib, importlib.util, inspect, json
import subprocess, sys, time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
DAY = 86400000
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
FROZEN = T / 'level_group_coverage_20261123/historical_availability/2025-12-17'
CAPTURE = T / 'channel_boundary_strength_20261123/experiments/candidate_own_compare/2025-12-17'
BASE = T / 'chop_contact_reinforcement_20261124/candidate'
TRIAL = STAGE / 'candidate'

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.resolve().relative_to(ROOT).as_posix()
def digest(x): return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()
def save(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
def now(): return datetime.now(timezone.utc).isoformat()

def package(path, name):
    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
    spec = importlib.util.spec_from_file_location(name, path/'__init__.py', submodule_search_locations=[str(path)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    # Match the normal research package bootstrap, including author-scale setup.
    for key in ('snapshot', 'engine.level_discovery', 'engine.level_selection'):
        importlib.import_module(name + '.' + key)
    return importlib.import_module(name+'.engine.level_discovery'), importlib.import_module(name+'.engine.level_selection')

def params_from_dict(d, values):
    values = deepcopy(values)
    for key in ('excluded_level_prices', 'excluded_contacts', 'automatic_origin_exclusions'):
        values[key] = tuple(tuple(v) if isinstance(v, list) else v for v in values[key])
    for key in ('automatic_origin_events', 'research_PN_lineage_origins', 'own_current_leg_evidence'):
        values[key] = tuple(values[key])
    return d.DiscoveryParams(**values)

def refresh_catalog(snapshot, selected, full, offset):
    # Execute only the existing pure metadata helper, never validator top-level code.
    source = STAGE/'validate_replays.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    node = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == 'refresh_native_catalog')
    namespace = dict(deepcopy=deepcopy, datetime=datetime, hashlib=hashlib, json=json)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
    return namespace['refresh_native_catalog'](snapshot, selected, full, offset)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--variant', choices=('baseline', 'trial'), required=True)
    args = parser.parse_args()
    folder = OUT/'2025-12-17'/args.variant
    folder.mkdir(parents=True, exist_ok=True)
    assert not (folder/'verification.json').exists(), 'Do not overwrite a completed run.'
    candidate = BASE if args.variant == 'baseline' else TRIAL
    raw, original, captured = read(FROZEN/'preselection.json'), read(FROZEN/'snapshot.json'), read(CAPTURE/'selection_params.json')
    capture_verification = read(CAPTURE/'verification.json')
    assert capture_verification['all_checks_passed'] and capture_verification['checks']['raw_geometry_exact']
    assert raw == read(CAPTURE/'preselection.json'), 'Captured params must correspond to the exact raw pool.'
    for path, value in capture_verification['source_hashes'].items():
        assert sha(ROOT/path) == value, path
    offset = captured['working_offset']
    assert offset == 0
    full = [b for b in read(MARKET)['bars'] if b['open_time_ms'] + DAY <= original['as_of_ms']]
    assert len(raw) == 503 and len(full) == original['closed_D1_count'] == 421
    assert full[-1]['open_time_ms'] + DAY == original['as_of_ms']
    inputs = [Path(__file__), MARKET, STAGE/'validate_replays.py',
        FROZEN/'preselection.json', FROZEN/'snapshot.json', FROZEN/'verification.json',
        CAPTURE/'preselection.json', CAPTURE/'selection_params.json', CAPTURE/'verification.json',
        T/'channel_boundary_strength_20261123/run_experiment.py',
        T/'author_90422_rejection_20261123/params_adapter.py',
        T/'author_90597_rejection_20261120/group_review/evaluate.py']
    inputs += list(BASE.rglob('*.py')) + list(TRIAL.rglob('*.py'))
    inputs += list((T/'level_chop_context_20261014').glob('*.py')) + list((T/'level_causal_lineage_20261014').glob('*.py'))
    hashes = {rel(p): sha(p) for p in inputs}
    name = 'december_full_' + args.variant
    d, selector = package(candidate, name)
    params = params_from_dict(d, captured['params'])
    assert json.loads(json.dumps(asdict(params))) == captured['params']
    assert params.working_selection and params.working_breakout_attribution
    allowed = {f.name for f in fields(d.Level)}
    assert all(set(row) <= allowed for row in raw)
    levels = [d.Level(**deepcopy(row)) for row in raw]
    bars = [d.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0) for b in full]
    # Observation only: original builder, params and output are untouched.
    pn = importlib.import_module(name+'.engine.historical_PN_context')
    builder = pn.build_historical_PN_context
    signature = inspect.signature(builder)
    pn_calls = []
    def observed_builder(*a, **kw):
        bound = signature.bind(*a, **kw).arguments
        local = bound['local_bars']; supplied = bound['full_bars']
        cutoff = local[-1].open_time + DAY if local else None
        closed = [b for b in supplied if cutoff is not None and b.open_time + DAY <= cutoff]
        item = dict(call_number=len(pn_calls)+1, supplied_count=len(supplied), local_count=len(local),
            full_closed_count=len(closed), first_open_ms=closed[0].open_time if closed else None,
            last_open_ms=closed[-1].open_time if closed else None, closed_cutoff_ms=cutoff,
            history_start_index=bound['history']['start_index'],
            params_sha256=digest(asdict(bound['params'])), input_bars_sha256=digest([asdict(b) for b in supplied]),
            within_run_cutoff=cutoff is not None and cutoff <= original['as_of_ms'])
        pn_calls.append(item); started=time.perf_counter()
        try:
            result=builder(*a, **kw)
            item['status']='completed'; item['diagnostics']=result.get('diagnostics')
            return result
        except Exception as exc:
            item['status']='error';item['error']=repr(exc);raise
        finally:
            item['seconds']=time.perf_counter()-started
            save(folder/'pn_calls.json', pn_calls)
    pn.build_historical_PN_context = observed_builder
    binding = dict(schema='exact_frozen_full_selection_inputs_v1', date='2025-12-17', variant=args.variant,
        candidate=rel(candidate), raw=rel(FROZEN/'preselection.json'), full_market=rel(MARKET),
        frozen_snapshot=rel(FROZEN/'snapshot.json'), exact_params=rel(CAPTURE/'selection_params.json'),
        params_capture_producer=rel(T/'channel_boundary_strength_20261123/run_experiment.py'),
        params_capture_raw_exact=True, raw_count=len(raw), full_closed_count=len(full), working_offset=offset,
        supplied_history_index_coordinates=True, as_of_ms=original['as_of_ms'],
        started_at=now(), source_hashes=hashes, standalone_discovery_runs=0,
        internal_PN_policy='normal closed-prefix attribution, observed without caching or substitution')
    save(folder/'input_bindings.json', binding)
    print(json.dumps(dict(status='started', variant=args.variant, at=binding['started_at'], raw=len(raw), bars=len(bars))), flush=True)
    audit=[]; attribution={}; started=time.perf_counter()
    selected=selector.select_working_levels(bars, levels, params, audit=audit,
        full_bars=bars, working_offset=offset, attribution_audit=attribution)
    seconds=time.perf_counter()-started
    selected=[asdict(x) for x in selected]
    save(folder/'selection_audit.json',audit);save(folder/'attribution.json',attribution)
    save(folder/'selected_levels.json',selected)
    save(folder/'working_selection.json',[dict(price=x['price'],bsu_index=x['bsu_index'],bsu_time=x['bsu_time']) for x in selected])
    snapshot=deepcopy(original)
    snapshot['levels']=selected;snapshot['selection_audit']=audit;snapshot['breakout_attribution']=attribution
    catalog=refresh_catalog(snapshot,selected,full,offset)
    save(folder/'catalogue_review.json',catalog)
    snapshot['research_replay_provenance']=dict(schema='frozen_discovery_fresh_full_selection_v1',
        frozen_discovery_snapshot=rel(FROZEN/'snapshot.json'), frozen_raw_pool=rel(FROZEN/'preselection.json'),
        fresh_selection_candidate=rel(candidate), fresh_selection_script=rel(Path(__file__)),
        fresh_full_selector=True,standalone_discovery_recomputed=False,internal_PN_recomputed=True,
        input_bindings=rel(folder/'input_bindings.json'), display_scope='complete fresh selected objects',
        frozen_proof_certificates_preserved=True,derived_native_selection_metadata_refreshed=True)
    save(folder/'snapshot.json',snapshot)
    checks=dict(exact_params_raw_binding=True, full_closed_prefix=True, working_offset_zero=True,
        all_candidates_audited=len(audit)==len(raw),audit_prices_same={x['price'] for x in audit}=={x['price'] for x in raw},
        selected_exactly_kept={x['price'] for x in selected}=={x['price'] for x in audit if x['decision']=='kept'},
        internal_PN_called=bool(pn_calls), internal_PN_all_closed=all(x['within_run_cutoff'] and x['status']=='completed' for x in pn_calls),
        proof_certificates_unchanged=catalog['proof_certificates_pending_and_enumeration_unchanged'],
        sources_unchanged=all(sha(ROOT/path)==h for path,h in hashes.items()))
    report=dict(schema='frozen_discovery_fresh_full_selection_v1',date='2025-12-17',variant=args.variant,
        all_checks_passed=all(checks.values()),checks=checks,source_hashes=hashes,
        input_bindings=rel(folder/'input_bindings.json'),started_at=binding['started_at'],finished_at=now(),seconds=seconds,
        candidate_count=len(raw),working_count=len(selected),standalone_discovery_runs=0,
        internal_PN_call_count=len(pn_calls),PN_accounting=rel(folder/'pn_calls.json'),
        internal_PN_closed_counts=sorted({x['full_closed_count'] for x in pn_calls}),
        no_attribution_disabled_or_substituted=True, no_cross_run_cache=True)
    save(folder/'verification.json',report)
    gate=T/'author_90597_rejection_20261120/group_review/evaluate.py'
    command=[sys.executable,'-X','utf8','-B',str(gate),'--snapshot',str(folder/'snapshot.json'),'--output',str(folder/'J0242_evaluation.json')]
    result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    save(folder/'gate_run.json',dict(command=command,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
    print(json.dumps(dict(status='completed',variant=args.variant,seconds=seconds,working=len(selected),pn_calls=len(pn_calls),gate_exit_code=result.returncode,checks=checks)),flush=True)

if __name__=='__main__': main()
