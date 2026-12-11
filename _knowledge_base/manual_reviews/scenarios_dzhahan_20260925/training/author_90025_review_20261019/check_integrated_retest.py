"""Bounded isolated-candidate API check, guard controls and review artifacts."""
from copy import deepcopy
from dataclasses import fields, replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
import bounded_retest_experiment as trial
OUT, ROOT, C = trial.OUT, trial.ROOT, trial.C

def main():
    context = trial.main()
    bars, rows, params = (context[k] for k in ('bars','rows','params'))
    baseline, expected = (context[k] for k in ('baseline','experiment'))
    checks = []
    def check(name, condition):
        checks.append({'name':name,'passed':bool(condition)})
        assert condition, name
    def write(path, obj):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    name = '_native_90025_retest_check'
    spec = importlib.util.spec_from_file_location(name, OUT/'candidate/__init__.py',
        submodule_search_locations=[str(OUT/'candidate')])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    d = importlib.import_module(name+'.engine.level_discovery')
    selection = importlib.import_module(name+'.engine.level_selection')
    helper = importlib.import_module(name+'.engine.fresh_retest_context')
    h = importlib.import_module(name+'.engine.level_history')
    attrs = {f.name for f in fields(d.Level)}
    levels = [d.Level(**{k:deepcopy(v) for k,v in r.items() if k in attrs}) for r in rows]
    audit=[]
    selected = selection.select_working_levels(bars,levels,params,audit=audit)
    check('native_integrated_selector_equals_pure_helper_experiment',audit==expected)
    byprice={a['price']:a for a in audit}
    check('old10_exact_constraints_preserved',all(x['entire_audit_unchanged'] for x in context['comparisons'])
          and len(context['comparisons'])==10)
    row=next(r for r in rows if r['price']==90025.)
    level=d.Level(**{k:deepcopy(v) for k,v in row.items() if k in attrs})
    profile=level.structure
    atrs=context['atrs']
    chop=selection.interaction_chopping(bars,level.price,profile['events'],atrs,params)
    original=selection.stopping_contexts(bars,level.price,profile['events'],params,chop['runs'],origin_index=level.bsu_index)
    i=next(e['index'] for e in profile['events'] if e['time'].startswith('2026-01-12') and e.get('confirms_level'))
    inputs=deepcopy((profile,original,chop))
    recovered,observations=helper.recover_fresh_retests(bars,level,profile,original,params,chop['runs'])
    check('helper_preserves_all_source_inputs',(profile,original,chop)==inputs)
    check('ordinary_contact_restored_without_clean_hold_invention',
          original[i,'L']['basis'] is None and recovered[i,'L']['basis']=='rejection_tail'
          and recovered[i,'L']['hold_indices']==[])
    check('old_formation_chop_and_LP_roles_unchanged',
          recovered[i,'L']['formation_chop']==original[i,'L']['formation_chop'] and profile==inputs[0])
    future=deepcopy(original)
    for key,item in future.items():
        if key[0]<=i:
            item['known_index']=max(item['known_index'],i)
    future_contexts,_=helper.recover_fresh_retests(bars,level,profile,future,params,chop['runs'])
    check('foundation_known_at_or_after_retest_cannot_admit_it',future_contexts[i,'L']['basis'] is None)
    noLP=deepcopy(profile)
    e=next(e for e in noLP['events'] if e['index']==i and e.get('confirms_level'))
    e['confirms_level']=False; e['entry_context_only']=True; e['role']='false_breakout'
    veto,_=helper.recover_fresh_retests(bars,level,noLP,original,params,chop['runs'])
    check('LP_bar_remains_forbidden',veto[i,'L']['basis'] is None)
    no_contact=deepcopy(profile)
    for e in no_contact['events']:
        if e['index']==i: e['confirms_level']=False
    veto,_=helper.recover_fresh_retests(bars,level,no_contact,original,params,chop['runs'])
    check('missing_ordinary_contact_remains_forbidden',veto[i,'L']['basis'] is None)
    modified=list(bars)
    for j in (i-2,i-1): modified[j]=replace(bars[j],low=level.price-1)
    veto,_=helper.recover_fresh_retests(modified,level,profile,original,params,chop['runs'])
    check('no_completed_full_separator_no_recovery',veto[i,'L']['basis'] is None)
    modified=list(bars); modified[i-1]=replace(bars[i-1],close=level.price-1)
    veto,_=helper.recover_fresh_retests(modified,level,profile,original,params,chop['runs'])
    check('intervening_close_through_level_blocks_recovery',veto[i,'L']['basis'] is None)
    # Filter existing witnesses to this supplied prefix. This is a local API
    # causality control, not a claim that native discovery already found it.
    prefix=bars[:i+1]
    prefix_profile=deepcopy(profile)
    prefix_profile['events']=[e for e in prefix_profile['events'] if e.get('known_index',e['index'])<=i
        and all(j<=i for j in e.get('indices',[e['index']]))]
    prefix_context={key:value for key,value in original.items() if key[0]<=i and value['known_index']<=i}
    prefix_runs=[r for r in chop['runs'] if max(r['indices'])<=i]
    prefix_recovered,_=helper.recover_fresh_retests(prefix,level,prefix_profile,prefix_context,params,prefix_runs)
    prefix_departures=selection.ordinary_departures(prefix,level.price,prefix_profile['events'],params,
                                                  contexts=prefix_recovered)
    check('unclosed_future_departure_never_supplies_strength',not any(e['best']['index']==i for e in prefix_departures))
    target_episode=next(e for e in byprice[90025.]['reaction_episodes'] if e['best']['index']==i)
    check('actual_departure_known_after_retest',target_episode['best']['known_index']>i)
    check('H_and_L_both_exercised_by_actual_generic_context_changes',
          {x['kind'] for x in context['changes']}=={'H','L'})
    changed_files=[p.relative_to(C/'candidate').as_posix() for p in (C/'candidate').rglob('*.py')
        if p.read_bytes()!=(OUT/'candidate'/p.relative_to(C/'candidate')).read_bytes()]
    extra_files=[p.relative_to(OUT/'candidate').as_posix() for p in (OUT/'candidate').rglob('*.py')
                 if not (C/'candidate'/p.relative_to(OUT/'candidate')).exists()]
    check('only_selection_integration_and_new_helper_changed',
          changed_files==['engine/level_selection.py'] and extra_files==['engine/fresh_retest_context.py'])
    check('proposal_helper_exactly_integrated',(OUT/'proposal/fresh_retest_context.py').read_bytes()==
          (OUT/'candidate/engine/fresh_retest_context.py').read_bytes())
    result=OUT/'result'; result.mkdir(exist_ok=True)
    shutil.copyfile(C/'result/preselection.json',result/'preselection.json')
    shutil.copyfile(C/'result/historical_PN_context.json',result/'historical_PN_context.json')
    global_audit=h.rebase_bar_indices(audit,context['offset'])
    snapshot=deepcopy(context['snap'])
    # Displayed levels are outside the changed identities; prove before reuse.
    old={a['price']:a for a in context['snap']['selection_audit']}
    new={a['price']:a for a in global_audit}
    check('all_three_returned_display_levels_entire_audit_unchanged',
          all(old[x['price']]==new[x['price']] for x in snapshot['levels']))
    snapshot['selection_audit']=global_audit
    snapshot['bounded_reselection']={'method':'native_select_working_levels_on_frozen_preselection',
        'full_discovery_rerun':False,'PN_graph_recomputed':False,
        'display_levels_reused_after_exact_audit_equality':True,
        'snapshot_earliest_prefix_availability_claimed':False}
    write(result/'snapshot.json',snapshot)
    working={'schema':'bounded_fresh_retest_research_selection_v1','candidate':'../candidate',
        'as_of_ms':snapshot['as_of_ms'],'selection_count':len(selected),
        'selection':sorted([a for a in global_audit if a['decision']=='kept'],key=lambda a:a['price']),
        'production_promoted':False,'automatic_orders_allowed':False}
    write(result/'working_selection.json',working)
    sources={}
    for p in [Path(__file__),OUT/'bounded_retest_experiment.py',OUT/'bounded_retest_experiment.json',
              *sorted((OUT/'candidate').rglob('*.py')),*sorted(result.glob('*.json'))]:
        sources[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    report={'schema':'integrated_fresh_retest_bounded_review_v1',
        'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),
        'raw_count':len(rows),'selected_count':len(selected),
        'selection_changes':{'removed':context['report']['selected_removed'],'added':context['report']['selected_added']},
        'context_changes':context['report']['context_changes_local_indices'],
        'old10_exact_constraints_unchanged':True,'new90025_working_satisfied':byprice[90025.]['decision']=='kept',
        'Apr6_negative_satisfied':byprice[83774.3]['decision']!='kept',
        'all_author_constraints_satisfied':False,'production_promotion_allowed':False,
        'research_candidate_update_requires_independent_review':True,
        'scope':'Complete598 native selector replay from unchanged saved discovery profiles and verified cached PN. Public whole discovery and earliest full-prefix availability not claimed.',
        'changed_candidate_files':changed_files,'added_candidate_files':extra_files,
        'source_hashes':sources}
    write(OUT/'integrated_retest_report.json',report)
    print(json.dumps({'integrated_checks':len(checks),'all_passed':report['all_checks_passed'],
                      'selection_changes':report['selection_changes']}))

if __name__=='__main__': main()
