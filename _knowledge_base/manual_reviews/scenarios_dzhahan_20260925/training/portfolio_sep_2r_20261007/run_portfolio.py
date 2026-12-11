"""Compare 2R/3R on freshly regenerated September entries and fixed stop rule."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
import math
import re
import subprocess
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from knowledge_bot.research_monthly_entries import load_bars, SYMBOLS, MINUTE
from knowledge_bot.research_portfolio_report import structural_stop
from knowledge_bot.research_portfolio import simulate_portfolio

OUT = Path(__file__).resolve().parent
OLD = OUT.parent / 'portfolio_aug_sep_2026'
START, END = 1788220800000, 1790812800000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    sources = {}

    def record(path):
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        return path

    def read(path):
        return json.loads(record(path).read_text(encoding='utf-8'))

    request = read(OUT / 'author_request.json')
    manifest = read(OLD / 'data_manifest.json')
    expected_data = {a['file']: a['sha256'] for a in manifest['artifacts']}
    previous_report = read(OLD / 'report.json')
    previous_3r = next(r for r in previous_report['results'] if r['name'] == 'last_level_interaction_3R')
    specs = read(OLD / 'data/instruments.json')['instruments']
    assert sha(OLD / 'data/instruments.json') == expected_data['data/instruments.json']
    data, funding, signals, rejected_stops, scan_summary = {}, [], [], [], {}
    for symbol in SYMBOLS:
        data[symbol] = {}
        for interval in ('1d', '1h', '1m'):
            relative = f'data/{symbol}_{interval}.json'
            path = record(OLD / relative)
            assert sha(path) == expected_data[relative], relative
            data[symbol][interval] = load_bars(symbol, interval)
        path = OLD / f'data/{symbol}_funding.json'
        raw_funding = read(path)
        assert sha(path) == expected_data[f'data/{symbol}_funding.json']
        assert raw_funding['pagination_exhausted_for_requested_range']
        assert raw_funding['requested_end_observed']
        for event in raw_funding['events']:
            funding.append(dict(symbol=symbol, observed_at_ms=event['timestamp_ms'],
                rate=event['funding_rate'], price=event['price'], price_source=event['price_source'],
                price_observed_at_ms=event['price_observed_at_ms'], source_refs=[path.relative_to(ROOT).as_posix()]))
        raw = read(OUT / 'signals' / f'{symbol}.json')
        assert raw['symbol'] == symbol
        assert raw['schema'] == 'latest_continuous_September_entries_v1'
        assert raw['status'] == 'completed_offline_research_scan'
        assert (raw['start_ms'], raw['end_ms_exclusive']) == (START, END)
        for key in ('all_signals_inside_September', 'all_signals_before_original_30h_expiry',
                    'signal_ids_unique', 'Aug31_warmup_observed', 'no_review_inputs_fabricated',
                    'all_public_parity_checks_equal', 'future_M1_extremes_not_used_for_entries',
                    'dependencies_unchanged'):
            assert raw['checks'][key] is True, (symbol, key)
        assert raw['checks']['old_signal_lists_used'] is False
        for name, checksum in {**raw['source_sha256'], **raw['code_sha256']}.items():
            path = ROOT / name
            assert sha(path) == checksum, name
            record(path)
        original = raw['signals']
        scan_summary[symbol] = {'first_entry_signals': len(original),
            'setup_families': dict(Counter(s['setup'] for s in original))}
        for signal in original:
            assert signal['symbol'] == symbol and START <= signal['observed_at_ms'] < END
            assert signal['observed_at_ms'] % MINUTE == 0
            assert signal['permission_ms'] <= signal['observed_at_ms'] < signal['permission_ms'] + 30 * 3600000
            for relative in signal['source_refs']:
                path = ROOT / relative
                if path.is_file():
                    record(path)
            stop, evidence = structural_stop(signal, data[symbol]['1h'], data[symbol]['1d'],
                float(specs[symbol]['priceFilter']['tickSize']), 'last_level_interaction')
            assert all(at <= signal['observed_at_ms'] for at in evidence.get('anchor_known_times_ms', []))
            if stop is None:
                rejected_stops.append(dict(signal_id=signal['signal_id'], symbol=symbol,
                    observed_at_ms=signal['observed_at_ms'], evidence=evidence))
            else:
                signals.append({**signal, 'stop': stop, 'stop_evidence': evidence,
                    'source_refs': signal['source_refs'] + [(OUT / 'author_request.json').relative_to(ROOT).as_posix()]})
    signals.sort(key=lambda s: (s['observed_at_ms'], s['symbol'], s['signal_id']))
    assert len({s['signal_id'] for s in signals}) == len(signals)
    prepared_path = OUT / 'prepared/last_level_interaction.json'
    write(prepared_path, dict(signals=signals, rejected=rejected_stops,
        stop_variant='last_level_interaction', source_sha256=sources))
    record(prepared_path)
    bars = {symbol: [b for b in data[symbol]['1m'] if START <= b['open_time_ms'] < END] for symbol in SYMBOLS}
    assert all(len(rows) == 43200 and rows[0]['open_time_ms'] == START
        and rows[-1]['close_time_ms'] == END for rows in bars.values())
    summaries, all_checks, runs = [], {}, {}
    for target in (2, 3):
        result = simulate_portfolio(signals, bars, start_ms=START, end_ms=END,
            initial_equity=request['initial_equity'], fixed_risk_money=request['fixed_price_risk_money'],
            target_r=target, fee_rate=request['fee_rate_each_side'],
            slippage_fraction=request['adverse_slippage_each_side'],
            max_gross_leverage=request['max_gross_leverage'], funding_events=funding,
            funding_coverage_complete=True, instrument_specs=specs)
        completed, opened = result['trades'], result['open_positions']
        checks = dict(
            month_only=len(result['monthly']) == 1 and result['monthly'][0]['month'] == '2026-09',
            fresh_ten_thousand_start=result['initial_equity'] == 10000,
            exact_target_selected=result['policy']['target_r'] == target,
            all_signals_accounted=len(signals) == len(completed) + len(opened) + len(result['rejected_signals']),
            all_history_complete=result['all_market_coverage_complete'],
            funding_included=result['net_costs_complete'],
            fixed_price_risk_not_exceeded=all(p['initial_price_risk_money'] <= 100 + 1e-8 for p in completed + opened),
            entries_only_in_september=all(START <= p['entry_time_ms'] < END for p in completed + opened),
            balance_reconciles_cash_events=math.isclose(result['ending_balance'] - 10000,
                sum(e['cash_change'] for e in result['cash_events']), abs_tol=1e-7),
            equity_reconciles_closed_and_open_pnl=math.isclose(result['marked_pnl'],
                sum(p['net_pnl'] for p in completed) + sum(p['marked_net_pnl'] for p in opened), abs_tol=1e-7),
            win_rate_from_net_closed_trades=(result['net_win_rate'] is None if not completed else
                math.isclose(result['net_win_rate'], sum(p['net_pnl'] > 0 for p in completed) / len(completed))),
            no_actual_orders=result['automatic_order_execution_allowed'] is False)
        assert all(checks.values()), checks
        all_checks[f'{target}R'] = checks
        result.update(stop_variant='last_level_interaction', stop_rejections=rejected_stops,
            input_signal_count=len(signals), source_sha256=sources, latest_entries_rescanned=True)
        write(OUT / 'results' / f'last_level_interaction_{target}R.json', result)
        with (OUT / 'results' / f'last_level_interaction_{target}R_trades.csv').open('w', encoding='utf-8-sig', newline='') as stream:
            columns = ['symbol', 'direction', 'entry_time_ms', 'entry', 'stop', 'target', 'quantity',
                'initial_price_risk_money', 'exit_time_ms', 'exit', 'exit_reason', 'net_pnl',
                'entry_fee', 'exit_fee', 'funding_cashflow', 'signal_id']
            writer = csv.DictWriter(stream, fieldnames=columns, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(completed)
        summary = {k: result[k] for k in ('closed_trades', 'profitable_closed_trades',
            'losing_closed_trades', 'net_win_rate', 'ending_balance', 'ending_marked_equity',
            'marked_pnl', 'total_fees', 'estimated_funding_cashflow',
            'max_observed_drawdown_money', 'max_observed_drawdown_fraction', 'ambiguous_stop_target_minutes')}
        summary.update(target_r=target, return_percent=result['marked_pnl'] / 10000 * 100,
            closed_net_pnl=sum(p['net_pnl'] for p in completed), open_positions=len(opened),
            portfolio_rejected=len(result['rejected_signals']),
            rejection_reasons=dict(Counter(r['reason'] for r in result['rejected_signals'])),
            per_symbol=[dict(symbol=symbol, closed_trades=len(part := [p for p in completed if p['symbol'] == symbol]),
                wins=sum(p['net_pnl'] > 0 for p in part),
                net_win_rate=sum(p['net_pnl'] > 0 for p in part) / len(part) if part else None,
                closed_net_pnl=sum(p['net_pnl'] for p in part),
                marked_net_pnl=sum(p['net_pnl'] for p in part) + sum(p['marked_net_pnl'] for p in opened if p['symbol'] == symbol))
                for symbol in SYMBOLS])
        summaries.append(summary)
        runs[target] = result
        print(json.dumps({k: v for k, v in summary.items() if k != 'per_symbol'}, ensure_ascii=True), flush=True)
    ids = {target: {p['signal_id'] for p in result['trades'] + result['open_positions']}
        for target, result in runs.items()}
    admission = dict(common_admitted=len(ids[2] & ids[3]), only_2R_admitted=sorted(ids[2] - ids[3]),
        only_3R_admitted=sorted(ids[3] - ids[2]),
        portfolios_resimulated_from_same_signal_stream=True, old_completed_trades_not_relabelled=True)
    code = {f'knowledge_bot/{name}.py': sha(ROOT / f'knowledge_bot/{name}.py') for name in (
        'research_portfolio', 'research_portfolio_report', 'research_monthly_entries')}
    code[Path(__file__).relative_to(ROOT).as_posix()] = sha(Path(__file__))
    assert all(sha(ROOT / name) == digest for name, digest in sources.items())
    report = dict(schema='current_entries_september_2R_vs_3R_comparison_v1',
        created_utc=datetime.now(timezone.utc).isoformat(), author_request=request,
        period_utc=request['period_utc'], latest_entries_rescanned=True,
        signals=scan_summary, prepared_signal_count=len(signals), stop_rejected=len(rejected_stops),
        results=summaries, admission_comparison=admission, checks=all_checks,
        old_25_64_reference=dict(period=previous_report['period_utc'],
            profitable_closed_trades=previous_3r['profitable_closed_trades'],
            closed_trades=previous_3r['closed_trades'], net_win_rate=previous_3r['net_win_rate'],
            same_version_as_current=False, current_result_is_not_direct_old25_64_target_only_comparison=True),
        source_sha256=sources, code_sha256=code,
        actual_fills_or_profit_guaranteed=False, full_author_strategy_implemented=False,
        independent_blind_holdout=False, automatic_order_execution_allowed=False,
        limitations=[
            'Latest executable rules with frozen weights; manually reviewed individual examples do not supply an automatic policy selector or a complete premise registry.',
            'Default at_confirmation policy; source-bound manual after_full_H1_zone and direction/accumulation reviews are not fabricated for new dates.',
            'Same previously discovered causal pass levels and structural stop variant1; no fitting on September outcome.',
            'Fresh September account; August31 scenario emissions are consumed in warmup, but August positions are not carried into this account.',
            'Minute-open entries; subsequent M1 high/low for stop/target, conservative stop first when order ambiguous.',
            'Fee0.055percent and slippage0.01percent each side are unchanged assumptions; funding settlement uses the saved historical price proxy.',
            'Current saved instrument filters assumed historically applicable; leverage cap at entry, liquidation not simulated.',
            'End open positions marked, not included in success denominator, future exit fees excluded.',
            'Unresolved260 and307 fixes are not included; adhesion research was not reopened.'
        ])
    write(OUT / 'report.json', report)
    command = [sys.executable, '-B', '-m', 'unittest', 'tests.test_research_portfolio', 'tests.test_research_monthly_entries']
    with (OUT / 'portfolio_tests.log').open('w', encoding='utf-8') as log:
        proc = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=False)
    log_text = (OUT / 'portfolio_tests.log').read_text(encoding='utf-8')
    match = re.search(r'Ran (\d+) tests', log_text)
    write(OUT / 'portfolio_tests_verification.json', dict(command=command, exit_code=proc.returncode,
        run=int(match[1]) if match else None, result='OK' if proc.returncode == 0 else 'FAILED',
        log_sha256=sha(OUT / 'portfolio_tests.log'), runner_sha256=sha(Path(__file__))))
    if proc.returncode:
        print(log_text)
        raise SystemExit(proc.returncode)


if __name__ == '__main__':
    main()
