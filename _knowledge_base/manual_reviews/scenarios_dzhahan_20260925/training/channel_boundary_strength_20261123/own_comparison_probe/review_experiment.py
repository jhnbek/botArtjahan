"""Read-only independent review of the one fresh Dec17 own-score experiment."""
from pathlib import Path
import hashlib,json

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'author_90422_rejection_20261123'
REF=T/'level_group_coverage_20261123/historical_availability/2025-12-17'
RUN=STAGE/'experiments/candidate_own_compare/2025-12-17'
HASHES={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
    return json.loads(p.read_text('utf-8-sig'))
def walk(value,path=''):
    if isinstance(value,dict):
        yield path,value
        for k,v in value.items():yield from walk(v,path+'/'+str(k))
    elif isinstance(value,list):
        for n,v in enumerate(value):yield from walk(v,path+'/'+str(n))
def main():
    old=read(REF/'snapshot.json');new=read(RUN/'snapshot.json')
    rawold=read(REF/'preselection.json');rawnew=read(RUN/'preselection.json')
    verification=read(RUN/'verification.json');gate=read(OUT/'J0242_experiment.json')
    runtime=read(STAGE/'runtime_before.json')
    runtime_differences=[p for p,h in runtime.items() if sha(ROOT/p)!=h]
    source_differences=[p for p,h in verification['source_hashes'].items() if sha(ROOT/p)!=h]
    oldrows={(r['price'],r['bsu_index']):r for r in old['selection_audit']}
    newrows={(r['price'],r['bsu_index']):r for r in new['selection_audit']}
    common=oldrows.keys()&newrows.keys()
    fields=('independent_strength','strength_score','native_admission_strength_score',
            'reaction_episodes','origin_evidence','stopping_contacts','interaction_chopping',
            'channel_standalone_stop_quality','confirmed_inflection','clean_contact_count','type_confluence')
    field_differences={field:[list(k) for k in common if oldrows[k].get(field)!=newrows[k].get(field)] for field in fields}
    changes=[{'identity':list(k),'date':newrows[k]['bsu_time'],
        'old_decision':oldrows[k]['decision'],'new_decision':newrows[k]['decision'],
        'old_reasons':oldrows[k]['reasons'],'new_reasons':newrows[k]['reasons']}
        for k in sorted(common) if oldrows[k]['decision']!=newrows[k]['decision'] or oldrows[k]['reasons']!=newrows[k]['reasons']]
    keptold={k for k,r in oldrows.items() if r['decision']=='kept'}
    keptnew={k for k,r in newrows.items() if r['decision']=='kept'}
    asof=new['as_of_ms'];last=new['closed_D1_count']-1
    future=[];windows=[]
    clocks={'as_of_ms','known_at_ms','observed_closed_at_ms','requested_as_of_ms',
        'observed_closed_cutoff_ms','actual_close_time_ms','confirmation_at_ms','channel_known_at_ms',
        'first_actual_available_at_ms','comparison_known_at_ms','formation_known_at_ms'}
    for pointer,obj in walk({'snapshot':new,'preselection':rawnew}):
        for key,value in obj.items():
            if key in clocks and isinstance(value,(int,float)) and value>asof:
                future.append({'path':pointer+'/'+key,'value':value,'cutoff':asof})
            if key=='end_index' and pointer.endswith('/history_window'):
                windows.append(type(value) is int and 0<=obj['start_index']<=value<=last+1
                    and value-obj['start_index']==obj['retained_count'])
                continue
            if (key.endswith('_index') or key=='index') and type(value) is int and value>last:
                future.append({'path':pointer+'/'+key,'value':value,'last_closed_index':last})
    candidate=STAGE/'candidate_own_compare'
    filesold={p.relative_to(BASE/'candidate').as_posix():sha(p) for p in (BASE/'candidate').rglob('*.py')}
    filesnew={p.relative_to(candidate).as_posix():sha(p) for p in candidate.rglob('*.py')}
    changed_files=[p for p in filesold.keys()|filesnew.keys() if filesold.get(p)!=filesnew.get(p)]
    views=[r['channel_comparison'] for r in newrows.values() if 'channel_comparison' in r]
    checks={'runner_checks_pass':verification['all_checks_passed'] is True,
        'same_closed421_asof':old['as_of_ms']==asof and old['closed_D1_count']==new['closed_D1_count']==421,
        'raw_preselection_exact':rawold==rawnew,'all503_identities_exact':oldrows.keys()==newrows.keys() and len(newrows)==503,
        'all_own_native_reactions_roles_and_clocks_exact':not any(field_differences.values()),
        'proved_catalog_exact':old['formation_catalog']['proved_formation_records']==new['formation_catalog']['proved_formation_records'],
        'pending_catalog_exact':old['formation_catalog']['pending_candidates']==new['formation_catalog']['pending_candidates'],
        'new_comparison_is_own_score':all(r['channel_comparison']['score']==r['strength_score'] for r in newrows.values() if 'channel_comparison' in r),
        'new_comparison_cutoff_exact':bool(views) and all(v['as_of_ms']==asof for v in views),
        'no_future_evidence_clock':not future,'history_exclusive_windows_valid':all(windows),
        'only_two_declared_candidate_files_changed':set(changed_files)=={'engine/level_selection.py','engine/side_channel_quality.py'},
        'runner_bound_sources_exact':not source_differences,'runtime_and_models_unchanged':not runtime_differences,
        'J0242_gate_input_valid':gate['all_input_checks_passed'] is True,
        'not_connected_to_model_or_orders':new['active_model_connected'] is False and new['automatic_orders_allowed'] is False}
    for p in [Path(__file__),STAGE/'run_experiment.py',*sorted(candidate.rglob('*.py'))]:
        HASHES[p.relative_to(ROOT).as_posix()]=sha(p)
    result={'schema':'independent_closed_own_comparison_experiment_review_v1',
        'technical_checks':checks,'all_technical_checks_passed':all(checks.values()),
        'known_J0242_semantic_contract_passed':gate['pass'],
        'all_checks_passed':all(checks.values()) and gate['pass'],
        'working_count_before':len(keptold),'working_count_after':len(keptnew),
        'added_selected_identities':[list(k) for k in sorted(keptnew-keptold)],
        'removed_selected_identities':[list(k) for k in sorted(keptold-keptnew)],
        'decision_reason_changes':changes,'field_differences':field_differences,
        'future_evidence':future,'candidate_changed_files':changed_files,
        'source_differences':source_differences,'runtime_differences':runtime_differences,
        'J0242_selected_conflicts':gate['selected_historical_group_conflicts'],
        'adoption_recommended':False,
        'scope':'One fresh December17 closed-prefix comparison experiment. Technical invariants do not waive historical author rejection. No independent rerun, own-chop termination implementation, additional author gates, other dates, other assets or profitability claim.',
        'source_hashes':HASHES}
    (OUT/'experiment_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({k:result[k] for k in ('all_technical_checks_passed','known_J0242_semantic_contract_passed','all_checks_passed','added_selected_identities','removed_selected_identities')}))
if __name__=='__main__':main()
