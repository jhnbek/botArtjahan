"""Exercise the pure source assessor on real frozen frames and in-memory faults."""
from copy import deepcopy
from pathlib import Path
import json
import evaluate as e

OUT=Path(__file__).resolve().parent

def accepted(frame):
    return next(r for r in frame['rows'] if r['price']==frame['accepted']['price'])
def rejected(frame):
    return next(r for r in frame['rows'] if r['price']==frame['rejected']['price'])
def own(frame):return accepted(frame)['independent_strength']
def event(frame,date):return next(x for x in own(frame)['profile']['events'] if x.get('time','')[:10]==date and x.get('kind')=='L')
def origin_evidence(frame):return next(x for x in own(frame)['origin_strength_evidence']['body_strength_evidence'] if 'price_origin' in x.get('sources',[]))
def set_final(frame,decision,reasons):
    row=accepted(frame);row['decision']=decision;row['reasons']=reasons
    frame['selected_identities']=[x for x in frame['selected_identities'] if tuple(x)!=e.row_id(row)]
    if decision=='kept':frame['selected_identities'].append(list(e.row_id(row)))
def restore_may27(frame):
    row=rejected(frame);row['decision']='kept';row['reasons']=[]
    frame['selected_identities'].append(list(e.row_id(row)))
def lose_origin(frame):frame['rows'].remove(accepted(frame))
def stale_j97(frame):frame['source_scopes']['j97'].update(status='active',superseded_by=[])
def mix_may19(frame):frame['source_scopes']['j240'].update(origin_date='2025-05-19',price=107134.3)
def no_origin_strength(frame):
    data=own(frame)['origin_strength_evidence'];data['body_strength_evidence']=[x for x in data['body_strength_evidence'] if 'price_origin' not in x.get('sources',[])]
def future_proof(frame):
    index=len(frame['market'])+10
    frame['proof']['confirmation_index']=index-frame['params_offset']
    frame['proof']['closed_ordinary_departure_validation']['known_index']=index-frame['params_offset']
def backdate_all_proof_clocks(frame):
    p=frame['proof'];v=p['closed_ordinary_departure_validation'];i=p['index'];full=i+frame['params_offset']
    p['confirmation_index']=i;p['confirmation_time']=accepted(frame)['bsu_time']
    v.update(known_index=i,context_known_index=i,known_at_ms=frame['market'][full]['open_time_ms']+e.DAY)
    origin_evidence(frame)['known_index']=full
def lp_to_ordinary(frame):event(frame,'2025-09-01').update(role='touch',confirms_level=True,entry_context_only=False)
def delete_lp(frame):own(frame)['profile']['events'].remove(event(frame,'2025-09-01'))
def move_origin_to_lp(frame):
    row=accepted(frame);lp=event(frame,'2025-09-01');row.update(price=lp['price'],bsu_index=lp['index'],bsu_time=lp['time'])
def alter_may20(frame):
    item=next(x for x in own(frame)['profile']['events'] if x.get('time','')[:10]=='2025-05-20')
    item.update(role='false_breakout',confirms_level=False,entry_context_only=True)
def normalize_proof(frame):
    offset=frame['params_offset']
    def walk(obj):
        if isinstance(obj,dict):
            for key,value in obj.items():
                if (key=='index' or key.endswith('_index')) and type(value) is int:obj[key]=value+offset
                else:walk(value)
        elif isinstance(obj,list):
            for item in obj:walk(item)
    walk(frame['proof']);frame['params_offset']=0
def add_unreviewed_alias(frame):
    row=deepcopy(accepted(frame));idx=next(i for i,b in enumerate(frame['market']) if e.date_of(b)=='2025-07-07')
    bar=frame['market'][idx];time=e.datetime.fromtimestamp(bar['open_time_ms']/1000,e.timezone.utc).isoformat()
    row.update(price=bar['low'],bsu_index=idx,bsu_time=time,decision='kept',reasons=[])
    row['independent_strength'].update(price=bar['low'],origin_index=idx)
    row['independent_strength']['profile'].update(price=bar['low'],bsu_index=idx,bsu_time=time)
    frame['rows'].append(row);frame['selected_identities'].append(list(e.row_id(row)))

