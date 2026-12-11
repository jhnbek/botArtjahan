"""Fresh closed-history replays; labels are evaluation-only, never detector inputs."""
import argparse
import importlib
import importlib.util
from dataclasses import asdict
from datetime import datetime, timezone
import sys
import time
from common import *


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--case',choices=['current','dec18','dec17'],required=True)
    args=parser.parse_args()
    folder=OUT/('result' if args.case=='current' else 'prefix_replay/'+args.case)
    assert not (folder/'snapshot.json').exists(), 'Do not overwrite a completed replay'
    baseline=(BASE/'result' if args.case=='current' else PREVIOUS/'prefix_replay/2025-12-18')
    if args.case=='current':
        before=read(baseline/'snapshot.json'); asof=before['as_of_ms']
    else:
        asof=int(datetime(2025,12,18 if args.case=='dec18' else 17,tzinfo=timezone.utc).timestamp()*1000)
        before=read(baseline/'snapshot.json') if args.case=='dec18' else None
    rows=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=asof]
    bound={rel(p):sha(p) for p in [MARKET,Path(__file__),OUT/'common.py',*(OUT/'candidate').rglob('*.py')]}
    if before is not None:
        bound.update({rel(p):sha(p) for p in [baseline/'snapshot.json',baseline/'preselection.json']})
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_held_PN_catalog_public'
    spec=importlib.util.spec_from_file_location(name,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    api=importlib.import_module(name+'.snapshot')
    selector=importlib.import_module(name+'.engine.level_selection')
    pn=importlib.import_module(name+'.engine.historical_PN_context')
    original,original_pn=selector.select_working_levels,pn.build_historical_PN_context
    captured={}
    def capture(bars,levels,params,audit=None,**kwargs):
        captured['raw']=[asdict(v) for v in levels]
        captured['local_count']=len(bars)
        return original(bars,levels,params,audit=audit,**kwargs)
    def capture_pn(full,local,history,params):
        value=original_pn(full,local,history,params)
        if len(full)==len(rows) and 'PN' not in captured:captured['PN']=value
        return value
    selector.select_working_levels=capture;pn.build_historical_PN_context=capture_pn
    print(f'{args.case}: fresh {len(rows)} closed D1 replay started',flush=True)
    started=time.perf_counter()
    try:after=api.discover_author_daily_levels(rows,asof)
    finally:
        selector.select_working_levels=original;pn.build_historical_PN_context=original_pn
    for filename,value in [('snapshot.json',after),('preselection.json',captured['raw']),('historical_PN_context.json',captured['PN'])]:save(folder/filename,value)
    kept=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(folder/'working_selection.json',dict(as_of_ms=asof,selection=kept,selection_count=len(kept)))
    catalog=after['formation_catalog']
    checks=dict(closed_count_matches=after['closed_D1_count']==len(rows),
        asof_matches=after['as_of_ms']==asof,
        no_future_rows=all(r['open_time_ms']+DAY<=asof for r in rows),
        no_trade_authority=after['automatic_orders_allowed'] is False and not after['active_model_connected'],
        sources_unchanged=all(sha(ROOT/p)==h for p,h in bound.items()))
    if before is not None:
        checks.update(all_non_catalog_fields_exact={k:v for k,v in before.items() if k!='formation_catalog'}==
                {k:v for k,v in after.items() if k!='formation_catalog'},
            all_raw_profiles_exact=captured['raw']==read(baseline/'preselection.json'),
            old_working_catalog_exact=catalog['native_working_records']==before['formation_catalog']['native_working_records'],
            all_old_proofs_preserved=all(r in catalog['proved_formation_records'] for r in before['formation_catalog']['proved_formation_records']),
            all_old_pending_preserved=all(r in catalog['pending_candidates'] for r in before['formation_catalog']['pending_candidates']))
    if args.case=='current':
        checks['native_701_549_687_19_preserved']=(len(rows),captured['local_count'],len(captured['raw']),len(kept))==(701,549,687,19)
        checks['PN_graph_exact']=read(folder/'historical_PN_context.json')==read(BASE/'result/historical_PN_context.json')
    pn_records=[r for r in catalog['proved_formation_records'] if r['certificate']['schema']=='independent_ordinary_held_limit_under_foreign_PN_chop_v1']
    if args.case in ('dec18','dec17'):
        matches=[r for r in pn_records if r['price']==85211.1 and r['certificate']['formation_group']['indices']==[398,420,421]]
        checks['reviewed_group_appears_only_after_Dec17_close']=(len(matches)==1 if args.case=='dec18' else len(matches)==0)
    report=dict(case=args.case,all_regression_checks_passed=all(checks.values()),checks=checks,
        source_hashes=bound,seconds=round(time.perf_counter()-started,2),
        closed_count=len(rows),local_count=captured['local_count'],raw_count=len(captured['raw']),working_count=len(kept),
        new_PN_proof_count=len(pn_records),new_PN_proof_prices=[r['price'] for r in pn_records],
        catalog_proof_count=len(catalog['proved_formation_records']),pending_count=len(catalog['pending_candidates']),
        enumeration=catalog['enumeration'],author_prices_supplied_to_algorithm=False,
        saved_PN_used_by_algorithm=False,model_retrained=False,profitability_recalculated=False)
    save(folder/'public_report.json',report)
    print({k:v for k,v in report.items() if k not in ('source_hashes','enumeration')},flush=True)
    return 0 if all(checks.values()) else 1

if __name__=='__main__':raise SystemExit(main())
