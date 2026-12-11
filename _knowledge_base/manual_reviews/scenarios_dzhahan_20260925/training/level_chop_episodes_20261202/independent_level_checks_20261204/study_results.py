"""Produce a checked, reproducible summary of frozen level comparisons and their actual decisions."""
from collections import Counter
from datetime import datetime,timezone
from hashlib import sha256
import ast
import json
import re
from entry_cases import HERE, OLD, TRAINING, digest, read, save
from frames import ROOT
from knowledge_bot.scenario_intraday_breakout import BREAKOUT_SETUPS, price_within_breakout_limit

PANELS=('original_203','additional_201')


def load_panel(p):
    files={key:HERE/(prefix+p+'.json') for key,prefix in (
        ('prices','prices_'),('neighbors','neighbor_coverage_'),('turns','turn_results_'),
        ('risk','level_entry_results_'),('pn','pn_population_results_'),('pn_trades','pn_trade_results_'),
        ('pn_later','pn_later_rank_results_'),('pn_later_trades','pn_later_trade_results_'))}
    objects={k:read(f) for k,f in files.items()}
    risk=objects['risk']
    evidence={}
    for r in risk['events']+objects['pn_trades']['events']+objects['pn_later_trades']['events']:
        for name,sha in r.get('sources',{}).items():
            assert name not in evidence or evidence[name]==sha
            evidence[name]=sha
        sig=r['signal']
        if not sig:continue
        if sig['setup'] in BREAKOUT_SETUPS:
            assert price_within_breakout_limit(sig['entry'],r['level'])
    measure=objects['prices']['measure']
    return dict(chart_D1={k:measure['1D'][k] for k in ('native','qualified_combined')},
        chart_trading_H1={k:measure['H1_trading'][k] for k in ('native','qualified_combined')},
        end_to_end=dict(working_level_days=risk['working_level_days'],counts=risk['counts'],
                        barriers=risk['barrier_counts'],different_memberships=[r['key'] for r in risk['changed_membership']]),
        group_overrides=objects['neighbors']['counts'],turn_sources=objects['turns']['checked_distinct_origins'],
        changed_origin_records=objects['turns']['changes'],pn=objects['pn']['counts'],
        pn_incremental_D1_LP=dict(counts=objects['pn_trades']['counts'],barriers=objects['pn_trades']['barrier_counts'],
                                  events=objects['pn_trades']['distinct_events']),
        pn_later_close=dict(counts=objects['pn_later']['counts'],chart=objects['pn_later']['chart'],
            D1_LP=objects['pn_later_trades']['counts'],barriers=objects['pn_later_trades']['barrier_counts']),
        pn_chart=objects['pn']['chart'],pn_viewport=objects['pn']['viewport'],
        pn_published_old_rejected_controls=len(objects['pn']['historical_exact_negative_origins_added']),
        files={f.name:digest(f) for f in files.values()}),evidence


def transfer():
    inputs=[read(HERE/f) for f in ['transfer_plan_original_203.json','transfer_plan_additional_201.json',
                                     'monthly_transfer_plan.json','daily_transfer_plan.json']]
    old_clocks={}
    for source in (HERE.parent/'remaining_levels').glob('*.json'):
        doc=read(source)
        if isinstance(doc,dict) and 'comparisons' in doc and doc.get('symbol') and doc.get('cutoff'):
            old_clocks[doc['symbol']+'_'+doc['cutoff']]=dict(file=source.name,closed_days=doc['closed_D1'])
    groups={}
    keys=set()
    for label,data in zip(['confirmed_origins_first_panel','new_confirmed_origins','monthly_history','between_months'],inputs):
        rows=[];prior_dates=[];counts=Counter();scope=Counter()
        for j in data['jobs']:
            assert j['key'] not in keys
            keys.add(j['key'])
            result=read(HERE/'transfer_witnesses'/(j['key']+'.json'));assert j==result['job']
            if j.get('positive_instrumentation_control'):
                assert any(pair['outcome'] for pair in result['directed_native_checks'])
                counts['positive_BTC_controls']+=1
                continue
            if j['key'] in old_clocks:
                old=old_clocks[j['key']]
                prior_dates.append(dict(clock=j['key'],previous=old,current_closed_days=result['closed_days'],
                                        identical_history_length=old['closed_days']==result['closed_days']))
            counts['tested_non_BTC_cutoffs']+=1;counts['witness_origins_on_cutoffs']+=len(j['witnesses'])
            for r in result['directed_native_checks']:
                counts['direct_calls']+=1
                if r['outcome']:rows.append(dict(clock=j['key'],**r))
                else:
                    for reason in set(r['rejection_source_lines']):
                        scope[reason]+=1
        groups[label]=dict(counts=counts,previously_used_calendar_dates=prior_dates,actual_non_BTC_preferences=rows,rejection_source_lines=scope)
    return groups


