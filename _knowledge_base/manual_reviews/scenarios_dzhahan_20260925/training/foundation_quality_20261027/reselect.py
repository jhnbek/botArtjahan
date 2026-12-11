"""Bounded selection replay on verified native profiles; public replay is separate."""
import argparse
from copy import deepcopy
from dataclasses import fields, asdict
import importlib
import importlib.util
import sys
import time
from prepare import OUT,T,ROOT,BASE,AUTH,read,save,sha,rel


def module(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,path,
        submodule_search_locations=[str(path.parent)] if package else None)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod
    spec.loader.exec_module(mod);return mod


def fixture(candidate):
    paths=[BASE/'result/preselection.json',BASE/'result/snapshot.json',
           BASE/'result/historical_PN_context.json',
           T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json']
    rows,snapshot,lineage,market=(read(p) for p in paths)
    bindings={rel(p):sha(p) for p in paths}
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_foundation_quality_native'
    module(name,candidate/'__init__.py',True)
    d=importlib.import_module(name+'.engine.level_discovery')
    h=importlib.import_module(name+'.engine.level_history')
    selection=importlib.import_module(name+'.engine.level_selection')
    full=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)
          for b in market['bars'] if b['open_time_ms']+86400000<=snapshot['as_of_ms']]
    bars,history=h.daily_level_history(full,interval='1d',as_of_ms=snapshot['as_of_ms'])
    captured={}
    class Stop(Exception):pass
    def intercept(*args,**kwargs):
        captured['params']=sys._getframe(1).f_locals['p'];raise Stop()
    original=d.discover_strong_levels;d.discover_strong_levels=intercept
    try:d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
    except Stop:pass
    finally:d.discover_strong_levels=original
    for p in candidate.rglob('*.py'):bindings[rel(p)]=sha(p)
    return dict(rows=rows,snapshot=snapshot,lineage=lineage,full=full,bars=bars,
        offset=history['start_index'],params=captured['params'],d=d,h=h,
        selection=selection,bindings=bindings)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',type=__import__('pathlib').Path,default=BASE/'candidate')
    parser.add_argument('--output',type=__import__('pathlib').Path,default=OUT/'bounded_baseline')
    parser.add_argument('--require-baseline-equality',action='store_true')
    args=parser.parse_args();started=time.perf_counter()
    c=fixture(args.candidate.resolve());attrs={f.name for f in fields(c['d'].Level)}
    levels=[c['d'].Level(**{k:deepcopy(v) for k,v in row.items() if k in attrs}) for row in c['rows']]
    audit=[];attribution={}
    selected=c['selection'].select_working_levels(c['bars'],levels,c['params'],audit=audit,
        full_bars=c['full'],working_offset=c['offset'],attribution_audit=attribution)
    rebased=c['h'].rebase_bar_indices(audit,c['offset'])
    before={r['price']:r for r in c['snapshot']['selection_audit']};after={r['price']:r for r in rebased}
    oldkept={p for p,r in before.items() if r['decision']=='kept'}
    kept={v.price for v in selected}
    equal=rebased==c['snapshot']['selection_audit']
    if args.require_baseline_equality:assert equal,'Cached replay must reproduce the public baseline exactly'
    folder=args.output.resolve()
    snapshot=deepcopy(c['snapshot']);snapshot['selection_audit']=rebased
    snapshot['bounded_selection_replay_only']=True
    snapshot['displayed_levels_not_recomputed']=True
    save(folder/'snapshot.json',snapshot)
    save(folder/'preselection.json',c['rows'])
    save(folder/'working_selection.json',dict(as_of_ms=snapshot['as_of_ms'],
        selection=[r for r in rebased if r['decision']=='kept'],selection_count=len(kept)))
    evaluator=module('_foundation_working_eval',T/'sept20_breakout_attribution_20261021/shadow/run_replay.py')
    evaluator.PREFS=AUTH/'source_preferences_v34.json';evaluator.OUT=folder
    evaluation=evaluator.evaluate(folder/'snapshot.json',folder/'working_selection.json',folder/'author_evaluation.json')
    changes=[dict(price=p,before=before[p],after=after[p]) for p in before if before[p]!=after[p]]
    save(folder/'changes.json',changes)
    c['bindings'][rel(__import__('pathlib').Path(__file__))]=sha(__import__('pathlib').Path(__file__))
    report=dict(schema='bounded_saved_profile_selection_replay_v1',
        baseline_audit_exact=equal,full_public_replay_performed=False,
        source_profiles_from_verified_public_replay=True,raw_count=len(levels),
        scores_changed=[p for p in before if before[p]['strength_score']!=after[p]['strength_score']],
        added_working=sorted(kept-oldkept),removed_working=sorted(oldkept-kept),
        working_count=len(kept),all_author_constraints=evaluation['passes_all_author_constraints'],
        source_hashes=c['bindings'],seconds=round(time.perf_counter()-started,2),
        candidate_promoted=False,model_retrained=False)
    save(folder/'report.json',report)
    print({k:v for k,v in report.items() if k!='source_hashes'},flush=True)


if __name__=='__main__':main()
