"""Three actual historical PN prefix builds; no working discovery or selection."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'weak_68839_continuation_20261020'
OLD=T/'sept20_breakout_attribution_20261021'
DAY=86400000
HASHES,CHECKS={},{}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path):HASHES[path.relative_to(ROOT).as_posix()]=sha(path);return path
def read(path):return json.loads(bind(path).read_text(encoding='utf-8-sig'))
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def check(name,value):CHECKS[name]=bool(value)
def module(path,name,package=False):
    spec=importlib.util.spec_from_file_location(name,bind(path),submodule_search_locations=[str(path.parent)] if package else None)
    obj=importlib.util.module_from_spec(spec);sys.modules[name]=obj;spec.loader.exec_module(obj);return obj
def plain(bars):
    return [dict(open_time_ms=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close) for b in bars]


def main():
    bind(Path(__file__))
    sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    name='_actual_prefix_PN_review';module(BASE/'candidate/__init__.py',name,True)
    d=importlib.import_module(name+'.engine.level_discovery')
    context=importlib.import_module(name+'.engine.historical_PN_context')
    lineage=importlib.import_module(name+'.engine.historical_PN_lineage')
    oldscan=module(OLD/'chain_observer/scan.py','_old_chain_scan_readonly')
    observer=module(OLD/'chain_observer/observer.py','_old_chain_observer_readonly')
    oldledger=read(OLD/'chain_observer/ledger.json')
    snapshot=read(BASE/'result/snapshot.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)
          for b in market['bars'] if b['open_time_ms']+DAY<=snapshot['as_of_ms']]
    p=replace(d.DiscoveryParams(),current_leg_inflection=False,own_current_leg_evidence=(),
        excluded_level_prices=(),excluded_contacts=(),automatic_origin_events=(),
        automatic_origin_exclusions=(),research_PN_lineage_origins=())
    # Bind all actually loaded in-repository Python dependencies, including the
    # frozen PN producer/scanner imported indirectly by the lineage module.
    for mod in list(sys.modules.values()):
        path=getattr(mod,'__file__',None)
        if path:
            path=Path(path).resolve()
            if path.is_file() and path.suffix=='.py' and path.is_relative_to(ROOT):bind(path)
    compute_hashes={k:v for k,v in HASHES.items() if k.endswith('.py') and
                    '/prefix_PN/' not in k and '/chain_observer/' not in k}
    summaries=[];observations=[];all_boundaries={};before=digest(plain(bars))
    for subject in oldledger['screened_origins']:
        count=subject['PN_index'];prefix=bars[:count];cutoff=prefix[-1].open_time+DAY
        folder=OUT/f'prefix_{count}'
        cache=folder/'historical_PN_context.json';metadata_path=folder/'metadata.json'
        metadata=dict(prefix_count=count,closed_cutoff_ms=cutoff,
            OHLC_prefix_sha256=digest(plain(prefix)),code_hashes=compute_hashes,
            projection_offset=0,producer='build_historical_PN_context(prefix,prefix,start_index0,cleanparams)')
        actual=False;started=time.perf_counter()
        if cache.exists() and metadata_path.exists():
            saved=read(metadata_path)
            for k,v in metadata.items():
                if saved.get(k)!=v:raise ValueError('exact_prefix_cache_binding_mismatch:'+str(count)+':'+k)
            produced=read(cache)
        else:
            print(json.dumps(dict(start_actual_full_PN_prefix=count,last_closed_open=prefix[-1].open_time)),flush=True)
            produced=context.build_historical_PN_context(prefix,prefix,{'start_index':0},p)
            actual=True
            metadata.update(actual_native_compute_completed=True,compute_seconds=time.perf_counter()-started)
            write(cache,produced);write(metadata_path,metadata)
            bind(cache);bind(metadata_path)
        resolved=produced['full_history_resolution']
        check(f'prefix{count}_actual_closed_graph_unblocked',resolved['closed_count']==count
              and resolved['as_of_ms']==cutoff and not resolved['blocked_external_late_reclassification']
              and produced['diagnostics']['full_closed_count']==count)
        check(f'prefix{count}_all_retained_clocks_closed',all(0<=r['index']<=r['known_index']<count
              and r['known_at_ms']==prefix[r['known_index']].open_time+DAY for r in resolved['retained_origins']))
        check(f'prefix{count}_no_current_subset_input',not p.research_PN_lineage_origins
              and not p.automatic_origin_events and not p.automatic_origin_exclusions and not p.excluded_contacts)
        # Exercise actual builder prefix filtering and native external-event
        # recomputation with all future OHLC poisoned. Reuse only the exact
        # already-computed PN resolver after asserting BOTH of its inputs equal.
        future=deepcopy(bars)
        for b in future[count:]:b.open=b.high=b.low=b.close=-1.
        original=lineage.discover_PN_lineage;calls=[]
        def verified_cached(actual_bars,*,as_of_ms,external_origin_events=()):
            assert plain(actual_bars)==plain(prefix),'future_or_missing_bar_reached_PN_resolver'
            assert as_of_ms==cutoff,'wrong_cutoff_reached_PN_resolver'
            assert external_origin_events==produced['external_origin_events'],'prefix_external_roles_changed'
            calls.append(True)
            return deepcopy(resolved)
        lineage.discover_PN_lineage=verified_cached
        try:
            poisoned=context.build_historical_PN_context(future,prefix,{'start_index':0},p)
        finally:lineage.discover_PN_lineage=original
        check(f'prefix{count}_future_OHLC_and_included_future_rows_ignored',len(calls)==1 and poisoned==produced)
        check(f'prefix{count}_PN_bar_itself_not_in_boundary_prefix',prefix[-1].open_time+DAY==bars[count].open_time
              and len(prefix)==count and subject['origin_index']==count+2)
        boundaries,guard=oldscan.reconstruct_boundaries(prefix,d,resolved)
        for boundary in boundaries:
            boundary['source_field']='native_confirmed_inflection_with_actual_full_prefix_PN_context'
            boundary['causal_verification'].update(
                method='fresh_prefix_inflections_native_origin_events_and_actual_full_prefix_PN_graph',
                full_historical_PN_graph_reconstructed=True,
                saved_current_retained_subset_used=False,
                actual_PN_context_path=cache.relative_to(ROOT).as_posix(),actual_PN_context_sha256=sha(cache))
        guard['saved_current_retained_PN_subset_not_complete_historical_graph']=False
        guard['actual_full_closed_prefix_PN_resolution_used']=True
        matches=observer.observe_chain(bars,subject['origin_index'],subject['origin_price'],subject['kind'],boundaries)
        observations.extend(matches);all_boundaries[str(count)]=boundaries
        old_bounds=oldledger['independent_boundaries_by_prefix'][str(count)]
        identity=lambda b:(b['origin_index'],b['kind'],b['price'],b['known_index'])
        check(f'prefix{count}_guard_source_clocks_valid',guard['guard']['complete'])
        check(f'prefix{count}_boundary_verification_before_PN',all(b['verification_known_index']==count-1 for b in boundaries))
        summary=dict(prefix_count=count,last_closed_open_UTC=market['bars'][count-1]['open_time'],
            cutoff_ms=cutoff,PN_bar_open_UTC=market['bars'][count]['open_time'],subject=subject,
            cache_path=cache.relative_to(ROOT).as_posix(),cache_sha256=sha(cache),
            actual_native_compute_this_invocation=actual,compute_seconds=read(metadata_path)['compute_seconds'],
            full_retained=len(resolved['retained_origins']),full_events=len(resolved['events']),
            external_events=len(produced['external_origin_events']),nodes=len(resolved['nodes']),
            fresh_boundary_count=len(boundaries),matched_boundary_prices=[x['boundary']['price'] for x in matches],
            old_saved_subset_boundary_count=len(old_bounds),
            boundaries_added_vs_old_saved_subset=sorted(set(map(identity,boundaries))-set(map(identity,old_bounds))),
            boundaries_removed_vs_old_saved_subset=sorted(set(map(identity,old_bounds))-set(map(identity,boundaries))),
            guard=guard)
        summaries.append(summary)
        write(folder/'boundary_review.json',dict(summary=summary,boundaries=boundaries,matching_observations=matches))
        bind(folder/'boundary_review.json')
        print(json.dumps(dict(done_prefix=count,compute_seconds=summary['compute_seconds'],retained=summary['full_retained'],
            fresh_boundaries=len(boundaries),matching_boundary_prices=summary['matched_boundary_prices'])),flush=True)
    # Comparison only AFTER all actual prefix computations: the old current
    # retained set is never a producer input.
    current=read(BASE/'result/historical_PN_context.json')['full_history_resolution']
    for summary in summaries:
        n=summary['prefix_count'];actual=read(ROOT/summary['cache_path'])['full_history_resolution']
        ident=lambda r:(r['index'],r['kind'],r['price'])
        old={ident(r) for r in current['retained_origins'] if r['known_index']<n}
        fresh={ident(r) for r in actual['retained_origins']}
        summary['actual_PN_parents_missing_from_current_retained_subset']=sorted(fresh-old)
        summary['current_subset_parents_absent_in_actual_prefix']=sorted(old-fresh)
    check('all_three_actual_prefixes_completed',len(summaries)==3 and {x['prefix_count'] for x in summaries}=={182,261,696})
    check('81787_confirmed_under_actual_prefix_PN',any(x['boundary']['price']==81787.
          and x['origin_price']==80092.3 and x['boundary']['causal_verification']['full_historical_PN_graph_reconstructed'] for x in observations))
    check('input_OHLC_immutable',before==digest(plain(bars)))
    check('all_source_hashes_unchanged',all(sha(ROOT/k)==v for k,v in HASHES.items()))
    result=dict(schema='actual_three_prefix_PN_boundary_review_v1',all_checks_passed=all(CHECKS.values()),checks=CHECKS,
        observations=observations,prefixes=summaries,independent_boundaries_by_prefix=all_boundaries,
        source_hashes=HASHES,production_promotion_allowed=False,research_activation_allowed=False,
        scope=dict(actual_PN_graph_recomputed_on_each_closed_prefix=True,current_retained_subset_used_for_production=False,
            prefix_only_structural_verification=True,full_working_discovery_or_selection_rerun=False,
            actual_historical_working_selection_availability_established=False,
            future_test_recomputes_native_external_context_but_reuses_exact_verified_PN_result=True),
        limitations=['PN context remains the existing PN+ordinary-contact subset, not all level types.',
            'Fresh full-prefix PN resolution removes current-retained-set survivorship, but does not prove historical working selection.',
            'Future-mutation control verifies actual builder input closure and regenerated external events; it intentionally avoids a redundant expensive PN graph run.',
            'Other screened cases without a matching independent boundary remain unlabelled.'])
    write(OUT/'report.json',result)
    write(OUT/'ledger.json',dict(schema='actual_prefix_PN_chain_ledger_v1',observations=observations,
        all_checks_passed=all(CHECKS.values()),source_report='report.json',source_report_sha256=sha(OUT/'report.json'),
        source_hashes=HASHES,score_consumer_implemented=False,production_promotion_allowed=False))
    print(json.dumps(dict(all_checks_passed=all(CHECKS.values()),checks=len(CHECKS),
        failed=[k for k,v in CHECKS.items() if not v],matches=[(x['origin_price'],x['boundary']['price']) for x in observations])),flush=True)


if __name__=='__main__':main()
