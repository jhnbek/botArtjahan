"""Check a saved experiment on an identical closed prefix with poisoned future."""
from pathlib import Path
from collections import Counter
import cProfile
import hashlib
import importlib
import json
import sys
import time

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(OUT))
package=sys.argv[1] if len(sys.argv)>1 else 'candidate'
result_folder=OUT if package=='candidate' else OUT/'merge_experiment'
report=result_folder/'replay_verification.json'
if report.exists():raise FileExistsError(report)
snapshot=importlib.import_module(package+'.snapshot')
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
original=read(result_folder/'snapshot.json')
rows=read(OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
DAY=86400000
cutoff=original['as_of_ms']
closed=[r for r in rows if r['open_time_ms']+DAY<=cutoff]
future=dict(open_time_ms=(cutoff//DAY+1)*DAY,open=None,high='poison',low=-100,close=float('nan'))
timer=time.perf_counter();profiler=cProfile.Profile();profiler.enable()
try:replay=snapshot.discover_author_daily_levels(closed+[future],cutoff)
finally:profiler.disable()
assert replay==original,'closed_prefix_or_unobserved_future_changed_result'
forbidden=[];calls=Counter()
for entry in profiler.getstats():
    code=entry.code
    if isinstance(code,str):continue
    filename=code.co_filename.replace('\\','/')
    if '/knowledge_bot/' not in filename and '/btc_origin_fix_20261009/' not in filename:continue
    name=code.co_name;calls[name]+=entry.callcount
    if name in {'avg_range','penetration_limit','is_paranormal_body'} or ('/knowledge_bot/' in filename and name in {'atr_at','atr_series','true_range','true_ranges'}):
        forbidden.append([filename,name])
assert not forbidden,forbidden
assert calls['closed_author_atr']>0
protected=read(OUT/'build_manifest.json')['protected_sha256']
for name,digest in protected.items():assert sha(ROOT/name)==digest,name
report.write_text(json.dumps(dict(all_checks_passed=True,
    whole_snapshot_prefix_equal=True,future_poison_ignored=True,forbidden_legacy_calls=forbidden,
    author_atr_calls=calls['closed_author_atr'],closed_D1_count=len(closed),
    snapshot_sha256=sha(result_folder/'snapshot.json'),
    code_sha256={p.relative_to(OUT).as_posix():sha(p) for p in (OUT/package).rglob('*.py')},
    protected_files_unchanged=len(protected),runtime_seconds=time.perf_counter()-timer),indent=2)+'\n','utf-8')
print(report.read_text('utf-8'))
