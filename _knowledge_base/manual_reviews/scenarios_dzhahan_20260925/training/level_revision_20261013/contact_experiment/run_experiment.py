"""A single isolated full-prefix replay; preserves every old report and engine."""
from pathlib import Path
from dataclasses import asdict
import hashlib
import json
import sys
import time

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
ROOT=next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from contact_candidate.snapshot import discover_author_daily_levels
from contact_candidate.engine import level_selection

def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):
    p=OUT/name
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')

def main():
    started=time.perf_counter();m=read(OUT/'build_manifest.json')
    for k in ('source_sha256','production_sha256'):
        for name,saved in m[k].items():assert sha(ROOT/name)==saved,name
    baseline=read(ROOT/m['baseline_snapshot'])
    assert sha(ROOT/m['baseline_snapshot'])==m['baseline_snapshot_sha256']
    code={str(p.relative_to(ROOT)).replace('\\','/'):sha(p)
          for p in (STAGE/'contact_candidate').rglob('*.py')}
    preselection=[];original=level_selection.select_working_levels
    def capture(bars,levels,params,audit=None):
        preselection.extend(asdict(level) for level in levels)
        return original(bars,levels,params,audit=audit)
    level_selection.select_working_levels=capture
    try:
        snapshot=discover_author_daily_levels(read(ROOT/m['source_snapshot'])['bars'],baseline['as_of_ms'])
    finally:level_selection.select_working_levels=original
    write('snapshot.json',snapshot);write('preselection.json',preselection)
    before={(v['price'],v['bsu_time']):v for v in baseline['selection_audit']}
    after={(v['price'],v['bsu_time']):v for v in snapshot['selection_audit']}
    changes=[]
    for key in sorted(before.keys()|after.keys()):
        old,new=before.get(key),after.get(key)
        if old!=new:
            changes.append(dict(price=key[0],bsu_time=key[1],before=old,after=new,
                decision_changed=(old or {}).get('decision')!=(new or {}).get('decision')))
    result=dict(before_candidates=len(before),after_candidates=len(after),
        before_kept=[v['price'] for v in before.values() if v['decision']=='kept'],
        after_kept=[v['price'] for v in after.values() if v['decision']=='kept'],
        deltas=changes,seconds=time.perf_counter()-started,production_promoted=False,
        parameters_optimized=False,no_teacher_inputs=True)
    write('comparison.json',result)
    for k in ('source_sha256','production_sha256'):
        for name,saved in m[k].items():assert sha(ROOT/name)==saved,name
    for name,saved in code.items():assert sha(ROOT/name)==saved,name
    write('replay_verification.json',dict(all_checks_passed=True,
        code_sha256=code,source_sha256=m['source_sha256'],
        source_snapshot_sha256=sha(ROOT/m['source_snapshot']),
        baseline_sha256=m['baseline_snapshot_sha256'],
        production_files_unchanged=len(m['production_sha256']),
        artifacts_sha256={n:sha(OUT/n) for n in ('snapshot.json','preselection.json','comparison.json')},
        no_teacher_inputs=True,production_promoted=False))
    print(json.dumps({k:v for k,v in result.items() if k!='deltas'}),flush=True)
    print(json.dumps([dict(price=v['price'],before=(v['before'] or {}).get('decision'),
        after=(v['after'] or {}).get('decision'),reasons=(v['after'] or {}).get('reasons'))
        for v in changes if v['decision_changed']]),flush=True)

if __name__=='__main__':main()
