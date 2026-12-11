"""Summarize only completed dated D1 checks, with audited source identities and permission-clock qualifications."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from candidate_validation import HERE, read, digest
from december_selection import publish_record

def update():
    references={}
    def record(file):
        file=HERE/file if isinstance(file,str) else file
        if not file.is_file():return None
        references[file.relative_to(HERE).as_posix()]=digest(file)
        return read(file)
    core=record('confirmed_return_panel_summary_panel.json')
    choices=record('current_BTC_pair_choices.json');origins=record('BTC_pair_origin_decisions.json')
    greedy=record('surviving_spacing_screen.json');guard=record('spacing_evidence_balance.json')
    utility=record('BTC_Jan14_level_utility.json');timing=record('BTC_Jan14_utility_available.json')
    chain=record('BTC_449_Jan14_neighbor_path.json')
    all_scope=record('BTCUSDT_2026-01-14_surviving_neighbor_trace.json')
    frozen={}
    for file in sorted((HERE/'december_frozen').glob('*/*.json')):
        if file.parent.name not in ('visits','confirmed_returns'):continue
        row=record(file)
        assert row['configuration']['market']==read(HERE/'december_frozen'/'trial'/file.name)['configuration']['market']
        frozen[file.parent.name+'/'+file.stem]={k:row[k] for k in ('working_added','working_removed','public_added','public_removed')}
    pair_drops=greedy['explicit_BTC_changes']
    assert all(r['before']=='preferred_only' and r['after']=='neither' for r in pair_drops)
    affected={(r['key'],r['prices'][0]) for r in pair_drops}
    wld={}
    for folder in ('later_LP2_mirror_clocks','split_LP2_mirror_clocks','confirmed_mirror_own_reactions'):
        wld[folder]=[]
        for file in sorted((HERE/folder).glob('*.json')):
            row=record(file)
            wld[folder].append(dict(file=file.name,applied=len(row.get('scoped',row.get('applied',[]))),
                own_reaction_proofs=len(row.get('evidence',[])),
                compared_subjects=row.get('named',row.get('decisions',{})),changes=row['changes']))
    avax={}
    for file in sorted((HERE/'AVAX_17335_native').glob('*.json')):
        row=record(file);avax[file.stem]={k:row[k] for k in ('raw','working','visible','nearest_working')}
    coverage=record('current_chart_visibility.json')
    completed_author = record('completed_author_comparisons.json')
    transfer_queue = record('dated_turn_panel_queue.json')
    direct_turns = {}
    if transfer_queue:
        for path in sorted((HERE/'dated_turn_transfer').glob('*.json')):
            single = record(path)
            direct_turns[path.stem] = {k:single[k] for k in ('blocked_roles','changes','chart_changes')}
    xaut=record('XAUT275_successful_entries.json')
    xaut_sizing=record('XAUT275_fixed_risk_capacity.json')
    # This file follows the long-running native queue. Freeze its measured values and individual source hashes.
    turn_chart_sampling=read(HERE/'dated_turn_chart_scores.json')
    bonk_archive=record('BONK324_archive_contact_evidence.json')
    available_xaut=record('XAUT275_level_availability.json')
    chart_scope=record('BTC_pair_prices_in_original_D1_charts.json')
    all_btc_turns=record('BTC_all_dated_turn_choices.json')
    may_utility=record('BTC_May20_fixed_price_utility.json')
    may_sizing=record('BTC_May20_fixed_risk_capacity.json')
    may_permissions=HERE/'BTC_May20_native_permissions.json'
    may_observed=read(may_permissions) if may_permissions.exists() else None
    may_admitted={}
    if may_observed and may_observed['finished']==may_observed['planned']:
        from btc_may_neighbor_capacity import main as simulate_admitted
        for scope in ('working','public'):
            file=HERE/('BTC_May20_'+scope+'_risk_capacity.json')
            existing=read(file)['files'] if file.is_file() else {}
            if existing.get(may_permissions.name)!=digest(may_permissions) or existing.get('btc_may_neighbor_capacity.py')!=digest(HERE/'btc_may_neighbor_capacity.py'):
                simulate_admitted(scope)
            may_admitted[scope]={q:{v:{k:r[k] for k in ('closed_trades','profitable_closed_trades','ending_balance','exits','not_selected_at_permission')}
                                  for v,r in runs.items()} for q,runs in record(file)['results'].items()}
    wld_combined=record('WLD_combined_turn_and_mirror.json')
    jan_physical=record('Jan25_changed_chart_line_origins.json')
    near_observation=record('NEAR222_mirror_contact_windows.json')
    near_context=record('NEAR222_native_reaction_context.json')
    near_peers=record('NEAR222_peer_2183.json')
    virtual_settled = record('VIRTUAL_Sep28_closed_signal_outcomes.json')
    virtual_capacity = record('VIRTUAL_Sep28_fixed_risk_capacity.json')
    virtual_pre = record('VIRTUAL_Sep28_at_decision_fixed_risk_capacity.json')
    if virtual_pre:
        record('VIRTUAL_Sep28_at_decision_fixed_price_utility.json')
    if virtual_capacity:
        record('VIRTUAL_Sep28_fixed_price_utility.json')
    near_entries=record('NEAR222_fixed_price_utility.json')
    near_capacity=record('NEAR222_fixed_risk_capacity.json')
    near_ticks=record('NEAR222_stop_tick_sensitivity.json')
    record('fixed_level_entry_method_parity.json')
    contact_controls={}
    for path in sorted((HERE/'post_chop_new_contact').glob('*.json')):
        single=record(path)
        contact_controls[path.stem]={k:single[k] for k in ('changes','chart_changes','raw_sha256')}
    joint_controls={}
    for path in sorted((HERE/'joint_chop_turn').glob('*.json')):
        single=record(path)
        joint_controls[path.stem]={k:single[k] for k in ('bands','deltas','raw_sha256')}
    nearest_sampling=read(HERE/'dated_turn_price_distances.json')
    jan_full={}
    for path in sorted((HERE/'Jan25_changed_chart_full_history').glob('*.json')):
        row=record(path)
        jan_full[path.stem]={k:row[k] for k in ('generated','nearest_working','nearest_displayed')}
    for day,stamp in available_xaut['daily_timeline'].items():
        name='XAUT275_D1_permissions/'+day+'.json'
        record(name)
        assert references[name]==stamp['receipt']
    if (HERE/'BTC_94000_92757_full_history.json').is_file():record('BTC_94000_92757_full_history.json')
    record('BTC_94000_92757_D1.json')
    october=record('BTC_111968_October_dated_choices.json')
    october_cutoffs=record('BTC_111968_Oct23_24.json')
    origin_controls=record('mirror_prior_gate_control_origins.json')
    tests=record('project_tests_20261210.json')
    focused=record('focused_D1_tests_20261210.json')
    transfer=record('mirror_reaction_chart_transfer.json')
    collateral=record('WLD_neighbor_changes_20241030.json')
    stages={arm:dict(swaps=row['swaps'],BTC=row['BTC'],working=row['charts']['all/working'],test=row['charts']['test/working'])
            for arm,row in guard['summary'].items()}
    assert len(choices['rows']) and sum(choices['pair_dates_by_selection']['panel/original/confirmed_returns/working'].values())==182
    from remaining_full_scope import plan as remaining_full_scope
    finished_full,pending_full=remaining_full_scope()
    record('december_replay_summary.json')
    full_comparison=None
    if not pending_full:
        from december_progress import compare
        full_comparison=compare('full')
        assert full_comparison['completed_plan_dates']==len(finished_full) and not full_comparison['missing_planned']
    supplemental_plan=record('supplemental_wick_plan.json')
    supplemental_receipts = {}
    pending_supplements = []
    for key in sorted(supplemental_plan['dates']):
        for arm in ('normal','extended'):
            tag = f'{key}_{arm}'
            source = record('supplemental_wick_replay/'+tag+'.json')
            if source is None:
                pending_supplements.append(tag)
                continue
            assert source['configuration']['key']==key and source['configuration']['arm']==arm
            supplemental_receipts[tag] = [
                dict(scenario=row['scenario'], band=row['band'], supplied_D1=source['configuration']['days'],
                     physical=len(row['physical']), generated=len(row['generated']),
                     candidate_decisions=row['generated'], working=row['working'], displayed=row['displayed'])
                for row in source['observations']
            ]
    supplemental_changes={}
    supplemental_totals=Counter()
    for key in supplemental_plan['dates']:
        if any(key+'_'+arm not in supplemental_receipts for arm in ('normal','extended')):
            continue
        base=read(HERE/'supplemental_wick_replay'/(key+'_normal.json'))
        extended=read(HERE/'supplemental_wick_replay'/(key+'_extended.json'))
        assert base['configuration']['clock']==extended['configuration']['clock'] and base['configuration']['version']==extended['configuration']['version']
        def label(row):
            return row['scenario'], tuple(row['band'])
        early={label(row):row for row in base['observations']}
        late={label(row):row for row in extended['observations']}
        assert early.keys()==late.keys() and len(early)==len(base['observations'])==len(extended['observations'])
        changes=[]
        for case in early:
            for field in ('generated','working','displayed'):
                before,after=bool(early[case][field]),bool(late[case][field])
                supplemental_totals[field+'_'+str(before)+'_to_'+str(after)]+=1
                if before!=after:
                    changes.append(dict(scenario=case[0],band=case[1],stage=field,before=before,after=after))
        supplemental_changes[key]=changes
    supplemental_slots = 2*len(supplemental_plan['dates'])
    next_work=dict(
        full_D1_sources=dict(completed=len(finished_full),planned=len(finished_full)+len(pending_full),
            pending=pending_full,resume='remaining_full_scope.py'),
        BTC_author_price_origins=dict(completed=origins['completed_clocks'],planned=origins['eligible_clocks'],
            pending=origins['pending'],resume='btc_pair_origin_decisions.py --run'),
        BTC_frozen_inputs=dict(planned=8,completed=len(frozen),pending=sorted(
            a+'/'+d for a in ('confirmed_returns','visits') for d in ('2026-01-14','2025-12-25','2025-12-17','2026-09-23')
            if a+'/'+d not in frozen),resume='btc_frozen_comparison.py --days <pending date>'),
        BTC_Jan14_full_source_trace=dict(completed=all_scope is not None,resume='surviving_neighbor_trace.py BTCUSDT_2026-01-14 85211.1 86113.6'),
        supplemental_archives=dict(planned=supplemental_slots,completed=len(supplemental_receipts),pending=pending_supplements,resume='supplemental_wick_replay.py'))
    now=datetime.now(timezone.utc).isoformat()
    result=dict(resumable_D1_work=next_work,as_of_UTC=now,report_version=digest(Path(__file__)),scope='D1 levels only; 30-hour entry model used exclusively for fixed-price historical utility. No new trading permissions.',
        original_D1=dict(covered=core['covered'],direct_native=core['native_original_dates'],direct_when_rule_possible=core['native_active_dates'],
                         chart_scores=core['original_chart_comparisons'],line_reading='one pixel per screenshot interval'),
        BTC=dict(pairs=choices['strict_pairs'],windows=choices['origin_dates'],
            final_working=choices['pair_dates_by_selection']['panel/original/confirmed_returns/working'],
            direct_native_dates=origins['completed_clocks'],direct_native_counts=origins['counts'],direct_categories=origins['categories'],
            frozen_original_inputs=frozen,Jan14_frozen_chain=chain and chain['paths'],Jan14_full_chain=all_scope and all_scope['paths']),
        rapid_departure_screen=dict(affected_unique_BTC_line_dates=len(affected),affected_dates=len({k for k,p in affected}),
            affected_pair_date_rows=len(pair_drops),affected_preferred_prices=sorted({p for k,p in affected}),
            actual_chart_changes=[r for r in greedy['chart_changes'] if r['field']=='working'],variants=stages),
        BTC_fixed_price_comparison=dict(cycles=utility['cycles'],minute_days=utility['minute_days'],target_R=utility['target_R'],
            counts=utility['counts'],prior_reproduced=utility['reference_signals_reproduced'],
            normal_admission_at_permission=timing and timing['observations']),
        XAUT275_executable_targets={p:{v:sum(t['exit_reason']=='target' for t in a['trades']) for v,a in runs.items()}
                                            for p,runs in xaut_sizing['results'].items()},
        dated_turn_chart_sampling=turn_chart_sampling['counts'],
        dated_turn_chart_checkpoint={key:turn_chart_sampling[key] for key in ('method','observed','direct_snapshots','BTC_preference_pairs','visual_coverage','changed_bands','queue')},

        completed_full_input_comparison=full_comparison,
        paired_archive_wick_changes={'dates':supplemental_changes,'totals':supplemental_totals},
        BONK324_supplied_history={label:data['closed_bars'] for label,data in bonk_archive['arms'].items()},
        mirror_prior_gate_distinct_origins=origin_controls['original_market_origins'],
        mirror_prior_gate_sides=origin_controls['directions'],
        BTC_October_111968={**{k:v['details']['111968.0']['working'] for k,v in october.items()},
                    **{k:v['decisions']['111968.0']['working'] for k,v in october_cutoffs.items()}},
        XAUT275_admission_by_D1=available_xaut['first_visible_within_window'],
        BTC_pair_chart_coverage=chart_scope['comparisons'],
        nearest_quote_check={k:nearest_sampling[k] for k in ('files','receipts','counts','moves','distance_distribution')},
        Jan25_archived_origin_windows={key:{scope:len(v['physical']) for scope,v in row['windows'].items()}
                                      for key,row in jan_physical['lines'].items()},
        Jan25_full_input_quotes=jan_full,
        BTC_May20_technical_exits=may_utility['counts'],
        BTC_May20_realizable={q:{v:{k:r[k] for k in ('closed_trades','profitable_closed_trades','ending_balance','exits')}
                                 for v,r in runs.items()} for q,runs in may_sizing['results'].items()},
        BTC_May20_permission_check=may_observed,BTC_May20_portfolio_after_D1_selection=may_admitted,
        NEAR222_contact_and_peer={'physical_source':near_observation['key'],'native':near_context['decisions'],
                                'actual_peer_days':[r['day'] for r in near_peers['prices']['2.183']['ordinary']]},
        VIRTUAL_Sep28_independent_exits=virtual_settled['settled_counts'],
        VIRTUAL_Sep28_accounts_at_decision={q:{v:dict(exits=r['exits'],open_positions=len(r['open_positions']),
            balance=r['ending_balance'],marked_equity=r['ending_marked_equity']) for v,r in runs.items()}
            for q,runs in virtual_pre['results'].items()} if virtual_pre else None,
        VIRTUAL_Sep28_fixed_accounts={q:{v:{k:r[k] for k in ('closed_trades','profitable_closed_trades','ending_balance','exits')}
                                            for v,r in runs.items()} for q,runs in virtual_capacity['results'].items()} if virtual_capacity else None,
        NEAR222_precomparison={'clocks':near_entries['cycles'],'technical_counts':near_entries['counts'],
            'account_exits':{q:{v:r['exits'] for v,r in runs.items()} for q,runs in near_capacity['results'].items()},
            'archived_tick':near_ticks['stored_instrument_tick'],'observed_price_increment':near_ticks['observed_M1_price_increment']},
        after_chop_single_change=contact_controls,after_chop_joint_with_turn=joint_controls,
        all_BTC_turn_outcomes={k:all_btc_turns[k] for k in ('distinct_pairs','pair_dates','transitions','changes')},
        combined_WLD_author_prices={str(row['clock']):row['author_visual_prices'] for row in wld_combined.values()},
        mirror_trials=wld,mirror_trial_chart_transfer=dict(clocks=transfer['dated_charts'],counts=transfer['counts'],possible=transfer['possible']),
        WLD_collateral=collateral and collateral['probes'],AVAX_complete=avax,supplemental_input_arms=dict(completed=len(supplemental_receipts),clocks=len(supplemental_plan['dates']),receipts=supplemental_receipts),
        contemporary_turn_check=dict(plan=transfer_queue['counts'],native=direct_turns) if transfer_queue else None,
        completed_author_comparisons={'BTC':completed_author['BTC']['terminal'],'WLD_control_count':completed_author['mirror']['control_count'],
            'WLD_collateral_controls':completed_author['mirror']['controls_with_changes'],'XAUT_upper_prices':completed_author['XAUT275']['upper']['tested']} if completed_author else None,
        full_project_tests=tests and {k:tests[k] for k in ('test_count','exit_code','completed_utc')},
        focused_tests={k:focused[k] for k in ('count','result','location','run_utc')},
        XAUT275_xaut_fixed_prices=[dict(price=x['price'],counts=x['counts']) for x in xaut['completed_prices']] if xaut else [],question_ids=read(HERE/'progress.json')['question_ids'],files=references)
    publish_record(HERE/'dated_level_results_20261210.json',result)
    progress=read(HERE/'progress.json')
    progress.update(updated_utc=now,latest_D1_results='dated_level_results_20261210.json',
              remaining_full_history_comparisons='december_replay_summary.json',
              independent_BTC_origin_decisions='BTC_pair_origin_decisions.json',
              original_BTC_history_latest_comparison='december_frozen',
              BTC_fixed_price_three_neighbor_utility='BTC_Jan14_level_utility.json',
              daily_spacing_sensitivity='spacing_evidence_balance.json',
              WLD_later_foreign_LP2_own_mirror='split_LP2_mirror_clocks',
              D1_mirror_prior_visits_controls='completed_author_comparisons.json',
              current_supplemental_turn_transfer='dated_turn_panel_results.json',
              all_BTC_author_pairs_after_turn_change='BTC_all_dated_turn_choices.json',
              nearest_original_chart_quotes='dated_turn_price_distances.json',
              Jan25_chart_physical_origins='Jan25_changed_chart_line_origins.json')
    if tests and tests['exit_code']==0:
        progress['general_tests']=dict(report='project_tests_20261210.json',passed=tests['test_count'])
    publish_record(HERE/'progress.json',progress)
    print('dated BTC direct',origins['completed_clocks'],'AVAX',len(avax),'fixed BTC permission checks',bool(timing),
          'mirror receipts',[len(rows) for rows in wld.values()],'tests',result['full_project_tests'],flush=True)
    return result

def finish_panel():
    from subprocess import run
    from sys import executable
    from time import sleep
    dates=read(HERE/'dated_turn_panel_queue.json')['dates']
    scheduled=[HERE/'dated_turn_transfer'/(key+'.json') for key,entry in dates.items() if entry['status']=='native_check']
    nearby=[HERE/'Jan25_changed_chart_full_history'/(key+'_'+arm+'.json')
            for key in read(HERE/'Jan25_changed_chart_line_origins.json')['lines'] for arm in ('baseline','guard')]
    completed=set()
    full_plan=read(HERE/'december_full_replay_plan.json')
    full_keys=set(full_plan['possible']+full_plan['negative_controls']+full_plan['named'])
    full_files=[HERE/'december_full'/arm/(key+'.json') for key in full_keys for arm in ('base','trial')]
    older_files=[HERE/'supplemental_wick_replay'/(key+'_'+arm+'.json')
                 for key in read(HERE/'supplemental_wick_plan.json')['dates'] for arm in ('normal','extended')]
    while len(completed)<4:
        if 'focus' not in completed and all(f.is_file() for f in nearby):
            may=HERE/'BTC_May20_native_permissions.json'
            if may.is_file():
                progress=read(may)
                if progress['finished']==progress['planned']:
                    run([executable,'-X','utf8','-B',__file__],check=True)
                    run([executable,'-X','utf8','-B',str(HERE/'verify_dec10_results.py')],check=True)
                    completed.add('focus')
        if 'panel' not in completed and all(f.is_file() for f in scheduled):
            run([executable,'-X','utf8','-B',__file__,'--finalize-panel'],check=True)
            completed.add('panel')
        for label,files in [('archive_inputs',older_files),('full_scope',full_files)]:
            if label in completed or not all(f.is_file() for f in files):
                continue
            run([executable,'-X','utf8','-B',__file__],check=True)
            run([executable,'-X','utf8','-B',str(HERE/'verify_dec10_results.py')],check=True)
            completed.add(label)
        if len(completed)<4:
            sleep(45)


if __name__=='__main__':
    from argparse import ArgumentParser
    parser=ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--after-panel',action='store_true',help='Verify the dated panel, individual checks, full-history pairs and supplemental archives as each set finishes.')
    group.add_argument('--finalize-panel',action='store_true',help='Publish completed chart measurements and verify the report.')
    args=parser.parse_args()
    if args.after_panel:
        finish_panel()
    elif args.finalize_panel:
        from dated_turn_chart_scores import refresh
        from dated_turn_price_distances import report as measure_distances
        from verify_dec10_results import run as verify
        assert refresh()['observed'].get('pending',0)==0
        measure_distances()
        update()
        verify()
    else:
        update()
