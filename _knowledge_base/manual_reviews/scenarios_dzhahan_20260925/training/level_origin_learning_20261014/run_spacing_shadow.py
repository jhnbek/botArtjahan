"""Isolate learned ordering at final spacing, keeping every other gate fixed.

The feature table was computed for ALL autonomous candidates before labels were
joined. No author prices/choices are injected here. This is a same-chart fitted
model replay, not held-out market validation or a runtime change.
"""
from pathlib import Path
import hashlib
import json
import sys
import time

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N=OUT.parent/'level_revision_20261013'
sys.path[:0]=[str(OUT),str(N),str(ROOT),str(N/'history')]
from fit_origin_ranker import score
from qualified_candidate.engine import level_selection
from qualified_candidate.snapshot import discover_author_daily_levels
import snapshot_evaluator

def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    dest=OUT/'spacing_shadow';dest.mkdir(exist_ok=False)
    features=read(OUT/'feature_corpus_v2.json');model=read(OUT/'origin_ranker.json')
    assert features['features']==model['features']
    lookup={(float(r['origin']['price']),r['origin']['date']):r for r in features['rows']}
    original=level_selection.enforce_minimum_spacing;used={}
    def learned(levels,min_fraction,legacy_scores):
        learned_scores={}
        for level in levels:
            row=lookup[float(level.price),level.bsu_time[:10]]
            value=float(score(model,[row['values']])[0])
            used[float(level.price)]=value;learned_scores[level.price]=value
        return original(levels,min_fraction,learned_scores)
    frozen=N/'qualified_experiment/snapshot.json';before=read(frozen)
    source=OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw=read(source)['bars'];start=time.perf_counter()
    level_selection.enforce_minimum_spacing=learned
    try:after=discover_author_daily_levels(raw,before['as_of_ms'])
    finally:level_selection.enforce_minimum_spacing=original
    for row in after['selection_audit']:
        if row['price'] in used:row['learned_spacing_score']=used[row['price']]
    after['research_model_role']='final_spacing_order_only_fixed_original_admission_and_price_merge'
    after['independent_market_validation']=False
    after['source_fit_replay']=True
    write(dest/'snapshot.json',after)
    pre=N/'qualified_experiment/preselection.json'
    comparison=snapshot_evaluator.evaluate(snapshot_evaluator.with_details(before,pre),
                                           snapshot_evaluator.with_details(after,pre))
    write(dest/'history_evaluation.json',comparison)
    mapping={r['price']:r for r in before['selection_audit']}
    changes=[dict(price=r['price'],bsu_time=r['bsu_time'],
                  before=mapping[r['price']]['decision'],after=r['decision'],reasons=r['reasons'])
             for r in after['selection_audit'] if r['decision']!=mapping[r['price']]['decision']]
    report=dict(seconds=time.perf_counter()-start,changed_selection=changes,
        before_kept=sum(r['decision']=='kept' for r in before['selection_audit']),
        after_kept=sum(r['decision']=='kept' for r in after['selection_audit']),
        before= comparison['before']['summary'],after=comparison['after']['summary'],
        critical_review_findings=comparison['critical_review_findings'],
        no_author_labels_read_by_inference=True,candidate_admission_unchanged=True,
        same_area_representative_priority_unchanged=True,production_promoted=False,
        independent_market_validation=False,source_fit_replay=True,
        model_sha256=sha(OUT/'origin_ranker.json'),
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
            [OUT/'feature_corpus_v2.json',source,frozen,pre,Path(__file__)]})
    write(dest/'comparison.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ['source_sha256','critical_review_findings']}))

if __name__=='__main__':main()
