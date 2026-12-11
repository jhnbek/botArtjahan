"""Scoped complete-PN LP-strength ablation from saved598; no PN recomputation."""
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
bindings={}
def bind(p): bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def module(name,path,package=False):
    spec=importlib.util.spec_from_file_location(name,path,submodule_search_locations=[str(path.parent)] if package else None)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
def main():
    rows=read(BASE/'result/preselection.json');snap=read(BASE/'result/snapshot.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    lineage=read(BASE/'result/historical_PN_context.json')
    prefs=read(T/'author_reaction_priority_20261016/source_preferences_v13.json')
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_confirmed_limit_strength_trial';module(name,BASE/'candidate/__init__.py',True)
    d=importlib.import_module(name+'.engine.level_discovery');h=importlib.import_module(name+'.engine.level_history')
    s=importlib.import_module(name+'.engine.level_structure');selection=importlib.import_module(name+'.engine.level_selection')
    fresh=importlib.import_module(name+'.engine.fresh_retest_context')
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
    params=captured['params'];attrs={f.name for f in fields(d.Level)}
    def replay(fn):
        levels=[d.Level(**{k:deepcopy(v) for k,v in r.items() if k in attrs}) for r in rows]
        audit=[];selected=fn(bars,levels,params,audit=audit)
        return levels,selected,audit
    baseline_levels,baseline_selected,baseline=replay(selection.select_working_levels)
    assert h.rebase_bar_indices(baseline,offset)==snap['selection_audit']
    helper=module('_full_PN_LP_strength',OUT/'proposal/full_PN_LP_strength.py')
    full_context=lineage['full_history_resolution']
    retained={(a['index'],a['kind'],a['price']):a for a in full_context['retained_origins']}
    atrs=s.atr_series(bars,params.atr_period);diagnostics={}
    def strength_profile(bars,level,profile,p):
        result,diagnostic=helper.scoped_strength_profile(bars,level,profile,p,
            full_events=full_context['events'],retained=retained,offset=offset,rebase=h.rebase_bar_indices,
            stopping_contexts=selection.stopping_contexts,
            chopping=lambda b,price,events,q:selection.interaction_chopping(b,price,events,atrs,q),
            own_proofs=fresh.prior_original_foundations)
        if diagnostic:diagnostics[level.price]=diagnostic
        return result
    source=bind(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf8')
    needle="        from .independent_limit_foundation import params_for_profile"
    assert source.count(needle)==1
    proposed=source.replace(needle,"        profile = strength_profile(bars,level,profile,p)\n"+needle)
    path=OUT/'proposal/level_selection_experiment.py';path.write_text(proposed,encoding='utf8')
    namespace=dict(selection.__dict__);namespace['strength_profile']=strength_profile
    exec(compile(proposed,str(path),'exec'),namespace)
    levels,selected,audit=replay(namespace['select_working_levels'])
    before={a['price']:a for a in baseline};after={a['price']:a for a in audit}
    oldkept={x.price for x in baseline_selected};newkept={x.price for x in selected}
    def compact(a):return {k:deepcopy(a[k]) for k in ('price','bsu_index','bsu_time','decision','reasons','strength_score','stronger_price','representative_price','reaction_episodes','origin_evidence') if k in a}
    comparisons=[]
    for pref in prefs['preferences']:
        if pref.get('exact_origin_learning_eligible'):
            x=pref['preferred']['reference_price'];y=pref['disfavored']['reference_price']
            comparisons.append({'id':pref['id'],'preferred_price':x,'other_price':y,
                'entire_audit_unchanged':before.get(x)==after.get(x) and before.get(y)==after.get(y),
                'preferred_selected':x in newkept,'other_selected':y in newkept})
    checks=[{'name':'baseline598_exact_saved_audit','passed':len(rows)==598},
        {'name':'raw598_prices_preserved','passed':set(before)==set(after)},
        {'name':'native_profiles_and_roles_unmodified','passed':all(a.structure==b.structure for a,b in zip(baseline_levels,levels))},
        {'name':'old10_entire_audits_unchanged','passed':len(comparisons)==10 and all(x['entire_audit_unchanged'] for x in comparisons)},
        {'name':'90025_remains_selected','passed':90025. in newkept},
        {'name':'no_bound_inputs_changed','passed':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in bindings.items())}]
    for p in [Path(__file__),path,OUT/'proposal/full_PN_LP_strength.py',BASE/'candidate/engine/fresh_retest_context.py',BASE/'candidate/engine/level_evidence_strength.py']:bind(p)
    report={'schema':'full_retained_PN_LP_strength_bounded_ablation_v1','status':'experimental_not_promoted',
        'checks':checks,'all_technical_checks_passed':all(x['passed'] for x in checks),
        'counts':{'raw':len(rows),'baseline_selected':len(oldkept),'experiment_selected':len(newkept),
            'profiles_with_matching_full_LP':len(diagnostics),'profiles_with_restrictions':sum(bool(v['restriction_sources']) for v in diagnostics.values()),
            'audit_rows_changed':sum(before[p]!=after[p] for p in before)},
        'selected_removed':sorted(oldkept-newkept),'selected_added':sorted(newkept-oldkept),
        'old10_comparisons':comparisons,
        'supervision_observations':{str(p):{'raw_present':p in after,'selected':p in newkept,
            'decision':after[p]['decision'],'reasons':after[p]['reasons']} for p in (83774.3,84244.,83755.3,85211.1,90025.)},
        'target_before_after':{str(p):{'before':compact(before[p]),'after':compact(after[p]),'full_LP_diagnostic':diagnostics.get(p)}
            for p in (83774.3,84244.,83755.3,85211.1,86099.,90025.,97963.2,117896.7,59081.4)},
        'full_diagnostics_local_indices':diagnostics,
        'all_audit_changes_local_indices':[{'price':p,'before':compact(before[p]),'after':compact(after[p])} for p in before if before[p]!=after[p]],
        'interpretation':'Full retained PN ledger can expose a circular same-event reaction at an LP wick. This ablation changes only working consumption, preserves raw native identities and existing contact ledgers, and protects independently known own foundations.',
        'limitations':['Foreign LP role at another line is not a universal invalidation; this is a conservative scoped working-strength hypothesis.',
            'No native discovery/PN graph rerun; no earliest actual availability claim.',
            '85211 clean-limit completion is Dec17; it is not used as an already-known parent for Dec1.',
            'Apr5 chop/history and comparative held-limit strength require separate evidence; do not infer solved labels from one LP correction.'],
        'promotion_allowed':False,'production_promotion_allowed':False,'source_hashes':bindings}
    (OUT/'experiment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('counts','selected_removed','selected_added','all_technical_checks_passed','supervision_observations')}))
if __name__=='__main__':main()
