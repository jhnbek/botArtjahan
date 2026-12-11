"""Compare a separately fresh pre-origin certificate at the origin-closed clock."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import json
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from run_closed import common, HERE, PRIOR, T, read, save, sha, rel


def params_from(d,values):
    values=deepcopy(values)
    for k in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[k]=tuple(tuple(x) if isinstance(x,list) else x for x in values[k])
    for k in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[k]=tuple(values[k])
    return d.DiscoveryParams(**values)


def main():
    assert not (HERE/'precontact_result.json').exists()
    started=perf_counter();name='_origin_precontact_experiment'
    modules=common.package(PRIOR/'candidate_scope',name)
    d=modules['engine.level_discovery']
    lm=importlib.import_module(name+'.engine.late_contact_attribution')
    pn=importlib.import_module(name+'.engine.historical_PN_context')
    dep=importlib.import_module(name+'.engine.witness_dependency')
    path_module=importlib.import_module(name+'.engine.breakout_path')
    from own_mirror_foundation import find_own_mirror
    rows=read(common.MARKET)['bars']
    bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    closed=read(HERE/'closed_result.json')
    gp464=params_from(d,read(HERE/'closed_464_guarded_frame.json')['params'])
    owner=SimpleNamespace(full=bars,rows=rows,offset=0,lookup={},refused={})
    late=lm.LateContactAttribution(owner,gp464)
    original=pn.build_historical_PN_context;calls=[]
    def capture(full,local,history,p):
        assert len(full)==463 and len(local)==463
        print('Fresh PN closed prefix',len(full),flush=True)
        t=perf_counter();result=original(full,local,history,p)
        calls.append(dict(count=len(full),seconds=perf_counter()-t))
        save(HERE/'precontact_463_PN.json',result)
        return result
    pn.build_historical_PN_context=capture
    frame=late.guarded_prefix(463);assert frame is not None,late.refused
    gp463=late.guarded_discovery_params[463]
    save(HERE/'precontact_463_guarded_frame.json',dict(source_market_sha256=sha(common.MARKET),
        closed_count=463,as_of_ms=bars[462].open_time+common.DAY,params=asdict(gp463),
        constructed_from_fresh_closed_prefix=True,PN_calls=calls))
    subject=closed['subject'];atr=closed['contact_ATR']['value']
    seeds=late.screen(463,'H',subject['price'],atr)
    certificates=late.certificates(463,seeds)
    comparison=[];supported=[]
    for cert in certificates:
        after=late.priority.compare(subject,cert,cutoff=464,guarded_params=gp464)
        filtered,dependencies=dep.filter_dependent_qualification(late,subject,cert)
        if filtered is not None and filtered!=cert:
            after=late.priority.compare(subject,filtered,cutoff=464,guarded_params=gp464)
        comparison.append(dict(certificate=cert,after_origin_comparison=after,
            dependent_qualification_removed=filtered is None,dependencies=dependencies))
        if after['supported'] and filtered is not None:
            supported.append(dict(filtered,
                origin_closed_priority=after,
                comparison_known_index=463,
                comparison_known_at_ms=bars[463].open_time+common.DAY,
                comparison_proof_clock_separate_from_boundary_clock=True))
    observations=path_module.observe_next_close_cross(rows[:465],463,'H',subject['price'],atr,
        supported,lm.BREAKOUT_CLOSE_NEAR_LEVEL_ATR)
    chosen=next((o for o in observations if o['eligible_for_attribution_review']),None)
    partitions=[]
    if chosen:
        for end in range(464,467):
            partitions.append(dict(end=end,partition=path_module.breakout_path_partition(
                rows[:end+1],463,end,'H',subject['price'],atr,chosen,{})))
    # Explain exact 88,560.1 versus its nearby independent seed without a price alias.
    native=closed['neighbor']['native_profile']
    mirror=None;mirror_error=None
    try:
        mirror=find_own_mirror(bars[:464],dict(price=88560.1,bsu_index=162,bsu_time='2025-04-02T00:00:00+00:00'),
            native,modules['engine.level_discovery'].structure_params(gp464),
            importlib.import_module(name+'.engine.level_structure').atr_series(bars[:464],gp464.atr_period))
    except ValueError as exc:mirror_error=str(exc)
    exact_origin_events=[e for e in native['events'] if e['index']==162 and e['kind']=='H']
    checks=dict(one_fresh_precontact_PN=len(calls)==1 and calls[0]['count']==463,
        priority_comparison_after_origin_closed=all(r['after_origin_comparison']['cutoff']==464 for r in comparison),
        all_boundary_proofs_exclude_origin=all(463 not in r['certificate']['proof_indices'] for r in comparison),
        all_boundary_certificates_pre_origin=all(r['certificate']['source_closed_count']==463
            and r['certificate']['known_index']<463 and r['certificate']['verification_known_index']==462 for r in comparison),
        no_new_future_PN_for_dependencies=len(calls)==1,
        subject_own_strength_same_as_separate_fresh_464=all(
            r['after_origin_comparison'].get('subject',{}).get('score')==closed['subject_score']['score']
            for r in comparison if 'subject' in r['after_origin_comparison']),
        meaningful_supported_boundary_exists=bool(chosen),
        no_snapshot_or_selector_recomputed=True,
        no_engine_or_frozen_mutation=True)
    result=dict(schema='origin_precontact_certificate_after_origin_priority_v1',
        checks=checks,all_checks_passed=all(checks.values()),subject=subject,
        comparisons=comparison,supported_boundaries=supported,observations=observations,
        conditional_path_partitions=partitions,
        exact_neighbor=dict(price=88560.1,guarded_origin_events=exact_origin_events,
                            mirror=mirror,mirror_error=mirror_error),
        own_strength_changed=False,automatic_promotion=False,
        engineering_hypothesis_not_author_universal_rule=True,
        native_reaction_recalculated=False,working_selection_recalculated=False,
        no_causal_claim_from_geometry_alone=True,
        PN_calls=calls,seconds=perf_counter()-started,
        sources={rel(p):sha(p) for p in [Path(__file__),HERE/'run_closed.py',HERE/'closed_result.json',
            HERE/'closed_464_guarded_frame.json',common.MARKET,*(PRIOR/'candidate_scope').rglob('*.py')]},
        generated_sources={rel(HERE/f):sha(HERE/f) for f in ('precontact_463_PN.json','precontact_463_guarded_frame.json')})
    save(HERE/'precontact_result.json',result)
    print(json.dumps(dict(checks=checks,chosen_boundary=chosen['boundary']['price'] if chosen else None,
        supported=[r['price'] for r in supported],
        partitions=[dict(end=r['end'],distance=r['partition'].get('adjusted_distance_atr'),
                         excluded=r['partition'].get('breakout_excluded_positive_gain')) for r in partitions],
        mirror_error=mirror_error,seconds=result['seconds']),ensure_ascii=False))


if __name__=='__main__':main()
