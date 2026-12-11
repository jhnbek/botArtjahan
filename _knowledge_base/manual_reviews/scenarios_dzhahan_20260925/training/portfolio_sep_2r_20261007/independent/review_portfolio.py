"""Read-only financial audit of current September results, without engine reuse."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
import hashlib
import json
import math
from pathlib import Path


ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
OLD = STAGE.parent / 'portfolio_aug_sep_2026'
START, END = 1788220800000, 1790812800000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def close(a, b):
    return math.isclose(a, b, abs_tol=1e-7, rel_tol=1e-12)


def main():
    sources, code, checked_files, checks, findings = {}, {}, {}, {}, []

    def record(path, bucket=sources):
        key = path.relative_to(ROOT).as_posix()
        bucket[key] = sha(path)
        return path

    def read(path):
        return json.loads(record(path).read_text(encoding='utf-8'))

    def check(name, condition, details=None):
        checks[name] = bool(condition)
        if not condition:
            findings.append(dict(check=name, details=details))

    def check_hashes(mapping, label):
        bad = []
        for name, expected in mapping.items():
            path = ROOT / name
            normalized = path.relative_to(ROOT).as_posix()
            actual = sha(path)
            earlier = checked_files.get(normalized)
            checked_files[normalized] = actual
            if actual != expected or (earlier is not None and earlier != actual):
                bad.append(name)
        check(label, not bad, bad)

    report = read(STAGE / 'report.json')
    request = read(STAGE / 'author_request.json')
    prepared = read(STAGE / 'prepared/last_level_interaction.json')
    specs = read(OLD / 'data/instruments.json')['instruments']
    manifest = read(OLD / 'data_manifest.json')
    data_sha = {r['file']: r['sha256'] for r in manifest['artifacts']}
    check('instrument_filters_match_old_manifest', sha(OLD / 'data/instruments.json') == data_sha['data/instruments.json'])
    check_hashes(report['source_sha256'], 'report_source_hashes_match')
    check_hashes(report['code_sha256'], 'report_code_hashes_match')
    code.update(report['code_sha256'])
    signals = {r['signal_id']: r for r in prepared['signals']}
    check('prepared28_unique_signals', len(signals) == len(prepared['signals']) == report['prepared_signal_count'] == 28)
    raw_signal_ids = set()
    bars, bar_indices, funding = {}, {}, {}
    for symbol in request['symbols']:
        scanned = read(STAGE / 'signals' / f'{symbol}.json')
        check_hashes(scanned['source_sha256'], symbol + '_scanner_sources_match')
        check_hashes(scanned['code_sha256'], symbol + '_scanner_code_matches')
        code.update(scanned['code_sha256'])
        check(symbol + '_latest_scanner_complete', scanned['schema'] == 'latest_continuous_September_entries_v1'
            and scanned['status'] == 'completed_offline_research_scan'
            and scanned['start_ms'] == START and scanned['end_ms_exclusive'] == END
            and scanned['checks']['old_signal_lists_used'] is False
            and all(value for key, value in scanned['checks'].items() if key != 'old_signal_lists_used'))
        raw_signal_ids.update(r['signal_id'] for r in scanned['signals'])
        bars[symbol] = read(OLD / 'data' / f'{symbol}_1m.json')['bars']
        bar_indices[symbol] = {b['open_time_ms']: i for i, b in enumerate(bars[symbol])}
        funding[symbol] = read(OLD / 'data' / f'{symbol}_funding.json')['events']
    check('latest_signals_equal_prepared_signals_no_old_trade_list', raw_signal_ids == set(signals) and not prepared['rejected'])
    check('requested_scope_parameters', request['initial_equity'] == 10000 and request['initial_open_positions'] == 0
        and request['fixed_price_risk_money'] == 100 and request['max_gross_leverage'] == 3
        and request['fee_rate_each_side'] == .00055 and request['adverse_slippage_each_side'] == .0001
        and request['stop_variant'] == 'last_level_interaction')
    runs, ids, wins, losses, barriers, totals = {}, {}, {}, {}, [], {}
    for target in (2, 3):
        result = read(STAGE / 'results' / f'last_level_interaction_{target}R.json')
        runs[target] = result
        summary = next(r for r in report['results'] if r['target_r'] == target)
        completed, opened = result['trades'], result['open_positions']
        all_positions = completed + opened
        ids[target] = {p['signal_id'] for p in all_positions}
        wins[target] = {p['signal_id'] for p in completed if p['net_pnl'] > 0}
        losses[target] = {p['signal_id'] for p in completed if p['net_pnl'] < 0}
        cash_sum = sum(e['cash_change'] for e in result['cash_events'])
        closed_sum = sum(p['net_pnl'] for p in completed)
        open_net = sum(p['marked_net_pnl'] for p in opened)
        open_gross = sum(p['gross_unrealized_pnl'] for p in opened)
        fee_sum = sum(p['entry_fee'] for p in all_positions) + sum(p['exit_fee'] for p in completed)
        funding_sum = sum(p['funding_cashflow'] for p in all_positions)
        check(f'{target}R_fresh_september_scope', result['initial_equity'] == 10000
            and result['start_ms'] == START and result['end_ms'] == END
            and len(result['monthly']) == 1 and result['monthly'][0]['month'] == '2026-09'
            and all(START <= p['entry_time_ms'] < END for p in all_positions))
        check(f'{target}R_cash_balance', close(10000 + cash_sum, result['ending_balance']))
        check(f'{target}R_equity_open_gross', close(result['ending_balance'] + open_gross, result['ending_marked_equity']))
        check(f'{target}R_closed_open_net_reconcile', close(closed_sum + open_net, result['marked_pnl'])
            and close(result['ending_marked_equity'] - 10000, result['marked_pnl']))
        check(f'{target}R_fees_funding_reconcile', close(fee_sum, result['total_fees'])
            and close(funding_sum, result['estimated_funding_cashflow']))
        cash_balance = 10000.
        for event in result['cash_events']:
            cash_balance += event['cash_change']
            check(f'{target}R_cash_event_{len(checks)}', close(cash_balance, event['balance']))
        check(f'{target}R_counts_and_win_rate', len(completed) == result['closed_trades'] == 19
            and len(wins[target]) == result['profitable_closed_trades'] == 5
            and len(losses[target]) == result['losing_closed_trades'] == 14
            and close(result['net_win_rate'], 5 / 19)
            and len(opened) == 1 and len(result['rejected_signals']) == 8)
        check(f'{target}R_all28_signal_admissions_accounted', set(signals) == ids[target]
            | {r['signal_id'] for r in result['rejected_signals']}
            and not ids[target] & {r['signal_id'] for r in result['rejected_signals']})
        for key in ('closed_trades', 'profitable_closed_trades', 'losing_closed_trades', 'net_win_rate',
                'ending_balance', 'ending_marked_equity', 'marked_pnl', 'total_fees',
                'estimated_funding_cashflow', 'max_observed_drawdown_money',
                'max_observed_drawdown_fraction', 'ambiguous_stop_target_minutes'):
            check(f'{target}R_summary_{key}', close(summary[key], result[key]))
        check(f'{target}R_summary_closed_net', close(summary['closed_net_pnl'], closed_sum))
        for coin in summary['per_symbol']:
            closed = [p for p in completed if p['symbol'] == coin['symbol']]
            opened_coin = [p for p in opened if p['symbol'] == coin['symbol']]
            expected_wins = sum(p['net_pnl'] > 0 for p in closed)
            check(f'{target}R_coin_{coin["symbol"]}', coin['closed_trades'] == len(closed)
                and coin['wins'] == expected_wins
                and close(coin['closed_net_pnl'], sum(p['net_pnl'] for p in closed))
                and close(coin['marked_net_pnl'], sum(p['net_pnl'] for p in closed)
                    + sum(p['marked_net_pnl'] for p in opened_coin)))
        check(f'{target}R_bycoin_totals', close(sum(c['marked_net_pnl'] for c in summary['per_symbol']), result['marked_pnl']))

        for p in all_positions:
            sid, symbol = p['signal_id'], p['symbol']
            sign = 1 if p['direction'] == 'long' else -1
            name = f'{target}R_{sid}'
            source_signal = signals[sid]
            row = bars[symbol][bar_indices[symbol][p['entry_time_ms']]]
            check(name + '_entry_quote', p['quoted_entry'] == source_signal['entry'] == row['open']
                and p['entry_time_ms'] == source_signal['observed_at_ms']
                and p['stop'] == source_signal['stop']
                and close(p['entry'], p['quoted_entry'] * (1 + sign * .0001)))
            price_distance = sign * (p['entry'] - p['stop'])
            check(name + '_risk', close(p['initial_price_risk_money'], p['quantity'] * price_distance)
                and p['initial_price_risk_money'] <= 100 + 1e-8)
            tick = Decimal(specs[symbol]['priceFilter']['tickSize'])
            raw_target = p['entry'] + sign * target * price_distance
            expected_target = float((Decimal(str(raw_target)) / tick).to_integral_value(
                rounding=ROUND_CEILING if sign == 1 else ROUND_FLOOR) * tick)
            check(name + '_target', p['target'] == expected_target)
            check(name + '_entry_fee', close(p['entry_fee'], p['quantity'] * p['entry'] * .00055))
            expected_funding = 0.
            for event in funding[symbol]:
                at = event['timestamp_ms']
                included = p['entry_time_ms'] < at < END
                if p['status'] == 'closed':
                    included = included and (at < p['exit_time_ms'] or (
                        at == p['exit_time_ms'] and p['exit_interval_start_ms'] is None))
                if included:
                    expected_funding += -sign * p['quantity'] * event['price'] * event['funding_rate']
            check(name + '_funding_source_join', close(expected_funding, p['funding_cashflow']))
            stop_time = END if p['status'] == 'open' else p['exit_time_ms']
            first = None
            for b in bars[symbol][bar_indices[symbol][p['entry_time_ms']]:]:
                if b['open_time_ms'] >= END or b['open_time_ms'] > stop_time:
                    break
                if b['open_time_ms'] > p['entry_time_ms']:
                    stop_hit = sign * (b['open'] - p['stop']) <= 0
                    target_hit = sign * (b['open'] - p['target']) >= 0
                    if stop_hit or target_hit:
                        first = dict(time=b['open_time_ms'], reason='gap_stop' if stop_hit else 'gap_target',
                            base_price=b['open'] if stop_hit else p['target'], interval=None, ambiguous=False)
                        break
                if b['close_time_ms'] > stop_time:
                    break
                stop_hit = b['low'] <= p['stop'] if sign == 1 else b['high'] >= p['stop']
                target_hit = b['high'] >= p['target'] if sign == 1 else b['low'] <= p['target']
                if stop_hit or target_hit:
                    first = dict(time=b['close_time_ms'], reason='stop' if stop_hit else 'target',
                        base_price=p['stop'] if stop_hit else p['target'],
                        interval=b['open_time_ms'], ambiguous=stop_hit and target_hit)
                    break
            if p['status'] == 'closed':
                check(name + '_first_barrier', first is not None and first['time'] == p['exit_time_ms']
                    and first['reason'] == p['exit_reason'] and first['interval'] == p['exit_interval_start_ms']
                    and first['ambiguous'] == p['ambiguous_stop_and_target'])
                if first:
                    check(name + '_exit_slippage', close(p['exit'], first['base_price'] * (1 - sign * .0001)))
                gross = sign * p['quantity'] * (p['exit'] - p['entry'])
                check(name + '_gross_net_fees', close(gross, p['gross_pnl'])
                    and close(p['exit_fee'], p['quantity'] * p['exit'] * .00055)
                    and close(p['net_pnl'], gross - p['entry_fee'] - p['exit_fee'] + p['funding_cashflow']))
            else:
                check(name + '_no_barrier_until_end', first is None)
                final_bar = next(b for b in bars[symbol] if b['close_time_ms'] == END)
                check(name + '_marked_open', p['mark'] == final_bar['close']
                    and close(p['gross_unrealized_pnl'], sign * p['quantity'] * (p['mark'] - p['entry']))
                    and close(p['marked_net_pnl'], p['gross_unrealized_pnl'] - p['entry_fee'] + p['funding_cashflow'])
                    and p['future_exit_fee_excluded'])
            barriers.append(dict(target_r=target, signal_id=sid, symbol=symbol,
                status=p['status'], entry_time_ms=p['entry_time_ms'], target=p['target'],
                exit_time_ms=p.get('exit_time_ms'), exit_reason=p.get('exit_reason'),
                net_pnl=p.get('net_pnl'), independent_first_barrier=first))
        month = result['monthly'][0]
        check(f'{target}R_month_bookkeeping', month['start_equity'] == 10000
            and close(month['end_equity'], result['ending_marked_equity'])
            and close(month['cash_pnl'], cash_sum) and close(month['closed_trade_net_pnl'], closed_sum)
            and close(month['marked_pnl'], result['marked_pnl']))
        totals[str(target)] = dict(closed=19, wins=5, losses=14, net_win_rate=result['net_win_rate'],
            ending_balance=result['ending_balance'], ending_marked_equity=result['ending_marked_equity'],
            marked_pnl=result['marked_pnl'], closed_net_pnl=closed_sum, open_marked_net_pnl=open_net,
            open_gross_unrealized_pnl=open_gross, fees=fee_sum, funding=funding_sum)
    check('same20_admitted_ids', ids[2] == ids[3] and len(ids[2]) == 20)
    check('same5_winning_ids', wins[2] == wins[3] and len(wins[2]) == 5)
    check('same14_losing_ids', losses[2] == losses[3] and len(losses[2]) == 14)
    check('same_rejection_ids_and_reasons',
        {(r['signal_id'], r['reason']) for r in runs[2]['rejected_signals']} ==
        {(r['signal_id'], r['reason']) for r in runs[3]['rejected_signals']})
    check('same_open_position_id', {p['signal_id'] for p in runs[2]['open_positions']} ==
        {p['signal_id'] for p in runs[3]['open_positions']})
    for sid in ids[2]:
        two = next(p for p in runs[2]['trades'] + runs[2]['open_positions'] if p['signal_id'] == sid)
        three = next(p for p in runs[3]['trades'] + runs[3]['open_positions'] if p['signal_id'] == sid)
        check(sid + '_same_entry_stop_quantity', all(two[k] == three[k] for k in (
            'symbol', 'direction', 'entry_time_ms', 'entry', 'stop', 'quantity', 'initial_price_risk_money')))
    check('all5_winners_reached3R_without_prior_stop', all(
        p['exit_reason'] in ('target', 'gap_target') and not p['ambiguous_stop_and_target']
        for p in runs[3]['trades'] if p['signal_id'] in wins[3]))
    check('all14_stoppers_failed_to_reach2R_before_stop', all(
        p['exit_reason'] in ('stop', 'gap_stop') and not p['ambiguous_stop_and_target']
        for p in runs[2]['trades'] if p['signal_id'] in losses[2]))
    # Assert that parent outputs and inputs remained fixed throughout this audit.
    check_hashes(sources, 'read_files_unchanged_during_review')
    check_hashes(code, 'runtime_code_unchanged_during_review')
    record(Path(__file__), code)
    review = dict(schema='independent_current_september_portfolio_review_v1',
        created_utc=datetime.now(timezone.utc).isoformat(), blocking_findings=findings,
        check_count=len(checks), checks=checks, source_sha256=sources, code_sha256=code,
        parent_dependency_hashes_verified=len(checked_files), results=totals,
        winning_signal_ids=sorted(wins[2]), losing_signal_ids=sorted(losses[2]),
        independently_verified_barriers=barriers,
        engine_rerun=False, engine_imported_for_review=False,
        interpretation=dict(target2R_win_rate_improvement_percentage_points=0,
            same_admitted_positions=True, same_closed_winners=True, same_closed_losers=True,
            all_five_winners_also_hit3R=True,
            none_of_fourteen_losers_hit2R_before_stop=True,
            portfolio2R_marked_pnl_minus3R=runs[2]['marked_pnl'] - runs[3]['marked_pnl'],
            one_open_BTC_position_excluded_from_win_denominator=True,
            old25_64_is_different_period_and_entry_revision=True,
            latest_executable_partial_rules_not_complete_author_strategy=True,
            initial_fresh_september_account=True),
        prior_provenance_suggestions_resolved=True,
        source_or_runtime_files_modified=False)
    path = OUT / 'portfolio_review.json'
    path.write_text(json.dumps(review, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(blocking_findings=findings, checks=len(checks), results=totals,
        portfolio_difference=runs[2]['marked_pnl'] - runs[3]['marked_pnl'],
        artifact=path.relative_to(ROOT).as_posix(), sha256=sha(path)), indent=2), flush=True)
    if findings:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
