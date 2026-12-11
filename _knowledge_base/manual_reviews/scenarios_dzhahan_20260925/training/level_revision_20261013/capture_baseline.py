"""Bind complete baseline types/contact evidence without changing its snapshot."""
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = OUT.parent/'btc_levels_resume_20261009'
sys.path[:0] = [str(BASE), str(ROOT)]
from candidate.snapshot import discover_author_daily_levels
from candidate.engine import level_selection

def main():
    dest = OUT/'baseline_details'
    dest.mkdir(exist_ok=False)
    before = json.loads((BASE/'candidate/PN_snapshot.json').read_text('utf8'))
    source = OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows = json.loads(source.read_text('utf8'))['bars']
    pre = []
    original = level_selection.select_working_levels
    def observe(bars, levels, params, audit=None):
        pre.extend(asdict(v) for v in levels)
        return original(bars, levels, params, audit=audit)
    level_selection.select_working_levels = observe
    start = time.perf_counter()
    try:
        after = discover_author_daily_levels(rows, before['as_of_ms'])
    finally:
        level_selection.select_working_levels = original
    assert before == after, 'baseline_not_reproduced'
    for name, value in [('preselection.json', pre), ('verification.json', dict(
            exact_baseline_reproduced=True, candidates=len(pre),
            elapsed_seconds=time.perf_counter()-start,
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            baseline_sha256=hashlib.sha256((BASE/'candidate/PN_snapshot.json').read_bytes()).hexdigest()))]:
        (dest/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', 'utf8')
    print('Baseline reproduced exactly; complete type and contact detail captured.', flush=True)

if __name__ == '__main__':
    main()
