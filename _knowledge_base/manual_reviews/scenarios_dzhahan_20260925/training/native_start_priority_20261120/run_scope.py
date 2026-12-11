"""Replay complete boundary search at actual contacts, using exact frozen guard frames."""
from copy import deepcopy
from dataclasses import replace
import importlib
import time
from types import SimpleNamespace
from common import *

def rebase(value,offset,key=''):
    if isinstance(value,dict):return {k:rebase(v,offset,k) for k,v in value.items()}
    if isinstance(value,list):return [rebase(v,offset,'index' if key.endswith('indices') else key) for v in value]
    if type(value) is int and (key=='index' or key.endswith('_index')):return value+offset
    return value

def params_from_dict(d,values):
    values=deepcopy(values)
    for key in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[key]=tuple(tuple(x) if isinstance(x,list) else x for x in values[key])
    for key in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[key]=tuple(values[key])
    return d.DiscoveryParams(**values)

def main():
    target=OUT/'scope_result';assert not (target/'report.json').exists()
    start=time.perf_counter();name='_native_start_scope'
    m=package(OUT/'candidate_scope',name)
    d,s=m['engine.level_discovery'],m['engine.level_selection']
    g=importlib.import_module(name+'.engine.level_structure')
    late_module=importlib.import_module(name+'.engine.late_contact_attribution')
    evidence_module=importlib.import_module(name+'.engine.level_evidence_strength')
    minimum_module=importlib.import_module(name+'.engine.reaction_minimum_clock')
    prior=package(BASE/'candidate_confirmations','_native_start_control')
    before_snapshot=read(BASE/'confirmations_result/snapshot.json')
    raw=read(BASE/'confirmations_result/preselection.json')
    rows=read(MARKET)['bars'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    offset=before_snapshot['breakout_attribution']['working_offset']
    captured=read(T/'own_strength_selection_20261120/selector_input.json')
    p=params_from_dict(d,captured['params'])
    owner=SimpleNamespace(full=bars,rows=rows,offset=offset,lookup={},refused={})
    late=late_module.LateContactAttribution(owner,p);owner.for_subject=late.for_subject
    saved=read(REJECTED/'mechanism_review/guarded_frames.json')
    assert saved['source_market_sha256']==sha(MARKET)
    dependency_frames=read(OUT/'dependency_result/guarded_frames.json')
    assert dependency_frames['source_market_sha256']==sha(MARKET)
    saved['frames']+=dependency_frames['frames']
    # Provenance-bound test fixtures only. Production guarded_prefix still
    # constructs its own causal frames; no runtime reads this source file.
    for frame in saved['frames']:
        count=frame['closed_count'];gp=params_from_dict(d,frame['params'])
        late.guarded_discovery_params[count]=gp
        late.prefixes[count]=(d.structure_params(gp),g.atr_series(bars[:count],gp.atr_period))
    original_prefix=late.guarded_prefix
    additional=[]
    def bounded_fresh_prefix(count):
        if count not in late.prefixes:
            print('Fresh dependency prefix',count,flush=True)
            additional.append(count)
        return original_prefix(count)
    late.guarded_prefix=bounded_fresh_prefix
    checks={};consumers=[];comparators_unchanged=[]
    for price in (83774.3,67307.3,71805.2,74900.,90025.,117896.7):
        print('Closed-start full boundary search',price,flush=True)
        row=next(r for r in raw if r['price']==price)
        audit=next(r for r in before_snapshot['selection_audit'] if r['price']==price)
        profile=deepcopy(row['structure']);kind=profile['kind']
        contexts={(r['index']-offset,r['kind']):{k:rebase(v,-offset,k) for k,v in r.items() if k not in ('index','kind')}
                  for r in audit['stopping_contacts']}
        minimum,minimum_evidence=minimum_module.reaction_minimum(bars[offset:],profile,p)
        before=s.ordinary_departures(bars[offset:],price,profile['events'],p,minimum,
            contexts=contexts,minimum_evidence=minimum_evidence)
        after=s.ordinary_departures(bars[offset:],price,profile['events'],p,minimum,
            contexts=contexts,minimum_evidence=minimum_evidence,attribution=owner,
            subject_origin_index=row['bsu_index'],subject_origin_kind=kind)
        level=d.Level(**deepcopy(row))
        body_before=evidence_module.origin_evidence(bars[offset:],level,profile,contexts,before,p,
            rebase(audit['interaction_chopping']['runs'],-offset))
        body_after=evidence_module.origin_evidence(bars[offset:],level,profile,contexts,after,p,
            rebase(audit['interaction_chopping']['runs'],-offset),attribution=owner)
        checks[str(price)+'_baseline_episodes_exact']=rebase(before,offset)==audit['reaction_episodes']
        checks[str(price)+'_profile_unchanged']=profile==row['structure']
        current=m['engine.independent_strength'].IndependentStrengthComparator().calculate(bars[offset:],level,p,
            as_of_ms=bars[-1].open_time+DAY)
        previous=prior['engine.independent_strength'].IndependentStrengthComparator().calculate(bars[offset:],level,p,
            as_of_ms=bars[-1].open_time+DAY)
        checks[str(price)+'_independent_strength_entirely_unchanged']=current==previous
        comparators_unchanged.append(dict(price=price,score=current['score'],equal=current==previous))
        consumers.append(dict(price=price,before=rebase(before,offset),after=rebase(after,offset),
            body_before=rebase(body_before,offset),body_after=rebase(body_after,offset),
            episodes_unchanged=before==after))
    apr=next(r for r in consumers if r['price']==83774.3)
    sep=next(r for r in consumers if r['price']==117896.7)
    checks['Apr20_native_departure_removed']=not any(e['best']['index']==180 for e in apr['after'])
    checks['Apr20_derived_native_body_removed']=not any(e['index']==180 for e in apr['body_after']['body_strength_evidence'])
    checks['no_full701_PN_run']=all(count<len(bars) for count in additional)
    checks['Sep18_native_reaction_preserved']=sep['episodes_unchanged']
    checks['Apr29_74900_native_reaction_preserved']=next(r for r in consumers if r['price']==74900.)['episodes_unchanged']
    technical=all(v for k,v in checks.items() if not k.startswith('Apr20_'))
    report=dict(schema='native_closed_start_priority_bounded_v1',all_checks_passed=all(checks.values()),
        technical_checks_passed=technical,checks=checks,consumers=consumers,
        own_comparisons=comparators_unchanged,attribution=late.export(),
        summary=[dict(price=r['price'],unchanged=r['episodes_unchanged'],
            before_contacts=[x['best']['index'] for x in r['before']],
            after_contacts=[x['best']['index'] for x in r['after']]) for r in consumers],
        September117896_native_episodes_unchanged=sep['episodes_unchanged'],
        full701_or_selector_replayed=False,selected_levels_recomputed=False,
        known_guard_frames_reused=True,additional_fresh_PN_prefixes=additional,automatic_promotion=False,
        seconds=round(time.perf_counter()-start,3),
        source_hashes={rel(path):sha(path) for path in [Path(__file__),OUT/'common.py',MARKET,
            BASE/'confirmations_result/snapshot.json',BASE/'confirmations_result/preselection.json',
            T/'own_strength_selection_20261120/selector_input.json',REJECTED/'mechanism_review/guarded_frames.json',OUT/'dependency_result/guarded_frames.json',
            *(OUT/'candidate_scope').rglob('*.py')]})
    from dataclasses import asdict
    save(target/'guarded_frames.json',dict(source_market_sha256=sha(MARKET),frames=[dict(closed_count=k,params=asdict(late.guarded_discovery_params[k])) for k in additional if k in late.guarded_discovery_params]))
    report['source_hashes'][rel(target/'guarded_frames.json')]=sha(target/'guarded_frames.json')
    save(target/'report.json',report)
    print(json.dumps(dict(checks=checks,summary=report['summary'],seconds=report['seconds']),ensure_ascii=False),flush=True)
    return 0 if report['all_checks_passed'] else 1

if __name__=='__main__':raise SystemExit(main())
