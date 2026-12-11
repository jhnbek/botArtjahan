"""Fresh origin-closed causal frame; no active engine or frozen artifact edits."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
T=HERE.parent.parent
PRIOR=T/'native_start_priority_20261120'
spec=importlib.util.spec_from_file_location('_origin_closed_common',PRIOR/'common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
read,save,sha,rel=common.read,common.save,common.sha,common.rel


def main():
    assert not (HERE/'closed_result.json').exists()
    started=perf_counter();name='_origin_closed_experiment'
    modules=common.package(PRIOR/'candidate_scope',name)
    d=modules['engine.level_discovery']
    g=importlib.import_module(name+'.engine.level_structure')
    lm=importlib.import_module(name+'.engine.late_contact_attribution')
    bq=importlib.import_module(name+'.engine.boundary_qualification')
    pn=importlib.import_module(name+'.engine.historical_PN_context')
    from knowledge_bot.paranormal_scale import prior_author_atr_observation
    rows=read(common.MARKET)['bars']
    bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    snapshot=read(PRIOR/'public_result/snapshot.json')
    raw=read(PRIOR/'public_result/preselection.json')
    params_path=T/'own_strength_selection_20261120/selector_input.json'
    values=deepcopy(read(params_path)['params'])
    for k in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[k]=tuple(tuple(x) if isinstance(x,list) else x for x in values[k])
    for k in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[k]=tuple(values[k])
    params=d.DiscoveryParams(**values)
    original_pn=pn.build_historical_PN_context
    calls=[]
    def capture(full,local,history,p):
        assert len(full)==464 and len(local)==464, 'Only the authorized closed-origin frame may be replayed'
        print('Fresh PN closed prefix',len(full),flush=True)
        t=perf_counter();result=original_pn(full,local,history,p)
        calls.append(dict(full_count=len(full),local_count=len(local),seconds=perf_counter()-t))
        save(HERE/'closed_464_PN.json',result)
        return result
    pn.build_historical_PN_context=capture
    offset=snapshot['breakout_attribution']['working_offset']
    owner=SimpleNamespace(full=bars,rows=rows,offset=offset,lookup={},refused={})
    late=lm.LateContactAttribution(owner,params)
    frame=late.guarded_prefix(464)
    assert frame is not None,late.refused
    gp=late.guarded_discovery_params[464]
    save(HERE/'closed_464_guarded_frame.json',dict(source_market_sha256=sha(common.MARKET),
        closed_count=464,as_of_ms=bars[463].open_time+common.DAY,params=asdict(gp),
        constructed_from_fresh_closed_prefix=True,PN_calls=calls))
    item=next(r for r in raw if r['price']==90597.)
    event=next(e for e in item['structure']['events'] if e['index']==463-offset and e['kind']=='H')
    subject=dict(origin_index=463,kind='H',price=90597.)
    atr=prior_author_atr_observation(rows,463,interval_ms=common.DAY)
    seeds=late.screen(463,'H',90597.,atr['value'])
    certificates=late.certificates(464,seeds)
    subject_score=late.priority.score(subject,cutoff=464,guarded_params=gp)
    comparison=[]
    for cert in certificates:
        score=late.priority.compare(subject,cert,cutoff=464,guarded_params=gp)
        comparison.append(dict(certificate=cert,comparison=score,
            foundation_known_before_origin=cert['known_index']<463,
            origin_close_used_for_comparison=True,causal_allocation_proved=False))
    neighbor=(162,'H',88560.1)
    neighbor_native=g.level_profile(bars[:464],neighbor[2],neighbor[0],neighbor[1],*frame)
    neighbor_qualification=bq.qualify_boundary(bars[:464],neighbor[2],neighbor[0],neighbor[1],gp,
                                             as_of_ms=bars[463].open_time+common.DAY)
    neighbor_score=late.priority.score(dict(origin_index=162,kind='H',price=88560.1),
                                      cutoff=464,guarded_params=gp)
    own=subject_score.get('own_evidence',{})
    checks=dict(one_fresh_PN_prefix=len(calls)==1 and calls[0]['full_count']==464,
        subject_closed_at_cutoff=subject_score.get('status')=='available',
        author_ATR_matches_saved_contact=abs(atr['value']-event['atr'])<1e-8,
        all_boundary_comparisons_same_cutoff=all(r['comparison']['cutoff']==464 for r in comparison),
        no_following_bar_in_frame=all(b.open_time<bars[464].open_time for b in bars[:464]),
        current_subject_prior_reaction_has_no_future=all(e['best']['known_index']<464 for e in own.get('reaction_episodes',[])),
        no_attribution_applied=not late.applied,
        no_engine_mutation=True)
    sources=[Path(__file__),common.MARKET,PRIOR/'common.py',PRIOR/'public_result/snapshot.json',
        PRIOR/'public_result/preselection.json',params_path,
        T/'author_90597_rejection_20261120/local_context_review/report.json',
        *(PRIOR/'candidate_scope').rglob('*.py')]
    result=dict(schema='origin_closed_frame_90597_v1',checks=checks,all_checks_passed=all(checks.values()),
        subject=subject,closed_count=464,comparison_known_at_ms=bars[463].open_time+common.DAY,
        following_bar_open_time_ms=bars[464].open_time,
        contact_ATR=atr,subject_score=subject_score,
        proposal_seeds=seeds,comparisons=comparison,
        neighbor=dict(identity=neighbor,native_profile=neighbor_native,qualification=neighbor_qualification,
                      own_score=neighbor_score,proposal_present=neighbor in seeds,
                      certificate_present=any(c['price']==neighbor[2] for c in certificates)),
        late_observations=late.export(),PN_calls=calls,
        prices_are_diagnostic_subjects_not_engine_constants=True,
        certificate_timestamp_semantics='Closed-origin frame, not a precontact late certificate.',
        causal_allocation_proved=False,automatic_promotion=False,
        sources={rel(p):sha(p) for p in sources},
        generated_sources={rel(HERE/f):sha(HERE/f) for f in ('closed_464_PN.json','closed_464_guarded_frame.json')},
        seconds=perf_counter()-started)
    save(HERE/'closed_result.json',result)
    print(json.dumps(dict(checks=checks,subject_score=subject_score.get('score'),
        neighbor_score=neighbor_score.get('score'),neighbor_qualified=neighbor_qualification['qualified'],
        neighbor_certificate=result['neighbor']['certificate_present'],
        comparisons=[dict(price=r['certificate']['price'],known=r['certificate']['known_index'],
            supported=r['comparison']['supported'],reason=r['comparison'].get('reason'),
            score=r['comparison'].get('boundary',{}).get('score')) for r in comparison],
        seconds=result['seconds']),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
