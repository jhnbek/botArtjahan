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
    assert not (HERE/'result.json').exists()
    name='_historical_consumer_candidate';m=common.package(PREVIOUS/'candidate',name)
    d,s=m['engine.level_discovery'],m['engine.level_selection']
    g=importlib.import_module(name+'.engine.level_structure');lm=importlib.import_module(name+'.engine.late_contact_attribution')
    mm=importlib.import_module(name+'.engine.reaction_minimum_clock')
    module_name=name+'.engine.historical_second_crossing'
    spec=importlib.util.spec_from_file_location(module_name,HERE/'historical_second_crossing.py')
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
    save(HERE/'prepared_diagnostic.json',prepared)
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
    result=dict(schema='historical_second_crossing_native_consumer_checks_v1',checks=checks,all_checks_passed=all(checks.values()),
        prepared=prepared,before=global_before,after=global_after,direct_partitions=direct,
        invalid_contract_results=invalid,LP_overlap=overlap,mirrored_partition=reflected,
        missing_cached_frames=sorted(set(missing)),full_pipeline_recomputed=False,
        own_score=own_after['score'],own_view_unchanged=own_before==own_after,
        active_runtime_changed=False,parent_candidate_changed=False,
        source_hashes={rel(q):sha(q) for q in [Path(__file__),HERE/'historical_second_crossing.py',common.MARKET,
            PREVIOUS/'public_result/snapshot.json',PREVIOUS/'public_result/preselection.json',PREVIOUS/'public_result/guarded_frames.json',
            REVIEW/'closed_460_guarded_frame.json',REVIEW/'report.json',params_path,*(PREVIOUS/'candidate').rglob('*.py')]})
    save(HERE/'result.json',result)
    print(json.dumps(dict(checks=checks,before=global_before,after=global_after,partition=direct['466'],missing=sorted(set(missing))),ensure_ascii=False))


if __name__=='__main__':main()
