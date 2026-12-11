"""Read-only exact-prefix diagnosis of the newly selected 91227.7 candidate.

No candidate edits, new full PN replay, labels, or selection changes.
Numerical path partition below is explicitly hypothetical and not a consumer.
"""
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parent
STAGE=LOCAL.parent
T=STAGE.parent
spec=importlib.util.spec_from_file_location('_new91227_common',T/'native_start_priority_20261120/common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
read,save,sha,rel=common.read,common.save,common.sha,common.rel
spec=importlib.util.spec_from_file_location('_new91227_params',T/'episode_transition_quality_20261120/historical_episode/diagnose.py')
earlier=importlib.util.module_from_spec(spec);spec.loader.exec_module(earlier)


def main():
    name='_new91227_readonly'
    candidate=STAGE/'candidate_validated'
    modules=common.package(candidate,name)
    d,s=modules['engine.level_discovery'],modules['engine.level_selection']
    load=lambda module:importlib.import_module(name+'.engine.'+module)
    g,lm,helper,bp,mc,mg=[load(m) for m in ('level_structure','late_contact_attribution',
        'historical_second_crossing','breakout_path','independent_mirror_certificate','mirror_group_admission')]
    dependency=load('witness_dependency')
    existing_proximity=load('detector_prototype').BREAKOUT_CLOSE_NEAR_LEVEL_ATR
    from own_mirror_foundation import find_own_mirror
    params_from=earlier.params_from
    baseline=T/'origin_group_quality_20261120/public_result'
    snap=read(STAGE/'final_selector_result/snapshot.json')
    raw=read(baseline/'preselection.json')
    rows=[r for r in read(common.MARKET)['bars'] if r['open_time_ms']+common.DAY<=snap['as_of_ms']]
    bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    inputs=read(T/'own_strength_selection_20261120/selector_input.json')
    offset=inputs['working_offset'];params=params_from(d,inputs['params'])
    saved=read(baseline/'guarded_frames.json')
    assert saved['source_market_sha256']==sha(common.MARKET)
    extra=[LOCAL/'closed_459_guarded_frame.json',T/'episode_transition_quality_20261120/historical_episode/closed_460_guarded_frame.json']
    frames={f['closed_count']:f for f in saved['frames']}
    for file in extra:
        frame=read(file);assert frame['source_market_sha256']==sha(common.MARKET)
        frames[frame['closed_count']]=frame
    owner=SimpleNamespace(full=bars,rows=rows,offset=offset,lookup={},refused={})
    late=lm.LateContactAttribution(owner,params)
    for count,frame in frames.items():
        guarded=params_from(d,frame['params'])
        assert asdict(lm.clean_params(guarded))==asdict(late.params)
        late.guarded_discovery_params[count]=guarded
        late.prefixes[count]=(d.structure_params(guarded),g.atr_series(bars[:count],guarded.atr_period))
    requested=[];missing=[]
    def cache_only(count):
        requested.append(count)
        if count not in late.prefixes:
            missing.append(count);return None
        return late.prefixes[count]
    late.guarded_prefix=cache_only
    item=next(r for r in raw if r['price']==91227.7)
    audit=next(r for r in snap['selection_audit'] if r['price']==item['price'])
    profile=item['structure'];frozen=deepcopy(profile)
    event=next(e for e in profile['events'] if e['index']+offset==458 and e['kind']=='H')
    stored_context=next(c for c in audit['stopping_contacts'] if c['index']==458 and c['kind']=='H')
    context=helper._rebase({k:v for k,v in stored_context.items() if k not in ('index','kind')},-offset)
    subject=dict(origin_index=item['bsu_index']+offset,kind=profile['kind'],price=item['price'])
    physical=dict(origin_index=458,kind='H',price=event['price'])
    base=late.for_subject(item['bsu_index'],item['price'],profile['kind'])
    base.prepare(event,context,item['price'])
    base_result=base.adjust(event,context,item['price'],467-offset,event['atr'],{})
    wrapped=helper.HistoricalSecondCrossingSubject(base,profile,params.working_reaction_bars)
    wrapped.prepare(event,context,item['price'])
    current_helper=wrapped.prepared[event['index'],event['kind'],item['price']]
    target=(429,'H',88565.5)
    screens={str(i):late.screen(i,'H',item['price'],event['atr']) for i in (458,459,463)}
    sequence=helper.crossing_sequence(rows,458,467,'H',target[2])
    comparisons={};certificates={};subject_proofs={};observations={};dependencies={}
    for cutoff in (460,464):
        certs=late.certificates(cutoff,[target])
        if not certs:
            certificates[str(cutoff)]=None;continue
        cert=certs[0]
        clean,dep=dependency.filter_dependent_qualification(late,subject,cert)
        dependencies[str(cutoff)]=dep
        certificates[str(cutoff)]=clean
        if clean is None:continue
        guarded=late.guarded_discovery_params[cutoff]
        comparisons[str(cutoff)]={
            'existing_level_identity':late.priority.compare(subject,clean,cutoff=cutoff,guarded_params=guarded),
            'contact_wick_identity_diagnostic_only':late.priority.compare(physical,clean,cutoff=cutoff,guarded_params=guarded)}
        frame=cache_only(cutoff)
        cert_subject,reason=mc.certify_mirror_pair(bars[:cutoff],subject['origin_index'],subject['kind'],403,
            *frame,geometry=g)
        proof=dict(certificate=cert_subject,refusal=reason,full_history_prefix=True,earliest_discovery_admission_claimed=False)
        native=g.level_profile(bars[:cutoff],item['price'],subject['origin_index'],subject['kind'],*frame)
        proof['unscoped_native_contact458_events']=[e for e in native['events'] if e['index']==458]
        physical_profile=g.level_profile(bars[:cutoff],physical['price'],458,'H',*frame)
        proof['physical458_mirror_diagnostic_not_subject_substitute']=find_own_mirror(
            bars[:cutoff],dict(price=physical['price'],bsu_index=458,bsu_time=g.time_of(bars[458])),physical_profile,*frame)
        # Spell out which original guard fails the certificate's first
        # provenance check; do not silently drop it or reclassify its role.
        closed=mc.closed_params(frame[0],404)
        blockers=[]
        for endpoint_index,endpoint_kind in ((391,'L'),(403,'H')):
            matching=[tuple(c) for c in closed.automatic_origin_exclusions
                if c[0]==bars[endpoint_index].open_time and c[1]==endpoint_kind
                and abs(c[2]-item['price'])<=closed.merge_atr*frame[1][endpoint_index]]
            for constraint in matching:
                owners=[e for e in closed.automatic_origin_events if any(
                    (c['timestamp'],c['kind'],c['price'])==constraint for c in e.get('suppressed_contacts',[]))]
                for e in owners:
                    conditions=dict(event_index=e.get('index')==endpoint_index,
                        event_kind=e.get('kind')==endpoint_kind,singleton_indices=e.get('indices')==[endpoint_index],
                        singleton_participation=e.get('participating_indices',[endpoint_index])==[endpoint_index],
                        known_at_endpoint=e.get('known_index')==endpoint_index,
                        event_time=e.get('time')==g.time_of(bars[endpoint_index]),
                        source_supported=e.get('context_source') in ('prior_origin','research_causally_retained_PN_subset'))
                    if not all(conditions.values()):
                        blockers.append(dict(endpoint_index=endpoint_index,endpoint_kind=endpoint_kind,
                            failed_checks=[k for k,v in conditions.items() if not v],source=e))
        proof['exact_foreign_provenance_blockers']=blockers
        if cert_subject:
            scoped=mg.pair_params(frame[0],cert_subject,bars[:cutoff])
            fresh=g.level_profile(bars[:cutoff],item['price'],subject['origin_index'],subject['kind'],scoped,frame[1])
            proof['contact458_events']=[e for e in fresh['events'] if e['index']==458]
            proof['contact458_native_ordinary']=any(e['index']==458 and e['kind']=='H'
                and e['price']==physical['price'] and e.get('confirms_level') is True
                and e.get('role') in ('touch','near_touch') and not e.get('entry_context_only') for e in fresh['events'])
        subject_proofs[str(cutoff)]=proof
        observations[str(cutoff)]=bp.observe_next_close_cross(rows[:cutoff+1],cutoff-1,'H',item['price'],event['atr'],[clean],existing_proximity)
    # Same existing arithmetic, applied only as a diagnostic to a bounded
    # suffix; no discovery/selector consumer is installed or called with it.
    arithmetic=None
    observation=(observations.get('464') or [None])[0]
    if observation and observation['eligible_for_attribution_review']:
        rawpath=bp.breakout_path_partition(rows,458,467,'H',item['price'],event['atr'],None,{})
        suffix=bp.breakout_path_partition(rows,463,467,'H',item['price'],event['atr'],observation,{})
        gain=suffix['breakout_excluded_positive_gain']
        displacement=max(0.,rawpath['base_displacement']-gain)
        path=max(0.,rawpath['base_path']-gain)
        arithmetic=dict(engineering_hypothesis_only=True,consumer_installed=False,
            baseline=rawpath,suffix=suffix,positive_partition_starts_index=464,
            adjusted_displacement=displacement,adjusted_path=path,
            adjusted_distance_atr=displacement/event['atr'],adjusted_efficiency=displacement/path if path else 0.,
            revised_native_best_episode_or_selection_not_computed=True)
    numeric=[dict(index=i,date=datetime.fromtimestamp(rows[i]['open_time_ms']/1000,timezone.utc).isoformat(),
        **{k:rows[i][k] for k in ('open','high','low','close')}) for i in range(458,468)]
    compact={k:{name:dict(status=c['status'],supported=c['supported'],reason=c.get('reason'),
        subject_score=c.get('subject',{}).get('score'),boundary_score=c.get('boundary',{}).get('score'))
        for name,c in val.items()} for k,val in comparisons.items()}
    checks=dict(actual_late_contact_eligible=lm.eligible_contact(event,context,item['bsu_index'],len(bars)-offset),
        old_late_returns_none=base_result is None,
        target_not_next_close_cross=target not in screens['458'],
        same_target_screened_at_first_and_second=target in screens['459'] and target in screens['463'],
        exact_sequence=sequence==dict(first_cross=460,reclaim=462,second_cross=464),
        no_PN_replay=late.stats['PN_prefix_count']==0,
        all_required_prefixes_cached=not missing,
        input_profile_unchanged=profile==frozen,
        historical_v3_does_not_claim_this_late_contact=current_helper.get('accepted') is False)
    sources=[Path(__file__),common.MARKET,baseline/'preselection.json',baseline/'guarded_frames.json',
        STAGE/'final_selector_result/snapshot.json',T/'own_strength_selection_20261120/selector_input.json',
        *extra,*(candidate/'engine').glob('*.py')]
    out=dict(schema='new91227_late_reaction_context_diagnostic_v1',checks=checks,
        all_checks_passed=all(checks.values()),subject=subject,physical_contact=physical,
        original_audit={k:audit.get(k) for k in ('decision','strength_score','native_admission_strength_score','reaction_episodes','origin_evidence')},
        event_global=helper._rebase(event,offset),context_global=helper._rebase(context,offset),bars=numeric,
        current_late_prepared=[dict(key=list(k),value=v) for k,v in base.prepared.items()],
        current_late_adjust_result=base_result,current_historical_helper=current_helper,
        screen_results=screens,sequence=sequence,boundary_certificates=certificates,
        boundary_dependencies=dependencies,comparisons=comparisons,comparison_summary=compact,
        fresh_subject_pair_and_contact_proofs=subject_proofs,observations=observations,
        hypothetical_suffix_arithmetic=arithmetic,
        facts_and_gaps=dict(
            actual_subject_identity='Existing 391/L/91227.7 is compared, never a substituted future line.',
            current_native_late_scope='Only immediately next close after original ordinary contact; this contact is 458 and that next close is 459.',
            current_historical_scope='Pre-origin delayed mirror contacts only; 458 is later than existing origin391, therefore ineligible.',
            prospective_extension='A separate late ordinary second-crossing contract would need fresh known subject pair/contact, boundary dependency/priority, clocks and input guards. No new group is needed if prefix pair/contact proofs pass.',
            no_author_label_inferred=True,earliest_historical_working_selection_not_established=True),
        requested_cached_prefixes=sorted(set(requested)),missing_prefixes=sorted(set(missing)),
        active_runtime_or_candidate_changed=False,source_hashes={rel(p):sha(p) for p in sources})
    save(HERE/'report.json',out)
    print(json.dumps(dict(checks=checks,comparisons=compact,
        subject_proofs={k:dict(accepted=bool(v['certificate']),refusal=v['refusal'],ordinary=v.get('contact458_native_ordinary')) for k,v in subject_proofs.items()},
        hypothetical=None if arithmetic is None else {k:arithmetic[k] for k in ('adjusted_distance_atr','adjusted_efficiency')},
        helper_refusal=current_helper,report_sha256=sha(HERE/'report.json')),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
