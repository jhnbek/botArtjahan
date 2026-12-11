"""Bounded native-prefix proof and adverse controls; writes only this directory."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
ACTIVE = T/'held_PN_catalog_20261030/candidate'
FIXTURE = T/'level_quality_resume_20261030/source_review/temporal85211'
DAY = 86400000
BOUND = {}

def read(path):
    data=path.read_bytes(); BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))

def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def setup():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_held_PN_catalog_verification'
    spec=importlib.util.spec_from_file_location(name,ACTIVE/'__init__.py',submodule_search_locations=[str(ACTIVE)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    d=importlib.import_module(name+'.engine.level_discovery')
    g=importlib.import_module(name+'.engine.level_structure')
    proposal=importlib.import_module(name+'.engine.held_PN_limit_group')
    evidence=read(FIXTURE/'evidence.json'); context=read(FIXTURE/'actual_params.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    rows=[r for r in market['bars'] if r['open_time_ms']+DAY<=evidence['asof_ms']]
    bars=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in rows]
    dp=d.DiscoveryParams(); params=replace(d.structure_params(dp),
        automatic_origin_exclusions=tuple(map(tuple,context['automatic_origin_exclusions'])),
        automatic_origin_events=tuple(context['automatic_origin_events']),
        independent_confirmed_PN_origins=tuple(context['independent_confirmed_PN_origins']))
    return proposal,d,g,bars,dp,params,g.atr_series(bars,dp.atr_period),evidence

def main():
    started=time.perf_counter()
    p,d,g,bars,dp,params,atrs,evidence=setup()
    index=evidence['seed_index']; kind='L'; asof=evidence['asof_ms']
    original=deepcopy((bars,dp,params,atrs))
    replay=p.NativePNOwnerReplay(bars,dp)
    def prove(testparams=params, testbars=bars, testatrs=atrs, testasof=asof, cache=replay):
        return p.certificate_for_seed(testbars,index,kind,testparams,testatrs,dp,
                                      as_of_ms=testasof,owner_replay=cache)
    certificate,diagnostic=prove()
    write('certificate.json',{'certificate':certificate,'diagnostic':diagnostic})
    print('Real certificate',bool(certificate),diagnostic,flush=True)
    if certificate is None:
        write('report.json',{'all_checks_passed':False,'checks':{'real_certificate_proved':False},
            'diagnostic':diagnostic,'source_hashes':BOUND})
        raise SystemExit(1)
    checks={
        'real_certificate_proved':True,
        'exact_source_named_group':certificate['formation_group']['indices']==[398,420,421],
        'formation_known_only_after_last_contact_close':certificate['known_index']==421 and certificate['known_at_ms']==asof,
        'native_three_owner_prefixes_reproduced':certificate['prefix_checks']['owner_closed_counts']==[399,421,422],
        'independent_parent_known_before_all_contacts':all(e['origin_known_index']==394<e['index'] for e in certificate['foreign_context_evidence']),
        'own_seed_is_not_PN':g.paranormal_bar(bars,index,atrs[index],dp.paranormal_lookback) is False,
        'origin_not_fabricated_as_stopping_bar':certificate['stopping_contexts'][0]['basis'] is None,
        'later_pair_native_clean_hold':all(c['basis']=='clean_hold' for c in certificate['stopping_contexts'][1:]),
        'independent_departure_precedes_group_completion':certificate['independent_held_limit_basis']['ordinary_departure']['known_index']==407<421,
        'no_working_strength_or_entry_authorization':all(certificate[k] is False for k in ('working_selection_authorized','strength_change_authorized','entry_eligibility_evaluated','automatic_orders_allowed')),
        'no_single_origin_or_author_BSU_assignment':certificate['single_strong_origin_required'] is False and certificate['technical_price_endpoint']['author_BSU_assignment'] is False,
    }
    adverse=[]
    def refused(label,testparams=params,**kwargs):
        cert,diag=prove(testparams,**kwargs); checks[label]=cert is None
        adverse.append({'name':label,'refused':cert is None,'diagnostic':diag})
    for endpoint in certificate['formation_group']['indices']:
        actual=bars[endpoint].low
        constraint=(bars[endpoint].open_time,kind,actual)
        refused(f'manual_constraint_at_{endpoint}_preserved',replace(params,excluded_contacts=(*params.excluded_contacts,constraint)))
        refused(f'orphan_constraint_at_{endpoint}_preserved',replace(params,
            automatic_origin_exclusions=(*params.automatic_origin_exclusions,(constraint[0],kind,actual+.001))))
        existing=next(e for e in certificate['foreign_context_evidence'] if e['index']==endpoint)
        extra=deepcopy(existing);extra['role']='false_breakout';extra['context_source']='prior_origin'
        refused(f'additional_LP_owner_at_{endpoint}_preserved',replace(params,
            automatic_origin_events=(*params.automatic_origin_events,extra)))
    source=certificate['foreign_context_evidence'][0]
    def altered_source(label, mutate):
        bad=deepcopy(source);mutate(bad)
        modified=tuple(bad if e==source else e for e in params.automatic_origin_events)
        refused(label,replace(params,automatic_origin_events=modified))
    altered_source('future_owner_clock_refused',lambda e:e.update(known_index=e['index']+1))
    altered_source('wrong_parent_time_refused',lambda e:e.update(origin_time='2025-02-24'))
    altered_source('wrong_parent_price_refused',lambda e:e.update(origin_price=e['origin_price']+.1))
    altered_source('same_bar_parent_confirmation_refused',lambda e:e.update(origin_known_index=e['index']))
    altered_source('wrong_contact_price_refused',lambda e:e['suppressed_contacts'][0].update(price=e['suppressed_contacts'][0]['price']+.1))
    refused('unclosed_last_bar_refused',testasof=asof-1)
    refused('prefix_before_complete_group_refused',testbars=bars[:-1],testatrs=atrs[:-1],testasof=asof-DAY,cache=None)
    missing=replace(params,automatic_origin_events=(),automatic_origin_exclusions=())
    refused('no_foreign_source_is_not_new_certificate',missing)
    fc=importlib.import_module(p.__package__+'.formation_catalog')
    lh=importlib.import_module(p.__package__+'.level_history')
    seeds,enumeration=fc.held_PN_chop_seeds(bars,params,atrs)
    checks['generic_scan_finds_real_seed_without_price_input']=any(s['index']==index and s['kind']==kind for s in seeds)
    checks['generic_scan_exact_unique_OHLC_endpoints']=len({(s['index'],s['kind']) for s in seeds})==len(seeds) and all(s['price']==getattr(bars[s['index']],'high' if s['kind']=='H' else 'low') for s in seeds)
    malformed=deepcopy(source);malformed['known_index']=len(bars)
    wrong=replace(params,automatic_origin_events=(malformed,))
    checks['future_event_not_enumerated']=not fc.held_PN_chop_seeds(bars,wrong,atrs)[0]
    malformed=deepcopy(source);malformed['suppressed_contacts'][0]['price']+=.001
    wrong=replace(params,automatic_origin_events=(malformed,))
    checks['nonOHLC_seed_not_enumerated']=not fc.held_PN_chop_seeds(bars,wrong,atrs)[0]
    catalog=fc.build_formation_catalog(bars,params,atrs,dp,as_of_ms=asof,
        native_selected=None,full_bars=bars,window_offset=0)
    write('dec18_catalog_local.json',catalog)
    target=next((r for r in catalog['proved_formation_records'] if r['record_id'].startswith('held-PN-limit:') and r['certificate']['technical_price_endpoint']['index']==index),None)
    checks['generic_catalog_contains_real_proof']=target is not None and target['certificate']==certificate
    checks['raw_native_selection_is_unknown']=catalog['native_selection_evaluated'] is False and not catalog['native_working_records'] and all(r['native_selected_same_price'] is None for r in catalog['proved_formation_records'])
    checks['all_catalog_permissions_remain_false']=all(r['entry_eligibility_evaluated'] is False and r['working_selection_authorized'] is False and r['automatic_orders_allowed'] is False for r in catalog['proved_formation_records']+catalog['pending_candidates'])
    checks['enumeration_counts_complete']=catalog['enumeration']['proof_attempt_count']==catalog['enumeration']['proposed_seed_count']==len(catalog['proved_formation_records'])+len(catalog['pending_candidates'])
    checks['unsupported_interval_has_no_catalog_proof']=not fc.build_formation_catalog(bars,params,atrs,dp,as_of_ms=asof,is_daily=False)['proved_formation_records']
    checks['future_last_bar_has_no_catalog_proof']=not fc.build_formation_catalog(bars,params,atrs,dp,as_of_ms=asof-1)['proved_formation_records']
    # Same actual PN owners and geometry in a nonzero local coordinate system.
    # This is an explicit coordinate fixture, not a change to the native policy.
    offset=100;localbars=bars[offset:];localatrs=g.atr_series(localbars,dp.atr_period)
    projected_sources=tuple(lh.rebase_bar_indices(deepcopy(e),-offset) for e in params.automatic_origin_events
        if e.get('origin_index',-1)>=offset and e['index']>=offset)
    localparams=replace(d.structure_params(dp),automatic_origin_events=projected_sources,
        automatic_origin_exclusions=tuple(sorted({(c['timestamp'],c['kind'],c['price']) for e in projected_sources for c in e.get('suppressed_contacts',[])})))
    localreplay=p.NativePNOwnerReplay(localbars,dp,full_bars=bars,window_offset=offset)
    localcert,localdiag=p.certificate_for_seed(localbars,index-offset,kind,localparams,localatrs,dp,
        as_of_ms=asof,owner_replay=localreplay)
    write('coordinate_fixture.json',{'offset':offset,'certificate_local':localcert,'diagnostic':localdiag})
    checks['nonzero_window_uses_full_native_owner_proof']=localcert is not None and localcert['known_index']==421-offset
    if localcert:
        rebased=lh.rebase_bar_indices(localcert,offset)
        checks['exact_single_rebase_global_clock']=rebased['known_index']==421 and rebased['known_at_ms']==asof and rebased['formation_group']['indices']==[398,420,421]
        checks['owner_indices_rebase_once']=all(e['origin_index']==126 and e['origin_known_index']==394 for e in rebased['foreign_context_evidence'])
        checks['prefix_counts_are_not_rebased']=rebased['prefix_checks']==localcert['prefix_checks'] and rebased['prefix_checks']['authoritative_full_owner_closed_counts']==[399,421,422]
        checks['coordinate_descriptor_inherits_catalog']=rebased['index_coordinates']=='inherit_containing_formation_catalog'
    mismatched=p.NativePNOwnerReplay(localbars,dp,full_bars=bars,window_offset=offset+1)
    checks['wrong_window_mapping_refused']=p.certificate_for_seed(localbars,index-offset,kind,localparams,localatrs,dp,as_of_ms=asof,owner_replay=mismatched)[0] is None
    checks['all_inputs_unchanged']=(bars,dp,params,atrs)==original
    checks['all_saved_native_control_events_exact']=all(v['events_exactly_reproduced'] for v in evidence['control_profiles'].values())
    for path in [ACTIVE/'engine/held_PN_limit_group.py',Path(__file__),OUT/'certificate.json',FIXTURE/'source_bindings.json']:
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    for path in ACTIVE.rglob('*.py'):
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    result={'schema':'held_PN_catalog_native_integration_review_v1','all_checks_passed':all(checks.values()),
        'checks':checks,'adverse_controls':adverse,'source_hashes':BOUND,
        'elapsed_seconds':round(time.perf_counter()-started,3),
        'scope':'Native catalog enumeration on saved Dec18 parameters; focused guards and actual full-history/local-coordinate PN replay. Full public discovery is independently run by parent.',
        'enumeration':catalog['enumeration'],
        'proved_records':[{'record_id':r['record_id'],'price':r['price'],'known_index':r['certificate']['known_index']} for r in catalog['proved_formation_records']],
        'limitations':['Certificate proves this existing native held-group route only; it is not exhaustive formation coverage.',
            'The reusable cache is an internal trusted object bound to bars and parameters, not an untrusted serialized proof API.',
            'Only data-only catalog producer is extended; no native working selection or numerical strength permission is granted.',
            'Group known clock is a bounded structural proof, not earliest full-engine discovery or trading availability.']}
    write('report.json',result)
    print(json.dumps({'all_checks_passed':result['all_checks_passed'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'elapsed':result['elapsed_seconds']}),flush=True)
    if not result['all_checks_passed']:
        raise SystemExit(1)

if __name__=='__main__':main()