def interval_target_outcomes():
    totals=Counter();samples={};distinct=set();unchanged_preferred=set()
    plan=read(HERE/'interval_neighbor_plan.json')
    for market in plan['markets']:
        result=read(HERE/'interval_neighbor_results'/(market['symbol']+'.json'))
        clocks={j['key']:j for j in market['jobs']}
        for trial in result['results']:
            assert trial['key'] in clocks
            for source in clocks[trial['key']]['subjects']:
                identity=(market['symbol'],source['origin'],source['price'])
                distinct.add(identity)
                found=next((v for v in trial['target_rows'] if (v['origin'],v['price'])==identity[1:]),None)
                if trial['phase']=='full_selector':
                    if found:
                        reason='ranked_'+found['decision']
                        if reason=='ranked_kept' and not any(r['price']==source['price'] and r['verdict']
                                for r in trial['target_or_positive_pairs']):
                            unchanged_preferred.add(identity)
                    else:reason='absent_from_full_audit'
                else:
                    reason=trial['phase']
                totals[reason]+=1
                if reason not in samples:
                    samples[reason]=dict(clock=trial['key'],source=source,observed=found)
    return dict(own_origin_and_clock_status=totals,distinct_origins=len(distinct),example_per_status=samples,
        origins_observed_kept_without_targeted_override=sorted(unchanged_preferred))


def saved_chart_turn_geometry():
    from levels import get_frame
    checked=set()
    counts=Counter()
    compatible=[]
    for old,plan in ((True,read(OLD/'combined_plan.json')),(False,read(HERE/'plan.json'))):
        for job in plan['jobs']:
            k=job['key']
            if k in checked or job['symbol']=='BTCUSDT':
                continue
            checked.add(k)
            frame=get_frame(k,[k] if old else plan['shared_keys'])
            for row in frame['rows']:
                proof=row['own_leg']
                if not (row['native_turn'] and row['own_turn'] and proof['type']=='confirmed'):
                    continue
                known=proof['known_day']
                assert known and proof['kind'] in ('L','H')
                counts['confirmed_own_and_native_roles']+=1
                indices=[d for d,kind,_ in row['touches'] if kind==proof['kind']]
                origin=row['origin']
                if origin in indices and any(d<origin for d in indices) and any(d>known for d in indices):
                    counts['earlier_origin_and_later_ordinary_group']+=1
                    compatible.append(dict(clock=k,origin=origin,price=row['price']))
    return dict(unique_non_BTC_chart_cutoffs=len(checked),counts=counts,compatible=compatible)


