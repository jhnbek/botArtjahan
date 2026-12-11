"""Fresh public OHLC pipeline and PN graph after the isolated clock correction."""
from dataclasses import asdict
from copy import deepcopy
import importlib
import time
from common import *


def main():
    folder = OUT/'public_result'
    assert not (folder/'snapshot.json').exists()
    assert read(OUT/'result/verification.json')['all_checks_passed']
    previous = read(BASE/'public_result/snapshot.json')
    asof = previous['as_of_ms']
    rows = [b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY <= asof]
    modules = package(OUT/'candidate', '_reaction_minimum_public')
    api, selector = modules['snapshot'], modules['engine.level_selection']
    pn = importlib.import_module('_reaction_minimum_public.engine.historical_PN_context')
    original, original_pn = selector.select_working_levels, pn.build_historical_PN_context
    captured = {}
    def capture(bars, levels, params, audit=None, **kwargs):
        captured['raw'] = [asdict(v) for v in levels]
        print('Geometry ready; all-candidate selection starts', flush=True)
        return original(bars, levels, params, audit=audit, **kwargs)
    def capture_pn(full, local, history, params):
        value = original_pn(full, local, history, params)
        if len(full)==len(rows) and 'PN' not in captured:
            captured['PN'] = deepcopy(value)
            print('Fresh PN graph ready', flush=True)
        return value
    bindings = {rel(p):sha(p) for p in [MARKET, PREFS, Path(__file__),
        BASE/'public_result/snapshot.json', BASE/'public_result/preselection.json',
        BASE/'public_result/historical_PN_context.json', OUT/'result/snapshot.json',
        *(OUT/'candidate').rglob('*.py')]}
    selector.select_working_levels, pn.build_historical_PN_context = capture, capture_pn
    print('Fresh public pipeline: 701 closed daily bars', flush=True)
    started = time.perf_counter()
    try:
        after = api.discover_author_daily_levels(rows, asof)
    finally:
        selector.select_working_levels, pn.build_historical_PN_context = original, original_pn
    save(folder/'snapshot.json', after)
    save(folder/'preselection.json', captured['raw'])
    save(folder/'historical_PN_context.json', captured['PN'])
    kept = [r for r in after['selection_audit'] if r['decision']=='kept']
    save(folder/'working_selection.json',dict(as_of_ms=asof,selection=kept,selection_count=len(kept)))
    checks = dict(all701closed=after['closed_D1_count']==701,
        preselection_all687_exact=read(folder/'preselection.json')==read(BASE/'public_result/preselection.json'),
        PN_graph_exact=read(folder/'historical_PN_context.json')==read(BASE/'public_result/historical_PN_context.json'),
        selector_replay_exact=after['selection_audit']==read(OUT/'result/snapshot.json')['selection_audit'],
        catalog_proofs_exact=after['formation_catalog']['proved_formation_records']==previous['formation_catalog']['proved_formation_records'],
        catalog_pending_exact=after['formation_catalog']['pending_candidates']==previous['formation_catalog']['pending_candidates'],
        no_trade_authority=after['automatic_orders_allowed'] is False and after['active_model_connected'] is False,
        sources_unchanged=all(sha(ROOT/p)==v for p,v in bindings.items()))
    save(folder/'verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=bindings,elapsed_seconds=time.perf_counter()-started,
        full_pipeline_and_PN_recomputed=True,working_count=len(kept),
        known_unresolved_author_failure=116123.0))
    print('Public pipeline',checks,'seconds',round(time.perf_counter()-started,2),flush=True)
    assert all(checks.values()),checks


if __name__=='__main__':main()
