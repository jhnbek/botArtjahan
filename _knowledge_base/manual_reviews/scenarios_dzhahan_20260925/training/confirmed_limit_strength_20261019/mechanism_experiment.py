"""Bounded endpoint-strength and held-boundary ablations. No PN recomputation."""
from copy import deepcopy
from dataclasses import fields
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'author_90025_review_20261019'

def module(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,path,submodule_search_locations=[str(path.parent)] if package else None)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod);return mod

def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def fixture(candidate_root=None):
    bindings={}
    def read(p):
        bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
        return json.loads(p.read_text(encoding='utf-8-sig'))
    rows=read(BASE/'result/preselection.json');snap=read(BASE/'result/snapshot.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    lineage=read(BASE/'result/historical_PN_context.json')
    prefs=read(T/'author_reaction_priority_20261016/source_preferences_v13.json')
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    candidate_root=candidate_root or BASE/'candidate'
    name='_confirmed_limit_strength_trial' if candidate_root==BASE/'candidate' else '_confirmed_limit_strength_native'
    module(name,candidate_root/'__init__.py',True)
    d=importlib.import_module(name+'.engine.level_discovery');h=importlib.import_module(name+'.engine.level_history')
    selection=importlib.import_module(name+'.engine.level_selection')
    full=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market
          if b['open_time_ms']+86400000<=snap['as_of_ms']]
    bars,history=h.daily_level_history(full,interval='1d',as_of_ms=snap['as_of_ms']);offset=history['start_index']
    captured={}
    class Stop(Exception):pass
    def intercept(bars,preferred,params):captured['params']=sys._getframe(1).f_locals['p'];raise Stop()
    original=d.discover_strong_levels;d.discover_strong_levels=intercept
    try:d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
    except Stop:pass
    finally:d.discover_strong_levels=original
    return dict(rows=rows,snap=snap,lineage=lineage,prefs=prefs,bars=bars,offset=offset,
                params=captured['params'],d=d,h=h,selection=selection,bindings=bindings)

def replay(c,fn):
    attrs={f.name for f in fields(c['d'].Level)}
    levels=[c['d'].Level(**{k:deepcopy(v) for k,v in r.items() if k in attrs}) for r in c['rows']]
    audit=[];selected=fn(c['bars'],levels,c['params'],audit=audit)
    return levels,selected,audit

