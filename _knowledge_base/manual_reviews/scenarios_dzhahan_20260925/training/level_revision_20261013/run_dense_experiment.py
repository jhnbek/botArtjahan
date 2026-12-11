"""Same frozen BTC source/cutoff, no price-labelled detector inputs."""
from pathlib import Path
from dataclasses import asdict
import hashlib
import json
import sys
import time

STAGE=Path(__file__).resolve().parent
ROOT=next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
OUT=STAGE/'dense_experiment'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(STAGE)]
from dense_candidate.snapshot import discover_author_daily_levels
from dense_candidate.engine import level_selection

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,d):
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def verify(m):
    for field in ('source_sha256','candidate_sha256','protected_sha256'):
        for name,expected in m[field].items():assert sha(ROOT/name)==expected,(field,name)

def main():
    started=time.perf_counter()
    OUT.mkdir(exist_ok=False)
    manifest=read(STAGE/'dense_candidate/build_manifest.json')
    verify(manifest)
    baseline=read(ROOT/manifest['baseline_snapshot'])
    source=STAGE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows=read(source)['bars']
    write(OUT/'inputs.json',dict(source=str(source.relative_to(ROOT)),sha256=sha(source),
        as_of_ms=baseline['as_of_ms'],manifest_sha256=sha(STAGE/'dense_candidate/build_manifest.json'),
        source_sha256_before=manifest['source_sha256'],candidate_sha256_before=manifest['candidate_sha256']))
    pre=[]
    selector=level_selection.select_working_levels
    def observe(bars,levels,params,audit=None):
        pre.extend(asdict(level) for level in levels)
        print(json.dumps(dict(stage='working_selection',candidates=len(levels))),flush=True)
        return selector(bars,levels,params,audit=audit)
    level_selection.select_working_levels=observe
    try:current=discover_author_daily_levels(rows,baseline['as_of_ms'])
    finally:level_selection.select_working_levels=selector
    verify(manifest)
    before={(r['price'],r['bsu_time']):r for r in baseline['selection_audit']}
    after={(r['price'],r['bsu_time']):r for r in current['selection_audit']}
    changes=[dict(price=k[0],bsu_time=k[1],before=before.get(k),after=after.get(k),
        decision_changed=(before.get(k) or {}).get('decision')!=(after.get(k) or {}).get('decision'))
        for k in sorted(before.keys()|after.keys()) if before.get(k)!=after.get(k)]
    comparison=dict(before_candidates=len(before),after_candidates=len(after),
        before_kept=[r['price'] for r in before.values() if r['decision']=='kept'],
        after_kept=[r['price'] for r in after.values() if r['decision']=='kept'],
        changes=changes,elapsed_seconds=time.perf_counter()-started,
        production_promoted=False,no_teacher_price_inputs=True)
    write(OUT/'snapshot.json',current)
    write(OUT/'preselection.json',pre)
    write(OUT/'comparison.json',comparison)
    write(OUT/'verification.json',dict(all_checks_passed=True,
        source_sha256_after=manifest['source_sha256'],candidate_sha256_after=manifest['candidate_sha256'],
        protected_code_unchanged=True,
        output_sha256={p.name:sha(p) for p in OUT.glob('*.json')},
        scope='Same-as-of snapshot with immutable code/source checks; separate tests and causality replay required.'))
    print(json.dumps({k:v for k,v in comparison.items() if k!='changes'}),flush=True)

if __name__=='__main__':main()
