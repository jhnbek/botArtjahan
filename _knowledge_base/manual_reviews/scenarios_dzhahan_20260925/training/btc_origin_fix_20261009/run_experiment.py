"""New frozen experiment only; never runs or overwrites old-stage builders."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T = OUT.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(OUT))
from candidate.snapshot import discover_author_daily_levels
from candidate.engine import level_selection

def read(path): return json.loads(path.read_text('utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path, data):
    if path.exists(): raise FileExistsError(path)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf-8')

def main():
    start = time.perf_counter()
    manifest = read(OUT/'build_manifest.json')
    for key in ('source_sha256','protected_sha256'):
        for name, value in manifest[key].items():
            assert sha(ROOT/name) == value, ('changed_before',name)
    baseline = read(ROOT/manifest['baseline_snapshot'])
    assert sha(ROOT/manifest['baseline_snapshot']) == manifest['baseline_sha256']
    source = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows = read(source)['bars']
    preselection = []
    selector = level_selection.select_working_levels
    def observe(bars, levels, params, audit=None):
        from dataclasses import asdict
        preselection.extend(asdict(level) for level in levels)
        return selector(bars, levels, params, audit=audit)
    level_selection.select_working_levels = observe
    try:
        after = discover_author_daily_levels(rows, baseline['as_of_ms'])
    finally:
        level_selection.select_working_levels = selector
    write(OUT/'snapshot.json', after)
    write(OUT/'preselection.json', preselection)
    b = {(v['price'],v['bsu_time']):v for v in baseline['selection_audit']}
    a = {(v['price'],v['bsu_time']):v for v in after['selection_audit']}
    changes = []
    for key in sorted(b.keys() | a.keys()):
        old, new = b.get(key), a.get(key)
        if old != new:
            changes.append(dict(price=key[0], bsu_time=key[1], before=old, after=new,
                decision_changed=(old or {}).get('decision')!=(new or {}).get('decision')))
    comparison = dict(before_candidates=len(b),after_candidates=len(a),
        before_kept=[v['price'] for v in b.values() if v['decision']=='kept'],
        after_kept=[v['price'] for v in a.values() if v['decision']=='kept'],
        deltas=changes, runtime_seconds=time.perf_counter()-start,
        parameters_optimized=False, production_promoted=False)
    write(OUT/'comparison.json',comparison)
    for name, value in manifest['protected_sha256'].items():
        assert sha(ROOT/name)==value,('protected_changed',name)
    print(json.dumps({k:v for k,v in comparison.items() if k!='deltas'}),flush=True)
    print(json.dumps([dict(price=x['price'],before=(x['before'] or {}).get('decision'),
        after=(x['after'] or {}).get('decision'),reasons=(x['after'] or {}).get('reasons'))
        for x in changes if x['decision_changed']]),flush=True)

if __name__=='__main__': main()
