"""Pin experimentA inputs and compare without running its detector."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
from snapshot_evaluator import evaluate,load_registry

OUT=Path(__file__).resolve().parent;N=OUT.parent;T=N.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')

def main():
    if (OUT/'comparisonA.json').exists():raise FileExistsError('Frozen evaluation already exists')
    base=T/'btc_levels_resume_20261009/candidate/PN_snapshot.json'
    sources={base.relative_to(ROOT).as_posix():sha(base)}
    for name in ('snapshot.json','preselection.json'):
        src=N/name;dst=OUT/('experimentA_'+name)
        if dst.exists():raise FileExistsError(dst)
        dst.write_bytes(src.read_bytes());sources[src.relative_to(ROOT).as_posix()]=sha(src)
        sources[dst.relative_to(ROOT).as_posix()]=sha(dst)
    before=read(base);after=read(OUT/'experimentA_snapshot.json');pre=read(OUT/'experimentA_preselection.json')
    history=after['levels'][0]['history_window']
    assert history['input_count']==after['closed_D1_count'] and history['end_index']==after['closed_D1_count']
    enriched=deepcopy(after);enriched['all_levels']=pre;enriched['all_levels_index_offset']=history['start_index']
    result=evaluate(before,enriched)
    result['source_sha256']={**sources,(OUT/'author_registry.json').relative_to(ROOT).as_posix():sha(OUT/'author_registry.json')}
    result['code_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in (OUT/'snapshot_evaluator.py',Path(__file__))}
    result['evidence_index_binding']=dict(preselection_local_offset=history['start_index'],
        origin_date_for_each_detail_verified=True,selection_audit_already_global=True)
    result['experiment_status']='research_candidate_not_activated'
    write(OUT/'comparisonA.json',result)
    print(json.dumps(dict(critical_review_count=result['critical_review_count'],
        critical_ids=[x['id'] for x in result['critical_review_findings']],
        diagnostic_losses=[x['id'] for x in result['diagnostic_positive_losses']],
        before=result['before']['summary'],after=result['after']['summary'])))

if __name__=='__main__':main()