def experiment_selector(c,include_chop,prefer_held,helper_path=None):
    helper=module('_isolated_reaction_strength',helper_path or OUT/'proposal/isolated_reaction_strength.py')
    full=c['lineage']['full_history_resolution']
    retained={(a['index'],a['kind'],a['price']):a for a in full['retained_origins']}
    selection=c['selection'];diagnostics={};edges=[]
    def adjust(bars,level,profile,record,p):
        score,diagnostic=helper.scoped_reaction_strength(bars,level,profile,record,p,
            full_events=full['events'],retained=retained,offset=c['offset'],
            rebase=c['h'].rebase_bar_indices,ordinary_departures=selection.ordinary_departures,
            origin_evidence=selection.origin_evidence,include_chop=include_chop)
        if diagnostic:diagnostics[level.price]=diagnostic
        return score
    def spacing(eligible,records,profiles,p,bars,scores):
        if prefer_held:edges.extend(helper.holding_preference_edges(eligible,records,profiles,p,bars))
        return helper.spacing_with_holding_preference(eligible,p.min_level_distance_fraction,scores,
            edges=edges,original=selection.enforce_minimum_spacing)
    source=(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf8')
    needle='        records[level.price]=details\n'
    assert source.count(needle)==1
    proposed=source.replace(needle,needle+'        old_score=score\n        score=adjust(bars,level,profile,details,p)\n        admission_scores[level.price]=max(0.0,admission_scores[level.price]+score-old_score)\n')
    needle='    selected,spacing=enforce_minimum_spacing(eligible,p.min_level_distance_fraction,scores)'
    assert proposed.count(needle)==1
    proposed=proposed.replace(needle,'    selected,spacing=held_spacing(eligible,records,profiles,p,bars,scores)')
    namespace=dict(selection.__dict__);namespace.update(adjust=adjust,held_spacing=spacing)
    exec(compile(proposed,'<bounded_selector>','exec'),namespace)
    return namespace['select_working_levels'],diagnostics,edges,proposed

def compact(a):
    return {k:deepcopy(a[k]) for k in ('price','bsu_index','bsu_time','decision','reasons','strength_score','stronger_price','representative_price','reaction_episodes','origin_evidence','independent_held_limit_basis','held_boundary_comparison') if k in a}

def main():
    c=fixture();baseline_levels,baseline_selected,baseline=replay(c,c['selection'].select_working_levels)
    assert c['h'].rebase_bar_indices(baseline,c['offset'])==c['snap']['selection_audit']
    before={a['price']:a for a in baseline};oldkept={x.price for x in baseline_selected};summaries=[]
    for name,chop,held in [('LP_only',False,False),('LP_and_chop',True,False),('combined',True,True)]:
        fn,diagnostics,edges,source=experiment_selector(c,chop,held,OUT/'proposal/isolated_reaction_strength_all_full_events.py')
        levels,selected,audit=replay(c,fn);after={a['price']:a for a in audit};kept={x.price for x in selected}
        old10=[]
        for pref in c['prefs']['preferences']:
            if pref.get('exact_origin_learning_eligible'):
                x=pref['preferred']['reference_price'];y=pref['disfavored']['reference_price']
                old10.append({'id':pref['id'],'preferred_selected':x in kept,'other_selected':y in kept,
                    'entire_audit_unchanged':before.get(x)==after.get(x) and before.get(y)==after.get(y)})
        checks=[{'name':'baseline598_exact_saved_audit','passed':len(c['rows'])==598},
            {'name':'raw598_prices_preserved','passed':set(before)==set(after)},
            {'name':'native_profiles_and_roles_unmodified','passed':all(a.structure==b.structure for a,b in zip(baseline_levels,levels))},
            {'name':'native_foundation_admission_preserved','passed':all(all(before[p]['origin_evidence'][k]==after[p]['origin_evidence'][k]
                for k in ('valid','original_foundation_valid','own_mirror_research_route','confirmed_PN_research_route')) for p in before)},
            {'name':'old10_selection_constraints','passed':len(old10)==10 and all(x['preferred_selected'] and not x['other_selected'] for x in old10)},
            {'name':'90025_remains_selected','passed':90025. in kept},
            {'name':'protected97963_125849_117896_entire_audits_preserved','passed':all(before[p]==after[p] for p in (97963.2,125849.7,117896.7))}]
        report={'schema':'isolated_reaction_and_held_boundary_ablation_v1','variant':name,
            'all_checks_passed':all(x['passed'] for x in checks),'checks':checks,
            'counts':{'raw':len(c['rows']),'baseline_selected':len(oldkept),'selected':len(kept),
                'matching_full_context':len(diagnostics),'restricted':sum(bool(x.get('consumer_applied')) for x in diagnostics.values()),
                'score_changed':sum(before[p]['strength_score']!=after[p]['strength_score'] for p in before)},
            'selected_removed':sorted(oldkept-kept),'selected_added':sorted(kept-oldkept),'old10':old10,
            'holding_preference_edges_local_indices':edges,
            'supervision_observations':{str(p):{'raw_present':p in after,'selected':p in kept,'decision':after[p]['decision'],'reasons':after[p]['reasons']}
                for p in (83774.3,84244.,83755.3,85211.1,86099.,90025.)},
            'target_before_after':{str(p):{'before':compact(before[p]),'after':compact(after[p]),'full_context_diagnostic':diagnostics.get(p)}
                for p in (83774.3,84244.,83755.3,85211.1,86099.,90025.,97963.2,125849.7,117896.7,59081.4)},
            'changed_scores_local_indices':[{'price':p,'before':before[p]['strength_score'],'after':after[p]['strength_score']} for p in before if before[p]['strength_score']!=after[p]['strength_score']],
            'full_diagnostics_local_indices':diagnostics,'promotion_allowed':False,'production_promotion_allowed':False}
        write(OUT/f'experiment_{name}.json',report)
        summaries.append({k:report[k] for k in ('variant','all_checks_passed','counts','selected_removed','selected_added','supervision_observations')})
        print(json.dumps(summaries[-1]),flush=True)
        if name=='combined':
            write(OUT/'proposal/combined_audit_local.json',audit)
            (OUT/'proposal/level_selection_combined.py').write_text(source,encoding='utf8')
    bindings=c['bindings']
    for p in [Path(__file__),OUT/'proposal/isolated_reaction_strength_all_full_events.py',BASE/'candidate/engine/level_selection.py']:
        bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    write(OUT/'mechanism_experiment.json',{'schema':'scoped_two_part_strength_experiments_v1','variants':summaries,
        'source_hashes':bindings,'full_PN_graph_recomputed':False,'full_native_discovery_rerun':False,
        'promotion_allowed':False,'production_promotion_allowed':False})

if __name__=='__main__':main()
