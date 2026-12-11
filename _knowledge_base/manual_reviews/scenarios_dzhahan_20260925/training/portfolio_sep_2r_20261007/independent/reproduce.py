"""Independent reproduction of old 3R accounting and a 2R carry comparison.

All entry signals and structural stops remain the original research inputs.
Positions, admission limits, cash, commissions and funding are simulated anew.
The September comparison here carries August positions and equity forward.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from knowledge_bot.align_scenario_market import digest
from knowledge_bot.research_portfolio import simulate_portfolio
from knowledge_bot.research_portfolio_report import structural_stop


ROOT = Path.cwd()
BASE = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/portfolio_aug_sep_2026'
OUT = BASE.parent / 'portfolio_sep_2r_20261007/independent'
SYMBOLS = ('BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT')
START, SEPTEMBER, END = 1785542400000, 1788220800000, 1790812800000


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def compare_subset(actual, historical, path='result'):
    """The old report adds metadata and monthly win counts to engine output."""
    if isinstance(actual, dict):
        if not isinstance(historical, dict):
            raise ValueError('type_mismatch:' + path)
        for key, value in actual.items():
            compare_subset(value, historical[key], path + '.' + key)
    elif isinstance(actual, list):
        if not isinstance(historical, list) or len(actual) != len(historical):
            raise ValueError('length_mismatch:' + path)
        for i, (value, old) in enumerate(zip(actual, historical)):
            compare_subset(value, old, f'{path}[{i}]')
    elif actual != historical:
        raise ValueError(f'exact_reproduction_mismatch:{path}:{actual!r}:{historical!r}')


def month_of_trade(trade):
    stamp = trade['exit_interval_start_ms']
    if stamp is None:
        stamp = trade['exit_time_ms']
    return datetime.fromtimestamp(stamp / 1000, timezone.utc).strftime('%Y-%m')


def summary(result):
    keys = ('closed_trades', 'profitable_closed_trades', 'losing_closed_trades',
        'net_win_rate', 'ending_balance', 'ending_marked_equity', 'marked_pnl',
        'total_fees', 'estimated_funding_cashflow', 'max_observed_drawdown_money',
        'max_observed_drawdown_fraction', 'ambiguous_stop_target_minutes')
    value = {k: result[k] for k in keys}
    value.update(open_positions=len(result['open_positions']),
        rejected_signals=len(result['rejected_signals']),
        rejection_reasons=dict(Counter(r['reason'] for r in result['rejected_signals'])))
    monthly = []
    for month in result['monthly']:
        closed = [t for t in result['trades'] if month_of_trade(t) == month['month']]
        wins = sum(t['net_pnl'] > 0 for t in closed)
        monthly.append({**month, 'profitable_closed_trades': wins,
            'losing_closed_trades': sum(t['net_pnl'] < 0 for t in closed),
            'net_win_rate': wins / len(closed) if closed else None,
            'closed_trades_entered_before_month': sum(
                datetime.fromtimestamp(t['entry_time_ms'] / 1000, timezone.utc).strftime('%Y-%m') < month['month']
                for t in closed)})
    value['monthly'] = monthly
    return value


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    old_report = read(BASE / 'report.json')
    manifest = read(BASE / 'data_manifest.json')
    if digest(BASE / 'data_manifest.json') != old_report['source_manifest_sha256']:
        raise ValueError('historical_manifest_changed')
    source = {}
    for name in ('research_portfolio.py', 'research_portfolio_report.py'):
        path = ROOT / 'knowledge_bot' / name
        if digest(path) != old_report['source_sha256']['knowledge_bot/' + name]:
            raise ValueError('historical_portfolio_or_stop_code_changed:' + name)
        source[str(path.relative_to(ROOT))] = digest(path)
    for item in manifest['artifacts']:
        path = BASE / item['file']
        if digest(path) != item['sha256']:
            raise ValueError('manifest_market_source_changed:' + item['file'])
        source[str(path.relative_to(ROOT))] = item['sha256']
    required = ('report.json', 'data_manifest.json', 'prepared/last_level_interaction.json',
        'results/last_level_interaction_3R.json', 'revisions/research_monthly_entries_used_for_replay.py')
    for name in required:
        path = BASE / name
        source[str(path.relative_to(ROOT))] = digest(path)
    checkpoint = read(BASE.parent / 'TRAINING_STATE.json')
    verification_name = 'portfolio_aug_sep_2026/verification.json'
    if digest(BASE / 'verification.json') != checkpoint['artifacts_sha256'][verification_name]:
        raise ValueError('portfolio_verification_not_checkpoint_bound')
    portfolio_verification = read(BASE / 'verification.json')
    source[str((BASE / 'verification.json').relative_to(ROOT))] = digest(BASE / 'verification.json')
    for name in ('report.json', 'data_manifest.json', 'author_request.json',
                 'prepared/last_level_interaction.json', 'results/last_level_interaction_3R.json'):
        if digest(BASE / name) != portfolio_verification['artifacts_sha256'][name]:
            raise ValueError('portfolio_input_not_checkpoint_bound:' + name)
        source[str((BASE / name).relative_to(ROOT))] = digest(BASE / name)
    specs = read(BASE / 'data/instruments.json')['instruments']
    data = {s: {tf: read(BASE / 'data' / f'{s}_{tf}.json')['bars'] for tf in ('1d', '1h', '1m')}
        for s in SYMBOLS}
    prepared = read(BASE / 'prepared/last_level_interaction.json')
    raw_signals = {}
    for symbol in SYMBOLS:
        path = BASE / 'signals' / f'{symbol}.json'
        rel = str(path.relative_to(ROOT))
        if digest(path) != old_report['source_sha256'][rel]:
            raise ValueError('historical_signal_source_changed:' + symbol)
        source[rel] = digest(path)
        raw_signals.update({s['signal_id']: s for s in read(path)['signals']})
    if len(prepared['signals']) != 71 or len(raw_signals) != 71 or prepared['rejected']:
        raise ValueError('historical71signal_coverage_changed')
    for signal in prepared['signals']:
        raw = raw_signals[signal['signal_id']]
        symbol = signal['symbol']
        if any(signal[k] != v for k, v in raw.items() if k != 'source_refs'):
            raise ValueError('prepared_signal_content_changed')
        stop, evidence = structural_stop(raw, data[symbol]['1h'], data[symbol]['1d'],
            float(specs[symbol]['priceFilter']['tickSize']), 'last_level_interaction')
        if stop != signal['stop'] or evidence != signal['stop_evidence']:
            raise ValueError('structural_stop_reproduction_mismatch')
    funding = []
    for symbol in SYMBOLS:
        path = BASE / 'data' / f'{symbol}_funding.json'
        doc = read(path)
        if not doc['pagination_exhausted_for_requested_range'] or not doc['requested_end_observed']:
            raise ValueError('funding_coverage_unverified')
        rel = str(path.relative_to(ROOT))
        if digest(path) != old_report['source_sha256'][rel]:
            raise ValueError('historical_funding_source_changed')
        source[rel] = digest(path)
        for row in doc['events']:
            funding.append(dict(symbol=symbol, observed_at_ms=row['timestamp_ms'], rate=row['funding_rate'],
                price=row['price'], price_source=row['price_source'],
                price_observed_at_ms=row['price_observed_at_ms'], source_refs=[rel]))
    historical = read(BASE / 'results/last_level_interaction_3R.json')
    summaries = {}
    results = {}
    for target in (3, 2):
        print(f'Replaying August-September from all 71 original signals at {target}R.', flush=True)
        result = simulate_portfolio(prepared['signals'], {s: data[s]['1m'] for s in SYMBOLS},
            start_ms=START, end_ms=END, initial_equity=10000, fixed_risk_money=100,
            target_r=target, fee_rate=.00055, slippage_fraction=.0001, max_gross_leverage=3,
            funding_events=funding, funding_coverage_complete=True, instrument_specs=specs)
        if target == 3:
            compare_subset(result, historical)
            if (result['closed_trades'], result['profitable_closed_trades']) != (39, 10):
                raise ValueError('original25_64percent_not_reproduced')
        summaries[str(target)] = summary(result)
        results[target] = result
        write(f'aug_sep_{target}R.json', result)
        print(json.dumps({'target_r': target, 'summary': summaries[str(target)]}, indent=2), flush=True)
    for name, sha in source.items():
        if digest(ROOT / name) != sha:
            raise ValueError('source_changed_during_replay:' + name)
    sept = {target: next(m for m in details['monthly'] if m['month'] == '2026-09')
        for target, details in summaries.items()}
    admitted = {target: {p['signal_id'] for p in result['trades'] + result['open_positions']}
        for target, result in results.items()}
    report = dict(status='independent_original3R_exactly_reproduced_and2R_carry_recomputed',
        created_utc=datetime.now(timezone.utc).isoformat(),
        source_sha256=source, runner_sha256=digest(Path(__file__)),
        original3R_engine_result_exact_match=True,
        original_25_64percent=dict(period='2026-08-01/2026-10-01', target_r=3,
            stop_variant='last_level_interaction', closed=39, wins=10, net_win_rate=10/39),
        august_september=summaries, september_continued_from_august=sept,
        admitted_only_in2R=sorted(admitted[2] - admitted[3]),
        admitted_only_in3R=sorted(admitted[3] - admitted[2]),
        original_signals=71, original_signal_generation_frozen=True,
        original_closed_trades_reused_as_fixed_trade_list=False,
        positions_capital_fees_funding_resimulated=True,
        latest_retained_chop_or_daily_majority_predictor_used=False,
        independent_new_strategy_test=False, new_model_fitted=False,
        fresh_September_10000_scope=False,
        monthly_win_rate_uses_close_economic_interval_month=True,
        open_positions_are_not_counted_as_closed_wins=True,
        future_exit_cost_of_open_positions_not_charged=True)
    write('report.json', report)
    write('verification.json', dict(source_sha256=source,
        runner_sha256=digest(Path(__file__)), original3R_exact_match=True,
        stops_reproduced=71, source_files_unchanged=True,
        artifacts_sha256={name: digest(OUT / name) for name in ('aug_sep_3R.json', 'aug_sep_2R.json', 'report.json')}))
    print(json.dumps({'september_carry': sept, 'newly_admitted_2R': len(admitted[2] - admitted[3])}, indent=2), flush=True)


if __name__ == '__main__':
    main()
