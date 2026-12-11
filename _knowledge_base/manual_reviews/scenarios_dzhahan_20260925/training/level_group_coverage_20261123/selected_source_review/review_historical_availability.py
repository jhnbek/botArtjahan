"""Independent reader for two fresh closed-prefix runs; does not run discovery."""
from __future__ import annotations
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge/catalog').is_dir())
STAGE=OUT.parent
T=STAGE.parent
BASE=T/'author_90422_rejection_20261123'
DAY=86400000
HASHES={}

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    HASHES[p.relative_to(ROOT).as_posix()]=digest(p)
    return json.loads(p.read_text('utf-8-sig'))

def walk(v,at=''):
    if isinstance(v,dict):
        yield at,v
        for k,x in v.items():yield from walk(x,at+'/'+str(k))
    elif isinstance(v,list):
        for i,x in enumerate(v):yield from walk(x,at+'/'+str(i))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--date',action='append',dest='dates')
    args=parser.parse_args()
    dates=args.dates or ['2025-12-17','2025-12-25']
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path)['bars']
    runtime=read(STAGE/'runtime_before.json')
    runtime_differences=[p for p,h in runtime.items() if digest(ROOT/p)!=h]
    # Public candidate imports these immutable PN helpers from the older stage.
    # The runner binds candidate files; supplement its chain with the frozen
    # producer manifest, rather than pretending these are candidate-local files.
    upstream=T/'level_chop_context_20261014'
    upstream_binding=read(upstream/'candidate_experiment/code_binding.json')
    upstream_differences=[]
    for relative,expected in upstream_binding.items():
        p=upstream/relative
        HASHES[p.relative_to(ROOT).as_posix()]=digest(p)
        if digest(p)!=expected:upstream_differences.append(relative)
    runner=STAGE/'replay_level_availability.py'
    runner_text=runner.read_text('utf-8-sig')
    HASHES[runner.relative_to(ROOT).as_posix()]=digest(runner)
    tree=ast.parse(runner_text)
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
           and n.func.attr=='discover_author_daily_levels']
    api_two_inputs=(len(calls)==1 and len(calls[0].args)==2 and not calls[0].keywords
        and isinstance(calls[0].args[0],ast.Name) and calls[0].args[0].id=='bars'
        and isinstance(calls[0].args[1],ast.Name) and calls[0].args[1].id=='asof')
    api_path=BASE/'candidate/snapshot.py'
    api_text=api_path.read_text('utf-8-sig')
    HASHES[api_path.relative_to(ROOT).as_posix()]=digest(api_path)
    history_path=BASE/'candidate/engine/level_history.py'
    history_text=history_path.read_text('utf-8-sig')
    HASHES[history_path.relative_to(ROOT).as_posix()]=digest(history_path)
    assert 'return original[start:end], metadata' in history_text
    reports=[]
    for date in dates:
        folder=STAGE/'historical_availability'/date
        snapshot=read(folder/'snapshot.json');pre=read(folder/'preselection.json');v=read(folder/'verification.json')
        asof=int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
        closed=[b for b in market if b['open_time_ms']+DAY<=asof]
        last=len(closed)-1
        audit=snapshot['selection_audit']
        source_changes=[p for p,h in v['source_hashes'].items() if digest(ROOT/p)!=h]
        future_clocks=[];future_indices=[];exclusive_windows=[]
        clock_keys={'as_of_ms','known_at_ms','observed_closed_at_ms','requested_as_of_ms',
            'observed_closed_cutoff_ms','actual_close_time_ms','confirmation_at_ms','channel_known_at_ms',
            'first_actual_available_at_ms','comparison_known_at_ms','formation_known_at_ms'}
        for label,obj in [('snapshot',snapshot),('preselection',pre)]:
            for pointer,d in walk(obj,label):
                for key,value in d.items():
                    if key in clock_keys and isinstance(value,(int,float)) and value>asof:
                        future_clocks.append({'path':pointer+'/'+key,'value':value,'cutoff':asof})
                    if key=='end_index' and pointer.endswith('/history_window'):
                        valid=(type(value) is int and 0<=d['start_index']<=value<=len(closed)
                            and value-d['start_index']==d['retained_count'] and d['input_count']==len(closed))
                        exclusive_windows.append({'path':pointer,'valid':valid,'end_index_exclusive':value,
                            'source':'candidate/engine/level_history.py:131 original[start:end]'})
                        continue
                    if (key.endswith('_index') or key=='index') and type(value) is int and value>last:
                        future_indices.append({'path':pointer+'/'+key,'value':value,'last_closed_index':last})
        identities=[]
        for price,index,kind in [(87460.,395,'H'),(87521.9,418,'L'),(87533.7,425,'L'),(87515.,436,'L')]:
            b=market[index]
            physical=float(b['high' if kind=='H' else 'low'])==price
            available_bar=b['open_time_ms']+DAY<=asof
            matches=[r for r in audit if r['price']==price and r['bsu_index']==index]
            identities.append({'price':price,'origin_global_index':index,'wick':kind,
                'origin_date_UTC':datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat(),
                'physical_identity_verified':physical,'origin_bar_closed':available_bar,
                'present':bool(matches),'selected':any(r['decision']=='kept' for r in matches),
                'matches':[{'decision':r['decision'],'reasons':r['reasons']} for r in matches],
                'absence_interpretation':None if matches else ('origin_not_yet_closed' if not available_bar else 'not_discovered'),
                'author_rejection_injected':False})
        raw_origins=[]
        for row in pre:
            bsu=row.get('bsu_time')
            stamp=int(datetime.fromisoformat(bsu).timestamp()*1000) if bsu else None
            raw_origins.append(stamp is not None and stamp+DAY<=asof)
        checks={
            'recomputed_closed_prefix_count_and_cutoff':snapshot['closed_D1_count']==len(closed)==v['input_closed_count'] and snapshot['as_of_ms']==asof,
            'last_closed_bar_exact':snapshot['last_closed_D1_open']==closed[-1]['open_time_ms'],
            'fresh_raw_discovery_count_matches_capture':len(pre)==v['raw_count']==len(audit),
            'raw_origins_closed':all(raw_origins),
            'all_checked_proof_clocks_within_prefix':not future_clocks,
            'all_checked_proof_indices_within_prefix':not future_indices,
            'exclusive_history_windows_valid':all(x['valid'] for x in exclusive_windows),
            'runner_candidate_sources_unchanged':not source_changes,
            'four_price_date_wick_identities_verified':all(x['physical_identity_verified'] for x in identities),
            'future_origins_never_selected':all(not x['selected'] for x in identities if not x['origin_bar_closed']),
            'no_teacher_inputs_or_trading':snapshot['no_teacher_inputs'] is True and snapshot['automatic_orders_allowed'] is False and snapshot['active_model_connected'] is False,
            'runner_checks_pass':v['all_checks_passed'] is True,
        }
        reports.append({'date_UTC':date,'input_closed_count':len(closed),'last_closed_date_UTC':datetime.fromtimestamp(closed[-1]['open_time_ms']/1000,timezone.utc).date().isoformat(),
            'raw_count':len(pre),'working_count':sum(r['decision']=='kept' for r in audit),
            'checks':checks,'all_checks_passed':all(checks.values()),'four_representatives':identities,
            'future_clocks':future_clocks,'future_indices':future_indices,'exclusive_history_windows':exclusive_windows,'source_changes':source_changes,
            'other_historical_working_levels':[{'price':r['price'],'bsu_index':r['bsu_index'],'bsu_time':r['bsu_time']}
                for r in audit if r['decision']=='kept'],
            'other_working_scope':'Independent historical working set, not automatically author-approved or erroneous by a later nearby rejection.'})
    checks={
        'discovery_receives_only_bars_and_asof':api_two_inputs,
        'runner_closes_D1_before_discovery':"b['open_time_ms']+DAY<=asof" in runner_text,
        'API_also_rejects_unclosed_rows':"if opening + DAY > as_of_ms:" in api_text,
        'API_uses_discovery_defaults_not_supplied_levels':'params = DiscoveryParams(working_selection=not raw)' in api_text,
        'frozen_external_PN_producer_and_geometry_unchanged':not upstream_differences,
        'runtime_and_models_unchanged':not runtime_differences,
        'each_available_run_verified':all(r['all_checks_passed'] for r in reports),
    }
    result={'schema':'independent_two_closed_prefix_availability_review_v1','dates_reviewed':dates,
        'checks':checks,'all_checks_passed':all(checks.values()),'runs':reports,
        'scope':'Current corrected research detector, on each requested past closed prefix, freshly discovers levels. Not a September-audit slice, a supplied-level entry test, historical deployed behavior, earliest availability, all historical dates, or profitability.',
        'four_representatives_claim':{'all_not_selected_at_reviewed_dates':all(not x['selected'] for r in reports for x in r['four_representatives']),
            'unknown_future_dates_remain_unknown':True,'arbitrary_nearby_prices_excluded_by_this_review':False},
        'external_source_binding_differences':upstream_differences,'runtime_differences':runtime_differences,
        'source_hashes':HASHES}
    name='historical_availability_review.json' if len(dates)==2 else 'historical_availability_review_'+dates[0]+'.json'
    result['source_hashes'][Path(__file__).relative_to(ROOT).as_posix()]=digest(Path(__file__))
    (OUT/name).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({'all_checks_passed':result['all_checks_passed'],'checks':checks,
        'runs':[{'date':r['date_UTC'],'checks':r['checks'],'four':[{k:x[k] for k in ('price','origin_bar_closed','present','selected')} for x in r['four_representatives']]} for r in reports]}))
    if not result['all_checks_passed']:raise SystemExit(1)

if __name__=='__main__':main()
