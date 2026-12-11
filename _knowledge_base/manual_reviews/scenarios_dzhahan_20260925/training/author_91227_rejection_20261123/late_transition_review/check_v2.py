"""Bounded actual-consumer/negative checks; cached PN only, no candidate edits."""
from copy import deepcopy
from dataclasses import asdict,replace
import importlib,importlib.util,json,sys
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent;T=HERE.parent.parent
PARENT=T/'group_native_admission_20261120'
spec=importlib.util.spec_from_file_location('_late_review_common',T/'native_start_priority_20261120/common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
read,save,sha,rel=c.read,c.save,c.sha,c.rel
spec=importlib.util.spec_from_file_location('_late_review_params',T/'episode_transition_quality_20261120/historical_episode/diagnose.py')
params_util=importlib.util.module_from_spec(spec);spec.loader.exec_module(params_util)


def main():
    name='_late_retrospective_review';m=c.package(PARENT/'candidate_validated',name)
    d,s=m['engine.level_discovery'],m['engine.level_selection']
    load=lambda key:importlib.import_module(name+'.engine.'+key)
    g,lm,hm,mm=[load(k) for k in ('level_structure','late_contact_attribution','historical_second_crossing','reaction_minimum_clock')]
    spec=importlib.util.spec_from_file_location(name+'.engine.retrospective_late_transition',HERE/'current_mirror_reaction_quality_v2.py')
    helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
    snapshot=read(PARENT/'public_result/snapshot.json');raw=read(PARENT/'public_result/preselection.json')
    rows=[r for r in read(c.MARKET)['bars'] if r['open_time_ms']+c.DAY<=snapshot['as_of_ms']]
    bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    inputs=read(T/'own_strength_selection_20261120/selector_input.json');offset=inputs['working_offset']
    params=params_util.params_from(d,inputs['params']);saved=read(PARENT/'public_result/guarded_frames.json')
    assert saved['source_market_sha256']==sha(c.MARKET)
    frames={f['closed_count']:f for f in saved['frames']}
    owner=SimpleNamespace(full=bars,rows=rows,offset=offset,lookup={},refused={})
    late=lm.LateContactAttribution(owner,params)
    for count,frame in frames.items():
        gp=params_util.params_from(d,frame['params'])
        assert asdict(lm.clean_params(gp))==asdict(late.params)
        late.guarded_discovery_params[count]=gp
        late.prefixes[count]=d.structure_params(gp),g.atr_series(bars[:count],gp.atr_period)
    missing=[];requests=[]
    def cache_only(count):
        requests.append(count)
        if count not in late.prefixes:missing.append(count);return None
        return late.prefixes[count]
    late.guarded_prefix=cache_only
    results=[];primary=None
    for price in (91227.7,91254.5,91180.,81787.,88560.1,74900.):
        item=next(r for r in raw if r['price']==price)
        audit=next(r for r in snapshot['selection_audit'] if r['price']==price)
        profile=item['structure'];frozen=deepcopy(profile)
        contexts={(r['index']-offset,r['kind']):hm._rebase({k:v for k,v in r.items() if k not in ('index','kind')},-offset)
            for r in audit['stopping_contacts']}
        original=late.for_subject(item['bsu_index'],price,profile['kind'])
        old=hm.HistoricalSecondCrossingSubject(original,profile,params.working_reaction_bars)
        wrapped=helper.CurrentMirrorReactionSubject(old,original,profile,params.working_reaction_bars)
        minimum,evidence=mm.reaction_minimum(bars[offset:],profile,params)
        def departures(adapter):
            return s.ordinary_departures(bars[offset:],price,profile['events'],params,minimum,
                contexts=contexts,minimum_evidence=evidence,attribution=adapter,
                subject_origin_index=item['bsu_index'],subject_origin_kind=profile['kind'])
        requests_before=len(requests);missing_before=len(missing)
        before=departures(old);after=departures(wrapped)
        result=dict(price=price,origin_index=item['bsu_index']+offset,current_decision=audit['decision'],
            before=hm._rebase(before,offset),after=hm._rebase(after,offset),unchanged=before==after,
            native_baseline_matches=hm._rebase(before,offset)==audit['reaction_episodes'],
            profile_unchanged=profile==frozen,accepted_routes=[p for p in wrapped.prepared.values() if p.get('accepted')],
            prepared=list(wrapped.prepared.values()),applied=list(wrapped.applied.values()),
            requested_counts=sorted(set(requests[requests_before:])),missing_counts=sorted(set(missing[missing_before:])))
        results.append(result)
        print(json.dumps(dict(price=price,baseline=result['native_baseline_matches'],before=result['before'],after=result['after'],
            accepted=len(result['accepted_routes']),missing=result['missing_counts']),ensure_ascii=False),flush=True)
        if price==91227.7:
            primary=(item,profile,contexts,original,old,wrapped)
    item,profile,contexts,original,old,wrapped=primary
    event=next(e for e in profile['events'] if e['index']+offset==458 and e['kind']=='H')
    context=contexts[event['index'],'H'];prepared=wrapped.prepared[event['index'],event['kind'],item['price']]
    if not prepared.get('accepted'):
        save(HERE/'blocked_v2.json',dict(results=results,prepared=prepared,missing_counts=sorted(set(missing))))
        raise RuntimeError('Primary retrospective contract not accepted; inspect blocked.json')
    proof=prepared['contract'];direct={}
    for last in range(459,469):
        direct[str(last)]=wrapped.adjust(event,context,item['price'],last-offset,event['atr'],{})
    invalid={}
    def reject(label,change):
        p=deepcopy(proof);change(p)
        invalid[label]=helper.partition(rows,p,467,event['atr'],{})
    reject('current_group_not_admitted',lambda p:p['scope']['current_group'].update(existence_admission=False))
    reject('current_group_completed_after_contact',lambda p:p['scope']['current_group']['formation_group'].update(known_index=464,known_at_ms=rows[464]['open_time_ms']+c.DAY))
    reject('event_is_own_LP',lambda p:p['scope']['event'].update(role='false_breakout',entry_context_only=True))
    reject('own_geometry_is_LP',lambda p:p['own_contact']['event'].update(role='false_breakout',entry_context_only=True))
    reject('own_geometry_clock_in_future',lambda p:p['own_contact'].update(source_closed_count=465))
    reject('own_geometry_historical_admission_claim',lambda p:p['own_contact'].update(historical_ordinary_admission_authorized=True))
    reject('manual_constraints_not_preserved',lambda p:p['own_contact'].update(manual_constraints_retained=False))
    reject('historical_foreign_role_modified',lambda p:p['own_contact'].update(native_foreign_roles_modified=True))
    reject('future_subject_identity_substituted',lambda p:p['first_priority']['subject']['identity'].update(origin_index=463,price=90597.,kind='H'))
    reject('boundary_not_stronger',lambda p:p['second_priority']['boundary'].update(score=p['second_priority']['subject']['score']))
    reject('future_priority_cutoff',lambda p:p['first_priority'].update(cutoff=464))
    reject('dependency_disputed_contact',lambda p:p['first_boundary']['proof_indices'].append(458))
    reject('dependent_boundary_reaction',lambda p:p['first_dependencies'][0].update(dependent=True))
    reject('missing_dependency_review',lambda p:p.update(second_dependencies=[]))
    reject('context_clock_in_future',lambda p:p['scope']['context'].update(known_index=459))
    cache_controls={}
    def cache_refuse(label,event_change=None,context_change=None,profile_change=None):
        ev,cx=deepcopy(event),deepcopy(context);original_profile=wrapped.profile;wrapped.profile=deepcopy(original_profile)
        if event_change:event_change(ev)
        if context_change:context_change(cx)
        if profile_change:profile_change(wrapped.profile)
        value=wrapped.adjust(ev,cx,item['price'],467-offset,event['atr'],{})
        cache_controls[label]=value is None;wrapped.profile=original_profile
    cache_refuse('event_role',event_change=lambda e:e.update(role='false_breakout',entry_context_only=True))
    cache_refuse('context_known',context_change=lambda c:c.update(known_index=c['known_index']+1))
    cache_refuse('profile_origin',profile_change=lambda p:p.update(bsu_index=p['bsu_index']+1))
    cache_refuse('profile_contact_removed',profile_change=lambda p:p.update(events=[e for e in p['events'] if e['index']!=event['index']]))
    channel=wrapped.adjust(event,dict(context,index=event['index'],kind='H'),item['price'],467-offset,event['atr'],{})
    old_clean=late.params
    late.params=replace(old_clean,excluded_level_prices=old_clean.excluded_level_prices+(item['price'],))
    clean_config_mutation_refused=wrapped.adjust(event,context,item['price'],467-offset,event['atr'],{}) is None
    late.params=old_clean
    old_frame=late.guarded_discovery_params[459]
    late.guarded_discovery_params[459]=replace(old_frame,excluded_level_prices=old_frame.excluded_level_prices+(item['price'],))
    guarded_frame_mutation_refused=wrapped.adjust(event,context,item['price'],467-offset,event['atr'],{}) is None
    late.guarded_discovery_params[459]=old_frame
    restored_after_parameter_mutation=wrapped.adjust(event,context,item['price'],467-offset,event['atr'],{})==direct['467']
    wrong_original=late.for_subject(item['bsu_index']+1,item['price'],profile['kind'])
    wrong_wrapper=helper.CurrentMirrorReactionSubject(old,wrong_original,profile,params.working_reaction_bars)
    wrong_wrapper.prepare(event,context,item['price'])
    wrong_identity_refused=not wrong_wrapper.prepared[event['index'],event['kind'],item['price']].get('accepted')
    old_adjust=old.adjust;calls=[]
    def existing_result(*args):
        calls.append('existing_adjust');return dict(existing_route_sentinel=True)
    old.adjust=existing_result
    precedence=wrapped.adjust(event,context,item['price'],467-offset,event['atr'],{})
    old.adjust=old_adjust
    own_comparator=load('independent_strength').IndependentStrengthComparator()
    own_before=own_comparator.calculate(bars[offset:],d.Level(**deepcopy(item)),params,as_of_ms=snapshot['as_of_ms'])
    wrapped.adjust(event,context,item['price'],467-offset,event['atr'],{})
    own_after=own_comparator.calculate(bars[offset:],d.Level(**deepcopy(item)),params,as_of_ms=snapshot['as_of_ms'])
    # Reversal symmetry of the validated contract and fixed policy arithmetic.
    ceiling=200000.
    def mirror(value,key=''):
        if isinstance(value,dict):return {k:mirror(v,k) for k,v in value.items()}
        if isinstance(value,list):return [mirror(v,key) for v in value]
        if key in ('kind','origin_kind','wick_side'):return {'H':'L','L':'H'}.get(value,value)
        if key in ('price','candidate_price') and type(value) in (int,float):return ceiling-value
        return value
    mirrored_rows=[dict(r,open=ceiling-r['open'],high=ceiling-r['low'],low=ceiling-r['high'],close=ceiling-r['close']) for r in rows]
    mirrored=mirror(proof)
    mirrored['own_contact']['prefix_ohlc_sha256']=helper.fingerprint([[r['open_time_ms'],r['open'],r['high'],r['low'],r['close']] for r in mirrored_rows[:459]])
    mirrored_contract=helper.contract(mirrored_rows,*(mirrored[k] for k in ('scope','own_contact','first_boundary','first_priority','first_dependencies','second_boundary','second_priority','second_dependencies')),
        last=mirrored['last_index'],close_near_atr=mirrored['existing_close_near_atr'])
    mirrored_result=helper.partition(mirrored_rows,mirrored_contract,467,event['atr'],{})
    overlap=helper.partition(rows,proof,467,event['atr'],{464:rows[463]['close']-rows[464]['close']})
    controls=[r for r in results if r['price'] in (81787.,88560.1,74900.)]
    checks=dict(primary_producer_accepted=prepared['accepted'],all_native_baselines_reproduced=all(r['native_baseline_matches'] for r in results),
        target_reaction_no_longer_uses_february_first=not any(e['end_index']==467 for e in results[0]['after']),
        current_contacts_and_profiles_unchanged=all(r['profile_unchanged'] for r in results),
        protected_controls_unchanged=all(r['unchanged'] for r in controls),
        no_PN_replay=late.stats['PN_prefix_count']==0,all_requested_frames_available=not missing,
        current_eval_and_historical_transition_separate=direct['467']['current_evaluation_known_index']==700 and direct['467']['historical_transition_known_index']==464,
        historical_foreign_roles_preserved=proof['own_contact']['historical_native_ordinary'] is False and len(proof['own_contact']['native_guarded_contact_events'])>0,
        no_new_historical_admission_claim=proof['historical_group_admission_established'] is False,
        invalid_contracts_fail_closed=all(v is None for v in invalid.values()),
        same_bar_current_endpoint_supported=any(p['contract']['scope']['endpoint_and_contact_coincide'] for r in results if r['price']==91180. for p in r['accepted_routes']),
        same_group_origin_alias_no_old_reaction=not next(r for r in results if r['price']==91180.)['after'],
        cached_configuration_and_frames_bound=clean_config_mutation_refused and guarded_frame_mutation_refused and restored_after_parameter_mutation,
        original_subject_profile_identity_bound=wrong_identity_refused,
        existing_route_has_priority_single_adjust=precedence==dict(existing_route_sentinel=True) and calls==['existing_adjust'],
        full_own_comparative_view_unchanged=own_before==own_after,
        cache_inputs_bound=all(cache_controls.values()),channel_context_metadata_allowed=channel==direct['467'],
        prior_path_retained=all(x['breakout_excluded_positive_gain']==0 for x in direct['467']['steps'] if x['index']<464),
        no_adjustment_before_second_cross=all(direct[str(i)] is None for i in range(459,464)),
        LP_overlap_not_subtracted_twice=next(x for x in overlap['steps'] if x['index']==464)['breakout_excluded_positive_gain']==0.,
        mirrored_result_equal=mirrored_result is not None and abs(mirrored_result['adjusted_distance_atr']-direct['467']['adjusted_distance_atr'])<1e-8
            and abs(mirrored_result['adjusted_efficiency']-direct['467']['adjusted_efficiency'])<1e-8,
        adjustment_never_increases_distance_or_efficiency=all(v is None or (v['adjusted_displacement']<=v['base_displacement'] and
            v['adjusted_efficiency']<=v['base_displacement']/v['base_path']+1e-12) for v in direct.values()))
    sources=[Path(__file__),HERE/'current_mirror_reaction_quality_v2.py',c.MARKET,T/'own_strength_selection_20261120/selector_input.json',
        PARENT/'public_result/snapshot.json',PARENT/'public_result/preselection.json',PARENT/'public_result/guarded_frames.json',
        *(PARENT/'candidate_validated').rglob('*.py')]
    result=dict(schema='retrospective_late_current_group_bounded_checks_v1',checks=checks,all_checks_passed=all(checks.values()),
        results=results,prepared=prepared,direct_partitions=direct,invalid_contract_results=invalid,
        cache_controls=cache_controls,mirrored_contract=mirrored_contract,mirrored_result=mirrored_result,LP_overlap=overlap,
        missing_frames=sorted(set(missing)),requested_frames=sorted(set(requests)),runtime_or_candidate_modified=False,
        full_pipeline_recomputed=False,own_comparative_score_consumer_not_modified=True,
        source_hashes={rel(p):sha(p) for p in sources})
    save(HERE/'result_v2.json',result)
    print(json.dumps(dict(checks=checks,result_sha256=sha(HERE/'result_v2.json'),helper_sha256=sha(HERE/'current_mirror_reaction_quality_v2.py')),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