NEGATIVES=[
    ('accepted_origin_removed',lose_origin,'accepted_Aug29_origin_present'),
    ('accepted_inflection_role_removed',lambda f:own(f).update(confirmed_inflection=False),'Aug29_independent_inflection_role'),
    ('accepted_type_removed',lambda f:own(f)['type_confluence']['types'].remove('inflection'),'Aug29_independent_inflection_role'),
    ('own_origin_evidence_removed',no_origin_strength,'audit_own_origin_proof_matches_producer'),
    ('stale_J0097_reactivated',stale_j97,'J0097_superseded_type_only'),
    ('whole_core_veto_substituted_for_line_origin',lambda f:f['source_scopes']['j240'].update(scope='mirror_pair'),'J0240_whole_reviewed_origin_not_pair_veto'),
    ('inferred_pair_promoted_to_training_label',lambda f:f['source_scopes']['pair'].update(status='explicit',pairwise_label=1,strict_pairwise_training_eligible=True),'May27_Aug29_pair_remains_inferred'),
    ('May19_explanation_misbound_to_May27',mix_may19,'source_J0240_is_May27_not_May19'),
    ('May27_working_rejection_lost',restore_may27,'May27_working_rejection_preserved'),
    ('accepted_kind_changed_to_high',lambda f:own(f)['profile'].update(kind='H'),'Aug29_exact_OHLC_identity'),
    ('accepted_date_changed',lambda f:accepted(f).update(bsu_time='2025-08-30T00:00:00+00:00'),'accepted_Aug29_origin_present'),
    ('accepted_full_index_changed',lambda f:accepted(f).update(bsu_index=312),'Aug29_exact_OHLC_identity'),
    ('accepted_own_origin_index_changed',lambda f:own(f).update(origin_index=217),'Aug29_exact_OHLC_identity'),
    ('accepted_nearby_price_substituted',lambda f:accepted(f).update(price=107433.0),'accepted_Aug29_origin_present'),
    ('proof_kind_changed',lambda f:f['proof'].update(kind='H'),'own_leg_proof_origin_bound'),
    ('proof_local_offset_wrong',lambda f:f.update(params_offset=f['params_offset']+1),'own_leg_proof_origin_bound'),
    ('audit_future_known_clock',lambda f:origin_evidence(f).update(known_index=len(f['market'])+1),'audit_own_origin_proof_matches_producer'),
    ('producer_future_known_clock',future_proof,'late_own_leg_proof_closed_clock'),
    ('confirmation_date_mismatches_index',lambda f:f['proof'].update(confirmation_time='2025-09-10T00:00:00+00:00'),'late_own_leg_proof_closed_clock'),
    ('coherent_but_backdated_late_proof',backdate_all_proof_clocks,'late_proof_not_backdated_from_bound_producer'),
    ('Sep1_LP_converted_to_ordinary',lp_to_ordinary,'September1_LP_not_ordinary_or_new_origin'),
    ('Sep1_LP_evidence_deleted',delete_lp,'September1_LP_not_ordinary_or_new_origin'),
    ('Aug29_origin_moved_to_Sep1_wick',move_origin_to_lp,'accepted_Aug29_origin_present'),
    ('May20_historical_support_retyped_LP',alter_may20,'May20_dated_confirmation_preserved'),
    ('July7_new_negative_label',lambda f:f['source_scopes']['july7'].update(status='explicit',pairwise_label=-1),'July7_not_new_negative_label'),
    ('representative_reassigned_to_May27',lambda f:rejected(f).update(representative_price=f['rejected']['price']),'Aug29_representative_preserved'),
    ('close_rule_replaced_by_wick_rule',lambda f:f['close_rule'].update(definition='Low[current] < Low[previous]'),'author_close_rule_unchanged'),
    ('equal_close_wrongly_counts_as_update',lambda f:f['close_rule'].update(equal_closes_update_lows=True),'author_close_rule_unchanged'),
    ('Aug30_claimed_lower_close',lambda f:f['proof']['context'].update(next_close_extends_leg=True),'Aug30_lower_wick_higher_close_is_valid'),
    ('wrong_market_identity',lambda f:f['market_identity'].update(symbol='ETHUSDT'),'market_identity'),
    ('unproved_mirror_context_index',lambda f:own(f)['profile'].update(mirror_pair=[209,217]),'observed_mirror_context_is_dated_ordinary'),
    ('group_veto_applied_to_accepted_origin',lambda f:set_final(f,'rejected',['J0240_shared_mirror_core_blacklist']),None),
]

