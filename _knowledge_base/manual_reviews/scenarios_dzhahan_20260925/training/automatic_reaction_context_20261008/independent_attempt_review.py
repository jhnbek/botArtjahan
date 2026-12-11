"""Independent read-only code/data review of the isolated retry research."""
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import sys
import unittest

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def close(actual, expected):
    assert math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-7), (actual, expected)


def full_minute_drawdown(result, minutes):
    """Independently mark the saved trade/cash lifecycle at every close/open.

    The engine's stored curve is sparse, although its DD accumulator runs on
    every minute. Reconstruct both phases: intraminute exits at the completed
    bar close, then funding/gap exits/entries at the next observed open.
    """
    trades = {t['signal_id']: t for t in result['trades']+result['open_positions']}
    cash_by_time = defaultdict(list)
    for event in result['cash_events']:
        assert event['observed_at_ms'] % 60_000 == 0
        cash_by_time[event['observed_at_ms']].append(event)
    active = {}
    balance = peak = 10000.
    worst_money = worst_fraction = 0.

    def book(event):
        nonlocal balance
        balance += event['cash_change']
        identity = event['signal_id']
        if event['kind'] == 'entry_fee':
            assert identity not in active
            active[identity] = trades[identity]
        elif event['kind'] == 'exit':
            assert identity in active
            del active[identity]
        else:
            assert event['kind'] == 'funding_estimate' and identity in active

    def mark(price):
        nonlocal peak, worst_money, worst_fraction
        value = balance+sum((1 if t['direction'] == 'long' else -1)*t['quantity']*(price-t['entry']) for t in active.values())
        peak = max(peak, value)
        worst_money = max(worst_money, peak-value)
        worst_fraction = max(worst_fraction, (peak-value)/peak)

    for index in range(len(minutes)+1):
        previous = None if index == 0 else minutes[index-1]
        current = minutes[index] if index < len(minutes) else None
        at = current['open_time_ms'] if current is not None else previous['close_time_ms']
        group = cash_by_time.pop(at, [])
        closing = [event for event in group if event['kind'] == 'exit'
                   and trades[event['signal_id']]['exit_interval_start_ms'] is not None]
        for event in closing:
            book(event)
        if previous is not None:
            mark(previous['close'])
        if current is None:
            assert len(group) == len(closing)
            break
        for event in group:
            if event not in closing:
                book(event)
        mark(current['open'])
    assert not cash_by_time
    return worst_money, worst_fraction


