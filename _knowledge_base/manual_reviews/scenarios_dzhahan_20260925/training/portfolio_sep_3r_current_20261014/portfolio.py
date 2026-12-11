"""Joint five-market account using newly scanned current-model signals."""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.research_monthly_entries import load_bars, SYMBOLS
from knowledge_bot.research_portfolio_report import structural_stop
from knowledge_bot.research_portfolio import simulate_portfolio
OLD=OUT.parent/'portfolio_aug_sep_2026'
START,END=1788220800000,1790812800000

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    source={}
    def read(p):
        source[p.relative_to(ROOT).as_posix()]=sha(p)
        return json.loads(p.read_text('utf8'))
    request=read(OUT/'request.json')
    for relative,checksum in request['runtime_sha256'].items(): assert sha(ROOT/relative)==checksum,relative
    assert read(OUT.parent/'ACTIVE_SCENARIO_MODEL.json')==request['active_model']
    manifest=read(OLD/'data_manifest.json')
    expected={x['file']:x['sha256'] for x in manifest['artifacts']}
    instruments=read(OLD/'data/instruments.json')['instruments']
    assert sha(OLD/'data/instruments.json')==expected['data/instruments.json']
    bars={}; funding=[]; signals=[]; rejected=[]; scans={}
    for symbol in SYMBOLS:
        data={i:load_bars(symbol,i) for i in ('1d','1h','1m')}
        for interval in data:
            rel=f'data/{symbol}_{interval}.json'; p=OLD/rel
            assert sha(p)==expected[rel]
            source[p.relative_to(ROOT).as_posix()]=sha(p)
        bars[symbol]=[b for b in data['1m'] if START<=b['open_time_ms']<END]
        assert len(bars[symbol])==43200
        scan=read(OUT/'signals'/f'{symbol}.json')
        assert scan['status']=='completed_offline_research_scan'
        assert (scan['start_ms'],scan['end_ms_exclusive'])==(START,END)
        assert scan['checks']['old_signal_lists_used'] is False
        assert all(v for k,v in scan['checks'].items() if k!='old_signal_lists_used')
        for rel,checksum in {**scan['source_sha256'],**scan['code_sha256']}.items():
            assert sha(ROOT/rel)==checksum,rel
            source[rel]=checksum
        scans[symbol]=dict(signals=len(scan['signals']),hourly_states=scan['counts']['hourly_states'],
            public_parity_checks=len(scan['public_predictor_parity']),families=scan['setup_counts'])
        for signal in scan['signals']:
            stop,evidence=structural_stop(signal,data['1h'],data['1d'],
                float(instruments[symbol]['priceFilter']['tickSize']),'last_level_interaction')
            assert all(at<=signal['observed_at_ms'] for at in evidence.get('anchor_known_times_ms',[]))
            if stop is None: rejected.append(dict(signal=signal,evidence=evidence))
            else: signals.append({**signal,'stop':stop,'stop_evidence':evidence})
        path=OLD/f'data/{symbol}_funding.json'; raw=read(path)
        assert sha(path)==expected[f'data/{symbol}_funding.json']
        assert raw['pagination_exhausted_for_requested_range'] and raw['requested_end_observed']
        assert raw['range_start_ms']<=START and raw['range_end_exclusive_ms']>=END
        for e in raw['events']:
            funding.append(dict(symbol=symbol,observed_at_ms=e['timestamp_ms'],rate=e['funding_rate'],
                price=e['price'],price_source=e['price_source'],price_observed_at_ms=e['price_observed_at_ms'],
                source_refs=[path.relative_to(ROOT).as_posix()]))
    signals.sort(key=lambda x:(x['observed_at_ms'],x['symbol'],x['signal_id']))
    write(OUT/'prepared.json',dict(signals=signals,rejected_stops=rejected))
    result=simulate_portfolio(signals,bars,start_ms=START,end_ms=END,initial_equity=10000,
        fixed_risk_money=100,target_r=3,fee_rate=request['fee_rate_each_side'],
        slippage_fraction=request['adverse_slippage_each_side'],max_gross_leverage=3,
        funding_events=funding,funding_coverage_complete=True,instrument_specs=instruments)
    trades,opened=result['trades'],result['open_positions']
    checks=dict(all_signals_accounted=len(signals)==len(trades)+len(opened)+len(result['rejected_signals']),
        history_complete=result['all_market_coverage_complete'],funding_included=result['net_costs_complete'],
        fixed_price_risk_not_exceeded=all(p['initial_price_risk_money']<=100+1e-8 for p in trades+opened),
        cash_reconciles=math.isclose(result['ending_balance']-10000,sum(e['cash_change'] for e in result['cash_events']),abs_tol=1e-7),
        equity_reconciles=math.isclose(result['marked_pnl'],sum(p['net_pnl'] for p in trades)+sum(p['marked_net_pnl'] for p in opened),abs_tol=1e-7),
        win_rate_reconciles=(result['net_win_rate'] is None if not trades else math.isclose(result['net_win_rate'],sum(p['net_pnl']>0 for p in trades)/len(trades))),
        all_entries_in_september=all(START<=p['entry_time_ms']<END for p in trades+opened),
        only_september=len(result['monthly'])==1 and result['monthly'][0]['month']=='2026-09',
        no_live_orders=result['automatic_order_execution_allowed'] is False)
    assert all(checks.values()),checks
    result.update(source_sha256=source,checks=checks,stop_variant='last_level_interaction',active_model=request['active_model'])
    write(OUT/'result_3R.json',result)
    columns=['symbol','direction','entry_time_ms','entry','stop','target','quantity','initial_price_risk_money',
        'exit_time_ms','exit','exit_reason','net_pnl','entry_fee','exit_fee','funding_cashflow','signal_id']
    with (OUT/'trades.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=columns,extrasaction='ignore');writer.writeheader();writer.writerows(trades)
    summary={k:result[k] for k in ('closed_trades','profitable_closed_trades','losing_closed_trades','net_win_rate',
        'ending_balance','ending_marked_equity','marked_pnl','total_fees','estimated_funding_cashflow',
        'max_observed_drawdown_money','max_observed_drawdown_fraction','ambiguous_stop_target_minutes')}
    summary.update(open_positions=len(opened),return_percent=result['marked_pnl']/100,
        target_exits=sum(p['exit_reason']=='target' for p in trades),exit_reasons=dict(Counter(p['exit_reason'] for p in trades)),
        stop_rejections=len(rejected),portfolio_rejections=len(result['rejected_signals']),
        rejection_reasons=dict(Counter(p['reason'] for p in result['rejected_signals'])),
        per_symbol=[dict(symbol=s,closed_trades=len(part:=[p for p in trades if p['symbol']==s]),
            wins=sum(p['net_pnl']>0 for p in part),win_rate=sum(p['net_pnl']>0 for p in part)/len(part) if part else None,
            closed_net_pnl=sum(p['net_pnl'] for p in part),open_positions=sum(p['symbol']==s for p in opened),
            marked_pnl=sum(p['net_pnl'] for p in part)+sum(p['marked_net_pnl'] for p in opened if p['symbol']==s)) for s in SYMBOLS])
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),request=request,summary=summary,checks=checks,
        signal_scans=scans,source_sha256=source,latest_runtime_used=True,full_author_strategy_complete=False,
        independent_blind_holdout=False,minute_open_entries=True,intraminute_stop_first_if_ambiguous=True,
        costs_are_estimates=True,unclosed_positions_excluded_from_win_rate=True,automatic_order_execution_allowed=False)
    write(OUT/'report.json',report)
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__': main()
