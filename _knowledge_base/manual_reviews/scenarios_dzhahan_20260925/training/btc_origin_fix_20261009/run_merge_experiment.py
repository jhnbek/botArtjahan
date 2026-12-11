"""Bounded isolated experiment B. No target prices or active-state writes."""
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p / 'knowledge_bot').is_dir())
OUT = STAGE / 'merge_experiment'
MANIFEST = STAGE / 'merge_candidate/build_manifest.json'
sys.dont_write_bytecode = True


def read(path):
    return json.loads(path.read_text('utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def write(path, value):
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+'\n', 'utf-8')


def validate(manifest):
    for key in ('source_sha256', 'protected_sha256', 'candidate_sha256'):
        for name, expected in manifest[key].items():
            assert sha(ROOT / name) == expected, (key, name)


def worker():
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(STAGE))
    from merge_candidate.snapshot import discover_author_daily_levels
    from merge_candidate.engine import level_selection
    start = time.perf_counter()
    manifest = read(MANIFEST)
    validate(manifest)
    baseline = read(ROOT / manifest['baseline_snapshot'])
    source = STAGE.parent / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows = read(source)['bars']
    write(OUT / 'run_inputs.json', dict(source=rel(source), source_sha256=sha(source),
        as_of_ms=baseline['as_of_ms'], raw_rows=len(rows),
        manifest_sha256=sha(MANIFEST), script_sha256=sha(Path(__file__)),
        source_sha256_before=manifest['source_sha256'],
        candidate_sha256_before=manifest['candidate_sha256'],
        protected_sha256_before=manifest['protected_sha256']))
    preselection = []
    select = level_selection.select_working_levels
    def observe(bars, levels, params, audit=None):
        preselection.extend(asdict(level) for level in levels)
        print(json.dumps(dict(stage='working_selection', candidates=len(levels),
            elapsed_seconds=time.perf_counter()-start)), flush=True)
        return select(bars, levels, params, audit=audit)
    level_selection.select_working_levels = observe
    print(json.dumps(dict(stage='discovery_started', as_of_ms=baseline['as_of_ms'])), flush=True)
    try:
        current = discover_author_daily_levels(rows, baseline['as_of_ms'])
    finally:
        level_selection.select_working_levels = select
    validate(manifest)
    old = {(x['price'], x['bsu_time']): x for x in baseline['selection_audit']}
    new = {(x['price'], x['bsu_time']): x for x in current['selection_audit']}
    deltas = []
    for key in sorted(old.keys() | new.keys()):
        before, after = old.get(key), new.get(key)
        if before != after:
            deltas.append(dict(price=key[0], bsu_time=key[1], before=before, after=after,
                decision_changed=(before or {}).get('decision') != (after or {}).get('decision')))
    write(OUT / 'snapshot.json', current)
    write(OUT / 'preselection.json', preselection)
    result = dict(before_candidates=len(old), after_candidates=len(new),
        before_kept=[x['price'] for x in old.values() if x['decision']=='kept'],
        after_kept=[x['price'] for x in new.values() if x['decision']=='kept'],
        changed_records=len(deltas), changed_decisions=sum(x['decision_changed'] for x in deltas),
        deltas=deltas, elapsed_seconds=time.perf_counter()-start,
        parameters_optimized=False, no_teacher_price_inputs=True,
        production_promoted=False, candidate_only=True)
    write(OUT / 'comparison.json', result)
    write(OUT / 'verification.json', dict(all_checks_passed=True,
        source_unchanged=True, candidate_unchanged=True, active_runtime_unchanged=True,
        frozen_experiment_A_unchanged=True, original_60bar_context_unchanged=True,
        same_as_of_and_raw_source_as_baseline=True,
        source_sha256_after={p: sha(ROOT/p) for p in manifest['source_sha256']},
        candidate_sha256_after={p: sha(ROOT/p) for p in manifest['candidate_sha256']},
        protected_sha256_after={p: sha(ROOT/p) for p in manifest['protected_sha256']},
        output_sha256={p.name: sha(p) for p in OUT.glob('*.json')},
        elapsed_seconds=time.perf_counter()-start,
        limitations=['Single closed-data snapshot; no new quality thresholds authorized.',
            'No full-history causality replay or performance optimization in this bounded experiment.']))
    print(json.dumps({k: v for k, v in result.items() if k != 'deltas'}), flush=True)


def main():
    if '--worker' in sys.argv:
        worker()
        return
    OUT.mkdir(exist_ok=False)
    start = time.perf_counter()
    with (OUT / 'run.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', str(Path(__file__)), '--worker'],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        try:
            code = process.wait(timeout=60)
            status = 'completed' if code == 0 else 'failed'
        except subprocess.TimeoutExpired:
            process.terminate()
            code = process.wait(timeout=10)
            status = 'stopped_at_parent_60_second_budget'
    write(OUT / 'process_status.json', dict(status=status, exit_code=code,
        wall_seconds=time.perf_counter()-start, snapshot_complete=(OUT/'verification.json').exists(),
        production_promoted=False))
    print((OUT / 'run.log').read_text('utf-8'), end='')
    print(json.dumps(read(OUT / 'process_status.json')))
    if status != 'completed':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
