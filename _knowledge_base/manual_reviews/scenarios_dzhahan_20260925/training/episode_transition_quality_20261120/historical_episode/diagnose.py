"""Historical-contact identity and independent mirror bridge; no native consumer edit."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import importlib.util
import json
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent;T=HERE.parent.parent
PREVIOUS=T/'origin_group_quality_20261120'
ORIGINAL=T/'native_start_priority_20261120'
spec=importlib.util.spec_from_file_location('_episode_common',ORIGINAL/'common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
read,save,sha,rel=common.read,common.save,common.sha,common.rel


def params_from(d,values):
    values=deepcopy(values)
    for k in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[k]=tuple(tuple(x) if isinstance(x,list) else x for x in values[k])
    for k in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[k]=tuple(values[k])
    return d.DiscoveryParams(**values)


def main():
    assert not (HERE/'diagnostic.json').exists()
    started=perf_counter();name='_historical_episode_readonly'
    modules=common.package(PREVIOUS/'candidate',name)
    d=modules['engine.level_discovery'];g=importlib.import_module(name+'.engine.level_structure')
    lm=importlib.import_module(name+'.engine.late_contact_attribution')
    pn=importlib.import_module(name+'.engine.historical_PN_context')
    cert=importlib.import_module(name+'.engine.independent_mirror_certificate')
    from own_mirror_foundation import find_own_mirror
    rows=read(common.MARKET)['bars'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    pp=T/'own_strength_selection_20261120/selector_input.json'
    params=params_from(d,read(pp)['params'])
    owner=SimpleNamespace(full=bars,rows=rows,offset=0,lookup={},refused={})
    late=lm.LateContactAttribution(owner,params)
    saved_path=PREVIOUS/'public_result/guarded_frames.json';saved=read(saved_path)
    assert saved['source_market_sha256']==sha(common.MARKET)
    for frame in saved['frames']:
        count=frame['closed_count']
        if count not in (456,458,462,463,464):continue
        gp=params_from(d,frame['params'])
        assert asdict(lm.clean_params(gp))==asdict(lm.clean_params(params))
        late.guarded_discovery_params[count]=gp
        late.prefixes[count]=(d.structure_params(gp),g.atr_series(bars[:count],gp.atr_period))
    original=pn.build_historical_PN_context;calls=[]
    def capture(full,local,history,p):
        assert len(full)==460 and len(local)==460
        print('Fresh physical crossing prefix460',flush=True)
        start=perf_counter();result=original(full,local,history,p)
        calls.append(dict(count=460,seconds=perf_counter()-start))
        save(HERE/'closed_460_PN.json',result);return result
    pn.build_historical_PN_context=capture
    frame=late.guarded_prefix(460);assert frame is not None
    gp=late.guarded_discovery_params[460]
    save(HERE/'closed_460_guarded_frame.json',dict(source_market_sha256=sha(common.MARKET),closed_count=460,
        params=asdict(gp),fresh_closed_prefix=True))
    native=g.level_profile(bars[:460],bars[456].high,456,'H',*frame)
    identity=dict(origin_index=456,kind='H',price=bars[456].high)
    historical_mirror=find_own_mirror(bars[:460],dict(price=bars[456].high,bsu_index=456,bsu_time=g.time_of(bars[456])),native,*frame)
    independent,independent_reason=cert.certify_mirror_pair(bars[:460],456,'H',439,*frame,geometry=g)
    historical_score=late.priority.score(identity,cutoff=460,guarded_params=gp)
    # Every price in this diagnostic comes from actual old OHLC; the future
    # selected coordinate 90,597 is never used as the historical score identity.
    seeds=late.screen(459,'H',identity['price'],g.atr_series(bars[:460],gp.atr_period)[459])
    certificates=late.certificates(460,seeds)
    comparisons=[dict(certificate=b,comparison=late.priority.compare(identity,b,cutoff=460,guarded_params=gp)) for b in certificates]
    snapshot=read(PREVIOUS/'public_result/snapshot.json')
    modern=next(r for r in snapshot['selection_audit'] if r['price']==90597.)
    modern_mirror=modern['independent_mirror_formation']
    old_contacts=(historical_mirror or {}).get('contacts',[])
    modern_contacts=modern_mirror['formation_group']['contacts']
    shared=[dict(index=a['index'],kind=a['kind'],price=a['price'])
        for a in old_contacts for b in modern_contacts
        if (a['index'],a['kind'],a['price'])==(b['index'],b['kind'],b['price'])]
    if independent:
        shared_independent=[dict(index=a['index'],kind=a['kind'],price=a['price'])
            for a in independent['formation_group']['contacts'] for b in modern_contacts
            if (a['index'],a['kind'],a['price'])==(b['index'],b['kind'],b['price'])]
    else:shared_independent=[]
    result=dict(schema='historical_physical_contact_pretransition_diagnostic_v1',
        physical_identity=identity,cutoff=460,actual_date='2026-01-25T00:00:00Z',
        no_future_origin_identity_used=True,historical_native_profile=native,
        historical_native_mirror=historical_mirror,historical_independent_mirror=independent,
        historical_independent_mirror_refusal=independent_reason,historical_score=historical_score,
        comparisons=comparisons,current_mirror=modern_mirror,
        shared_native_mirror_contacts=shared,shared_independent_mirror_contacts=shared_independent,
        bridge_proved=False,bridge_limitation='Shared contact geometry alone does not prove transfer of causal episode ownership.',
        boundary_transition_indices=dict(first_down_cross=460,reclaim=462,next_down_cross=464),
        delayed_current_mirror_admission=463,
        PN_calls=calls,seconds=perf_counter()-started,
        source_hashes={rel(p):sha(p) for p in [Path(__file__),common.MARKET,pp,saved_path,
            PREVIOUS/'public_result/snapshot.json',PREVIOUS/'integration_review/fallback_report.json',
            *(PREVIOUS/'candidate').rglob('*.py')]},
        generated_sources={rel(HERE/p):sha(HERE/p) for p in ('closed_460_PN.json','closed_460_guarded_frame.json')},
        active_algorithm_changed=False,selection_recomputed=False)
    save(HERE/'diagnostic.json',result)
    print(json.dumps(dict(historical_score=historical_score.get('score'),native_mirror=bool(historical_mirror),
        independent_mirror=bool(independent),independent_refusal=independent_reason,
        shared_native_contacts=shared,shared_independent_contacts=shared_independent,
        boundaries=[dict(price=b['certificate']['price'],score=b['comparison'].get('boundary',{}).get('score'),
                         supported=b['comparison']['supported'],known=b['certificate']['known_index']) for b in comparisons],
        seconds=result['seconds']),ensure_ascii=False))


if __name__=='__main__':main()