def verify_structural_windows():
    from interval_neighbor_check import PLAN as interval_plan, detector
    from interval_neighbor_fast import __file__ as observer_path
    from inspect import getsourcefile
    from pathlib import Path
    exact = read(HERE/'exact_turn_window_results.json')
    targets = read(interval_plan)
    source = digest(HERE/'interval_neighbor_check.py')
    engine = digest(Path(getsourcefile(detector)))
    observer = digest(Path(observer_path))
    plan_hash = digest(interval_plan)
    for market in targets['markets']:
        result = read(HERE/'interval_neighbor_results'/(market['symbol']+'.json'))
        assert (result['script_sha256'],result['plan_sha256'],result['engine_sha256']) == (source,plan_hash,engine)
        assert len(result['results'])==len(market['jobs'])
        assert all(r.get('instrumentation_sha256',observer)==observer
                   for r in result['results'])
    assert len(exact['markets'])==len({r['market'] for r in exact['markets']})==28
    for market in exact['markets']:
        for stage in ('screen','native'):
            path=HERE/'exact_turn_windows'/stage/(market['market']+'.json')
            assert digest(path)==market[stage+'_sha256']
        row=read(HERE/'exact_turn_windows/screen'/(market['market']+'.json'))
        assert row['script_sha256']==digest(HERE/'exact_turn_windows.py')
        assert digest(TRAINING.parent/row['source']['source'])==row['source']['source_sha256']
    counts=exact['counts']
    assert counts['all_closed_windows']==sum(counts.get(k,0) for k in (
        'existing_full_clock','no_possible_wick_group','all_price_groups_already_replayed','exact_raw_window_checked'))
    return {k:v for k,v in exact.items() if k!='markets'}


def verify_inputs(sources):
    from levels import source_cases
    observed=dict(sources)
    def add(path,sha):
        assert observed.get(path,sha)==sha,path
        observed[path]=sha
    def unpack(x):
        if isinstance(x,dict):
            if 'file' in x and 'sha256' in x:add(x['file'],x['sha256'])
            else:
                for v in x.values():unpack(v)
        elif isinstance(x,list):
            for v in x:unpack(v)
    manifests=[*sorted(HERE.glob('level_entry_sources_*.json')),*sorted(HERE.glob('pn_trade_sources_*.json')),
        *sorted(HERE.glob('pn_later_trade_sources_*.json')),HERE/'local_100688_pair_sources.json',
        HERE/'local_100688_lp_sources.json',HERE/'local_intraday_sources.json',HERE/'pn_forward_entry_sources.json']
    for f in manifests:unpack(read(f))
    archive_sources=set()
    for case in source_cases():
        for interval in ('daily','hourly'):
            column='source_'+interval+'_cache';p=TRAINING.parent/case[column]
            path=p.relative_to(ROOT).as_posix();add(path,case[column+'_sha256']);archive_sources.add(path)
    for path,sha in observed.items():assert digest(ROOT/path)==sha,path
    kb=read(HERE/'pn_primary_context.json')
    assert digest(ROOT/kb['source_review'])==kb['source_review_sha256']
    for section in kb['verified_primary_sections']:
        lo,hi=section['lines']
        content=(ROOT/section['path']).read_text(encoding='utf-8-sig').splitlines()[lo-1:hi]
        assert sha256(('\n'.join(content)).encode()).hexdigest()==section['context_sha256'],section['id']
    return dict(unique_inputs=len(observed),archived_D1_and_H1_inputs=len(archive_sources),manifest_files=[f.name for f in manifests],
                verified_knowledge_base_sections=[r['id'] for r in kb['verified_primary_sections']])

