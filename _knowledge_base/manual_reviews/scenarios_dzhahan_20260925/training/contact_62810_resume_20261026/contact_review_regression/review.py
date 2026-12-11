"""Bounded saved-result causal review. No selector, PN or candidate edits."""
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from math import isfinite, isclose
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'limit_group_quality_20261023';NEW=OUT.parent
HASHES={}
def bind(p):
    HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def display(value):
    if isinstance(value,float) and not isfinite(value):return str(value)
    if isinstance(value,(tuple,list)):return [display(v) for v in value]
    return value

def main():
    old=read(BASE/'result/snapshot.json');new=read(NEW/'result/snapshot.json')
    before=read(BASE/'result/preselection.json');after=read(NEW/'result/preselection.json')
    changes=read(NEW/'all_changes.json');raw_changes=read(NEW/'raw_changes.json')
    public=read(NEW/'public_report.json')
    read(T/'author_one_ATR_spacing_20261026/source_preferences_v33.json')
    read(T/'author_one_ATR_spacing_20261026/author_confirmation.json')
    sep=read(T/'foreign_contact_scope_20261014/author_instruction.json')
    inputs=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    offset=inputs['global_offset']
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    package='_late_limit_regression_readonly'
    spec=importlib.util.spec_from_file_location(package,NEW/'candidate/__init__.py',submodule_search_locations=[str(NEW/'candidate')])
    mod=importlib.util.module_from_spec(spec);sys.modules[package]=mod;spec.loader.exec_module(mod)
    g=importlib.import_module(package+'.engine.level_structure')
    h=importlib.import_module(package+'.engine.level_history')
    local=importlib.import_module(package+'.engine.local_chop_selection')
    ob={r['price']:r for r in old['selection_audit']};na={r['price']:r for r in new['selection_audit']}
    rb={r['price']:r for r in before};ra={r['price']:r for r in after}
    parent,alias,child=117896.7,117900.0,119844.9  # evaluated identities, never an engine input rule
    first=g.profile_priority(ra[parent]['structure']);second=g.profile_priority(ra[alias]['structure'])
    def working_key(price):
        value=g.profile_priority(ra[price]['structure'])
        return (*value[:7],-na[price]['strength_score'],*value[8:])
    # Isolated existing relation: do not rerun selection or propose resurrection.
    full=[SimpleNamespace(open_time=b['open_time_ms']) for b in market['bars']
          if b['open_time_ms']+86400000<=new['as_of_ms']]
    def lv(price):
        r=h.rebase_bar_indices(deepcopy(ra[price]),offset)
        return SimpleNamespace(**{k:r[k] for k in ('price','structure','basis_tags','higher_timeframe_confirmed','bsu_index','bsu_time')})
    current_relation=local.local_chop_neighbor_relation(full,lv(child),lv(parent),na)
    counter=deepcopy(na);counter[parent]['decision']='kept'
    restored_relation=local.local_chop_neighbor_relation(full,lv(child),lv(parent),counter)
    basekept={p for p,r in ob.items()if r['decision']=='kept'};newkept={p for p,r in na.items()if r['decision']=='kept'}
    keys={p:g.profile_priority(r['structure']) for p,r in ra.items()
          if 'exact_price_contact_count' in r.get('structure',{})}
    workkeys={p:working_key(p) for p in keys}
    pairs_checked=0;prefix_preserved=True
    prices=list(keys)
    for i,p in enumerate(prices):
        for q in prices[i+1:]:
            if keys[p][:7]!=keys[q][:7]:
                pairs_checked+=1
                prefix_preserved &= (keys[p]<keys[q])==(workkeys[p]<workkeys[q])
    oldalias,newalias=rb[alias]['structure'],ra[alias]['structure']
    chain=[]
    for p in [parent,alias,child,117374.5]:
        chain.append(dict(price=p,origin=na[p]['bsu_time'],
            before={k:ob[p].get(k) for k in ('decision','reasons','strength_score','representative_price','stronger_price')},
            after={k:na[p].get(k) for k in ('decision','reasons','strength_score','representative_price','stronger_price')}))
    oldbonus=min(2,len(oldalias['channels']));newbonus=min(2,len(newalias['channels']))
    checks={
        'same687_raw_identity_set':set(rb)==set(ra) and len(ra)==687,
        'reported20_to20_only119844_added117896_removed':len(basekept)==len(newkept)==20 and newkept-basekept=={child} and basekept-newkept=={parent},
        'first_full_experiment_correctly_failed_v33':public['all_checks_passed'] is False and public['checks']['all_v33_constraints'] is False,
        '117896_reaction_and_origin_evidence_exact':ob[parent]['reaction_episodes']==na[parent]['reaction_episodes'] and ob[parent]['origin_evidence']==na[parent]['origin_evidence'],
        '117896_working_score_exact':ob[parent]['strength_score']==na[parent]['strength_score'],
        '117896_removed_by_same_area117900':na[parent]['reasons']==['same_area_qualified_origin'] and na[parent]['representative_price']==alias,
        '117900_original_missing_reaction_recovered':ob[alias]['reasons']==['no_fast_strong_reaction'] and len(na[alias]['reaction_episodes'])==1,
        '117900_raw_priority_wins_equal_first7':first[:7]==second[:7] and second<first,
        '117896_working_score_strictly_stronger':na[parent]['strength_score']>na[alias]['strength_score'],
        'proposed_working_tiebreak_keeps_first7_and_suffix':all(keys[p][:7]==workkeys[p][:7] and keys[p][8:]==workkeys[p][8:] for p in keys),
        'all_distinct_higher_priority_orders_unchanged':prefix_preserved,
        'proposed_tiebreak_selects_stronger_pair_coordinate':working_key(parent)<working_key(alias),
        'same_price_zone_native_test_true':g.same_price_zone(ra[parent]['structure'],ra[alias]['structure'],g.StructureParams()),
        '117900_also_lost_after_suppressing_parent':na[alias]['reasons']==['too_close_to_stronger_level'] and na[alias]['stronger_price']==117374.5,
        '119844_entire_raw_profile_exact':rb[child]==ra[child],
        '119844_reaction_origin_score_exact':all(ob[child][k]==na[child][k]for k in ('reaction_episodes','origin_evidence','strength_score','interaction_chopping')),
        'actual_rejected_parent_disables_existing_local_chop_relation':current_relation is None,
        'restoring_only_parent_selected_status_reproduces_original_local_chop_witness':restored_relation==ob[child]['local_chop_neighbor'],
        '117900_channel_bonus_unchanged':oldbonus==newbonus==1,
        '117900_structural_delta_from_one_episode_one_precise_one_touch':isclose(newalias['strength_score']-oldalias['strength_score'],3.1,abs_tol=1e-12) and newalias['strong_reaction_count']==oldalias['strong_reaction_count']+1 and newalias['precise_contact_count']==oldalias['precise_contact_count']+1 and newalias['contact_count']==oldalias['contact_count']+1,
    }
    for name in ['level_selection','level_structure','local_chop_selection','held_boundary_priority','level_discovery','late_limit_confirmation','mirror_group_admission']:
        bind(NEW/f'candidate/engine/{name}.py')
    bind(Path(__file__))
    report=dict(schema='saved_native_late_contact_regression_causal_review_v1',all_checks_passed=all(checks.values()),checks=checks,source_hashes=HASHES,
        scope='Read-only old/new saved profile and audit comparison, native two-profile priority/same-area functions and one existing local-chop relation control. No full selector, PN/discovery replay or candidate edit.',
        actual_chain=chain,
        cause='Recovered Sep18 makes alias117900 independently eligible. Same-area representative merge ranks its raw structural score9.4 above117896.7 score8.775 although current working strength is lower3.65829 versus5.24683. It suppresses117896.7 before1.5% spacing, then itself loses to117374.5. Without the selected confirmed-PN parent, the unchanged existing local-chop rule no longer excludes119844.9. This is an inconsistent quality comparator and sequential dependency, not lost PN roles/reaction or a new119844 score.',
        role_scope={'accepted_117896':{'source_path':str((T/'foreign_contact_scope_20261014/author_instruction.json').relative_to(ROOT)).replace('\\','/'),'exact_answer':sep['exact_user_answer']},'no_transferred_author_label':'The ordinary Sep18 contact can be valid on both nearby observed quotes. That does not give the Aug9 technical coordinate a stronger-author-label or deny the Jul10 PN foundation.'},
        exact_priorities={str(parent):display(first),str(alias):display(second)},
        proposed_priorities={str(parent):display(working_key(parent)),str(alias):display(working_key(alias))},
        comparator_contract={'change':'Only tuple element7: replace negative raw profile strength with negative already computed working score. Keep elements0–6 and8–9 exactly.',
            'higher_priority_pair_controls':pairs_checked,'stored_profiles_with_native_priority_fields':len(keys),
            'empty_stored_structures_not_recomputed':len(ra)-len(keys),'no_new_numeric_threshold':True,'no_PN_or_price_branch':True,
            'scope':'Before same-area representative rejection; no resurrection of a line already removed by a later filter.',
            'required_full_validation':'All687 identities, actual changed set, allv33 overrides, former8+2 negatives,71805/97963,59081out58042kept; preserve exact/round/group/mirror distinctions and equal-working-score deterministic suffix.',
            'risks':['Working strength still contains engineering heuristics and unresolved reaction attribution; a ranking consistency fix does not validate62810 Aug13–21 gain.','More same-priority aliases may reorder; full collateral assessment is required.','A universally preferred PN/single-origin rule is not inferred. Group/mirror alternatives retain their existing higher-priority criteria.']},
        channel_refresh={'117896_before':rb[parent]['structure']['channels'],'117896_after':ra[parent]['structure']['channels'],
            '117900_before':oldalias['channels'],'117900_after':newalias['channels'],
            '117900_old_channel_bonus':oldbonus,'117900_new_channel_bonus':newbonus,
            'assessment':'Fresh channel geometry changes actual partner/windows, and117900 receives an interior0.75 penalty while the preknown PN117896 retains its existing protection. The decisive merge nevertheless uses raw structural priority. Equal channel bonuses show the raw3.1 increase was the recovered ordinary contact/episode, not a new channel bonus.'},
        local_chop_counterfactual={'operation':'Set only117896 decision back to kept in copied current records, invoke existing relation for119844; no selection replay or forced finalkeep.','restored_witness':restored_relation},
        source_policy='v33 confirms oneD1ATR and excludes59081. No spacing revocation/reopening or price blacklist is proposed.119844 override remains a failed quality constraint of this first experiment.',
        promotion_allowed=False)
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'failed':[k for k,v in checks.items()if not v],'higher_priority_pair_controls':pairs_checked,'sha256':hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()}))

if __name__=='__main__':main()
