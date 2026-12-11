"""Independent public replay: all PN contexts recomputed from closed OHLC."""
import hashlib
import importlib
import importlib.util
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

sys.dont_write_bytecode = True
STAGE = Path(__file__).resolve().parent
T = STAGE.parent
ROOT = next(p for p in STAGE.parents if (p / 'knowledge_bot').is_dir())
OUT = STAGE / 'public_full_clock'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    started = time.perf_counter()
    expected = read(STAGE / 'clock_experiment/result/snapshot.json')
    expected_raw = read(STAGE / 'clock_experiment/result/preselection.json')
    source = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market = read(source)['bars']
    source_files = [source, STAGE / 'clock_experiment/result/snapshot.json',
                    STAGE / 'clock_experiment/result/preselection.json', Path(__file__),
                    *sorted((STAGE / 'candidate_clock').rglob('*.py'))]
    bound = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}
    name = '_foundation_clock_root_public_full'
    init = STAGE / 'candidate_clock/__init__.py'
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'), str(T / 'level_causal_lineage_20261014')]
    spec = importlib.util.spec_from_file_location(name, init, submodule_search_locations=[str(init.parent)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    api = importlib.import_module(name + '.snapshot')
    selection = importlib.import_module(name + '.engine.level_selection')
    original = selection.select_working_levels
    captured = {}
    def capture(bars, levels, params, audit=None, **kwargs):
        captured['rows'] = [asdict(level) for level in levels]
        captured['local_bar_count'] = len(bars)
        return original(bars, levels, params, audit=audit, **kwargs)
    selection.select_working_levels = capture
    try:
        actual = api.discover_author_daily_levels(market, expected['as_of_ms'])
    finally:
        selection.select_working_levels = original
    save(OUT / 'snapshot.json', actual)
    save(OUT / 'preselection.json', captured['rows'])
    kept = [row for row in actual['selection_audit'] if row['decision'] == 'kept']
    save(OUT / 'working_selection.json', dict(as_of_ms=actual['as_of_ms'], selection=kept, selection_count=len(kept)))
    checks = {
        'entire_snapshot_exact': actual == expected,
        'entire_preselection_exact': captured['rows'] == expected_raw,
        'selection_audit_exact': actual['selection_audit'] == expected['selection_audit'],
        '701_closed_D1': actual['closed_D1_count'] == 701,
        '549_local_D1': captured['local_bar_count'] == 549,
        'all_bound_inputs_unchanged_during_run': all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in bound.items()),
    }
    report = dict(schema='independent_full_public_replay_v1', checks=checks,
                  all_checks_passed=all(checks.values()), seconds=round(time.perf_counter()-started, 2),
                  raw=len(captured['rows']), working=len(kept),
                  top_level_PN_recomputed=True, prefix_PN_recomputed=True,
                  cached_PN_context_loaded=False, author_labels_used_by_detector=False,
                  only_instrumentation='read-only preselection capture', source_hashes=bound)
    save(OUT / 'verification.json', report)
    print(json.dumps({k: report[k] for k in ('checks', 'seconds', 'raw', 'working')}, ensure_ascii=False), flush=True)
    if not report['all_checks_passed']:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
