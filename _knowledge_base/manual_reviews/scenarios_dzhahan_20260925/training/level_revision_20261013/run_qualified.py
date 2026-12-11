"""One fresh closed-snapshot research run; label prices never enter discovery."""
from pathlib import Path
from dataclasses import asdict
import hashlib
import json
import sys
import time
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(OUT))
from qualified_candidate.snapshot import discover_author_daily_levels
from qualified_candidate.engine import level_selection
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,v):
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def main():
    dest=OUT/'qualified_experiment';dest.mkdir(exist_ok=True)
    baseline=read(OUT.parent/'btc_levels_resume_20261009/candidate/PN_snapshot.json')
    manifest=read(OUT/'origin_manifest.json')
    for key in ['source_sha256','protected_sha256']:
        for path,digest in manifest[key].items():assert sha(ROOT/path)==digest,path
    rows=read(OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    pre=[];select=level_selection.select_working_levels
    def observe(bars,levels,params,audit=None):
        pre.extend(asdict(v) for v in levels)
        return select(bars,levels,params,audit=audit)
    level_selection.select_working_levels=observe
    start=time.perf_counter()
    try:current=discover_author_daily_levels(rows,baseline['as_of_ms'])
    finally:level_selection.select_working_levels=select
    write(dest/'snapshot.json',current);write(dest/'preselection.json',pre)
    old={(v['price'],v['bsu_time']):v for v in baseline['selection_audit']}
    new={(v['price'],v['bsu_time']):v for v in current['selection_audit']}
    deltas=[dict(price=k[0],bsu_time=k[1],before=old.get(k),after=new.get(k))
            for k in sorted(old.keys()|new.keys()) if old.get(k)!=new.get(k)]
    report=dict(before_candidates=len(old),after_candidates=len(new),
        before_kept=[v['price'] for v in old.values() if v['decision']=='kept'],
        after_kept=[v['price'] for v in new.values() if v['decision']=='kept'],
        deltas=deltas,seconds=time.perf_counter()-start,production_promoted=False)
    write(dest/'comparison.json',report)
    write(dest/'code_binding.json',{p.relative_to(OUT).as_posix():sha(p) for p in (OUT/'qualified_candidate').rglob('*.py')})
    print(json.dumps({k:v for k,v in report.items() if k!='deltas'}),flush=True)
if __name__=='__main__':main()
