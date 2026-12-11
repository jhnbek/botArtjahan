"""Compute an arbitrary closed-prefix foundation catalog, with verified reuse."""
from common import *
from dataclasses import asdict
import argparse
import importlib
import time

def calculate(index):
    started=time.perf_counter();market=read(MARKET)
    whole=market['bars'];bars=whole[:index]
    assert type(index) is int and 1<index<len(whole)
    cutoff=whole[index]['open_time_ms']
    assert all(b['open_time_ms']+DAY<=cutoff for b in bars)
    cert_module=module(OUT/'proposal/foundation_certificates.py','_general_certificates')
    bindings={rel(p):sha(p) for p in (Path(__file__),OUT/'common.py',
        OUT/'proposal/foundation_certificates.py',MARKET)}
    cache=PREVIOUS/'prefix_boundaries'/f'prefix_{index}'
    cached=False
    if (cache/'summary.json').exists():
        summary=read(cache/'summary.json')
        assert summary['all_checks_passed'] and summary['contact_index']==index and summary['cutoff_ms']==cutoff
        for p,h in summary['source_hashes'].items():
            assert sha(ROOT/p)==h,('prior_cache_source_changed',p)
        bindings.update(summary['source_hashes'])
        for name in ('summary.json','snapshot.json','preselection.json','historical_PN_context.json'):
            bindings[rel(cache/name)]=sha(cache/name)
        snapshot=read(cache/'snapshot.json');raw=read(cache/'preselection.json')
        pn=read(cache/'historical_PN_context.json');offset=raw['working_offset'];raw=raw['levels']
        cached=True
    else:
        sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
        name='_generic_prefix_candidate';module(BASE/'candidate/__init__.py',name,True)
        api=importlib.import_module(name+'.snapshot')
        context=importlib.import_module(name+'.engine.historical_PN_context')
        selector=importlib.import_module(name+'.engine.level_selection')
        original_context=context.build_historical_PN_context;original_selector=selector.select_working_levels
        captured={};full_context={}
        def capture_context(full,local,history,params):
            result=original_context(full,local,history,params)
            if len(full)==index and local[-1].open_time+DAY==cutoff:full_context.update(result)
            return result
        def capture_selector(local,levels,params,audit=None,**kwargs):
            captured.update(raw=[asdict(x) for x in levels],offset=kwargs['working_offset'],
                full_count=len(kwargs['full_bars']),manual=bool(params.excluded_level_prices or params.excluded_contacts))
            return original_selector(local,levels,params,audit=audit,**kwargs)
        context.build_historical_PN_context=capture_context;selector.select_working_levels=capture_selector
        try:snapshot=api.discover_author_daily_levels(bars,cutoff)
        finally:context.build_historical_PN_context=original_context;selector.select_working_levels=original_selector
        assert captured['full_count']==index and not captured['manual']
        raw=captured['raw'];offset=captured['offset'];pn=full_context
        for mod in list(sys.modules.values()):
            f=getattr(mod,'__file__',None)
            if f:
                p=Path(f).resolve()
                if p.is_file() and p.suffix=='.py' and p.is_relative_to(ROOT):bindings[rel(p)]=sha(p)
    assert snapshot['closed_D1_count']==index
    assert pn['diagnostics']['full_closed_count']==index
    assert pn['full_history_resolution']['as_of_ms']==cutoff
    assert not pn['full_history_resolution']['blocked_external_late_reclassification']
    certificates=cert_module.enumerate_foundation_certificates(snapshot,raw,pn,bars,working_offset=offset)
    checks=dict(closed_prefix_exact=True,full_PN_resolution_before_contact=True,
        all_foundations_known_before_contact=all(c['origin_index']<=c['known_index']<index for c in certificates),
        exact_origin_OHLC=all(bars[c['origin_index']]['high' if c['kind']=='H' else 'low']==c['price'] for c in certificates),
        raw_audit_identity_match={(r['bsu_index']+offset,r['price']) for r in raw}==
            {(r['bsu_index'],r['price']) for r in snapshot['selection_audit']},
        all_source_hashes_match=all(sha(ROOT/p)==h for p,h in bindings.items()))
    folder=OUT/'prefixes'/f'prefix_{index}'
    write(folder/'certificates.json',certificates)
    bindings[rel(folder/'certificates.json')]=sha(folder/'certificates.json')
    write(folder/'summary.json',dict(schema='arbitrary_closed_prefix_foundation_catalog_v1',
        contact_index=index,cutoff_ms=cutoff,working_offset=offset,raw_count=len(raw),
        working_count=sum(x['decision']=='kept' for x in snapshot['selection_audit']),
        certificate_count=len(certificates),seconds=time.perf_counter()-started,
        prior_identical_public_prefix_reused=cached,checks=checks,all_checks_passed=all(checks.values()),
        source_hashes=bindings,raw_snapshot_saved_again=False,
        source='verified_prior_public_snapshot' if cached else 'fresh_public_OHLC_discovery',
        current_saved_PN_subset_used=False,labels_or_manual_prices_used=False))
    assert all(checks.values())
    print(dict(index=index,raw=len(raw),certificates=len(certificates),cached=cached,
               seconds=round(time.perf_counter()-started,2)),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--index',type=int,required=True)
    calculate(p.parse_args().index)
