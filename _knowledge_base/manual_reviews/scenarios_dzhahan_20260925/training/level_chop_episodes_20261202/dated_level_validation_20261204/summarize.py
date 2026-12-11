"""Verify the completed panel and assemble an auditable summary from the per-date artifacts."""
import csv
from collections import Counter
from datetime import datetime, timezone

from chart_evaluation import METHODS
from replay import DAY, FOLDER, HERE, TRAINING, code_digest, digest, frame, read, save
from frames import ROOT
from turn_comparison import CUTOFFS


def panel_checks():
    plan=read(HERE/'combined_plan.json')
    study=read(HERE/'chart_results.json')
    jobs={j['key']:j for j in plan['jobs']}
    assert {f.name[:-8] for f in FOLDER.glob('*.json.gz')}==set(jobs)
    assert len(jobs)==study['observed_frames']==study['planned_frames']==202
    assert len({a['scenario'] for a in plan['assignments']})==study['evaluated_scenarios']==203
    version=code_digest()
    sources={}
    for j in jobs.values():
        f=frame(j['key'])
        sources.setdefault(j['source'],j['source_sha256'])
        assert sources[j['source']]==j['source_sha256']
        assert f['job']==j and f['version']==version and 0<f['closed_days']<=365
        assert (datetime.fromisoformat(f['history_start']).replace(tzinfo=timezone.utc).timestamp()*1000
                == j['at']-DAY*f['closed_days'])
        assert all(r['origin']<j['key'].split('_')[-1] for r in f['rows'])
    assert all(digest(TRAINING.parent/k)==v for k,v in sources.items())
    csv_path=HERE/'chart_lines.csv'
    with csv_path.open(encoding='utf-8-sig',newline='') as src:
        count=sum(1 for _ in csv.reader(src,delimiter=';'))-1
    lines=read(HERE/'chart_lines.json')
    assert count==len(lines)==study['group_counts']['1D']['lines']+study['group_counts']['1H']['lines']
    for g in study['group_counts'].values():
        for method in METHODS[1:]:
            assert g['within_one_pixel'][method]-g['within_one_pixel']['native']==g['gained_vs_native'][method]-g['lost_vs_native'][method]
    return study,dict(code_digest=version,verified_market_sources=len(sources),prices_csv_rows=count,
        assignments_by_split=dict(Counter(a['split'] for a in plan['assignments'])),
        frame_files=len(jobs),scenario_count=study['evaluated_scenarios'],market_count=len(study['markets']),
        raw_candidate_observations=sum(f['raw_count'] for f in study['frames']),
        selected_price_observations=sum(f['kept_count'] for f in study['frames']),
        candidate_pair_observations=sum(f['pairs'] for f in study['frames']),
        frames_changed={m:sum(m in f['changes'] for f in study['frames']) for m in METHODS[1:]},
        unpriced_charts=study['unpriced_charts'],closed_days_range=[min(f['closed_days'] for f in study['frames']),
                                                                  max(f['closed_days'] for f in study['frames'])])


def turn_checks():
    results=[]
    for day in CUTOFFS:
        stage=read(HERE/'turn_replays'/(day+'.json'))
        rank=read(HERE/'ranking_replays'/(day+'.json'))
        assert stage['as_of']==rank['as_of']==day and rank['before']==stage['native_working']
        points=rank['reviewed']
        author_changes=[]
        for point in points:
            expected=point['author']['turn']
            left,right=point['native'],point['trial']
            if not left or not right or left['turn']==right['turn']:
                continue
            author_changes.append(dict(origin=point['day'],price=point['price'],expected=expected,
                                       native=left['turn'],trial=right['turn']))
        target=next(r for r in points if r['price']==111950.0 and r['day']=='2025-08-02')
        results.append(dict(day=day,stage1_removed=stage['removed'],stage1_added=stage['added'],
                            stage2_removed=rank['removed'],stage2_added=rank['added'],
                            all_changed_rows=len(rank['changes']),reviewed_rows=len(points),changed_reviewed_turns=author_changes,
                            august2_native=target['native'],august2_trial=target['trial']))
    return results