def main():
    names = ('retry_study.py', 'retry_study_tests.py', 'retry_data_verification.json',
             'retry_events.json', 'retry_results.json', 'retry_study_verification.json',
             'repeat_attempt_source_scope.json', 'author_general_chop_rule.json',
             'general_scope_application.json')
    hashes = {(OUT/name).relative_to(ROOT).as_posix(): sha(OUT/name) for name in names}
    for name in ('research_portfolio.py', 'research_portfolio_report.py', 'scenario_automatic_chop_atr.py'):
        hashes['knowledge_bot/'+name] = sha(ROOT/'knowledge_bot'/name)
    data = read(OUT/'retry_data_verification.json')
    events = read(OUT/'retry_events.json')
    results = read(OUT/'retry_results.json')
    verification = read(OUT/'retry_study_verification.json')
    assert data['all_checks_passed'] and verification['all_checks_passed']
    verified_source_counts = {}
    for label, document in (('raw_data', data), ('events', events), ('outcomes', results), ('verification', verification)):
        for name, expected in document['source_sha256'].items():
            assert sha(ROOT/name) == expected, (label, name)
        verified_source_counts[label] = len(document['source_sha256'])
    for name, expected in verification['artifacts_sha256'].items():
        assert sha(OUT/name) == expected, name

    spec = importlib.util.spec_from_file_location('independently_loaded_retry_tests', OUT/'retry_study_tests.py')
    tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tests)
    log = io.StringIO()
    test_result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
    assert test_result.wasSuccessful(), log.getvalue()
    log_path = OUT/'independent_attempt_review_tests.log'
    log_path.write_text(log.getvalue(), encoding='utf-8')

    episodes = {row['scenario_id']: row for row in events['records']}
    event_checks = trade_checks = 0
    for episode in episodes.values():
        assert episode['deadline_ms'] == episode['permission_ms']+30*3_600_000
        assert episode['end_ms'] == episode['permission_ms']+78*3_600_000
        assert len(episode['contexts']) == 30
        for rearm, waves in episode['waves'].items():
            for number, wave in enumerate(waves, 1):
                assert wave['wave'] == number
                assert episode['permission_ms'] <= wave['observed_at_ms'] < episode['deadline_ms']
                assert wave['context_cutoff_ms'] <= wave['observed_at_ms'] < wave['context_cutoff_ms']+3_600_000
                context = episode['contexts'][(wave['observed_at_ms']-episode['permission_ms'])//3_600_000]
                assert context['eligible'] and not context['blockers']
                assert context['first_chop_ms'] <= wave['context_cutoff_ms']
                assert context['D1_counts']['long'] == context['D1_counts']['short'] > 0
                close(wave['ATR'], context['ATR'])
                close(wave['threshold_price'], context['threshold_price'])
                if number > 1:
                    evidence = wave['rearm_evidence']
                    assert evidence is not None and evidence['observed_at_ms'] < wave['observed_at_ms']
                    reset = waves[number-2]['threshold_price'] if rearm == 'below_previous_frozen_ATR_trigger' else episode['level']
                    close(evidence['reset_price'], reset)
                event_checks += 1

    stop_evidence = defaultdict(dict)
    minute_histories = {sid: read(OUT/'retry_data'/f'{sid}_1m.json')['bars'] for sid in episodes}
    sparse_curve_understates_full_DD = 0
    for result in results['records']:
        episode = episodes[result['scenario_id']]
        closed, opened = result['trades'], result['open_positions']
        assert result['financial_return_of_shared_account'] is False
        assert result['sequential_selection_matches_whole_episode_replay']
        close(result['closed_net_pnl'], sum(t['net_pnl'] for t in closed))
        close(result['ending_equity'], 10000+sum(t['net_pnl'] for t in closed)+sum(t['marked_net_pnl'] for t in opened))
        close(result['total_fees'], sum(t['entry_fee'] for t in closed+opened)+sum(t['exit_fee'] for t in closed))
        close(result['estimated_funding_cashflow'], sum(t['funding_cashflow'] for t in closed+opened))
        peak = 10000.
        worst_money = worst_fraction = 0.
        for point in result['equity_curve']:
            value = point['equity']
            peak = max(peak, value)
            worst_money = max(worst_money, peak-value)
            worst_fraction = max(worst_fraction, (peak-value)/peak)
        sparse_curve_understates_full_DD += result['max_observed_drawdown_money'] > worst_money+1e-7
        assert result['max_observed_drawdown_money'] >= worst_money-1e-7
        full_money, full_fraction = full_minute_drawdown(result, minute_histories[result['scenario_id']])
        close(result['max_observed_drawdown_money'], full_money)
        close(result['max_observed_drawdown_fraction'], full_fraction)
        trades_by_entry = sorted(closed+opened, key=lambda t: t['entry_time_ms'])
        for index, trade in enumerate(trades_by_entry):
            assert trade['entry_time_ms'] < episode['deadline_ms']
            assert trade['requested_risk_money'] == 100
            assert 0 < trade['initial_price_risk_money'] <= 100+1e-7
            assert trade['size_reduced_by_gross_cap'] is False
            assert trade['quantity']*trade['quoted_entry'] <= 3*trade['entry_equity']+1e-6
            evidence = trade['stop_evidence']
            assert max(evidence['anchor_known_times_ms']) <= trade['entry_time_ms']
            if result['stop_variant'] == 'confirmation_or_last_H1':
                assert evidence['reason'] == 'last_closed_H1_before_observed_ATR'
            else:
                assert evidence['reason'] == 'last_closed_H1_interacting_with_level'
            key = (result['scenario_id'], result['rearm'], result['target_R'], result['policy'], trade['wave'])
            stop_evidence[key][result['stop_variant']] = (trade['stop'], evidence['anchor_known_times_ms'])
            if index > 0:
                previous = trades_by_entry[index-1]
                assert previous['status'] == 'closed' and previous['exit_reason'] in ('stop', 'gap_stop')
                assert trade['entry_time_ms'] > previous['exit_time_ms']
                assert result['policy'] in ('D_after_stop_max_2', 'E_after_stop_max_3')
            trade_checks += 1
        if result['policy'] in ('A_first_wave', 'B_second_wave_only', 'C_third_wave_only'):
            expected_wave = ('A_first_wave', 'B_second_wave_only', 'C_third_wave_only').index(result['policy'])+1
            assert all(wave == expected_wave for wave in result['selected_wave_ids'])
        assert result['net_wins'] <= result['closed_count']
        assert result['censored_open_count'] == len(opened)

    for row in results['aggregate']:
        selected = [result for result in results['records'] if all(result[key] == row[key]
                    for key in ('rearm', 'stop_variant', 'target_R', 'policy'))]
        assert row['sum_independent_episode_pnl_not_shared_account_return']
        for key in ('closed_count', 'censored_open_count', 'stops', 'target_hits', 'net_wins',
                    'closed_net_pnl', 'marked_pnl', 'total_fees', 'estimated_funding_cashflow'):
            close(row[key], sum(result[key] for result in selected))
        close(row['worst_individual_episode_drawdown_money'], max(result['max_observed_drawdown_money'] for result in selected))
        assert row['skipped_first_net_winners'] == sum(result['skipped_first_wave_would_have_been_net_winner'] for result in selected)
    paired = [values for values in stop_evidence.values() if len(values) == 2]
    distinct = sum(values['last_level_interaction'] != values['confirmation_or_last_H1'] for values in paired)

    primary = read(OUT/'repeat_attempt_source_scope.json')['primary_evidence'][:2]
    for source in primary:
        assert sha(ROOT/source['path']) == source['sha256']
        hashes[source['path']] = source['sha256']
    changes = [name for name, expected in hashes.items() if sha(ROOT/name) != expected]
    assert not changes, changes
    report = dict(schema='independent_second_third_attempt_research_review_v1',
        created_utc=datetime.now(timezone.utc).isoformat(), reviewer='audit_all_levels',
        all_checks_passed=True, blocking_findings=[],
        source_sha256=hashes, script_sha256=sha(Path(__file__)), source_changes_during_review=changes,
        focused_tests_rerun=test_result.testsRun, log_sha256=sha(log_path),
        artifact_checks=dict(source_hash_counts=verified_source_counts, episodes=len(episodes),
            event_observations_checked=event_checks, outcome_records=len(results['records']),
            trade_or_open_position_records_checked=trade_checks,
            stop_variant_paired_records=len(paired), genuinely_distinct_stop_or_anchor_pairs=distinct,
            sparse_curve_understates_full_DD_records=sparse_curve_understates_full_DD,
            drawdown_checked_against_independent_complete_minute_mark_and_cash_reconstruction=True,
            aggregate_variants=len(results['aggregate'])),
        resolved_findings=[dict(id='RR01', issue='Raw M1/funding/instrument bytes were not reverified in simulate.',
            resolution='Raw-data source hashes now copied into event provenance and independently rechecked by simulate; final review rechecked all four source registries.'),
            dict(id='RR02', issue='Per-trade wrapper discarded fees/funding/equity curve and whole-episode drawdown.',
            resolution='Causally selected waves replayed together through the existing engine; ending-equity/trade-count parity asserted; independent review recomputed fees/funding/drawdown from actual records. No summed per-trade drawdown.')],
        causal_conclusions=['Fixed previous ATR-trigger or original-level reset; a stationary quote and shrinking ATR cannot create a repeat wave.',
            'New crossing uses actual consecutive M1 opens. H1 context and ATR are already closed. Adjacent still-held quotes are not distinct attempts.',
            'B/C skip early waves without requiring their future losses. D/E book actual earlier losses/fees before later waves after known stop; same-time reentry excluded.',
            'ATR-specific stop adapter correctly maps variant2 to last closed H1; variant1 remains last level interaction. Open/future H1 cannot anchor either stop.',
            'Risk100 before costs, instrument rounding and3x gross admission checked by the existing engine. Independent episodes are not a combined account.',
            'Entries stop at original30h; open positions at78h remain censored and are not closed wins. Intraminute ambiguous stop/target stays stop-first.',
            'D/E retain explicit research assumption that the picture survives a structural stop; primary KB says this is conditional and not universally true.'],
        remaining_limits=['13 preselected retrospective LP-context episodes and their fixed opposite-LP study directions; not full general-rule coverage or a blind profitability test.',
            'Second/third-wave reset definitions are research assumptions, not an author-selected production policy.',
            'M1-open triggers miss intraminute quotes; historical tick/lot filters assumed current; funding mark-H1-open is a settlement proxy.',
            'Worst individual episode drawdown and sum of independent PnL must not be reported as shared-portfolio results.',
            'Saved equity_curve is sparse: it can omit the peak/drawdown extrema. Full DD was independently verified from M1 closes/opens plus the recorded cash/trade lifecycle.',
            'This review does not establish improved future profitability or authorize active retry/reset behavior.'],
        runtime_model_labels_and_journal_changed_by_reviewer=False,
        active_policy_changed=False, automatic_order_execution_allowed=False)
    path = OUT/'independent_attempt_review.json'
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(report=path.relative_to(ROOT).as_posix(), sha256=sha(path),
                         checks=report['artifact_checks'], tests=test_result.testsRun)))


if __name__ == '__main__':
    main()
