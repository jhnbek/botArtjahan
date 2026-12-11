"""Build isolated candidate; replay its native selector on the saved598 only."""
from copy import deepcopy
from dataclasses import asdict,replace
import hashlib
import importlib
import json
from math import isclose
from pathlib import Path
import shutil
import sys
sys.dont_write_bytecode=True
import mechanism_experiment as m
OUT,ROOT,BASE=m.OUT,m.ROOT,m.BASE

def build():
    candidate=OUT/'candidate'
    shutil.copytree(BASE/'candidate',candidate,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copyfile(OUT/'proposal/isolated_reaction_strength.py',candidate/'engine/isolated_reaction_strength.py')
    path=candidate/'engine/level_selection.py';source=path.read_text(encoding='utf8')
    source=source.replace('from .fresh_retest_context import recover_fresh_retests',
        'from .fresh_retest_context import recover_fresh_retests\nfrom .isolated_reaction_strength import adjust_native_strength, native_holding_spacing')
    needle='        records[level.price]=details\n';assert source.count(needle)==1
    source=source.replace(needle,needle+'        old_score=score\n        score=adjust_native_strength(bars,level,profile,details,p)\n        admission_scores[level.price]=max(0.0,admission_scores[level.price]+score-old_score)\n')
    needle='    selected,spacing=enforce_minimum_spacing(eligible,p.min_level_distance_fraction,scores)';assert source.count(needle)==1
    source=source.replace(needle,'    selected,spacing=native_holding_spacing(eligible,records,profiles,p,bars,scores)')
    path.write_text(source,encoding='utf8')
    path=candidate/'engine/level_discovery.py';source=path.read_text(encoding='utf8')
    needle='    research_PN_lineage_origins: tuple = ()  # local closed-prefix subset, not author labels'
    assert source.count(needle)==1
    source=source.replace(needle,needle+'\n    working_full_PN_context: dict | None = None  # strength consumer only; no origin veto')
    needle="    p = replace(p, research_PN_lineage_origins=tuple(lineage['retained_origins']))"
    assert source.count(needle)==1
    source=source.replace(needle,"    p = replace(p, research_PN_lineage_origins=tuple(lineage['retained_origins']),\n                working_full_PN_context=lineage.get('full_history_resolution'))")
    path.write_text(source,encoding='utf8')
    return candidate

def display(selected,c):
    # Execute only the unchanged native display/validator tail; no discovery.
    source=(OUT/'candidate/engine/level_discovery.py').read_text(encoding='utf8')
    start=source.index('    # nearest-level flag = closest level to current price on each side')
    end=source.index('    if observation_audit is not None:',start)
    body=source[start:end]+'    return levels\n'
    namespace=dict(c['d'].__dict__)
    exec(compile('def bounded_display(levels,bars,p,last_price):\n'+body,'<unchanged_native_display_tail>','exec'),namespace)
    return namespace['bounded_display'](deepcopy(selected),c['bars'],c['params'],c['bars'][-1].close)

def main():
    candidate=build();c=m.fixture(candidate);levels,selected,audit=m.replay(c,c['selection'].select_working_levels)
    pure,diagnostics,edges,_=m.experiment_selector(c,True,True)
    _,_,expected=m.replay(c,pure)
    experiment=json.loads((OUT/'experiment_combined.json').read_text(encoding='utf8'))
    checks=[]
    def check(name,value):checks.append({'name':name,'passed':bool(value)})
    check('native_selector_exactly_matches_bounded_combined',audit==expected)
    m.write(OUT/'proposal/final_prewindow_audit_local.json',expected)
    check('strength_components_sum_all598',all(isclose(x['origin_evidence']['strength_bonus'],
        x['origin_evidence']['stopped_movement_score']+x['origin_evidence']['density_score']+
        x['origin_evidence']['body_strength_score'],rel_tol=1e-12,abs_tol=1e-12) for x in audit))
    check('native_discovery_supplies_complete_PN_context',c['params'].working_full_PN_context==c['lineage']['full_history_resolution'])
    check('native_raw_geometry_and_roles_preserved',all(l.structure==r['structure'] for l,r in zip(levels,c['rows'])))
    after={x['price']:x for x in audit};before={x['price']:x for x in c['snap']['selection_audit']}
    helper=importlib.import_module(c['selection'].__package__+'.isolated_reaction_strength')
    target=next(x for x in levels if x.price==83774.3)
    original=c['h'].rebase_bar_indices(before[target.price],-c['offset'])
    profile=deepcopy(target.structure);native=deepcopy(original);full=c['lineage']['full_history_resolution']
    retained={(x['index'],x['kind'],x['price']):x for x in full['retained_origins']}
    def probe(events,parents=retained):
        record=deepcopy(original)
        score,diag=helper.scoped_reaction_strength(c['bars'],target,profile,record,c['params'],
            full_events=events,retained=parents,offset=c['offset'],rebase=c['h'].rebase_bar_indices,
            ordinary_departures=c['selection'].ordinary_departures,origin_evidence=c['selection'].origin_evidence)
        return score,diag,record
    events=deepcopy(full['events'])
    for e in events:e['known_index']=len(c['bars'])+c['offset']
    check('future_context_cannot_change_strength',probe(events)[0]==original['strength_score'])
    check('orphan_context_cannot_change_strength',probe(full['events'],{})[0]==original['strength_score'])
    events=[deepcopy(e) for e in full['events'] if e['index']==405 and e['role']=='false_breakout']
    for e in events:
        for contact in e['suppressed_contacts']:
            contact['kind']='H';contact['price']=c['bars'][405-c['offset']].high
    check('opposite_wick_role_not_transferred',probe(events)[0]==original['strength_score'])
    check('helper_does_not_mutate_native_inputs',target.structure==profile and native==original)
    absent=replace(c['params'],working_full_PN_context=None)
    check('absent_complete_ledger_no_fabricated_restriction',helper.adjust_native_strength(c['bars'],target,profile,deepcopy(original),absent)==original['strength_score'])
    late=replace(c['params'],working_full_PN_context={**full,'as_of_ms':full['as_of_ms']+86400000})
    check('mismatched_cutoff_no_full_history_restriction',helper.adjust_native_strength(c['bars'],target,profile,deepcopy(original),late)==original['strength_score'])
    for price in (97963.2,125849.7,117896.7):
        check(f'protected_exact_audit_{price}',c['h'].rebase_bar_indices(after[price],c['offset'])==before[price])
    check('85211_held_basis_unchanged',c['h'].rebase_bar_indices(after[85211.1]['independent_held_limit_basis'],c['offset'])==before[85211.1]['independent_held_limit_basis'])
    check('new_author_working_constraints_satisfied',after[85211.1]['decision']=='kept' and after[90025.]['decision']=='kept'
        and all(after[p]['decision']!='kept' for p in (83774.3,84244.,83755.3)))
    check('old10_constraints_satisfied',next(x['passed'] for x in experiment['checks'] if x['name']=='old10_selection_constraints'))
    newkept={x.price for x in selected};oldkept={x['price'] for x in c['snap']['selection_audit'] if x['decision']=='kept'}
    removed=sorted(oldkept-newkept);added_prices=sorted(newkept-oldkept)
    check('prewindow_scope_control_keeps_same_selected_result',removed==experiment['selected_removed'] and added_prices==experiment['selected_added'])
    check('all_applied_parents_before_window',all(item['source']['origin_index']<0 for x in audit
        for item in x.get('full_history_isolated_reaction_strength',{}).get('matching_full_context',[])))
    result=OUT/'result';result.mkdir(exist_ok=True)
    for name in ('preselection.json','historical_PN_context.json'):shutil.copyfile(BASE/'result'/name,result/name)
    global_audit=c['h'].rebase_bar_indices(audit,c['offset'])
    shown=display(selected,c);global_shown=c['h'].rebase_bar_indices([asdict(x) for x in shown],c['offset'])
    snap=deepcopy(c['snap']);snap['selection_audit']=global_audit;snap['levels']=global_shown
    kept_ids={(x['bsu_index'],x['price']) for x in global_audit if x['decision']=='kept'}
    shown_ids={(x['bsu_index'],x['price']) for x in global_shown}
    obs=snap['historical_mirror_observation']
    for group in (obs['eligibility'],obs['relation_refusals'],snap['historical_mirror_relations']):
        for row in group:
            key=(row.get('origin_index',row.get('index')),row.get('quoted_price',row.get('price')))
            row['selected_in_working_snapshot']=key in kept_ids
            row['returned_in_snapshot']=key in shown_ids
    snap['bounded_reselection']={'method':'native_selector_saved598_plus_unchanged_native_display_tail',
        'full_discovery_rerun':False,'PN_graph_recomputed':False,'raw_profiles_unchanged':True,
        'observation_geometry_reused_with_exact_identity_membership_refreshed':True,
        'earliest_full_engine_availability_claimed':False}
    m.write(result/'snapshot.json',snap)
    m.write(result/'working_selection.json',{'schema':'bounded_confirmed_limit_strength_selection_v1','candidate':'../candidate',
        'as_of_ms':snap['as_of_ms'],'selection_count':len(selected),'selection':sorted([x for x in global_audit if x['decision']=='kept'],key=lambda x:x['price']),
        'production_promoted':False,'automatic_orders_allowed':False})
    unknown=[p for p in removed if p not in (83774.3,86099.,95700.1)]
    changes=[]
    for price in removed+added_prices:
        changes.append({'price':price,'before':before[price],'after':next(x for x in global_audit if x['price']==price),
            'author_status':'unassessed_change' if price in unknown or price==86099. else 'explicit_supervision_context'})
    m.write(OUT/'selection_change_audit.json',{'schema':'bounded_strength_selection_changes_v1','changes':changes,
        'unknown_removed_prices':unknown,'Apr13_remains_pending':True,'removed_does_not_mean_author_negative':True})
    changed=[p.relative_to(candidate).as_posix() for p in candidate.rglob('*.py') if (BASE/'candidate'/p.relative_to(candidate)).exists()
             and p.read_bytes()!=(BASE/'candidate'/p.relative_to(candidate)).read_bytes()]
    added=[p.relative_to(candidate).as_posix() for p in candidate.rglob('*.py') if not (BASE/'candidate'/p.relative_to(candidate)).exists()]
    check('candidate_changes_confined_to_wiring_and_pure_consumer',set(changed)=={'engine/level_selection.py','engine/level_discovery.py'} and added==['engine/isolated_reaction_strength.py'])
    bindings=dict(c['bindings'])
    for p in [Path(__file__),OUT/'mechanism_experiment.py',OUT/'proposal/isolated_reaction_strength.py',OUT/'experiment_combined.json',
              OUT/'selection_change_audit.json',ROOT/'_knowledge_base/user_level_feedback.jsonl',
              *candidate.rglob('*.py'),*result.glob('*.json')]:
        bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    report={'schema':'confirmed_limit_strength_native_bounded_report_v1','checks':checks,'all_checks_passed':all(x['passed'] for x in checks),
        'raw_count':len(c['rows']),'baseline_selected_count':25,'selected_count':len(selected),'displayed_count':len(shown),
        'selected_removed':removed,'selected_added':added_prices,
        'unknown_removed_prices':unknown,'Apr13_comparative_displacement_not_author_negative':True,
        'candidate_path':candidate.relative_to(ROOT).as_posix(),'result_paths':{p.stem:p.relative_to(ROOT).as_posix() for p in result.glob('*.json')},
        'scope':'Native selector and native display tail on saved598 profiles, complete cached701-bar retained PN context; no native discovery or PN recomputation.',
        'fullheldknownscope':{'held_basis_global_known_index':421,'channel_window_global_end_index':439,
            'current_cutoff_only':True,'held_basis_not_claimed_known_on_Dec1':True,'earliest_actual_engine_availability_claimed':False},
        'consumer_scope':'Only full retained PN parents with origin before the working window are added. Only profiles lacking independent own PN, own turn, held-limit/dense proof, and own ordinary departure outside matched foreign context lose strength at exact LP/chop endpoints. Protected profiles remain outside this consumer; no universal zero-LP claim.',
        'comparison_scope':'Existing spacing conflicts only: independently held own clean-limit channel boundary precedes a mirror-only origin with only later reaction evidence. No extra numeric coefficient or threshold.',
        'additional_exact_author_negative':{'price':95700.1,'date':'2025-05-03','kind':'L','source':'_knowledge_base/user_level_feedback.jsonl','physical_line':237,'note':'нету сильной реакции от уровня'},
        'limitations':['Five additional working removals lack current exact author labels and remain unassessed.',
            'Full retained PN subset is not exhaustive coverage of every historical level type.',
            'No formula change inferred literally from primary lectures; this is a scoped engineering interpretation.',
            'No production or trading performance validation.'],
        'accepted_for_research':False,'research_acceptance_requires_independent_review_and_unknown_change_decision':True,
        'production_promotion_allowed':False,'changed_candidate_files':changed,'added_candidate_files':added,'source_hashes':bindings}
    m.write(OUT/'final_mechanism_report.json',report)
    print(json.dumps({k:report[k] for k in ('all_checks_passed','raw_count','selected_count','displayed_count','selected_removed','selected_added','unknown_removed_prices')},indent=2))

if __name__=='__main__':main()
