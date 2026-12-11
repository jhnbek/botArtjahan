"""Run actual candidate consumers, not AST proposal copies. No full replay."""
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys
from analyze import T,ROOT,OUT,BASE
STAGE=OUT.parent
sys.dont_write_bytecode=True
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_actual_reaction_termination_integration'
    spec=importlib.util.spec_from_file_location(name,STAGE/'candidate/__init__.py',submodule_search_locations=[str(STAGE/'candidate')])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    modules={n:importlib.import_module(name+'.engine.'+n) for n in ['level_discovery','level_selection','level_structure','level_history','level_evidence_strength','fresh_retest_context','reaction_termination']}
    d,s,g,h,origin,fresh,helper=(modules[n] for n in ['level_discovery','level_selection','level_structure','level_history','level_evidence_strength','fresh_retest_context','reaction_termination'])
    inputs=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    bars=[d.Bar(**x) for x in inputs['bars']];atrs=inputs['atrs'];offset=inputs['global_offset'];p=d.DiscoveryParams()
    scoped=read(T/'limit_group_quality_20261023/contact_62810/evidence.json')['local_probe']
    profile=scoped['scoped_current_profile'];events=profile['events'];price=62810.
    chop=s.interaction_chopping(bars,price,events,atrs,p)
    contexts=s.stopping_contexts(bars,price,events,p,chop['runs'],origin_index=446)
    before=deepcopy((profile,contexts))
    actual=s.ordinary_departures(bars,price,events,p,contexts=contexts)
    no_role_context=s.ordinary_departures(bars,price,events,p,contexts=contexts,role_events=[])
    narrowed=[e for e in events if (e['index']==508 and e.get('confirms_level')) or e.get('entry_context_only')]
    narrow_correct=s.ordinary_departures(bars,price,narrowed,p,contexts=contexts,role_events=events)
    narrow_missing=s.ordinary_departures(bars,price,narrowed,p,contexts=contexts)
    checks={
        'candidate_helper_byte_exact_frozen_proposal':Path(helper.__file__).read_bytes()==(OUT/'termination_proposal.py').read_bytes(),
        'actual_consumer_removes_scoped_old62810_episode':actual==[],
        'actual_counterfactual_without_role_context_reproduces_old_13_92':no_role_context==scoped['native_ordinary_reaction_episodes'],
        'narrowed_ordinary_input_plus_full_roles_obeys_guard':narrow_correct==[],
        'narrowed_input_without_full_roles_reproduces_bypass':bool(narrow_missing) and narrow_missing[0]['best']['distance_atr']==no_role_context[0]['best']['distance_atr'],
        'actual_consumer_preserves_inputs':before==(profile,contexts),
    }
    raw=read(BASE/'result/preselection.json');snapshot=read(BASE/'result/snapshot.json');aud={x['price']:x for x in snapshot['selection_audit']}
    actual_controls=[]
    for price in [59081.4,64250.,65666.,67679.,65770.,94000.,100688.]:
        row=next(x for x in raw if x['price']==price);profile=row['structure'];audit=aud[price]
        contexts={(e['index']-offset,e['kind']):h.rebase_bar_indices({k:v for k,v in e.items() if k not in ['index','kind']},-offset) for e in audit['stopping_contacts']}
        minimum=1.5 if profile.get('clean_limit_group') or profile.get('reinforced_round_origin') else p.working_min_reaction_atr
        result=s.ordinary_departures(bars,price,profile['events'],p,minimum,contexts=contexts)
        actual_controls.append(dict(price=price,exact=result==h.rebase_bar_indices(audit['reaction_episodes'],-offset)))
    checks['seven_actual_native_consumer_controls_exact']=all(x['exact'] for x in actual_controls)
    # Exercise BOTH actual origin-only call sites, observing the full role
    # argument and the preserved ordinary-input restriction.
    row=next(x for x in raw if x['price']==100688.);level=SimpleNamespace(**deepcopy(row));profile=level.structure;audit=aud[level.price]
    contexts={(e['index']-offset,e['kind']):h.rebase_bar_indices({k:v for k,v in e.items() if k not in ['index','kind']},-offset) for e in audit['stopping_contacts']}
    calls=[];native=s.ordinary_departures
    def spy(bs,quote,event_input,params,*args,**kwargs):
        full=kwargs.get('role_events')
        calls.append(dict(full_profile_roles_same_object=full is profile['events'],full_chop_present=any(e.get('role')=='chop' for e in (full or [])),
            ordinary_inputs_only_own_origin=all(e['index']==level.bsu_index for e in event_input if e.get('confirms_level')),
            ordinary_input_count=sum(bool(e.get('confirms_level')) for e in event_input)))
        return native(bs,quote,event_input,params,*args,**kwargs)
    s.ordinary_departures=spy
    try:
        origin_result=origin.origin_evidence(bars,level,profile,contexts,h.rebase_bar_indices(audit['reaction_episodes'],-offset),p)
        origin_calls=deepcopy(calls);calls.clear()
        fresh_result=fresh.prior_original_foundations(bars,level,profile,contexts,p)
        fresh_calls=deepcopy(calls)
    finally:s.ordinary_departures=native
    for label,observed in [('origin_evidence',origin_calls),('fresh_retest_original_foundations',fresh_calls)]:
        checks[label+'_passes_complete_roles_without_new_ordinary_contacts']=len(observed)==1 and all(observed[0][k] for k in ['full_profile_roles_same_object','full_chop_present','ordinary_inputs_only_own_origin'])
    artifacts=[Path(__file__),OUT/'review.json',OUT/'guard_report.json',OUT/'diagnostic.json',OUT/'termination_proposal.py',
        T/'author_71805_mirror_20261023/mirror_experiment/inputs.json',T/'limit_group_quality_20261023/contact_62810/evidence.json',
        BASE/'result/preselection.json',BASE/'result/snapshot.json']+[Path(m.__file__) for m in modules.values()]
    report=dict(all_checks_passed=all(checks.values()),checks=checks,actual_controls=actual_controls,
        origin_only_call_spies=dict(origin_evidence=origin_calls,fresh_retest_original_foundations=fresh_calls),
        scoped62810=dict(ordinary_restoration_fixture_not_active_native=True,actual_after=actual,counterfactual_without_new_role_context=no_role_context,
            narrowed_full_role_after=narrow_correct,narrowed_missing_role_bypass=narrow_missing),
        source_hashes={x.relative_to(ROOT).as_posix():sha(x) for x in artifacts},no_full_PN_or_selector_replay=True)
    (OUT/'integration_controls.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v]),ensure_ascii=False))
if __name__=='__main__':main()
