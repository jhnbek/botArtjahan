"""Fresh Dec25 complete public API trial; explicit measured-runtime baseline qualification. No cached or substituted engine results.

Run baseline first, then trial. The observer only records selector inputs and
outputs, and calls the original selector without changing its arguments.
"""
from pathlib import Path
from dataclasses import asdict, is_dataclass
import argparse
import hashlib
import importlib
import importlib.util
import json
import os
import sys
import threading
import time
import traceback

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
T = STAGE.parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
CAPTURE = STAGE / 'capture'
REFERENCE = T / 'level_group_coverage_20261123/historical_availability/2025-12-25'
ASOF = 1766620800000
DAY = 86400000
ORIGINAL_RUNNER_SHA256 = 'd5b99f272e2e4a365dfed20d4e35192e4a042f2d0f6725a00eeb1afe24e5372e'
CANDIDATES = {
    'baseline': T / 'author_90422_rejection_20261123/candidate',
    'trial': T / 'author_Aug29_neighbor_20261127/candidate',
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.resolve().relative_to(ROOT).as_posix()


def normal(value):
    if is_dataclass(value):
        return normal(asdict(value))
    if isinstance(value, dict):
        return {str(k): normal(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [normal(v) for v in value]
    return value


def first_diff(left, right, limit=80):
    differences = []

    def visit(a, b, path):
        if a == b or len(differences) >= limit:
            return
        if isinstance(a, dict) and isinstance(b, dict):
            for key in sorted(a.keys() | b.keys()):
                if len(differences) >= limit:
                    break
                if key not in a or key not in b:
                    differences.append({'path': path + '.' + key, 'missing': 'actual' if key not in a else 'reference'})
                else:
                    visit(a[key], b[key], path + '.' + key)
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                differences.append({'path': path, 'actual_length': len(a), 'reference_length': len(b)})
            for n, (x, y) in enumerate(zip(a, b)):
                if len(differences) >= limit:
                    break
                visit(x, y, f'{path}[{n}]')
        else:
            differences.append({'path': path, 'actual': a, 'reference': b})

    visit(left, right, '$')
    return differences


def identity(row):
    return (row['bsu_index'], row['bsu_time'], row['price'])


def compare_rows(actual, reference):
    aa = {identity(x): x for x in actual}
    bb = {identity(x): x for x in reference}
    keys = sorted(aa.keys() | bb.keys())
    return {
        'actual_count': len(actual), 'reference_count': len(reference),
        'actual_identity_unique': len(aa) == len(actual),
        'reference_identity_unique': len(bb) == len(reference),
        'ordered_exact': actual == reference,
        'added': [list(k) for k in keys if k not in bb],
        'removed': [list(k) for k in keys if k not in aa],
        'changed': [{'identity': list(k), 'changed_top_level_fields': sorted(f for f in aa[k].keys() | bb[k].keys() if aa[k].get(f) != bb[k].get(f))}
                    for k in keys if k in aa and k in bb and aa[k] != bb[k]],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--case', choices=('trial',), default='trial')
    args = parser.parse_args()
    out = HERE / args.case
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / 'report.json').exists(), 'Completed output directory is immutable'
    candidate = CANDIDATES[args.case]

    def save(name, value):
        path = out / name
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    capture_report = read(CAPTURE / 'verification_final.json')
    assert capture_report['all_checks_passed'], 'Capture must finish with all checks passing'
    assert capture_report['raw_count'] == 514 and capture_report['closed_D1_count'] == 429
    capture_manifest = read(CAPTURE / 'manifest.json')
    assert all(sha(CAPTURE / path) == digest for path, digest in capture_manifest.items()), 'Capture manifest mismatch'
    assert all(sha(ROOT / path) == digest for path, digest in capture_report['source_hashes'].items())
    if args.case == 'trial':
        baseline_report = read(HERE / 'baseline/report.json')
        baseline_verification = read(HERE / 'baseline_verification.json')
        assert baseline_verification['all_checks_passed'], 'PN-runtime-only exact baseline verification is required'
        assert baseline_verification['ignored_comparison_leaf_only'] == ['breakout_attribution', 'late_ordinary_contacts', 'stats', 'PN_seconds']
        assert baseline_verification['full_snapshot_engine_evidence_equality_excluding_exact_runtime_diagnostic']
        assert baseline_report['checks']['full_audit_exact_to_frozen']
        assert baseline_report['checks']['full_public_level_objects_exact_to_frozen']
        assert all(sha(ROOT / path) == digest for path, digest in baseline_verification['source_hashes'].items())
        assert all(sha(HERE / 'baseline' / path) == digest for path, digest in read(HERE / 'baseline/manifest.json').items())
        assert sha(HERE / 'run_public.py') == ORIGINAL_RUNNER_SHA256

    bars = read(CAPTURE / 'closed_bars.json')
    assert len(bars) == 429 and bars[-1]['open_time_ms'] + DAY == ASOF
    assert all(x['open_time_ms'] + DAY <= ASOF for x in bars)
    assert all(b['open_time_ms'] - a['open_time_ms'] == DAY for a, b in zip(bars, bars[1:]))
    capture_raw = read(CAPTURE / 'preselection.json')
    capture_params = read(CAPTURE / 'selection_params.json')
    capture_context = read(CAPTURE / 'selector_context.json')
    expected = read(REFERENCE / 'snapshot.json')
    old_verification = read(REFERENCE / 'verification.json')
    assert all(sha(ROOT / path) == digest for path, digest in old_verification['source_hashes'].items())
    bound = [Path(__file__), HERE / 'run_public.py', HERE / 'baseline_verification.json', HERE / 'verify_baseline_timing.py', CAPTURE / 'report.json', CAPTURE / 'verification_final.json', CAPTURE / 'manifest.json',
             CAPTURE / 'closed_bars.json', CAPTURE / 'preselection.json',
             CAPTURE / 'selection_params.json', CAPTURE / 'selector_context.json',
             CAPTURE / 'actual_modules.json', REFERENCE / 'snapshot.json',
             REFERENCE / 'preselection.json', REFERENCE / 'verification.json']
    if args.case == 'trial':
        bound += [HERE / 'baseline/report.json', HERE / 'baseline/snapshot.json', HERE / 'baseline/manifest.json']
    bound += sorted(candidate.rglob('*.py'))
    search_path = [ROOT, T / 'level_chop_context_20261014', T / 'level_causal_lineage_20261014']
    for directory in search_path[1:]:
        bound += sorted(directory.rglob('*.py'))
    source_hashes = {rel(path): sha(path) for path in bound}
    save('input_manifest.json', {'schema': 'full_public_api_closed_input_sources_v1',
         'case': args.case, 'candidate': rel(candidate), 'as_of_ms': ASOF,
         'closed_D1_count': len(bars), 'source_hashes': source_hashes})

    started = time.perf_counter()
    state = {'phase': 'imports', 'case': args.case, 'seconds': 0.0}
    executed = {}
    blocked_writes = []

    def audit_hook(event, values):
        if event == 'exec':
            name = getattr(values[0], 'co_filename', '')
            if name and not name.startswith('<'):
                path = Path(name).resolve()
                if path.is_file() and path.is_relative_to(ROOT):
                    executed.setdefault(rel(path), sha(path))
        elif event == 'open':
            name, mode, flags = values
            writing = (isinstance(mode, str) and any(x in mode for x in 'wax+')) or bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            if writing and isinstance(name, (str, bytes)):
                path = Path(os.fsdecode(name)).resolve()
                if not path.is_relative_to(out):
                    blocked_writes.append(str(path))
                    raise RuntimeError('Full replay forbids writes outside case output: ' + str(path))

    sys.dont_write_bytecode = True
    sys.addaudithook(audit_hook)
    sys.path[:0] = list(map(str, search_path))
    package_name = '_Dec25_fresh_public_' + args.case
    spec = importlib.util.spec_from_file_location(package_name, candidate / '__init__.py', submodule_search_locations=[str(candidate)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[package_name] = package
    spec.loader.exec_module(package)
    api = importlib.import_module(package_name + '.snapshot')
    module = importlib.import_module(package_name + '.engine.level_selection')
    original = module.select_working_levels
    captured = {}
    timing = {}
    checks = {}
    call_count = 0

    def progress(phase=None):
        if phase is not None:
            state['phase'] = phase
        state.update(seconds=round(time.perf_counter() - started, 3), imported_project_sources=len(executed))
        save('progress.json', state)
        print(json.dumps(state), flush=True)

    def observer(local_bars, levels, params, audit=None, **kwargs):
        nonlocal call_count
        call_count += 1
        assert call_count == 1, 'Unexpected additional selector call'
        timing['before_selector_seconds'] = round(time.perf_counter() - started, 3)
        captured['preselection'] = normal([asdict(level) for level in levels])
        captured['selection_params'] = {'params': normal(asdict(params)), 'working_offset': kwargs.get('working_offset')}
        captured['selector_context'] = {'bars': normal(local_bars), 'full_bars': normal(kwargs.get('full_bars')),
              'kwargs': normal({k: v for k, v in kwargs.items() if k != 'full_bars'}), 'audit_argument': normal(audit)}
        for key, value in captured.items():
            save(key + '.json', value)
        checks['selector_context_exact_to_independent_capture'] = captured['selector_context'] == capture_context
        if args.case == 'baseline':
            checks['complete_ordered_raw_exact_to_independent_capture'] = captured['preselection'] == capture_raw
            checks['complete_parameters_exact_to_independent_capture'] = captured['selection_params'] == capture_params
            if not all(checks.values()):
                save('preselection_mismatch.json', {key: first_diff(captured[key], ref) for key, ref in [('preselection', capture_raw), ('selection_params', capture_params), ('selector_context', capture_context)]})
                raise AssertionError('Baseline preselection does not exactly match independent capture')
        progress('full_selector_running')
        then = time.perf_counter()
        selected = original(local_bars, levels, params, audit=audit, **kwargs)
        timing['selector_seconds'] = round(time.perf_counter() - then, 3)
        captured['selector_selected_levels'] = normal([asdict(level) for level in selected])
        save('selector_selected_levels.json', captured['selector_selected_levels'])
        save('selection_audit_at_selector_return.json', normal(audit))
        progress('full_public_tail_running')
        return selected

    module.select_working_levels = observer
    stop = threading.Event()

    def heartbeat():
        while not stop.wait(30):
            progress()

    worker = threading.Thread(target=heartbeat, daemon=True)
    worker.start()
    error = None
    snapshot = None
    progress('full_discovery_and_PN_running')
    try:
        snapshot = normal(api.discover_author_daily_levels(bars, ASOF))
    except BaseException as exc:
        error = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally:
        module.select_working_levels = original
        stop.set()
        worker.join(timeout=5)
    timing['total_api_and_capture_seconds'] = round(time.perf_counter() - started, 3)
    progress('writing_verification' if error is None else 'failed')

    modules = []
    for name, loaded in sorted(sys.modules.items()):
        filename = getattr(loaded, '__file__', None)
        if not filename:
            continue
        path = Path(filename).resolve()
        if path.is_file() and path.is_relative_to(ROOT):
            modules.append({'module': name, 'path': rel(path), 'sha256': sha(path),
                            'before_execution_sha256': executed.get(rel(path)),
                            'inside_candidate': path.is_relative_to(candidate)})
    save('actual_modules.json', {'modules': modules, 'executed_project_sources': executed,
         'source_path_order': list(map(rel, search_path)), 'python_executable': sys.executable,
         'python_version': sys.version, 'platform': sys.platform})
    source_hashes.update(executed)
    checks.update(single_selector_call=call_count == 1, complete_public_call_succeeded=error is None,
        selector_restored=module.select_working_levels is original, no_external_writes=not blocked_writes,
        all_bound_sources_unchanged=all(sha(ROOT / path) == digest for path, digest in source_hashes.items()))
    comparison = {}
    if snapshot is not None:
        save('snapshot.json', snapshot)
        save('selection_audit.json', snapshot['selection_audit'])
        save('selected_levels.json', snapshot['levels'])
        checks.update(only_closed_input=all(x['open_time_ms'] + DAY <= ASOF for x in bars),
            closed_count_exact=snapshot['closed_D1_count'] == len(bars) == 429,
            asof_exact=snapshot['as_of_ms'] == ASOF,
            latest_open_exact=snapshot['last_closed_D1_open'] == bars[-1]['open_time_ms'],
            no_teacher_inputs=snapshot['no_teacher_inputs'] is True,
            trading_disabled=snapshot['automatic_orders_allowed'] is False and snapshot['active_model_connected'] is False,
            captured_raw_count_equals_audit=len(captured['preselection']) == len(snapshot['selection_audit']))
        comparison = {'raw': compare_rows(captured['preselection'], capture_raw),
            'audit': compare_rows(snapshot['selection_audit'], expected['selection_audit']),
            'public_levels': compare_rows(snapshot['levels'], expected['levels']),
            'full_snapshot_exact': snapshot == expected,
            'changed_top_level_snapshot_fields': sorted(k for k in snapshot.keys() | expected.keys() if snapshot.get(k) != expected.get(k)),
            'first_full_snapshot_differences': first_diff(snapshot, expected)}
        if args.case == 'baseline':
            checks.update(full_snapshot_exact_to_frozen=snapshot == expected,
                full_audit_exact_to_frozen=snapshot['selection_audit'] == expected['selection_audit'],
                full_public_level_objects_exact_to_frozen=snapshot['levels'] == expected['levels'])
        save('comparison_to_frozen.json', comparison)
    report = {'schema': 'Dec25_fresh_complete_public_API_replay_v1', 'case': args.case,
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'candidate': rel(candidate), 'as_of_ms': ASOF, 'closed_D1_count': len(bars),
        'raw_count': len(captured.get('preselection', [])),
        'selector_selected_count': len(captured.get('selector_selected_levels', [])),
        'audit_kept_count': sum(x.get('decision') == 'kept' for x in snapshot['selection_audit']) if snapshot else None,
        'public_selected_count': len(snapshot['levels']) if snapshot else None,
        'timing': timing, 'source_hashes': source_hashes,
        'scope': {'full_public_API': True, 'full_discovery_recomputed': True, 'PN_recomputed': True,
          'complete_selector_executed': 'selector_seconds' in timing,
          'own_strength_and_native_admission_recomputed': 'selector_seconds' in timing,
          'complete_postselection_tail_executed': snapshot is not None,
          'frozen_raw_or_params_substituted': False, 'PN_cache_substituted': False,
          'historical_runtime_helper_resolution_proven': False,
          'qualification': 'Fresh resolved helper bytes are bound. Exact baseline replay does not prove all historical sys.modules/import choices.',
          'historical_earliest_trade_admission_proven': False,
          'runtime_or_active_model_changed': False, 'automatic_orders_allowed': False},
        'error': error, 'blocked_external_writes': blocked_writes}
    save('report.json', report)
    save('manifest.json', {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name != 'manifest.json'})
    print(json.dumps({k: report[k] for k in ('case', 'all_checks_passed', 'raw_count', 'selector_selected_count', 'audit_kept_count', 'public_selected_count', 'timing', 'error')}, ensure_ascii=False), flush=True)
    if not report['all_checks_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
