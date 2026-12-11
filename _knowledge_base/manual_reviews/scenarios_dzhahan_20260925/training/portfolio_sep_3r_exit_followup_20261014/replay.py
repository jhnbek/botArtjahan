"""Replay the unchanged September signal cohort through observed October exits."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import math
import csv
import sys
from fetch_exit_windows import OUT,ROOT,BASE,START as OCTOBER,write
sys.path.insert(0,str(ROOT))
from knowledge_bot.research_monthly_entries import SYMBOLS,load_bars
from knowledge_bot.research_portfolio import simulate_portfolio

OLD=OUT.parent/'portfolio_aug_sep_2026'
SEPTEMBER=1788220800000
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()

def main():
    sources={}
    def read(p):
        sources[p.relative_to(ROOT).as_posix()]=sha(p)
        return json.loads(p.read_text('utf8'))
    base=read(BASE/'result_3R.json'); request=read(BASE/'request.json'); windows=read(OUT/'exit_windows.json')
    assert sha(BASE/'result_3R.json')==windows['base_result_sha256']
    for rel,digest in request['runtime_sha256'].items():assert sha(ROOT/rel)==digest,rel
    frozen=read(BASE/'final_manifest.json')
    assert all(sha(BASE/rel)==digest for rel,digest in frozen['artifacts'].items())
    prepared=read(BASE/'prepared.json')['signals']; end=windows['replay_end_ms']
    assert all(SEPTEMBER<=p['observed_at_ms']<OCTOBER for p in prepared)
    bars={}; funding=[]
    for symbol in SYMBOLS:
        past=read(OLD/f'data/{symbol}_1m.json')
        extension=read(OUT/f'data/{symbol}_1m.json')
        assert past['coverage_complete'] and extension['coverage_complete']
        bars[symbol]=[b for b in past['bars'] if SEPTEMBER<=b['open_time_ms']<OCTOBER]+extension['bars']
        rows=bars[symbol]
        assert rows[0]['open_time_ms']==SEPTEMBER and rows[-1]['close_time_ms']==end
        assert all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(rows,rows[1:]))
        for path in (OLD/f'data/{symbol}_funding.json',OUT/f'data/{symbol}_funding.json'):
            data=read(path)
            assert data['pagination_exhausted_for_requested_range'] and data['requested_end_observed']
            for e in data['events']:
                funding.append(dict(symbol=symbol,observed_at_ms=e['timestamp_ms'],rate=e['funding_rate'],
                    price=e['price'],price_source=e['price_source'],price_observed_at_ms=e['price_observed_at_ms'],
                    source_refs=[path.relative_to(ROOT).as_posix()]))
    assert len({(x['symbol'],x['observed_at_ms']) for x in funding})==len(funding)
    instruments=read(OLD/'data/instruments.json')['instruments']
    result=simulate_portfolio(prepared,bars,start_ms=SEPTEMBER,end_ms=end,initial_equity=10000,
        fixed_risk_money=100,target_r=3,fee_rate=request['fee_rate_each_side'],
        slippage_fraction=request['adverse_slippage_each_side'],max_gross_leverage=3,
        funding_events=funding,funding_coverage_complete=True,instrument_specs=instruments)
    old_ids={x['signal_id'] for x in base['trades']+base['open_positions']}
    new_ids={x['signal_id'] for x in result['trades']+result['open_positions']}
    assert old_ids==new_ids and result['rejected_signals']==base['rejected_signals']
    keyed={x['signal_id']:x for x in result['trades']}
    assert all(keyed[p['signal_id']]==p for p in base['trades'])
    oct_exits=[]
    for p in base['open_positions']:
        new=keyed[p['signal_id']]
        for k in ('entry_time_ms','entry','quoted_entry','stop','target','quantity','entry_fee','initial_price_risk_money'):
            assert new[k]==p[k],(p['symbol'],k)
        oct_exits.append(dict(symbol=new['symbol'],direction=new['direction'],entry_utc=utc(new['entry_time_ms']),
            exit_minute_start_utc=utc(new['exit_interval_start_ms']) if new['exit_interval_start_ms'] is not None else None,
            exit_known_at_utc=utc(new['exit_time_ms']),exit_reason=new['exit_reason'],
            entry=new['entry'],stop=new['stop'],target=new['target'],exit=new['exit'],net_pnl=new['net_pnl'],
            entry_fee=new['entry_fee'],exit_fee=new['exit_fee'],funding_cashflow=new['funding_cashflow']))
    for p in result['trades']:
        sign=1 if p['direction']=='long' else -1
        net=sign*(p['exit']-p['entry'])*p['quantity']-p['entry_fee']-p['exit_fee']+p['funding_cashflow']
        assert math.isclose(net,p['net_pnl'],abs_tol=1e-7)
    assert not result['open_positions']
    assert result['all_market_coverage_complete'] and result['net_costs_complete']
    assert math.isclose(result['ending_balance'],10000+sum(p['net_pnl'] for p in result['trades']),abs_tol=1e-7)
    result.update(source_sha256=sources,September_entries_only=True,unchanged_entries_and_stops=True)
    write(OUT/'result_3R_closed_cohort.json',result)
    summary={k:result[k] for k in ('closed_trades','profitable_closed_trades','losing_closed_trades','net_win_rate',
        'ending_balance','ending_marked_equity','marked_pnl','total_fees','estimated_funding_cashflow',
        'max_observed_drawdown_money','max_observed_drawdown_fraction','ambiguous_stop_target_minutes')}
    summary.update(return_percent=result['marked_pnl']/100,open_positions=0,october_exits=oct_exits,
        per_symbol=[dict(symbol=s,closed_trades=len(part:=[x for x in result['trades'] if x['symbol']==s]),
            wins=sum(x['net_pnl']>0 for x in part),net_pnl=sum(x['net_pnl'] for x in part)) for s in SYMBOLS])
    write(OUT/'report.json',dict(summary=summary,entry_period_utc=['2026-09-01T00:00:00Z','2026-10-01T00:00:00Z'],
        follow_through_end_utc=utc(end),new_October_entries=False,all_September_positions_closed=True,
        initial_deposit=10000,fixed_price_risk_money=100,target_r=3,gross_leverage_cap=3,
        source_sha256=sources,checks=dict(original_12_closed_trades_identical=True,all_14_admissions_identical=True,
        original_open_positions_entries_stops_targets_quantities_unchanged=True,all_5_market_histories_contiguous=True,
        no_duplicate_funding=True,independent_trade_pnl_recomputed=True,ending_balance_reconciles=True),
        full_author_strategy_complete=False,automatic_order_execution_allowed=False))
    with (OUT/'trades.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['symbol','direction','entry_time_ms','entry','stop','target','quantity','exit_time_ms','exit','exit_reason','net_pnl','entry_fee','exit_fee','funding_cashflow','signal_id']
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(result['trades'])
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':main()
