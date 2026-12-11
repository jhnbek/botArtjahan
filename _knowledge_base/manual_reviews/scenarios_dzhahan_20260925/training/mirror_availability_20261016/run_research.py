"""Replay integrated historical associations without changing native selection."""
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime,timezone,timedelta
import argparse
import importlib
import importlib.util
import json
import subprocess
import sys
from time import monotonic
from prepare import OUT,ROOT,BASE,PREFERENCES,ROLES,Q,RAW,read,write,sha

sys.path[:0]=[str(ROOT),str(Q)]
C=OUT/'candidate'
NAME='_mirror_availability_replay'
spec=importlib.util.spec_from_file_location(NAME,C/'__init__.py',submodule_search_locations=[str(C)])
package=importlib.util.module_from_spec(spec);sys.modules[NAME]=package;spec.loader.exec_module(package)
snapshot=importlib.import_module(NAME+'.snapshot')
selection=importlib.import_module(NAME+'.engine.level_selection')
context=importlib.import_module(NAME+'.engine.historical_PN_context')


def assess(path,*args):
    proc=subprocess.run([sys.executable,'-X','utf8','-B',str(path),*map(str,args)],
                        cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    if proc.returncode:raise RuntimeError(proc.stderr or proc.stdout)
    return json.loads(proc.stdout)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--last-close');parser.add_argument('--output',default='result');parser.add_argument('--context-cache')
    args=parser.parse_args();out=args.output
    previous=read(BASE/'result/snapshot.json');asof=previous['as_of_ms']
    if args.last_close:
        asof=int((datetime.fromisoformat(args.last_close).replace(tzinfo=timezone.utc)+timedelta(days=1)).timestamp()*1000)
    args_outer=args
    capture={};started=monotonic()
    build,select=context.build_historical_PN_context,selection.select_working_levels
    def capture_context(*args,**kwargs):
        result=read(ROOT/args_outer.context_cache) if args_outer.context_cache else build(*args,**kwargs)
        if args_outer.context_cache:
            assert result['diagnostics']['full_closed_count']==len(args[0]), 'cached_prefix_length_mismatch'
            assert result['diagnostics']['closed_cutoff_ms']==args[0][-1].open_time+86400000, 'cached_prefix_cutoff_mismatch'
        capture['context']=deepcopy(result);return result
    def capture_selection(bars,levels,p,audit=None):
        capture['preselection']=[asdict(x) for x in deepcopy(levels)]
        return select(bars,levels,p,audit=audit)
    context.build_historical_PN_context=capture_context;selection.select_working_levels=capture_selection
    try:new=snapshot.discover_author_daily_levels(read(RAW)['bars'],asof)
    finally:context.build_historical_PN_context=build;selection.select_working_levels=select
    write(f'{out}/snapshot.json',new);write(f'{out}/preselection.json',capture['preselection'])
    write(f'{out}/historical_PN_context.json',capture['context'])
    current={r['price']:r for r in new['selection_audit']}
    kept=lambda rows:{p for p,r in rows.items() if r['decision']=='kept'}
    selected=kept(current)
    summary=dict(as_of_ms=asof,closed_D1_count=new['closed_D1_count'],current_candidates=len(current),
        selected_current=len(selected),focus={str(p):current.get(p) for p in [59081.4,58042.6,97963.2,74900.]},
        full_historical_graph_recomputed=not bool(args.context_cache),source_close_field_used=False,
        closed_prefix_context_cache=(dict(path=args.context_cache,sha256=sha(ROOT/args.context_cache)) if args.context_cache else None),
        historical_relation_count=len(new.get('historical_mirror_relations',[])),
        historical_mirror_observation=new.get('historical_mirror_observation'),
        runtime_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        model_retrained=False,production_promoted=False,elapsed_seconds=monotonic()-started)
    if not args.last_close:
        pairs=assess(PREFERENCES/'evaluate_preferences.py','--snapshot',OUT/out/'snapshot.json')
        roles=assess(ROLES/'evaluate_roles.py','--snapshot',OUT/out/'snapshot.json','--preselection',OUT/out/'preselection.json')
        write(f'{out}/author_pairs.json',pairs);write(f'{out}/author_roles.json',roles)
        typed=assess(OUT/'evaluate_typed_roles.py','--snapshot',OUT/out/'snapshot.json','--legacy-assessment',OUT/out/'author_roles.json')
        write(f'{out}/typed_author_roles.json',typed)
        old={r['price']:r for r in previous['selection_audit']};was=kept(old)
        changed=[dict(price=p,before=old.get(p),after=r) for p,r in current.items() if old.get(p)!=r]
        write(f'{out}/audit_changes.json',changed)
        oldraw={r['price']:r for r in read(BASE/'result/preselection.json')}
        newraw={r['price']:r for r in capture['preselection']}
        protected={str(p):p in selected and all(old[p].get(k)==current[p].get(k)
                    for k in ['bsu_time','bsu_index','confirmed_inflection'])
                   for p in [107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6,74900.,97963.2]}
        excluded={str(p):p not in selected for p in [119844.9,120321.,117374.5,116998.,76200.9,108955.5]}
        summary.update(selected_previous=len(was),added=sorted(selected-was),removed=sorted(was-selected),
            changed_audit_prices=[r['price'] for r in changed],
            new_raw_prices=sorted(set(newraw)-set(oldraw)),removed_raw_prices=sorted(set(oldraw)-set(newraw)),
            changed_existing_raw_prices=[p for p in oldraw if p in newraw and oldraw[p]!=newraw[p]],
            historical_PN_context_unchanged=sha(OUT/out/'historical_PN_context.json')==sha(BASE/'result/historical_PN_context.json'),
            protected_origins_preserved=protected,rejected_neighbors_stay_rejected=excluded,
            pair_count=len(pairs['comparisons']),selection_violations=pairs['selection_violations'],
            unresolved_preferred=pairs['unresolved_preferred'],
            all_exact_author_selection_constraints_pass=pairs['passes_author_selection_constraints'],
            old_Jan14_ordinary_contact_roles_match=roles['matches_all_reviewed_roles'],
            source_typed_roles_match=typed['matches_source_typed_roles'],
            snapshot_without_observations_unchanged={k:v for k,v in new.items() if k not in ('historical_mirror_relations','historical_mirror_observation')}==previous)
        write(f'{out}/working_selection.json',dict(schema='typed_historical_mirror_research_selection_v1',
            candidate='../candidate',as_of_ms=asof,selection_count=len(selected),
            selection=[r for r in new['selection_audit'] if r['decision']=='kept'],
            research_only=True,no_manual_price_veto=True,all_selected_origins_author_approved=False,model_retrained=False))
    write(f'{out}/summary.json',summary)
    brief={k:v for k,v in summary.items() if k not in ('focus','historical_mirror_observation')}
    brief['focus']={p:None if r is None else {k:r.get(k) for k in ['price','bsu_time','decision','reasons','confirmed_inflection','strength_score']}
                    for p,r in summary['focus'].items()}
    print(json.dumps(brief,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
