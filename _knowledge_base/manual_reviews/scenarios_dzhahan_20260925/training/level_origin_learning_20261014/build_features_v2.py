"""Extract every generated origin before joining any author supervision."""
from pathlib import Path
from datetime import datetime,timezone
from copy import deepcopy
import hashlib
import json
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N=OUT.parent/'level_revision_20261013'
sys.path[:0]=[str(ROOT),str(N),str(OUT)]
from qualified_candidate.engine.level_discovery import Bar
from origin_features_v2 import FEATURES,extract

def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def build():
    sources=[N/'qualified_experiment/snapshot.json',N/'qualified_experiment/preselection.json',
             OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json']
    snapshot,pre,raw=map(read,sources)
    # Preselection intentionally precedes fallback profile creation for some
    # pivot-only candidates. Capture the exact evaluator input in a replay;
    # never fill it using guessed params or teacher/source bindings.
    from qualified_candidate.engine import level_selection
    from qualified_candidate.snapshot import discover_author_daily_levels
    original=level_selection.origin_evidence
    profiles={}
    def observe(bars,level,profile,contexts,episodes,p,chop_runs=()):
        profiles[float(level.price),level.bsu_time]=deepcopy(profile)
        return original(bars,level,profile,contexts,episodes,p,chop_runs)
    level_selection.origin_evidence=observe
    try:
        reproduced=discover_author_daily_levels(raw['bars'],snapshot['as_of_ms'])
    finally:
        level_selection.origin_evidence=original
    assert reproduced==snapshot,'frozen_qualified_snapshot_not_reproduced'
    end=snapshot['as_of_ms'];day=86_400_000
    closed=[r for r in raw['bars'] if r['open_time_ms']+day<=end]
    window=snapshot['levels'][0]['history_window'];offset=window['start_index']
    assert len(closed)==window['input_count']==snapshot['closed_D1_count']
    bars=[Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0)
          for r in closed[offset:window['end_index']]]
    audit={(float(r['price']),r['bsu_time']):r for r in snapshot['selection_audit']}
    rows=[]
    for level in pre:
        key=(float(level['price']),level['bsu_time'])
        detail=audit[key]
        level=deepcopy(level);level['structure']=profiles[key]
        vector=extract(bars,level,detail,audit_index_offset=offset)
        rows.append(dict(origin=dict(price=key[0],date=key[1][:10],kind=level['structure']['kind']),
            values=vector,as_of_ms=end,availability='current_closed_snapshot_only',
            baseline=dict(decision=detail['decision'],reasons=detail['reasons'],
                          score=detail['strength_score']),
            metadata_is_not_model_input=True))
    assert len(rows)==len(audit)==len(pre)
    return dict(schema='author_origin_feature_corpus_v1',features=list(FEATURES),rows=rows,
        current_snapshot_only=True,earliest_historical_availability_claimed=False,
        no_price_date_id_label_text_or_selection_scores_in_features=True,
        exact_detector_replay_verified=True,
        generated_candidates_before_author_label_join=len(rows),
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in sources},
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),OUT/'origin_features_v2.py']})

if __name__=='__main__':
    result=build();dest=OUT/'feature_corpus_v2.json';assert not dest.exists()
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps(dict(candidates=len(result['rows']),features=len(result['features']),labels_used=False)))
