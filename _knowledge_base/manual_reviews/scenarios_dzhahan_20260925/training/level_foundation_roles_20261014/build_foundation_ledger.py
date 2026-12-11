"""Replay unchanged detector and record typed evidence before any label join."""
from dataclasses import asdict
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N=OUT.parent/'level_revision_20261013'
sys.path[:0]=[str(OUT),str(N),str(ROOT)]
from qualified_candidate.engine import level_selection
from qualified_candidate.snapshot import discover_author_daily_levels
from foundation_roles import describe_origin


def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    dest=OUT/'foundation_ledger.json';assert not dest.exists()
    raw_path=OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    before_path=N/'qualified_experiment/snapshot.json'
    before=read(before_path);records=[]
    original=level_selection.select_working_levels
    evidence=level_selection.origin_evidence
    profiles={}
    def capture_evidence(bars, level, profile, contexts, episodes, params, chop_runs=()):
        profiles[float(level.price),level.bsu_time]=deepcopy(profile)
        return evidence(bars,level,profile,contexts,episodes,params,chop_runs)
    def capture_selection(bars, levels, params, audit=None):
        result=original(bars,levels,params,audit=audit)
        for level in levels:
            # Actual selector records are still in the local index frame here.
            records.append(describe_origin(bars,asdict(level),profiles[float(level.price),level.bsu_time],level.selection))
        return result
    level_selection.origin_evidence=capture_evidence
    level_selection.select_working_levels=capture_selection
    try:after=discover_author_daily_levels(read(raw_path)['bars'],before['as_of_ms'])
    finally:
        level_selection.origin_evidence=evidence
        level_selection.select_working_levels=original
    assert after==before,'ledger_modified_detector_behavior'
    assert len(records)==853
    result=dict(schema='typed_level_foundation_and_selection_ledger_v1',records=records,
                index_frame='selector_local_18_month_window_each_origin_has_date',
                author_labels_used=False,exact_detector_replay=True,
                PN_origins=sum(r['own_bar']['PN']['confirmed'] is True for r in records),
                selected_PN_origins=sum(r['own_bar']['PN']['confirmed'] is True and r['working_selection']['decision']=='kept' for r in records),
                production_promoted=False,
                source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [raw_path,before_path]},
                code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),OUT/'foundation_roles.py']})
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['records','source_sha256','code_sha256']}))


if __name__=='__main__':main()
