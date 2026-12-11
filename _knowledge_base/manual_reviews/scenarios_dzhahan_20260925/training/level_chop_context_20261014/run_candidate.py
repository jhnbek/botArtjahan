"""Evaluate a closed-chart candidate against both qualified and prior PN lanes."""
from dataclasses import asdict
from pathlib import Path
import hashlib
import importlib
import json
import sys
import time

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N = T/'level_revision_20261013'
sys.path[:0] = [str(OUT),str(ROOT),str(N/'history')]
import snapshot_evaluator


def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    assert not p.exists(), p
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')


def main(package):
    assert package in ('candidate',)
    dest = OUT/(package.removesuffix('_candidate')+'_experiment')
    dest.mkdir(exist_ok=False)
    snapshot = importlib.import_module(package+'.snapshot')
    selector = importlib.import_module(package+'.engine.level_selection')
    source = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    qualified_path = N/'qualified_experiment/snapshot.json'
    before = read(qualified_path)
    captured=[]
    lineage_context=[]
    lineage_module=importlib.import_module('pn_causal_lineage')
    original_lineage=lineage_module.discover_PN_lineage
    def capture_lineage(*args,**kwargs):
        result=original_lineage(*args,**kwargs)
        lineage_context.append(result)
        return result
    original = selector.select_working_levels
    def capture(bars,levels,params,audit=None):
        captured.extend(asdict(v) for v in levels)
        return original(bars,levels,params,audit=audit)
    selector.select_working_levels=capture
    lineage_module.discover_PN_lineage=capture_lineage
    start=time.perf_counter()
    try: after=snapshot.discover_author_daily_levels(read(source)['bars'],before['as_of_ms'])
    finally:
        selector.select_working_levels=original
        lineage_module.discover_PN_lineage=original_lineage
    write(dest/'snapshot.json',after)
    write(dest/'preselection.json',captured)
    assert len(lineage_context)==1
    write(dest/'lineage_context.json',lineage_context[0])
    comparisons={}
    for name,folder in [('qualified',N/'qualified_experiment'),('previous_C',T/'level_causal_lineage_20261014/mirror_lineage_experiment')]:
        prior=read(folder/'snapshot.json')
        full=snapshot_evaluator.evaluate(snapshot_evaluator.with_details(prior,folder/'preselection.json'),
            snapshot_evaluator.with_details(after,dest/'preselection.json'))
        write(dest/(name+'_history_evaluation.json'),full)
        comparisons[name]=dict(before=full['before']['summary'],after=full['after']['summary'],
                               critical_review_findings=full['critical_review_findings'])
    baseline={(r['price'],r['bsu_time']):r for r in before['selection_audit']}
    current={(r['price'],r['bsu_time']):r for r in after['selection_audit']}
    changes=[dict(price=k[0],date=k[1],before=baseline[k]['decision'] if k in baseline else 'not_generated',
                  after=current[k]['decision'] if k in current else 'not_generated',
                  reasons=current[k]['reasons'] if k in current else [],
                  stronger_price=current[k].get('stronger_price') if k in current else None,
                  representative_price=current[k].get('representative_price') if k in current else None)
             for k in sorted(baseline.keys()|current.keys())
             if k not in baseline or k not in current or
                (baseline[k]['decision'],baseline[k]['reasons']) != (current[k]['decision'],current[k]['reasons'])]
    result=dict(package=package,seconds=time.perf_counter()-start,comparisons=comparisons,changes=changes,
        generated_candidate_count=len(current),generated_before_count=len(baseline),
        generated_origin_identities_unchanged=baseline.keys()==current.keys(),
        lineage_diagnostics=lineage_context[0]['diagnostics'],
        new_confirmed_PN_admission=sum(bool(r['origin_evidence']['confirmed_PN_research_route'])
             and not r['origin_evidence']['original_foundation_valid'] for r in after['selection_audit']),
        new_own_mirror_admission=sum(bool(r['origin_evidence'].get('own_mirror_research_route'))
             for r in after['selection_audit']),
        no_author_inputs_at_inference=True,PN_subset_not_global_origin_completeness=True,
        no_new_score_formula=True,downstream_scores_can_change=True,
        production_promoted=False,independent_market_validation=False,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [source,qualified_path,Path(__file__)]})
    write(dest/'comparison.json',result)
    bindings={p.relative_to(OUT).as_posix():sha(p) for p in (OUT/package).rglob('*.py')}
    bindings['pn_causal_lineage.py']=sha(OUT/'pn_causal_lineage.py')
    if package=='candidate':
        bindings['own_mirror_foundation.py']=sha(OUT/'own_mirror_foundation.py')
    for name in ['chop_context.py','historical_protection.py','automatic_PN_origins.py']:
        bindings[name]=sha(OUT/name)
    write(dest/'code_binding.json',bindings)
    print(json.dumps({k:v for k,v in result.items() if k not in ['changes','source_sha256']},ensure_ascii=False))


if __name__=='__main__': main(sys.argv[1])