def main():
    dates,assignments=set(),set()
    for cfg in (read(OLD/'combined_plan.json'),read(HERE/'plan.json')):
        for a in cfg['assignments']:
            assert a['scenario'] not in assignments
            assignments.add(a['scenario']);dates.add(a['key'])
    assert len(assignments)==404 and len(dates)==403
    panels={};sources={}
    for p in PANELS:
        result,refs=load_panel(p);panels[p]=result
        for name,sha in refs.items():
            assert sources.get(name,sha)==sha;sources[name]=sha
    later=read(HERE/'pn_forward_entry_results.json')
    for row in read(HERE/'local_100688_lp_results.json')['events']+later['events']:
        for name,sha in row.get('sources',{}).items():
            assert sources.get(name,sha)==sha;sources[name]=sha
    total_inputs=verify_inputs(sources)
    question_ids=[]
    for q in read(HERE/'questions.json'):
        question_ids.append(q['id'])
        for field in ('chart','evidence'):
            path=TRAINING/q[field]
            assert path.is_file() and digest(path)==q['sha256'][field], path
    text=(HERE/'README.md').read_text(encoding='utf-8-sig')
    paths=re.findall(r'\[[^\]]+\]\(([^)]+)\)',text)
    for ref in paths:
        if ref!='study_results.json' and not ref.startswith(('https://','http://','#')):
            assert (HERE/ref.split('#')[0]).is_file(),ref
    test=read(HERE/'full_tests.json')
    assert test['exit_code']==0 and not test['source_changed_during_run'] and test['test_count']>=1416
    code=[*sorted((ROOT/'knowledge_bot').glob('*.py')),*sorted((ROOT/'tests').glob('*.py'))]
    current={f.relative_to(ROOT).as_posix():digest(f) for f in code}
    assert sha256(json.dumps(current,sort_keys=True).encode()).hexdigest()==test['code_and_tests_digest']
    for script in HERE.glob('*.py'):ast.parse(script.read_text(encoding='utf-8-sig'))
    model=TRAINING/'LP_runtime_guard_20261014/model.json'
    assert digest(model)=='b431da902ade36d5cdc91ea830643487ee3720f6c0c4d447011dc5cad2e1586c'
    result=dict(verified_utc=datetime.now(timezone.utc).isoformat(),unique_scenarios=len(assignments),
        unique_signal_dates_and_markets=len(dates),input_verification=total_inputs,market_source_hashes_checked_for_first_signals=len(sources),
        market_source_hashes=sources,model_sha256=digest(model),tests=test,panels=panels,transfer=transfer(),
        exact_native_turn_search=verify_structural_windows(),
        previously_saved_non_BTC_turn_geometry=saved_chart_turn_geometry(),
        exhaustive_targeted_comparisons=read(HERE/'interval_neighbor_summary.json')['counts'],
        targeted_own_origin_outcomes=interval_target_outcomes(),
        exhaustive_contextual_overrides=read(HERE/'interval_neighbor_summary.json')['overrides'],
        post_publication_PN_entries=dict(counts=later['counts'],barriers=later['barrier_counts'],firsts=later['first_LP_per_window']),
        post_publication_PN_observations=read(HERE/'pn_forward_visits.json')['counts'],
        local_false_breakout=read(HERE/'local_outcomes.json')['counts'],
        local_ordinary_breakout=read(HERE/'local_intraday_results.json')['calendar_days_touching_band'],
        supplemental_native_selection_stages=read(HERE/'source_group_coverage_additional_201.json')['stages'],
        second_local_D1_LP=read(HERE/'local_100688_lp_results.json')['counts'],
        second_local_deduplicated_signals={k:v['distinct_signals'] for k,v in
                     read(HERE/'local_100688_prospective_evidence.json')['views'].items()},
        second_local_ordinary_breakout=read(HERE/'local_100688_pair_results.json')['excluding_already_reviewed_D1_family_days'],
        distinct_BTC_opportunities=read(HERE/'local_prospective_evidence.json')['distinct_signals'],
        stop_reconciliation=read(HERE/'structural_stop_delta.json')['counts'],
        dated_BTC_preferences=read(HERE/'historical_pair_validation.json')['counts'],
        structural_median={k:v['counts'] for k,v in read(HERE/'structural_validation.json')['results'].items()},
        pending_author_questions=question_ids,readme_links_checked=len(paths),
        scope='Frozen level experiments plus live-entrypoint regressions on archived market data, not a live portfolio.')
    save(HERE/'study_results.json',result)
    assert (HERE/'study_results.json').is_file()
    print(len(assignments),len(dates),len(sources),len(paths),test['test_count'])


if __name__=='__main__':main()