def main():
    runs={};controls=[];hashes={e.rel(Path(__file__)):e.sha(Path(__file__)),e.rel(Path(e.__file__)):e.sha(Path(e.__file__))}
    frames={}
    for case in e.CASES:
        frame,binding=e.load_inputs(case);frames[case]=frame;hashes.update(binding['source_hashes'])
        result=e.assess(frame);result.update(all_input_checks_passed=True,input_validation=binding)
        e.save(OUT/'evaluations'/(case+'.json'),result);runs[case]=result
        for name,mutation,expected in NEGATIVES:
            changed=deepcopy(frame);mutation(changed);observed=e.assess(changed)
            caught=(not observed['passes_bounded_audit'] and (expected is None or expected in observed['failed_checks']))
            controls.append(dict(case=case,name=name,kind='negative_in_memory',expected_failure=expected or 'final_output_contract',
                passed=caught,source_roles_passed=observed['source_roles_passed'],failed_checks=observed['failed_checks'],
                final_status=observed['final_working_status']['status']))
        for name,mutation in [('normalized_full_index_proof',normalize_proof),('unreviewed_same_core_alias_not_blanket_rejected',add_unreviewed_alias)]:
            changed=deepcopy(frame);mutation(changed);observed=e.assess(changed)
            controls.append(dict(case=case,name=name,kind='positive_in_memory',passed=observed['passes_bounded_audit'],
                failed_checks=observed['failed_checks'],new_author_approval_for_unreviewed_alias=False))
        final_changed=deepcopy(frame)
        if case=='current':set_final(final_changed,'rejected',['too_close_to_stronger_level'])
        else:set_final(final_changed,'kept',[])
        observed=e.assess(final_changed)
        controls.append(dict(case=case,name='source_roles_separate_from_changed_final_admission',kind='separation_control',
            passed=observed['source_roles_passed'] and not observed['passes_bounded_audit'] and not observed['frozen_final_status_accurately_preserved'],
            source_roles_passed=observed['source_roles_passed'],final_status=observed['final_working_status']))
    # Real historical inputs are the positive controls for [91,217]. The current
    # input is the positive control for a lower Aug30 wick with a higher close.
    coverage=dict(historical_pair_91_217_allowed=all(runs[x]['source_roles_passed'] and
        [y['index'] for y in runs[x]['mirror_context']]==[91,217] for x in ('2026-01-14','2025-12-17')),
        current_pair_210_217_context_only=[x['index'] for x in runs['current']['mirror_context']]==[210,217],
        lower_Aug30_wick_allowed=all(x['checks']['Aug30_lower_wick_higher_close_is_valid'] for x in runs.values()),
        no_automatic_PN_origin_tag_required=all(not f['proof'].get('basis_tags') and e.assess(f)['source_roles_passed'] for f in frames.values()))
    checks=dict(all_bound_inputs_valid=all(x['all_input_checks_passed'] for x in runs.values()),
        all_source_roles_pass=all(x['source_roles_passed'] for x in runs.values()),
        current_final_working_origin_kept=runs['current']['final_working_status']['selected'],
        both_historical_final_rejections_explicit=all(runs[x]['final_working_status']['status']=='historical_spacing_unresolved' and
            runs[x]['final_working_status']['historical_positive_selection_passed'] is None for x in ('2026-01-14','2025-12-17')),
        all_frozen_final_statuses_accurate=all(x['frozen_final_status_accurately_preserved'] for x in runs.values()),
        all_controls_passed=all(x['passed'] for x in controls),all_positive_coverage_passed=all(coverage.values()),
        bound_sources_unchanged=all(e.sha(e.ROOT/p)==h for p,h in hashes.items()))
    e.save(OUT/'controls.json',dict(schema='J0240_meaningful_in_memory_controls_v1',all_checks_passed=all(x['passed'] for x in controls),
        count=len(controls),negative_count=sum(x['kind']=='negative_in_memory' for x in controls),
        controls=controls,real_input_positive_coverage=coverage,source_files_mutated=False,engine_runs=0,PN_runs=0))
    for p in [OUT/'controls.json',*(OUT/'evaluations').glob('*.json')]:hashes[e.rel(p)]=e.sha(p)
    report=dict(schema='J0240_source_roles_bounded_guard_results_v1',all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=hashes,control_count=len(controls),negative_control_count=sum(x['kind']=='negative_in_memory' for x in controls),
        cases={k:{n:v[n] for n in ('source_role_status','representative_choice_preserved','final_working_status','own_origin_proof','mirror_context')} for k,v in runs.items()},
        independent_audit_only=True,new_training_labels=False,price_or_group_filter_applied=False,
        remaining_historical_spacing=[dict(case=x,status='unresolved',reason='too_close_to_stronger_level',
            positive_working_selection_pass_claimed=False) for x in ('2026-01-14','2025-12-17')],
        full_historical_scope_completed=False,engine_runs=0,PN_runs=0,
        reproducible_command='python -X utf8 -B '+e.rel(Path(__file__)),
        evaluator_command='python -X utf8 -B '+e.rel(Path(e.__file__))+' --case current',
        limitation='PASS verifies frozen inputs, dated source roles, representative choice and truthful admission reporting. It does not resolve historical Aug29 spacing or prove all aliases acceptable.')
    e.save(OUT/'report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=checks,controls=len(controls),
        negative_controls=report['negative_control_count'],failed_controls=[(x['case'],x['name']) for x in controls if not x['passed']]),ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1

if __name__=='__main__':raise SystemExit(main())
