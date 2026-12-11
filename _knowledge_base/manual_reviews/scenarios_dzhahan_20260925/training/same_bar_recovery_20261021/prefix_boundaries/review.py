"""Actual public discovery strictly before three contacts; no manual candidates."""
import argparse
from copy import deepcopy
from dataclasses import asdict
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
CANDIDATE = T/'native_breakout_attribution_20261021/candidate'
RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86400000


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
def bindings(paths): return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}


def calculate(index):
    folder=OUT/f'prefix_{index}'
    market=read(RAW); contact=market['bars'][index]
    cutoff=contact['open_time_ms']
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_actual_precontact_public'
    spec=importlib.util.spec_from_file_location(name,CANDIDATE/'__init__.py',submodule_search_locations=[str(CANDIDATE)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    snapshot=importlib.import_module(name+'.snapshot')
    context=importlib.import_module(name+'.engine.historical_PN_context')
    selection=importlib.import_module(name+'.engine.level_selection')
    original_context=context.build_historical_PN_context
    original_selection=selection.select_working_levels
    contexts=[];captured=[]
    def capture_context(full,local,history,params):
        result=original_context(full,local,history,params)
        contexts.append(dict(full_supplied_count=len(full),local_count=len(local),
            closed_cutoff_ms=local[-1].open_time+DAY,history=deepcopy(history),result=deepcopy(result)))
        return result
    def capture_selection(bars,levels,params,audit=None,**kwargs):
        captured.append(dict(bars_count=len(bars),working_offset=kwargs.get('working_offset',0),
            full_history_count=len(kwargs.get('full_bars',bars)),
            levels=deepcopy([asdict(x) for x in levels]),params=asdict(params)))
        return original_selection(bars,levels,params,audit=audit,**kwargs)
    context.build_historical_PN_context=capture_context
    selection.select_working_levels=capture_selection
    started=time.perf_counter()
    try:
        result=snapshot.discover_author_daily_levels(market['bars'],cutoff)
    finally:
        context.build_historical_PN_context=original_context
        selection.select_working_levels=original_selection
    elapsed=time.perf_counter()-started
    assert len(captured)==1
    own=captured[0]
    history=next(x for x in contexts if x['local_count']==own['bars_count']
                 and x['closed_cutoff_ms']==cutoff)
    checks=dict(actual_public_discovery_completed=True,
        contact_and_future_not_supplied_to_selector=own['full_history_count']==index,
        public_count_exact=result['closed_D1_count']==index,
        PN_full_history_exact=history['result']['diagnostics']['full_closed_count']==index,
        PN_cutoff_before_contact=history['result']['full_history_resolution']['as_of_ms']==cutoff,
        PN_unblocked=not history['result']['full_history_resolution']['blocked_external_late_reclassification'],
        all_origin_indices_precontact=all(0<=x['bsu_index']<index for x in result['selection_audit']),
        no_manual_price_exclusions=not own['params']['excluded_level_prices'] and not own['params']['excluded_contacts'])
    paths=[RAW,Path(__file__),*CANDIDATE.rglob('*.py')]
    for mod in list(sys.modules.values()):
        path=getattr(mod,'__file__',None)
        if path:
            p=Path(path).resolve()
            if p.is_file() and p.suffix=='.py' and p.is_relative_to(ROOT):paths.append(p)
    source_hashes=bindings(set(paths))
    write(folder/'snapshot.json',result)
    write(folder/'preselection.json',own)
    write(folder/'historical_PN_context.json',history['result'])
    write(folder/'all_PN_calls.json',contexts)
    summary=dict(schema='actual_precontact_public_snapshot_v1',contact_index=index,contact=contact,
        cutoff_ms=cutoff,seconds=elapsed,raw_count=len(result['selection_audit']),
        working_count=sum(x['decision']=='kept' for x in result['selection_audit']),
        displayed_count=len(result['levels']),working_offset=own['working_offset'],
        source_hashes=source_hashes,checks=checks,all_checks_passed=all(checks.values()),
        cache_used=False,current_retained_subset_input=False,
        current_or_future_working_selection_used=False,
        full_historical_working_selection_established_at_this_cutoff=True,
        earliest_working_availability_established=False)
    write(folder/'summary.json',summary)
    print(json.dumps(dict(contact_index=index,seconds=elapsed,checks=checks,
        raw=summary['raw_count'],working=summary['working_count'])),flush=True)
    assert all(checks.values())


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--contact',type=int,required=True)
    calculate(parser.parse_args().contact)
