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
ACTIVE = T/'formation_catalog_20261029/candidate'
DAY = 86400000
BOUND = {}

def read(path):
    data=path.read_bytes(); BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))

def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def setup():
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_temporal85211_prototype'
    spec=importlib.util.spec_from_file_location(name,ACTIVE/'__init__.py',submodule_search_locations=[str(ACTIVE)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    d=importlib.import_module(name+'.engine.level_discovery')
    g=importlib.import_module(name+'.engine.level_structure')
    spec=importlib.util.spec_from_file_location(name+'.engine.held_PN_catalog_prototype',OUT/'prototype.py')
    proposal=importlib.util.module_from_spec(spec);sys.modules[spec.name]=proposal;spec.loader.exec_module(proposal)
    evidence=read(OUT/'evidence.json'); context=read(OUT/'actual_params.json')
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
        write('prototype_review.json',{'all_checks_passed':False,'checks':{'real_certificate_proved':False},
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
    checks['all_inputs_unchanged']=(bars,dp,params,atrs)==original
    checks['all_saved_native_control_events_exact']=all(v['events_exactly_reproduced'] for v in evidence['control_profiles'].values())
    for path in [OUT/'prototype.py',Path(__file__),OUT/'certificate.json',OUT/'source_bindings.json']:
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    for path in ACTIVE.rglob('*.py'):
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    result={'schema':'temporal_held_PN_catalog_prototype_review_v1','all_checks_passed':all(checks.values()),
        'checks':checks,'adverse_controls':adverse,'source_hashes':BOUND,
        'elapsed_seconds':round(time.perf_counter()-started,3),
        'scope':'One historical seed; three native owner-prefix replays. No selector/discovery rerun, no native integration.',
        'limitations':['Certificate proves this existing native held-group route only; it is not exhaustive formation coverage.',
            'The reusable cache is an internal trusted object bound to bars and parameters, not an untrusted serialized proof API.',
            'Current native working selection and formation_catalog remain unchanged; certificate grants no entry or numerical strength.',
            'Group known clock is a bounded structural proof, not earliest full-engine discovery or trading availability.']}
    write('prototype_review.json',result)
    print(json.dumps({'all_checks_passed':result['all_checks_passed'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'elapsed':result['elapsed_seconds']}),flush=True)
    if not result['all_checks_passed']:
        raise SystemExit(1)

if __name__=='__main__':main()
