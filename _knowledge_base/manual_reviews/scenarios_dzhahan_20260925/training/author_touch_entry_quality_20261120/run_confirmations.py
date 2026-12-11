"""Fresh public reconstruction with evidence added, every selection value intact."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import time
from common import *


def main():
    folder=OUT/'confirmations_result'
    assert not (folder/'snapshot.json').exists()
    before=read(PREV/'public_result/snapshot.json')
    rows=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=before['as_of_ms']]
    modules=package(OUT/'candidate_confirmations','_touch_entry_confirmations_public')
    api,selector=modules['snapshot'],modules['engine.level_selection']
    pn=importlib.import_module('_touch_entry_confirmations_public.engine.historical_PN_context')
    original,original_pn=selector.select_working_levels,pn.build_historical_PN_context
    capture={}
    def select(bars,levels,params,audit=None,**kwargs):
        capture['raw']=[asdict(v) for v in levels]
        print('Geometry ready;687 evidence records',flush=True)
        return original(bars,levels,params,audit=audit,**kwargs)
    def build(full,local,history,params):
        result=original_pn(full,local,history,params)
        if len(full)==len(rows) and 'PN' not in capture:
            capture['PN']=deepcopy(result)
            print('Fresh PN complete',flush=True)
        return result
    paths=[MARKET,PREV/'public_result/snapshot.json',PREV/'public_result/preselection.json',
        PREV/'public_result/historical_PN_context.json',OUT/'source_preferences_v41.json',Path(__file__),
        *(OUT/'candidate_confirmations').rglob('*.py')]
    bindings={rel(p):sha(p) for p in paths}
    print('Public evidence-only pipeline starts:701 closed D1',flush=True)
    start=time.perf_counter()
    selector.select_working_levels,pn.build_historical_PN_context=select,build
    try:
        after=api.discover_author_daily_levels(rows,before['as_of_ms'])
    finally:
        selector.select_working_levels,pn.build_historical_PN_context=original,original_pn
    save(folder/'snapshot.json',after)
    save(folder/'preselection.json',capture['raw'])
    save(folder/'historical_PN_context.json',capture['PN'])
    kept=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(folder/'working_selection.json',dict(as_of_ms=before['as_of_ms'],selection=kept,selection_count=len(kept)))
    stripped=deepcopy(after['selection_audit'])
    evidence=[r['independent_strength'].pop('touch_entry_evidence') for r in stripped]
    checks=dict(all701closed=after['closed_D1_count']==701,all687=len(stripped)==687,
        all_previous_audit_fields_exact=stripped==before['selection_audit'],
        raw_geometry_exact=read(folder/'preselection.json')==read(PREV/'public_result/preselection.json'),
        PN_graph_exact=read(folder/'historical_PN_context.json')==read(PREV/'public_result/historical_PN_context.json'),
        proved_catalog_exact=after['formation_catalog']['proved_formation_records']==before['formation_catalog']['proved_formation_records'],
        pending_catalog_exact=after['formation_catalog']['pending_candidates']==before['formation_catalog']['pending_candidates'],
        evidence_counts_exact=all(e['confirmation_count']==e['ordinary_contact_count']+e['LP_pattern_count'] for e in evidence),
        all_evidence_closed=all(x['known_at_ms']<=before['as_of_ms'] for e in evidence for x in e['ordinary_contacts']+e['LP_confirmations']),
        no_ranking_or_entry_authority=all(e['not_connected_to_numeric_ranking'] and not e['entry_permission'] and e['profitable_trade_count'] is None for e in evidence),
        sources_unchanged=all(sha(ROOT/p)==v for p,v in bindings.items()))
    save(folder/'verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=bindings,elapsed_seconds=time.perf_counter()-start,working_count=len(kept),
        full_pipeline_and_PN_recomputed=True,numeric_trial_promoted=False,
        author_model_improvement_claimed=False))
    print('Evidence-only public verification',checks,'seconds',round(time.perf_counter()-start,2),flush=True)
    assert all(checks.values()),checks


if __name__=='__main__':main()