def main():
    study,panel=panel_checks()
    import viewport,rank_archive,own_rebound_price,group_reaction_gate
    viewport.run()
    rank_archive.run()
    own_rebound_price.run()
    group_reaction_gate.run()
    bounds=read(HERE/'selection_bounds.json')
    reach=read(HERE/'history_reach.json')
    diag=read(HERE/'chart_diagnostics.json')
    adj=read(HERE/'adjacent_credit.json')
    assert {r['key'] for r in adj['panel_effects']}=={r['key'] for r in study['frames']}
    for scope,tag in [('1D','D1'),('H1_trading','H1_trading')]:
        n=study['group_counts'][scope]['lines']
        assert n==sum(bounds['counts'][tag].values())==reach['counts'][tag]['without_input_wick']+reach['counts'][tag]['wick_within_input_window']
        assert diag['pixel_and_price_sensitivity'][tag]['lines']==n
    cases=read(HERE/'local_entry_evidence.json')['cases']
    assert len(cases)==len({(r['level'],r['day']) for r in cases})==5
    refreshed=[read(HERE/'local_entries_current'/r['source'].split('/')[-1]) for r in cases]
    assert all(r['local_supplied_conditionally'] and
               (r['first_signal'] is not None or r['observations']==1800) for r in refreshed)
    runtime=read(HERE/'runtime_breakout_check.json')
    historical=read(HERE/'runtime_audit.json')['counts']
    return_hours=read(HERE/'runtime_return_windows.json')['counts']
    assert historical['scenarios']==404 and runtime['public_vs_cached_checks']==8
    assert return_hours['rejected']==historical['signals_before']-historical['signals_after']
    clocks={}
    for sid in (198,218):
        s=read(HERE/'case_clocks'/f'scenario_{sid}.json')
        assert [r['method'] for r in s['results']]==['pre_365','at_close_fixed_start','pre_all']
        clocks[sid]=[dict(method=r['method'],days=r['closed_days'],in_band=[v['price'] for v in r['in_band']],
                          selected=r['native_working']['matches'],nearest=r['native_working']['nearest']) for r in s['results']]
    effects=read(HERE/'price_effect.json')['pairs']
    state=read(TRAINING/'TRAINING_STATE.json')
    model_path=state['current_model']
    model_sha=digest(TRAINING/model_path)
    assert model_sha==state['artifacts_sha256'][model_path]
    choices=read(HERE/'author_working_levels.json')
    assert len(choices['ADA']['later_checks'])==6 and len(choices['ADA']['author_confirmations'])==5
    assert choices['PEPE']['working_price']==.003952 and not any(choices['PEPE']['published'].values())
    tested=[]
    for pair in effects:
        rows=[r for r in pair['observations'] if r['period']=='next_30_daily_bars']
        assert len({r['day'] for r in rows})==len(rows)==30
        tested.append(dict(market=pair['market'],prices=pair['prices'],
                           changed_dates=[r['day'] for r in rows if r['changed_fields']]))
    output=dict(generated_utc=datetime.now(timezone.utc).isoformat(),panel=panel,blue_lines=study['group_counts'],
        level_selection_promoted=False, weights_retrained=False, breakout_execution_updated=True,
        current_model_file=model_path,current_model_sha256=model_sha,
        ordinary_breakout_max_distance_pct=runtime['ordinary_breakout_max_distance_pct'],
        scenario_decision_clock_audit=historical,public_vs_cached_checks=runtime['public_vs_cached_checks'],
        subsequent_hours=return_hours,
        execution_sources_sha256={f.relative_to(ROOT).as_posix():digest(f) for f in (
            ROOT/'knowledge_bot/scenario_intraday_breakout.py',ROOT/'knowledge_bot/scenario_author_daily_atr.py',
            ROOT/'knowledge_bot/scenario_full_bar_confirmation.py',ROOT/'knowledge_bot/unified_setup_pipeline.py',
            ROOT/'knowledge_bot/scenario_no_reaction_breakout.py',ROOT/'knowledge_bot/active_scenario_model.py',
            TRAINING/'portfolio_sep_3r_current_20261014/scan_current.py')},
        chart_scope='Matched within one price-axis pixel on each original chart. Counts denote line occurrences.',
        sensitivity=diag['pixel_and_price_sensitivity'],selection_stage=bounds['counts'],
        optimistic_selected_slots=bounds['optimistic_slots'],outside_365_day_window=reach['counts'],
        axis_calibration=read(HERE/'axis_precision.json')['statistics'],
        published_inside_original_charts={tf:v['native'] for tf,v in read(HERE/'viewport.json')['scopes'].items()},
        nearest_price_changes={scope:v['all'] for scope,v in read(HERE/'price_distance.json')['summary'].items()},
        later_rebound_trial=read(HERE/'own_rebound_price.json')['summary'],
        reaction_only_rejections=read(HERE/'group_reaction_gate.json')['stats'],
        plotted_on_both=len(diag['overlapping_D1_H1_reference']),
        distinct_preferred_price_origin_pairs=len(diag['distinct_preferred_nearby_price_pairs']),
        rankings=turn_checks(),clocks=clocks,subsequent_30_daily_bars=tested,
        new_author_choices=dict(ADA=dict(price=choices['ADA']['working_price'],origin=choices['ADA']['author_origin']['day'],
            confirmations=[r['day'] for r in choices['ADA']['author_confirmations']],
            selected_at_scenario_open=choices['ADA']['later_checks'][0]['working'],
            final_confirmation_check=choices['ADA']['later_checks'][-1]['clock'],
            selected_after_all_confirmations=choices['ADA']['later_checks'][-1]['working']),
            PEPE=dict(price=choices['PEPE']['working_price'],origin=choices['PEPE']['author_origin'],
                      native=choices['PEPE']['robot_representative'],published=choices['PEPE']['published'])),
        prior_visits_to_questioned_levels=[dict(scenario=r['scenario'],bars=r['bar_count'],
            levels=[dict(price=v['price'],statistics=v['totals']) for v in r['levels']])
            for r in read(HERE/'origin_visits.json')['cases']],
        adjacent_credit=dict(reference_counts=adj['counts'],changed_frames=sum(bool(r['added_vs_count']) for r in adj['panel_effects'])),
        local_breakouts_before_revision=dict(cases=len(cases),signals=sum(bool(r['signal']) for r in cases),
            over_one_percent=sum(r['signal'] is not None and r['distance_pct']>1 for r in cases),
            minute_observations=sum(r['price_observations'] for r in cases),
            public_model_checks=sum(r['public_parity_checks'] for r in cases)),
        local_breakouts_after_revision=dict(cases=len(refreshed),minute_observations=sum(r['observations'] for r in refreshed),
            public_model_checks=sum(r['public_checks'] for r in refreshed),
            signals=[dict(level=r['level'],session=r['D1_open'],first_signal=r['first_signal']) for r in refreshed if r['first_signal']],
            window='From the selected D1 close until first signal or 30h; September 22 intraday is a separate earlier setup.'),
        evidence_sha256={f.relative_to(HERE).as_posix():digest(f) for f in sorted(HERE.rglob('*'))
                         if f.is_file() and (f.suffix in ('.py','.csv','.gz','.png') or f.suffix=='.json' and f!=HERE/'report.json')})
    save(HERE/'report.json',output)
    print(panel, output['scenario_decision_clock_audit'], output['local_breakouts_after_revision'])


if __name__=='__main__':
    main()
