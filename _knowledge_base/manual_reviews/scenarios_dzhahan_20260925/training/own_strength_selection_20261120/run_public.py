"""Fresh full public D1 pipeline after bounded selection controls pass."""
from dataclasses import asdict
from copy import deepcopy
import importlib
import sys
import time
from common import *
from replay_selection import package


def main():
    folder=OUT/'public_result'
    assert not (folder/'snapshot.json').exists(), 'Do not overwrite a completed public replay'
    assert read(OUT/'candidate_author_evaluation_v39.json')['passes_all_author_constraints']
    previous=read(BASE/'result/snapshot.json')
    asof=previous['as_of_ms']
    rows=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=asof]
    modules=package(OUT/'candidate','_own_strength_public')
    api=modules['snapshot']
    selector=modules['engine.level_selection']
    pn=importlib.import_module('_own_strength_public.engine.historical_PN_context')
    original,original_pn=selector.select_working_levels,pn.build_historical_PN_context
    captured={}
    def capture(bars,levels,params,audit=None,**kwargs):
        captured['raw']=[asdict(v) for v in levels]
        captured['local_count']=len(bars)
        captured['params']=asdict(params)
        print('Native geometry ready; independent selection starts',flush=True)
        value=original(bars,levels,params,audit=audit,**kwargs)
        print('Selection ready; downstream snapshot/catalog runs',flush=True)
        return value
    def capture_pn(full,local,history,params):
        value=original_pn(full,local,history,params)
        if len(full)==len(rows) and 'PN' not in captured:
            captured['PN']=deepcopy(value)
            print('Fresh PN graph ready',flush=True)
        return value
    bindings={rel(p):sha(p) for p in [MARKET,PREFS,BASE/'result/snapshot.json',
        BASE/'result/preselection.json',BASE/'result/historical_PN_context.json',
        OUT/'result/snapshot.json',Path(__file__),*(OUT/'candidate').rglob('*.py')]}
    selector.select_working_levels=capture
    pn.build_historical_PN_context=capture_pn
    print(f'Fresh public pipeline starts: {len(rows)} closed D1 bars, no PN cache',flush=True)
    started=time.perf_counter()
    try:
        after=api.discover_author_daily_levels(rows,asof)
    finally:
        selector.select_working_levels=original
        pn.build_historical_PN_context=original_pn
    save(folder/'snapshot.json',after)
    save(folder/'preselection.json',captured['raw'])
    save(folder/'historical_PN_context.json',captured['PN'])
    kept=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(folder/'working_selection.json',dict(as_of_ms=asof,selection=kept,selection_count=len(kept)))
    checks=dict(all701_closed_D1=after['closed_D1_count']==701,
        no_future_bars=all(b['open_time_ms']+DAY<=asof for b in rows),
        native_preselection_all687_exact=captured['raw']==read(BASE/'result/preselection.json'),
        full_PN_graph_exact=captured['PN']==read(BASE/'result/historical_PN_context.json'),
        archived_selector_audit_matches_fresh=after['selection_audit']==read(OUT/'result/snapshot.json')['selection_audit'],
        catalog_proofs_preserved=after['formation_catalog']['proved_formation_records']==previous['formation_catalog']['proved_formation_records'],
        catalog_pending_preserved=after['formation_catalog']['pending_candidates']==previous['formation_catalog']['pending_candidates'],
        no_trade_authority=after['automatic_orders_allowed'] is False and after['active_model_connected'] is False,
        sources_unchanged=all(sha(ROOT/p)==v for p,v in bindings.items()))
    before_prices={r['price'] for r in previous['selection_audit'] if r['decision']=='kept'}
    prices={r['price'] for r in kept}
    save(folder/'verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=bindings,elapsed_seconds=time.perf_counter()-started,
        full_pipeline_and_PN_recomputed=True, raw_count=len(captured['raw']),working_count=len(kept),
        selected_prices=sorted(prices),added=sorted(prices-before_prices),removed=sorted(before_prices-prices)))
    print('Fresh pipeline:',all(checks.values()),'kept',len(kept),'seconds',round(time.perf_counter()-started,2),flush=True)
    assert all(checks.values()),[k for k,v in checks.items() if not v]


if __name__=='__main__':main()
