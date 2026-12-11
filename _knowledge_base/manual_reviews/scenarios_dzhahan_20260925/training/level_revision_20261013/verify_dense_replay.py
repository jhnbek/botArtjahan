"""Exact full-snapshot parity using closed prefix plus invalid unseen future."""
from pathlib import Path
import hashlib
import json
import sys
import time

STAGE=Path(__file__).resolve().parent
ROOT=next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(STAGE)]
from dense_candidate.snapshot import discover_author_daily_levels
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

output=STAGE/'dense_experiment/replay_verification.json'
if output.exists():raise FileExistsError(output)
manifest=read(STAGE/'dense_candidate/build_manifest.json')
for key in ('source_sha256','candidate_sha256','protected_sha256'):
    for name,value in manifest[key].items():assert sha(ROOT/name)==value,name
snapshot=read(STAGE/'dense_experiment/snapshot.json')
source=STAGE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
rows=read(source)['bars'];cutoff=snapshot['as_of_ms'];DAY=86400000
closed=[r for r in rows if r['open_time_ms']+DAY<=cutoff]
future=dict(open_time_ms=(cutoff//DAY+1)*DAY,open=None,high='unobserved_poison',low=-1,close=float('nan'))
start=time.perf_counter()
replayed=discover_author_daily_levels(closed+[future],cutoff)
assert replayed==snapshot,'closed_prefix_or_future_poison_changed_snapshot'
for key in ('source_sha256','candidate_sha256','protected_sha256'):
    for name,value in manifest[key].items():assert sha(ROOT/name)==value,name
report=dict(all_checks_passed=True,closed_prefix_and_future_poison_exact_snapshot_equal=True,
    closed_D1_count=len(closed),elapsed_seconds=time.perf_counter()-start,
    snapshot_sha256=sha(STAGE/'dense_experiment/snapshot.json'),
    source_sha256=sha(source),candidate_sha256=manifest['candidate_sha256'],
    frozen_sources_and_active_code_unchanged=True,production_promoted=False)
output.write_text(json.dumps(report,indent=2)+'\n','utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='candidate_sha256'}))
