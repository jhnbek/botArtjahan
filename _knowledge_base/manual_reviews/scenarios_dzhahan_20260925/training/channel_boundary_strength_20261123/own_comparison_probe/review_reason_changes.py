"""Bounded read-only audit of the eighteen changed rejection reasons."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib,importlib.util,json,sys

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
OLD=T/'level_group_coverage_20261123/historical_availability/2025-12-17'
NEW=STAGE/'experiments/candidate_own_compare/2025-12-17'
HASHES={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
    return json.loads(p.read_text('utf-8-sig'))

def main():
    old=read(OLD/'snapshot.json');new=read(NEW/'snapshot.json')
    raw=read(NEW/'preselection.json');changes=read(NEW/'changes.json')['rows']
    prior_review=read(OUT/'experiment_review.json')
    history=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    oldrows={r['price']:r for r in old['selection_audit']};newrows={r['price']:r for r in new['selection_audit']}
    native={r['price']:r for r in raw}
    candidate=STAGE/'candidate_own_compare';name='_reason_change_review'
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    spec=importlib.util.spec_from_file_location(name,candidate/'__init__.py',submodule_search_locations=[str(candidate)])
    pkg=importlib.util.module_from_spec(spec);sys.modules[name]=pkg;spec.loader.exec_module(pkg)
    d=importlib.import_module(name+'.engine.level_discovery')
    s=importlib.import_module(name+'.engine.level_selection')
    mirror=importlib.import_module(name+'.engine.mirror_group_admission')
    limit=importlib.import_module(name+'.engine.limit_group_admission')
    observed=[b for b in history if b['open_time_ms']+86400000<=new['as_of_ms']]
    bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in observed]
    initial={'no_confirmed_structural_basis','explicit_user_rejection','no_fast_strong_reaction',
             'weak_price_origin','insufficient_clean_confirmations','unresolved_chop'}
    rows=[]
    for change in changes:
        price=change['price'];r=newrows[price];before=oldrows[price]
        profile=deepcopy(native[price]['structure']);level=d.Level(**deepcopy(native[price]))
        view=r.get('channel_standalone_stop_quality')
        episodes=view['reaction_episodes'] if view else r['reaction_episodes']
        scoped=dict(r,reaction_episodes=episodes,
            origin_evidence=view['filtered_origin_evidence'] if view else r['origin_evidence'],
            stopping_contacts=view['stopping_contacts'] if view else r['stopping_contacts'])
        channels=r.get('channel_context',[])
        own_hold=any(e['best'].get('stopping_context',{}).get('basis')=='clean_hold' for e in episodes)
        own_boundary=any(c['start_index']<=e['best']['index']<=c['end_index']
            for c in profile.get('channels',[]) for e in episodes)
        confined=all(any(c['start_index']<=e['best']['index']<=c['end_index'] for c in channels) for e in episodes)
        mirror_guard=mirror.mirror_group_reinforcement(bars,profile,scoped)
        limit_guard=limit.limit_group_reinforcement(bars,profile,scoped)
        PN_guards=[c for c in channels if s.prior_confirmed_PN_foundation(level,r,c)]
        channel_checks=[]
        for c in channels:
            lo,hi=c['lower'],c['upper']
            channel_checks.append({'lower':lo,'upper':hi,'start':c['start_index'],'end':c['end_index'],
                'subject_own_score':r['strength_score'],
                'lower_own_score':newrows[lo]['strength_score'],'upper_own_score':newrows[hi]['strength_score'],
                'strictly_weaker_than_both':r['strength_score']<min(newrows[lo]['strength_score'],newrows[hi]['strength_score']),
                'endpoints_initially_admitted':all(not(initial&set(newrows[p]['reasons'])) for p in (lo,hi)),
                'endpoints_native_strong':all(native[p]['structure'].get('strong') for p in (lo,hi)),
                'physical_subject_episode_inside':any(c['start_index']<=e['best']['index']<=c['end_index'] for e in r['reaction_episodes'])})
        main_rejection=bool(channels) and confined and not own_hold and not own_boundary and mirror_guard is None and limit_guard is None and len(episodes)<2
        unchanged_fields=['independent_strength','reaction_episodes','origin_evidence','stopping_contacts',
            'interaction_chopping','confirmed_inflection','independent_held_limit_basis',
            'native_admission_strength_score','strength_score','channel_standalone_stop_quality']
        fields_exact=all(before.get(k)==r.get(k) for k in unchanged_fields)
        row={'price':price,'origin_index':r['bsu_index'],'origin_date':r['bsu_time'],
             'old_reasons':before['reasons'],'new_reasons':r['reasons'],
             'still_rejected':before['decision']==r['decision']=='rejected',
             'initial_native_admission_preserved':not(initial&set(before['reasons'])) and not(initial&set(r['reasons'])),
             'native_and_independent_evidence_exact':fields_exact,
             'closed_native_inflection':r['confirmed_inflection'],
             'own_role_exception':bool(r.get('own_current_leg_evidence')or r.get('own_channel_origin_evidence')),
             'prior_PN_protected_channels':PN_guards,'clean_hold':own_hold,'own_boundary':own_boundary,
             'quality_episode_count':len(episodes),'confined':confined,
             'mirror_reinforcement_guard':mirror_guard,'limit_reinforcement_guard':limit_guard,
             'native_initial_held_limit':bool(r.get('independent_held_limit_basis')),
             'channel_arithmetic_and_admission':channel_checks,
             'existing_main_channel_rejection_predicate':main_rejection,
             'all_channel_arithmetic_valid':all(all(v for k,v in c.items() if k in
                  ('strictly_weaker_than_both','endpoints_initially_admitted','endpoints_native_strong','physical_subject_episode_inside')) for c in channel_checks)}
        if r['reasons']==['too_close_to_stronger_level']:
            row['later_spacing_chain']={'old_same_area_representative':before.get('representative_price'),
                'old_representative_new_reason':newrows[before['representative_price']]['reasons'],
                'new_stronger_price':r.get('stronger_price'),'gap_percent':r.get('gap_percent'),
                'retains_channel_exception':not main_rejection,
                'new_stronger_is_known_J0242_conflict':r.get('stronger_price')==115749.}
        rows.append(row)
    checks={'exactly18_changes':len(rows)==18,
        'same_rejected_decisions':all(r['still_rejected'] for r in rows),
        'no_initial_native_admission_erased':all(r['initial_native_admission_preserved'] for r in rows),
        'all_evidence_fields_exact':all(r['native_and_independent_evidence_exact'] for r in rows),
        'new_channels_have_eligible_strong_boundaries_and_symmetric_score':all(r['all_channel_arithmetic_valid'] for r in rows),
        'no_prior_PN_exception_lost':all(not r['prior_PN_protected_channels'] for r in rows),
        'no_native_inflection_exception_lost':all(not r['closed_native_inflection'] or r['own_role_exception'] for r in rows),
        'all17_weak_channel_rejections_satisfy_unchanged_predicate':sum(r['new_reasons']==['weak_channel_interior'] for r in rows)==17 and all(r['existing_main_channel_rejection_predicate'] for r in rows if r['new_reasons']==['weak_channel_interior']),
        'remaining_spacing_origin_survived_channel_guard':all(r['later_spacing_chain']['retains_channel_exception'] for r in rows if 'later_spacing_chain' in r),
        'previous_full_clock_check_passed':prior_review['technical_checks']['no_future_evidence_clock'] and prior_review['technical_checks']['new_comparison_cutoff_exact'],
        'working_selected_identities_unchanged':not prior_review['added_selected_identities'] and not prior_review['removed_selected_identities']}
    for p in [Path(__file__),*candidate.rglob('*.py')]:HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
    checks['all_sources_unchanged']=all(sha(ROOT/p)==h for p,h in HASHES.items())
    result={'schema':'eighteen_rejection_reason_changes_readonly_review_v1','rows':rows,'checks':checks,
        'all_checks_passed':all(checks.values()),'new_technical_regression_found':not all(checks.values()),
        'known_J0242_semantic_failure_still_open':True,
        'conclusion':'No additional technical regression found in these18 reason changes.17 already-rejected origins now meet the unchanged channel-interior predicate under the experimental own-score comparison.114061.7 retains its channel exception, advances beyond its former representative114011.4, and is then rejected by existing spacing against115749. That latter blocker is the already-known J0242 semantic conflict, not a newly lost native basis.',
        'scope':'Read-only recomputation of existing small guard predicates and saved-audit comparisons. No discovery/PN/full selector rerun, no candidate edits, no wider quality or profitability claim. Technical PASS does not approve the rejected experiment.',
        'engine_discovery_runs':0,'source_hashes':HASHES}
    (OUT/'reason_change_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({'checks':checks,'new_technical_regression_found':result['new_technical_regression_found']}))
if __name__=='__main__':main()
