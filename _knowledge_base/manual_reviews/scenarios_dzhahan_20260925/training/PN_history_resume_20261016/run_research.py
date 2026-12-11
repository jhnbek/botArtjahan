"""Full closed-history PN graph followed by the existing local selector."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
from prepare import OUT,T,ROOT,BASE,Q,RAW,read,write,sha

sys.path[:0]=[str(ROOT),str(Q)]
VARIANT=sys.argv[1] if __name__=='__main__' and len(sys.argv)>1 else 'candidate'
if VARIANT not in ('candidate','mirror_candidate'):raise ValueError('unknown_research_variant')
DEST='result' if VARIANT=='candidate' else 'mirror_result'
NAME='_PN_history_resume_candidate'
spec=importlib.util.spec_from_file_location(NAME,OUT/VARIANT/'__init__.py',
    submodule_search_locations=[str(OUT/VARIANT)])
module=importlib.util.module_from_spec(spec);sys.modules[NAME]=module;spec.loader.exec_module(module)
snapshot=importlib.import_module(NAME+'.snapshot')
d=importlib.import_module(NAME+'.engine.level_discovery')
selection=importlib.import_module(NAME+'.engine.level_selection')
context=importlib.import_module(NAME+'.engine.historical_PN_context')


def assessment(script,*args):
    p=subprocess.run([sys.executable,'-X','utf8','-B',str(BASE/script),*map(str,args)],
        cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    if p.returncode:raise RuntimeError(p.stderr or p.stdout)
    return json.loads(p.stdout)


def main():
    started=monotonic()
    old=read(BASE/'candidate_checks/baseline_snapshot.json')
    captured={};build=context.build_historical_PN_context;select=selection.select_working_levels
    def capture_context(*args,**kwargs):
        result=build(*args,**kwargs)
        captured['context']=deepcopy(result)
        return result
    def capture_selection(bars,levels,p,audit=None):
        captured['preselection']=[asdict(x) for x in deepcopy(levels)]
        return select(bars,levels,p,audit=audit)
    context.build_historical_PN_context=capture_context
    selection.select_working_levels=capture_selection
    try:new=snapshot.discover_author_daily_levels(read(RAW)['bars'],old['as_of_ms'])
    finally:
        context.build_historical_PN_context=build
        selection.select_working_levels=select
    write(DEST+'/snapshot.json',new)
    write(DEST+'/preselection.json',captured['preselection'])
    write(DEST+'/historical_PN_context.json',captured['context'])
    pairs=assessment('evaluate_preferences.py','--snapshot',OUT/DEST/'snapshot.json')
    roles=assessment('evaluate_roles.py','--snapshot',OUT/DEST/'snapshot.json',
                     '--preselection',OUT/DEST/'preselection.json')
    write(DEST+'/author_pairs.json',pairs);write(DEST+'/author_roles.json',roles)
    previous={x['price']:x for x in old['selection_audit']}
    current={x['price']:x for x in new['selection_audit']}
    before={p for p,x in previous.items() if x['decision']=='kept'}
    after={p for p,x in current.items() if x['decision']=='kept'}
    protected=[107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6]
    preserved={str(p):p in after and all(previous[p].get(k)==current[p].get(k)
        for k in ['bsu_time','bsu_index','confirmed_inflection']) for p in protected}
    excluded={str(p):p not in after for p in [119844.9,120321.,117374.5,116998.,76200.9]}
    summary=dict(scope='Full historical PN subset resolution projected to existing local selection window.',
        before_candidates=len(previous),after_candidates=len(current),selected_before=len(before),selected_after=len(after),
        selected_removed=sorted(before-after),selected_added=sorted(after-before),
        protected_origin_and_type_preserved=preserved,rejected_neighbors_stay_rejected=excluded,
        selection_violations=pairs['selection_violations'],unresolved_preferred=pairs['unresolved_preferred'],
        Jan14_all_reviewed_roles_match=roles['matches_all_reviewed_roles'],
        focus={str(p):{k:current.get(p,{}).get(k) for k in ['price','bsu_time','decision','reasons','strength_score','confirmed_inflection']}
               for p in [97963.2,74900.,59081.4]},
        PN_history=captured['context']['diagnostics'],
        no_manual_price_exceptions_in_detection=True,production_promoted=False,model_retrained=False,
        full_resolver_not_bypassed=True,elapsed_seconds=monotonic()-started,
        runtime_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    write(DEST+'/summary.json',summary)
    write(DEST+'/working_selection.json',dict(schema='historical_PN_research_selection_v1',
        candidate='../'+VARIANT,as_of_ms=new['as_of_ms'],selection_count=len(after),
        selection=[x for x in new['selection_audit'] if x['decision']=='kept'],
        no_manual_price_veto=True,research_only=True,all_selected_origins_author_approved=False,model_retrained=False))
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
