"""Actual native consumer checks; source-bound cached prefixes, no PN replay."""
from copy import deepcopy
from dataclasses import asdict
import importlib,importlib.util,json,sys
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent;T=HERE.parent.parent
PREVIOUS=T/'origin_group_quality_20261120';REVIEW=T/'episode_transition_quality_20261120/historical_episode'
spec=importlib.util.spec_from_file_location('_historical_consumer_common',T/'native_start_priority_20261120/common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
read,save,sha,rel=common.read,common.save,common.sha,common.rel
spec=importlib.util.spec_from_file_location('_historical_consumer_params',REVIEW/'diagnose.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
params_from=old.params_from


def main():
    assert not (HERE/'result_v3.json').exists()
    name='_historical_consumer_candidate';m=common.package(PREVIOUS/'candidate',name)
    d,s=m['engine.level_discovery'],m['engine.level_selection']
    g=importlib.import_module(name+'.engine.level_structure');lm=importlib.import_module(name+'.engine.late_contact_attribution')
    mm=importlib.import_module(name+'.engine.reaction_minimum_clock')
    module_name=name+'.engine.historical_second_crossing'
    spec=importlib.util.spec_from_file_location(module_name,HERE/'integration_review/historical_second_crossing_v3.py')
    helper=importlib.util.module_from_spec(spec);sys.modules[module_name]=helper;spec.loader.exec_module(helper)
    snapshot=read(PREVIOUS/'public_result/snapshot.json');raw=read(PREVIOUS/'public_result/preselection.json')
    rows=[r for r in read(common.MARKET)['bars'] if r['open_time_ms']+common.DAY<=snapshot['as_of_ms']]
    bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    assert len(bars)==701
    offset=snapshot['breakout_attribution']['working_offset']
    params_path=T/'own_strength_selection_20261120/selector_input.json';p=params_from(d,read(params_path)['params'])
    saved=read(PREVIOUS/'public_result/guarded_frames.json');assert saved['source_market_sha256']==sha(common.MARKET)
    frames={f['closed_count']:f['params'] for f in saved['frames']}
    fresh=read(REVIEW/'closed_460_guarded_frame.json');assert fresh['source_market_sha256']==sha(common.MARKET)
    frames[460]=fresh['params'];missing=[]
    additional=read(HERE/'closed_459_guarded_frame.json');assert additional['source_market_sha256']==sha(common.MARKET)
    frames[459]=additional['params']
    owner=SimpleNamespace(full=bars,rows=rows,offset=offset,lookup={},refused={})
    late=lm.LateContactAttribution(owner,p)
    for count,values in frames.items():
        gp=params_from(d,values);assert asdict(lm.clean_params(gp))==asdict(late.params)
        late.guarded_discovery_params[count]=gp
        late.prefixes[count]=(d.structure_params(gp),g.atr_series(bars[:count],gp.atr_period))
    def cache_only(count):
        if count not in late.prefixes:
            missing.append(count);return None
        return late.prefixes[count]
    late.guarded_prefix=cache_only
    level=next(r for r in raw if r['price']==90597.)
    audit=next(r for r in snapshot['selection_audit'] if r['price']==90597.)
    profile=level['structure'];frozen_profile=deepcopy(profile)
    contexts={(r['index']-offset,r['kind']):{k:helper._rebase(v,-offset,k) for k,v in r.items() if k not in ('index','kind')}
        for r in audit['stopping_contacts']}
    event=next(e for e in profile['events'] if e['index']==456-offset and e['kind']=='H')
    context=contexts[event['index'],'H'];frozen_event=deepcopy(event);frozen_context=deepcopy(context)
    base=late.for_subject(level['bsu_index'],level['price'],profile['kind'])
    wrapped=helper.HistoricalSecondCrossingSubject(base,profile,p.working_reaction_bars)
    wrapped.prepare(event,context,level['price'])
    prepared=wrapped.prepared[event['index'],event['kind'],level['price']]
    print(json.dumps(dict(prepared=prepared.get('accepted'),reason=prepared.get('reason'),missing=sorted(set(missing))),ensure_ascii=False),flush=True)
    save(HERE/'prepared_diagnostic_v3.json',prepared)
    if not prepared.get('accepted'):
        raise RuntimeError('Actual historical consumer proof was not prepared')
    contract=prepared['contract'];direct={}
    for last in range(459,467):
        direct[str(last)]=wrapped.adjust(event,context,level['price'],last-offset,event['atr'],{})
    minimum,evidence=mm.reaction_minimum(bars[offset:],profile,p)
    def departures(adapter):
        return s.ordinary_departures(bars[offset:],level['price'],profile['events'],p,minimum,
            contexts=contexts,minimum_evidence=evidence,attribution=adapter,
            subject_origin_index=level['bsu_index'],subject_origin_kind=profile['kind'])
    before=departures(base);after=departures(wrapped)
    global_before=helper._rebase(before,offset);global_after=helper._rebase(after,offset)
    checks=dict(actual_producer_prepared=prepared['accepted'],
        baseline_native_episode_reproduced=global_before==audit['reaction_episodes'],
        no_partition_before_second_cross=all(direct[str(i)] is None for i in range(459,464)),
        second_cross_partition_applies=all(direct[str(i)] and direct[str(i)].get('applied') for i in range(464,467)),
        native_old456_best_no_longer_uses466=not any(e['best']['index']==456 and e['end_index']>=466 for e in global_after),
        old_physical_identity_used=contract['physical_identity']==dict(origin_index=456,kind='H',price=90542.2),
        current_group_evaluation_separated=contract['evaluation_known_index']==700 and contract['historical_transition_known_index']==464 and contract['earliest_current_group_admission_index'] is None,
        profile_event_context_unchanged=profile==frozen_profile and event==frozen_event and context==frozen_context,
        zero_PN_replay=late.stats['PN_prefix_count']==0)
    # Invalid dated identity, missing historical basis and score/clock mutations.
    invalid={}
    def reject(label,change):
        ticket=deepcopy(contract);change(ticket)
        invalid[label]=helper.partition_after_second_crossing(rows,ticket,466,event['atr'],{})
    reject('future_price_as_historical_identity',lambda c:c['first_priority']['subject']['identity'].update(origin_index=463,price=90597.))
    reject('wrong_shared_anchor',lambda c:c['historical_mirror']['contacts'][0].update(price=90000.))
    reject('historical_mirror_not_validated',lambda c:c['historical_mirror'].update(fresh_prefix_validated=False))
    reject('second_boundary_not_stronger',lambda c:c['second_priority']['boundary'].update(score=c['second_priority']['subject']['score']))
    reject('future_comparison_cutoff',lambda c:c['first_priority'].update(cutoff=464))
    reject('wrong_current_group_identity',lambda c:c['current_group']['technical_price_endpoint'].update(price=90542.2))
    reject('event_is_entry_only_LP',lambda c:c['event'].update(role='false_breakout',entry_context_only=True))
    reject('evaluation_not_yet_at_current_group',lambda c:c.update(evaluation_closed_count=463))
    checks['invalid_contracts_fail_closed']=all(r is None for r in invalid.values())
    # Existing per-step deduction overlaps the entire second-cross extension;
    # additional subtraction on that step must become zero, not double-counted.
    step=rows[463]['close']-rows[464]['close']
    overlap=helper.partition_after_second_crossing(rows,contract,466,event['atr'],{464:step})
    checks['LP_overlap_not_subtracted_twice']=next(r for r in overlap['steps'] if r['index']==464)['breakout_excluded_positive_gain']==0.
    checks['prefix_before_second_cross_not_deducted']=all(r['breakout_excluded_positive_gain']==0 for r in direct['466']['steps'] if r['index']<464)
    checks['opposite_steps_remain_in_full_path']=direct['466']['raw_path']==sum(abs(r['directional_step']) for r in direct['466']['steps'])
    # Source-backed native ordinary score is independent of this adapter.
    comparator=m['engine.independent_strength'].IndependentStrengthComparator()
    own_before=comparator.calculate(bars[offset:],d.Level(**deepcopy(level)),p,as_of_ms=snapshot['as_of_ms'])
    own_after=comparator.calculate(bars[offset:],d.Level(**deepcopy(level)),p,as_of_ms=snapshot['as_of_ms'])
    checks['entire_own_view_unchanged']=own_before==own_after
    # Reflect all raw/proof prices and sides. Scores are already symmetric own
    # comparison inputs; this is algebra/identity testing, not a market replay.
    ceiling=200000.
    def mirror(value,key=''):
        if isinstance(value,dict):return {k:mirror(v,k) for k,v in value.items()}
        if isinstance(value,list):return [mirror(v,key) for v in value]
        if key in ('kind','origin_kind','wick_side'):return {'H':'L','L':'H'}.get(value,value)
        if key=='price' and type(value) in (int,float):return ceiling-value
        return value
    reflected_rows=[dict(r,open=ceiling-r['open'],high=ceiling-r['low'],low=ceiling-r['high'],close=ceiling-r['close']) for r in rows]
    a=[mirror(contract[k]) for k in ('event','context','current_group','historical_mirror','first_boundary','first_priority','second_boundary','second_priority')]
    reflected_contract=helper.transition_contract(reflected_rows,*a,evaluation_closed_count=701,reaction_last_index=466,close_near_atr=contract['existing_close_near_atr'])
    reflected=helper.partition_after_second_crossing(reflected_rows,reflected_contract,466,event['atr'],{})
    checks['mirrored_contract_and_partition']=reflected_contract['accepted'] and reflected is not None and abs(reflected['adjusted_displacement']-direct['466']['adjusted_displacement'])<1e-8 and abs(reflected['adjusted_path']-direct['466']['adjusted_path'])<1e-8
    accepted_controls=[]
    for price in (71805.2,104203.9,74900.,117896.7,88560.1,85211.1):
        other=next((r for r in raw if r['price']==price),None)
        other_audit=next((r for r in snapshot['selection_audit'] if r['price']==price),None)
        if other is None or other_audit is None:
            accepted_controls.append(dict(price=price,status='exact_quote_not_in_inventory'));continue
        other_profile=other['structure'];other_frozen=deepcopy(other_profile)
        other_contexts={(r['index']-offset,r['kind']):{k:helper._rebase(v,-offset,k) for k,v in r.items() if k not in ('index','kind')} for r in other_audit['stopping_contacts']}
        other_base=late.for_subject(other['bsu_index'],price,other_profile['kind'])
        other_wrapped=helper.HistoricalSecondCrossingSubject(other_base,other_profile,p.working_reaction_bars)
        other_minimum,other_evidence=mm.reaction_minimum(bars[offset:],other_profile,p)
        def other_departures(adapter):
            return s.ordinary_departures(bars[offset:],price,other_profile['events'],p,other_minimum,
                contexts=other_contexts,minimum_evidence=other_evidence,attribution=adapter,
                subject_origin_index=other['bsu_index'],subject_origin_kind=other_profile['kind'])
        a,b=other_departures(other_base),other_departures(other_wrapped)
        accepted_controls.append(dict(price=price,current_decision=other_audit['decision'],
            before=helper._rebase(a,offset),after=helper._rebase(b,offset),unchanged=a==b,
            baseline_matches_saved=helper._rebase(a,offset)==other_audit['reaction_episodes'],
            profile_unchanged=other_profile==other_frozen,
            accepted_new_routes=[x for x in other_wrapped.prepared.values() if x.get('accepted')]))
    checks['accepted_control_episodes_unchanged']=all(r.get('unchanged',True) and r.get('profile_unchanged',True) for r in accepted_controls)
    checks['accepted_control_baselines_reproduced']=all(r.get('baseline_matches_saved',True) for r in accepted_controls)
    wrong_profile=deepcopy(profile);wrong_profile['bsu_index']-=1
    wrong_adapter=helper.HistoricalSecondCrossingSubject(base,wrong_profile,p.working_reaction_bars)
    wrong_adapter.prepare(event,context,level['price'])
    checks['same_price_wrong_BSU_refused']=not wrong_adapter.prepared[event['index'],event['kind'],level['price']].get('accepted')
    reclaimed_rows=deepcopy(rows);reclaimed_rows[465]['close']=contract['second_boundary']['price']+1.
    reclaim_result=helper.partition_after_second_crossing(reclaimed_rows,contract,466,event['atr'],{})
    checks['later_reclaim_preserves_existing_termination_policy']=reclaim_result is not None and reclaim_result.get('terminate_old_episode') is True and reclaim_result['reclaim_index']==465
    checks['both_crossings_use_existing_proximity']=contract['first_close_observation']['eligible_for_attribution_review'] and contract['second_close_observation']['eligible_for_attribution_review']
    checks['all_requested_prefixes_available']=not missing
    cache_controls={}
    def cache_refuses(label,event_change=None,context_change=None,profile_change=None):
        ev,cx=deepcopy(event),deepcopy(context)
        old_profile=wrapped.profile;wrapped.profile=deepcopy(old_profile)
        if event_change:event_change(ev)
        if context_change:context_change(cx)
        if profile_change:profile_change(wrapped.profile)
        value=wrapped.adjust(ev,cx,level['price'],466-offset,event['atr'],{})
        cache_controls[label]=dict(refused=value is None,refusal_recorded=bool(wrapped.cache_scope_refusals))
        wrapped.profile=old_profile
    cache_refuses('event_role',event_change=lambda e:e.update(role='false_breakout',entry_context_only=True))
    cache_refuses('event_known_clock',event_change=lambda e:e.update(known_index=e['known_index']+1))
    cache_refuses('event_physical_price',event_change=lambda e:e.update(price=e['price']+1.))
    cache_refuses('context_known_clock',context_change=lambda c:c.update(known_index=c['known_index']+1))
    cache_refuses('context_basis',context_change=lambda c:c.update(basis='incoming_stop'))
    cache_refuses('context_tail_evidence',context_change=lambda c:c.update(tail_atr=c['tail_atr']+1.))
    cache_refuses('profile_origin',profile_change=lambda p:p.update(bsu_index=p['bsu_index']+1))
    cache_refuses('profile_price',profile_change=lambda p:p.update(price=p['price']+1.))
    cache_refuses('profile_kind',profile_change=lambda p:p.update(kind='L'))
    cache_refuses('profile_group',profile_change=lambda p:p['independent_mirror_formation']['formation_group'].update(known_index=314))
    def change_profile_event(p):
        next(e for e in p['events'] if e['index']==event['index'] and e['kind']==event['kind']).update(role='chop',confirms_level=False)
    cache_refuses('profile_event_role',profile_change=change_profile_event)
    channel_context=dict(context,index=event['index'],kind=event['kind'])
    channel_value=wrapped.adjust(event,channel_context,level['price'],466-offset,event['atr'],{})
    checks['cached_mutated_event_context_profile_fail_closed']=all(v['refused'] for v in cache_controls.values())
    checks['channel_context_index_kind_metadata_allowed']=channel_value is not None and channel_value['adjusted_displacement']==direct['466']['adjusted_displacement']
    checks['valid_inputs_still_work_after_refused_mutation']=wrapped.adjust(event,context,level['price'],466-offset,event['atr'],{})==direct['466']
    v2=read(HERE/'result_v2.json')
    checks['all_valid_outputs_match_v2']=global_before==v2['before'] and global_after==v2['after'] and direct==v2['direct_partitions']
    result=dict(schema='historical_second_crossing_native_consumer_checks_v1',checks=checks,all_checks_passed=all(checks.values()),
        prepared=prepared,before=global_before,after=global_after,direct_partitions=direct,
        invalid_contract_results=invalid,LP_overlap=overlap,mirrored_partition=reflected,
        accepted_controls=accepted_controls,later_reclaim_control=reclaim_result,
        cache_controls=cache_controls,cache_scope_refusals=list(wrapped.cache_scope_refusals.values()),
        missing_cached_frames=sorted(set(missing)),full_pipeline_recomputed=False,
        own_score=own_after['score'],own_view_unchanged=own_before==own_after,
        active_runtime_changed=False,parent_candidate_changed=False,
        source_hashes={rel(q):sha(q) for q in [Path(__file__),HERE/'integration_review/historical_second_crossing_v3.py',HERE/'result_v2.json',HERE/'closed_459_guarded_frame.json',common.MARKET,
            PREVIOUS/'public_result/snapshot.json',PREVIOUS/'public_result/preselection.json',PREVIOUS/'public_result/guarded_frames.json',
            REVIEW/'closed_460_guarded_frame.json',REVIEW/'report.json',params_path,*(PREVIOUS/'candidate').rglob('*.py')]})
    save(HERE/'result_v3.json',result)
    print(json.dumps(dict(checks=checks,before=global_before,after=global_after,partition=direct['466'],missing=sorted(set(missing))),ensure_ascii=False))


if __name__=='__main__':main()
