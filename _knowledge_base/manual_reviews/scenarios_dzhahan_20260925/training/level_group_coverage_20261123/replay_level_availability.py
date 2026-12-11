"""Discover levels on two closed D1 prefixes; no supplied trade level or future bars."""
from common import *
from dataclasses import asdict
from datetime import datetime,timezone
import importlib
import importlib.util
import sys
import time

DAY=86400000
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'

def package(name):
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    path=BASE/'candidate'
    spec=importlib.util.spec_from_file_location(name,path/'__init__.py',submodule_search_locations=[str(path)])
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return importlib.import_module(name+'.snapshot'),importlib.import_module(name+'.engine.level_selection')

def main():
    history=read(MARKET)['bars']
    source_paths=[Path(__file__),OUT/'common.py',MARKET,*sorted((BASE/'candidate').rglob('*.py'))]
    source_hashes={rel(p):sha(p) for p in source_paths}
    results=[]
    for date in ('2025-12-17','2025-12-25'):
        asof=int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
        bars=[b for b in history if b['open_time_ms']+DAY<=asof]
        folder=OUT/'historical_availability'/date
        assert not (folder/'snapshot.json').exists()
        api,selection=package('_level_availability_'+date.replace('-',''))
        captured={};original=selection.select_working_levels
        def capture(bars,levels,params,audit=None,**kwargs):
            captured['raw']=[asdict(x) for x in levels]
            print(json.dumps({'date':date,'raw':len(levels),'status':'selection_started'}),flush=True)
            return original(bars,levels,params,audit=audit,**kwargs)
        selection.select_working_levels=capture
        started=time.perf_counter()
        print(json.dumps({'date':date,'closed_input':len(bars),'status':'fresh_discovery_started'}),flush=True)
        try: snapshot=api.discover_author_daily_levels(bars,asof)
        finally:selection.select_working_levels=original
        save(folder/'snapshot.json',snapshot);save(folder/'preselection.json',captured['raw'])
        audit=snapshot['selection_audit']
        targets=[r for r in audit if r['price'] in (87460.,87521.9,87533.7,87515.)]
        for price in (87460.,87521.9,87533.7,87515.):
            matches=[r for r in targets if r['price']==price]
            results.append(dict(as_of_UTC=date+'T00:00:00Z',price=price,
                present=bool(matches),selected=any(r['decision']=='kept' for r in matches),
                matches=[{k:r.get(k) for k in ('price','bsu_index','bsu_time','decision','reasons','origin_evidence')} for r in matches]))
        checks=dict(input_contains_only_closed_bars=all(b['open_time_ms']+DAY<=asof for b in bars),
            closed_count_exact=snapshot['closed_D1_count']==len(bars),
            asof_exact=snapshot['as_of_ms']==asof,
            no_teacher_inputs=snapshot['no_teacher_inputs'] is True,
            trading_disabled=snapshot['automatic_orders_allowed'] is False and snapshot['active_model_connected'] is False,
            sources_unchanged=all(sha(ROOT/p)==h for p,h in source_hashes.items()))
        report=dict(schema='current_research_level_closed_prefix_discovery_v1',as_of_ms=asof,
            input_closed_count=len(bars),raw_count=len(captured['raw']),
            working_count=sum(r['decision']=='kept' for r in audit),
            seconds=round(time.perf_counter()-started,3),checks=checks,all_checks_passed=all(checks.values()),
            source_hashes=source_hashes,current_corrected_research_algorithm=True,
            historical_deployment_claimed=False,trade_level_supplied_to_discovery=False,
            conditional_entry_signals_reclassified_as_trades=False)
        save(folder/'verification.json',report)
        assert report['all_checks_passed'],checks
        print(json.dumps({k:v for k,v in report.items() if k!='source_hashes'}),flush=True)
    save(OUT/'historical_availability/report.json',dict(
        schema='J0233_closed_daily_level_availability_two_dates_v1',results=results,
        source_hashes=source_hashes,entry_policy_or_model_changed=False,
        scope='Current corrected level detector evaluated on past closed data; not proof of historical deployed behavior or profitability.'))
    print(json.dumps([{'date':r['as_of_UTC'],'price':r['price'],'present':r['present'],'selected':r['selected']} for r in results]),flush=True)

if __name__=='__main__':main()
