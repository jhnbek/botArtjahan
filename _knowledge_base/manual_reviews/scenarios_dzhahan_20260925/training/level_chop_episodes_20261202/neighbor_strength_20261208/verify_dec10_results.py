"""Verify reported dated results against individual native and shadow-cycle receipts."""
from pathlib import Path
from candidate_validation import HERE, read, digest
from datetime import datetime

def run():
    report=read(HERE/'dated_level_results_20261210.json')
    for name,expected in report['files'].items():
        assert digest(HERE/name)==expected, name
    root=next(p for p in HERE.parents if (p/'TRAINING_HANDOFF.md').is_file())
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        assert read(HERE.parent.parent/name)['current_handoff_sha256']==digest(root/'TRAINING_HANDOFF.md')
    pending={q['id'] for q in read(HERE.parent/'questions.json') if q['status']=='asked'}
    assert pending==set(report['question_ids'])
    utc=lambda s:int(datetime.fromisoformat(s).timestamp()*1000)
    coverage=report['original_D1']
    assert coverage['covered']==403 and coverage['direct_when_rule_possible']==67
    scores=coverage['chart_scores']
    assert (scores['all/1D/working']['new_matches'],scores['all/1D/public']['new_matches'])==(32,24)
    assert (scores['test/1D/working']['new_matches'],scores['test/1D/public']['new_matches'])==(3,2)
    assert len(report['AVAX_complete'])==5 and not any(x['working'] for x in report['AVAX_complete'].values())
    btc=report['BTC']
    assert btc['Jan14_frozen_chain']['85211.1']==[85211.1,85007.7,86113.6]
    assert sum(btc['final_working'].values())==182 and btc['direct_native_dates']<=25
    assert btc['direct_native_dates']==25 and btc['direct_native_counts']['direct_comparisons']==13
    assert btc['Jan14_full_chain']['85211.1']==btc['Jan14_frozen_chain']['85211.1']
    completed=read(HERE/'completed_author_comparisons.json')
    for name,h in completed['source_sha256'].items():assert digest(HERE/name)==h
    assert completed['BTC']['distinct_missed_price_dates']==32 and completed['BTC']['terminal']['working_neighbor']==25
    assert completed['mirror']['control_count']==10 and not completed['mirror']['controls_with_changes']
    assert completed['BTC']['direct_pair_ids']=={'P117_AUG22':13}
    assert report['mirror_prior_gate_distinct_origins']==3 and report['mirror_prior_gate_sides']==['high','low']
    assert len(completed['XAUT275']['upper']['tested'])==4 and len(completed['XAUT275']['upper']['signals'])==2
    assert len(completed['XAUT275']['lower']['signals'])==1
    assert report['supplemental_input_arms']['completed']==len(report['supplemental_input_arms']['receipts'])
    assert report['XAUT275_admission_by_D1']==dict(lower='2025-07-30',upper=None)
    assert all(n==0 for p in report['XAUT275_executable_targets'].values() for n in p.values())
    assert report['BONK324_supplied_history']=={'normal':502,'extended':862}
    paired_archives=report['paired_archive_wick_changes']
    assert '1000BONKUSDT_2025-05-17' in paired_archives['dates']
    for tag, observations in report['supplemental_input_arms']['receipts'].items():
        source = read(HERE / 'supplemental_wick_replay' / (tag + '.json'))
        assert len(observations) == len(source['observations'])
        for row, raw in zip(observations, source['observations']):
            assert (row['scenario'], row['band']) == (raw['scenario'], raw['band'])
            assert row['candidate_decisions'] == raw['generated']
            assert row['generated'] == len(raw['generated']) and row['physical'] == len(raw['physical'])
            assert row['supplied_D1'] == source['configuration']['days']
    zec = report['supplemental_input_arms']['receipts']
    normal, extended = (zec['ZECUSDT_2025-03-11_' + mode][0] for mode in ('normal', 'extended'))
    assert (normal['physical'], extended['physical']) == (4, 8)
    assert (normal['supplied_D1'], extended['supplied_D1']) == (435, 1203)
    assert not any(row[field] for row in (normal, extended) for field in ('working', 'displayed'))
    assert [(r['price'], r['origin'][:10], r['reasons']) for r in extended['candidate_decisions']] == [
        (28.1, '2023-11-14', ['same_area_qualified_origin'])
    ]
    assert len(paired_archives['dates'])*2<=report['supplemental_input_arms']['completed']
    per_stage=[sum(n for key,n in paired_archives['totals'].items() if key.startswith(stage+'_'))
               for stage in ('generated','working','displayed')]
    assert per_stage[0]>0 and len(set(per_stage))==1
    full_plan=report['resumable_D1_work']['full_D1_sources']
    if full_plan['completed']==full_plan['planned']:
        assert not report['completed_full_input_comparison']['missing_planned']

    score=report['dated_turn_chart_checkpoint']
    assert all(digest(HERE/'dated_turn_transfer'/name)==h for name,h in score['direct_snapshots'].items())
    assert sum(score['observed'].values())==403
    sizing=read(HERE/'XAUT275_fixed_risk_capacity.json')
    for quote,runs in sizing['results'].items():
        for variant,r in runs.items():
            assert all(x['reason']=='fixed_risk_exceeds_available_gross_cap' for x in r['rejected'])
            fills=[t['exit_reason'] for t in r['trades']]
            assert fills==(['stop'] if quote!='3344.29' and variant=='last_level_interaction' else [])
    october=report['BTC_October_111968']
    assert october=={'BTCUSDT_2025-10-22':False,'BTCUSDT_2025-10-23':False,
                     'BTCUSDT_2025-10-24':True,'BTCUSDT_2025-10-27':True}
    xaut=read(HERE/'XAUT275_level_availability.json')
    assert len(xaut['permissions'])==3 and len(xaut['daily_timeline'])==10
    assert all(not s['exact_working'] for d in xaut['permissions'].values() for s in d['signals'])
    assert sum(report['BTC_pair_chart_coverage'].values())==182
    may=read(HERE/'BTC_May20_fixed_price_utility.json')
    assert all(digest(HERE/'BTC_May20_entry_cycles'/name)==h for name,h in may['cycle_receipts'].items())
    assert may['cycles']==20 and len(may['signals'])==6
    capacity=report['BTC_May20_realizable']
    assert capacity['92757.6']['last_level_interaction']['exits']=={'target':1}
    assert capacity['94000.0']['last_level_interaction']['exits']=={'stop':4}
    assert capacity['92757.6']['confirmation_or_last_H1']['closed_trades']==0
    assert capacity['94000.0']['confirmation_or_last_H1']['exits']=={'stop':2}
    on_day=report['BTC_May20_permission_check']
    if on_day:
        assert all(digest(HERE/'BTC_May20_utility_permissions'/(day+'.json'))==h for day,h in on_day['receipts'].items())
        assert len(on_day['receipts'])==on_day['finished']<=on_day['planned']==6
        if on_day['finished']==on_day['planned']:
            for scope in ('working','public'):
                rows=report['BTC_May20_portfolio_after_D1_selection'][scope]
                accepted={(x['level'],x['entry'],x['direction']) for x in on_day['observations'] if x[scope]}
                for quote,variants in rows.items():
                    rejected={s['signal']['utc']+'_'+s['signal']['direction'] for s in may['signals']
                              if s['signal']['level']==float(quote) and (float(quote),s['signal']['utc'],s['signal']['direction']) not in accepted}
                    assert all(set(r['not_selected_at_permission'])==rejected for r in variants.values())
    btc_completed=read(HERE/'BTC_all_dated_turn_choices.json')
    assert all(digest(HERE/name)==h for name,h in btc_completed['files'].items())
    assert len(btc_completed['clocks'])==25 and btc_completed['pair_dates']==182
    for key,proof in btc_completed['clocks'].items():
        if proof['method']=='native':
            assert digest(HERE/'dated_turn_transfer'/(key+'.json'))==proof['receipt']
    assert btc_completed['transitions']=={'preferred_only -> preferred_only':137,'neither -> neither':39,'neither -> preferred_only':6}
    assert {row['prices'][0] for row in btc_completed['changes']}=={111968.0}
    assert len({row['key'] for row in btc_completed['changes']})==6
    assert report['all_BTC_turn_outcomes']['distinct_pairs']==10
    explicit_distances=report['nearest_quote_check']
    assert all(digest(HERE/name)==h for name,h in explicit_distances['files'].items())
    assert all(digest(HERE/'dated_turn_transfer'/(key+'.json'))==h for key,h in explicit_distances['receipts'].items())
    assert sum(explicit_distances['counts']['all/working'].values())==833
    assert sum(explicit_distances['counts']['test/public'].values())==154
    for group, arms in explicit_distances['distance_distribution'].items():
        checked = sum(n for k,n in explicit_distances['counts'][group].items() if k != 'pending')
        for result in arms.values():
            assert result['bands'] == checked
            assert 0 <= result['exact'] <= checked - result['no_selected_level']
            if result['median_gap_percent'] is not None:
                assert 0 <= result['median_gap_percent'] <= result['p90_gap_percent']
        exact_scores = report['dated_turn_chart_sampling'][group]
        if checked == exact_scores['original_bands'] == exact_scores['evaluated_bands']:
            assert arms['baseline']['exact'] == exact_scores['baseline_matches_on_evaluated']
            assert arms['trial']['exact'] == exact_scores['trial_matches_on_evaluated']

    assert report['Jan25_archived_origin_windows']=={'AAVEUSDT_2026-01-25':{'365':3,'active':3},
                                                   'ETHUSDT_2026-01-25':{'365':0,'active':3}}
    virtual = read(HERE / 'VIRTUAL_Sep28_closed_signal_outcomes.json')
    assert all(utc(r['utc']) < utc(virtual['level_decision_cutoff']) for r in virtual['signals'])
    assert len(virtual['signals']) == 8
    for quote, expected in [('0.6603', {'target':1, 'stop':3}), ('0.6724', {'target':2, 'stop':2})]:
        assert report['VIRTUAL_Sep28_independent_exits'][quote]['last_level_interaction'] == expected
        overnight = next(r for r in virtual['signals'] if r['price']==float(quote) and r['utc'].startswith('2026-08-22'))
        stop = overnight['exits']['last_level_interaction']
        assert stop['result']=='stop' and stop['known_utc']=='2026-10-30T01:00:00+00:00'
    if report['VIRTUAL_Sep28_fixed_accounts']:
        utility = read(HERE/'VIRTUAL_Sep28_fixed_price_utility.json')
        assert utility['source'] == digest(HERE/'VIRTUAL_Sep28_closed_signal_outcomes.json')
        for ref in utility['market_sources']:
            assert digest(HERE.parent.parent.parent/ref['file']) == ref['sha256']
        capacity = read(HERE/'VIRTUAL_Sep28_fixed_risk_capacity.json')
        live = report['VIRTUAL_Sep28_accounts_at_decision']
        if live:
            assert live['0.6603']['last_level_interaction']['exits']=={'target':1, 'stop':1}
            assert live['0.6724']['last_level_interaction']['exits']=={}
            assert all(live[price]['last_level_interaction']['open_positions']==1 for price in live)
            assert all(live[price]['confirmation_or_last_H1']['open_positions']==0 for price in live)
        assert [capacity['results'][q]['last_level_interaction']['exits'] for q in ('0.6603','0.6724')]==[{'target':1, 'stop':2},{'stop':1}]
        assert [capacity['results'][q]['confirmation_or_last_H1']['exits'] for q in ('0.6603','0.6724')]==[{}, {'target':1}]

        accounts = report['VIRTUAL_Sep28_fixed_accounts']
        for q, variants in capacity['results'].items():
            for variant, sim in variants.items():
                assert not sim['open_positions']
                assert accounts[q][variant]['exits'] == sim['exits']
                assert sum(sim['exits'].values()) == sim['closed_trades']
    near_key='NEARUSDT_2026-06-19'
    near_prices=read(HERE/'NEAR222_fixed_price_utility.json')
    assert all(digest(HERE/'NEAR222_entry_cycles'/name)==h for name,h in near_prices['cycle_receipts'].items())
    assert len(near_prices['signals'])==1 and near_prices['cycles']==14 and near_prices['signals'][0]['signal']['level']==2.119
    near_ticks=read(HERE/'NEAR222_stop_tick_sensitivity.json')
    assert all(x['saved']['result']==x['observed_spacing']['result']=='stop' for item in near_ticks['checks'] for x in item['exits'].values())
    assert all(r==({'stop':1} if q=='2.119' else {}) for q,arms in report['NEAR222_precomparison']['account_exits'].items() for r in arms.values())
    parity=read(HERE/'fixed_level_entry_method_parity.json')
    assert parity['earlier_result']==digest(HERE/'BTC_May20_fixed_price_utility.json') and parity['current_study']==digest(HERE/'btc_may_neighbor_entries.py')
    from candidate_validation import market_input
    observed_sides=set()
    for key in report['after_chop_single_change']:
        trace=read(HERE/'post_chop_new_contact'/(key+'.json'))
        rows,at,_,sources=market_input(key)
        assert trace['configuration']['clock']==at and trace['configuration']['sources']==sources
        observed=rows[-365:]
        indices={r['open_time'][:10]:idx for idx,r in enumerate(observed)}
        observed_sides.update(x['side'] for x in trace['daily_context_changes'])
        for contact in trace['daily_context_changes']:
            i=indices[contact['origin']]
            resolved=indices[contact['first_whole_prior_D1']]
            assert 0<=resolved<i
            q=contact['price']
            assert observed[resolved]['low']>q or observed[resolved]['high']<q
            if contact['side']=='L':
                assert observed[i-1]['low']>q
            else:
                assert observed[i-1]['high']<q
    assert observed_sides=={'H','L'}
    near_fixed=read(HERE/'post_chop_new_contact'/(near_key+'.json'))
    assert {q['price'] for q in near_fixed['daily_context_changes'] if q['origin']=='2025-07-08' and q['first_whole_prior_D1']=='2025-07-07'}>={2.1184,2.119}
    assert [r['peer'] for r in near_fixed['affected_origins'] if r['price']==2.119]==[2.3]
    assert report['NEAR222_contact_and_peer']['actual_peer_days']==['2025-10-11','2025-11-01']
    near_joint=report['after_chop_joint_with_turn'][near_key]
    assert near_joint['raw_sha256']==near_fixed['raw_sha256']
    middle=next(r for r in near_joint['bands'] if 2<r['band'][0]<2.2)
    assert [node['price'] for node in middle['combined_paths']['2.1184']]==[2.1184,2.119,2.183]
    assert all(not arm['working'] for arm in middle['matches'].values())
    combined=read(HERE/'WLD_combined_turn_and_mirror.json')
    combined_by_clock={row['clock']:row for row in combined.values()}
    assert len(combined_by_clock)==3
    assert all(not any(row['differences'].values()) for row in combined.values())
    assert not combined_by_clock[utc('2024-08-03T00:00:00+00:00')]['author_visual_prices']['2.457']['working']
    assert combined_by_clock[utc('2024-08-06T00:00:00+00:00')]['author_visual_prices']['2.457']['working']
    assert all(x['displayed'] for x in combined_by_clock[utc('2024-10-30T00:00:00+00:00')]['author_visual_prices'].values())
    transfer=report['contemporary_turn_check']
    assert sum(transfer['plan'].values())==403
    dated_plan=read(HERE/'dated_turn_transfer_plan.json')
    for key,sample in transfer['native'].items():
        permitted={(e['price'],e['origin']) for e in dated_plan['dates'][key]['candidates']}
        assert all((m['price'],m['origin']) in permitted for m in sample['blocked_roles'])
    archive=read(HERE/'BTC_Jan14_level_utility.json')
    assert all(utc(archive['from_utc'])<=s['signal']['observed_at_ms']<utc(archive['cutoff_exclusive']) for s in archive['signals'])
    for filename,h in archive['cycle_files'].items():assert digest(HERE/'BTC_Jan14_trade_cycles'/filename)==h
    assert len(archive['signals'])==2
    for s in report['BTC_fixed_price_comparison']['normal_admission_at_permission']:
        assert not s['published'] and all(row['permission']<=utc(s['entry']) for row in s['cycles'])
    route=report['mirror_trial_chart_transfer']
    assert route['clocks']==403 and route['counts']['raw_price_date_rows_tested']==469
    assert [(r['key'],r['price']) for r in route['possible']]==[('SOLUSDT_2025-05-19',163.87)]
    date_checks={}
    for file in sorted((HERE/'confirmed_mirror_own_reactions').glob('*.json')):
        r=read(file);cfg=r['configuration']
        assert set(r['public'])<=set(r['working']) and cfg['method']==digest(HERE/'confirmed_mirror_own_reaction.py')
        for s in r['scoped']:
            assert s['mirror_closed'] < s['foreign_LP2_closed']<=cfg['clock']
            assert s['first_bar_in_own_mirror'] and not s['second_bar_shared_scope']
        for e in r['evidence']:
            assert e['known_at_ms']<=cfg['clock'] and e['known_at_ms']>=e['foreign']['foreign_LP2_closed']
            eps=e['prior_before_origin']
            assert len(eps)>=2 and all(b['end']<c['start']for b,c in zip(eps,eps[1:]))
            assert all(utc(x['end']+'T00:00:00+00:00')+86_400_000<=e['origin'] for x in eps)
        if file.name.startswith('from_listing_WLD'):
            date_checks[cfg['clock']]=bool(r['evidence'])
    assert date_checks[utc('2024-08-03T00:00:00+00:00')]==False
    assert date_checks[utc('2024-08-06T00:00:00+00:00')]
    assert date_checks[utc('2024-10-30T00:00:00+00:00')]
    suite=read(HERE/'focused_D1_tests_20261210.json')
    assert all(digest(HERE/name)==h for name,h in suite['files'].items()) and suite['count']==report['focused_tests']['count']==21
    assert report['full_project_tests']['exit_code']==0 and report['full_project_tests']['test_count']==1417
    print('OK',len(report['files']),'dated report references;',btc['direct_native_dates'],'BTC direct closes;',len(date_checks),'WLD decision dates',flush=True)

if __name__=='__main__':run()
