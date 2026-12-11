"""Independent actual selector availability check at one earlier closed cutoff."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import sys
from time import monotonic

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
C = OUT/'candidate_march'
sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014')]
name = '_independent_closed_apr13'
spec = importlib.util.spec_from_file_location(name, C/'__init__.py', submodule_search_locations=[str(C)])
pkg = importlib.util.module_from_spec(spec)
sys.modules[name] = pkg
spec.loader.exec_module(pkg)
snapshot = importlib.import_module(name+'.snapshot')


def main():
    start = monotonic()
    cutoff = int(datetime(2026,4,14,tzinfo=timezone.utc).timestamp()*1000)
    raw = json.loads(RAW.read_text(encoding='utf-8'))['bars']
    prefix = [r for r in raw if r['open_time_ms'] + 86_400_000 <= cutoff]
    actual = snapshot.discover_author_daily_levels(prefix, cutoff)
    rows = {r['price']:r for r in actual['selection_audit']}
    march = rows.get(74900.)
    report = dict(schema='independent_actual_March_role_closed_prefix_v1',
        cutoff_ms=cutoff,cutoff_UTC='2026-04-14T00:00:00Z',
        actual_snapshot_called=True,full_selector_called=True,
        prefix_bars=len(prefix),last_input_open_ms=prefix[-1]['open_time_ms'],
        all_input_closed=all(r['open_time_ms']+86_400_000<=cutoff for r in prefix),
        snapshot_closed_D1_count=actual['closed_D1_count'],
        selected_count=sum(r['decision']=='kept' for r in rows.values()),
        candidate_count=len(rows),march_row=march,
        march_selected=bool(march and march['decision']=='kept'),
        march_own_channel_role=bool(march and march.get('own_channel_origin_evidence')),
        no_earliest_availability_claim=True,not_a_current_result_replacement=True,
        elapsed_seconds=monotonic()-start,
        checked_bindings={str(p.relative_to(ROOT)).replace('\\','/'):
            hashlib.sha256(p.read_bytes()).hexdigest() for p in [RAW,*C.rglob('*.py')]})
    (OUT/'independent_prefix_apr13.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('march_row','checked_bindings')},indent=2),flush=True)


if __name__=='__main__':main()
