"""Attach auditable structural stops and run the four requested experiments."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
import json
import csv

from .research_monthly_entries import OUT, ROOT, SYMBOLS, START, END, DAY, HOUR, digest, load_bars, write

STOP_VARIANTS=('last_level_interaction','confirmation_or_last_H1')


def structural_stop(signal, hourly, daily, tick_size, variant):
    """Only already closed candles may anchor a stop; no automatic fallback."""
    if variant not in STOP_VARIANTS or tick_size<=0:
        raise ValueError('invalid_stop_variant_or_tick')
    at=signal['observed_at_ms']; side=signal['direction']; sign=1 if side=='long' else -1
    h=[b for b in hourly if b['close_time_ms']<=at]
    d=[b for b in daily if b['close_time_ms']<=signal['permission_ms']]
    condition=signal.get('condition') or {}
    trigger=condition.get('trigger')
    full_hour_triggers = (
        'full_closed_H1', 'full_closed_H1_ending_chop', 'full_closed_H1_ending_pre_D1_chop',
        'observed_return_after_full_H1', 'observed_zone_after_closed_full_H1',
    )
    is_confirmation = trigger in full_hour_triggers or signal['setup'] == 'full_bar_confirmation'
    is_atr = trigger in (
        'observed_one_H1_ATR', 'observed_one_H1_ATR_after_chop', 'observed_one_H1_ATR_after_breakout',
        'observed_one_H1_ATR_in_retained_D1_chop', 'observed_one_H1_ATR_after_reviewed_LP_failure',
    )
    anchors=[]
    if signal['setup']=='daily_false_breakout' and not (is_confirmation or is_atr):
        two_bar=any(e['code']=='false_breakout_two_bar' for e in condition.get('daily_lp_evidence',[]))
        anchors=d[-(2 if two_bar else 1):]
        reason='closed_D1_false_breakout_extreme'
    elif variant=='confirmation_or_last_H1' and is_confirmation:
        known=condition.get('confirmation_known_at_ms') or condition.get('full_H1_known_at_ms')
        anchors=[b for b in h if b['close_time_ms']==known]
        reason='closed_confirming_H1_extreme'
    elif variant=='confirmation_or_last_H1' and is_atr:
        anchors=h[-1:]
        reason='last_closed_H1_before_observed_ATR'
    else:
        anchors=[b for b in h if b['low']<=signal['level']<=b['high']][-1:]
        reason='last_closed_H1_interacting_with_level'
    if not anchors:
        return None,dict(reason='no_causal_structural_stop_anchor',requested_anchor=reason)
    extreme=min(b['low'] for b in anchors) if side=='long' else max(b['high'] for b in anchors)
    tick=Decimal(str(tick_size)); raw=Decimal(str(extreme))
    rounding=ROUND_FLOOR if side=='long' else ROUND_CEILING
    stop=float((raw/tick).to_integral_value(rounding=rounding)*tick-sign*tick)
    evidence=dict(reason=reason,anchor_open_times_ms=[b['open_time_ms'] for b in anchors],
                  anchor_known_times_ms=[b['close_time_ms'] for b in anchors],
                  extreme=extreme,tick_size=tick_size,buffer_ticks=1,stop=stop,
                  historical_tick_size_assumed_current=True,variant=variant)
    if stop<=0 or sign*(signal['entry']-stop)<=0:
        return None,{**evidence,'rejection':'structural_stop_not_adverse_to_entry'}
    return stop,evidence


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only',action='store_true')
    args=parser.parse_args()
    data={s:{i:load_bars(s,i) for i in ('1d','1h','1m')} for s in SYMBOLS}
    instruments=json.loads((OUT/'data/instruments.json').read_text(encoding='utf-8'))
    # Keep the raw Bybit priceFilter/lotSizeFilter in the source file.
    specs=instruments['instruments']
    sources={str(p.relative_to(ROOT)):digest(p) for p in (OUT/'signals').glob('*.json')}
    sources.update({str(OUT.joinpath('data/instruments.json').relative_to(ROOT)):digest(OUT/'data/instruments.json')})
    for variant in STOP_VARIANTS:
        signals=[]; rejected=[]
        for symbol in SYMBOLS:
            ticks=float(specs[symbol]['priceFilter']['tickSize'])
            original=json.loads((OUT/'signals'/f'{symbol}.json').read_text(encoding='utf-8'))['signals']
            for signal in original:
                stop,evidence=structural_stop(signal,data[symbol]['1h'],data[symbol]['1d'],ticks,variant)
                if stop is None:
                    rejected.append(dict(signal_id=signal['signal_id'],symbol=symbol,
                        observed_at_ms=signal['observed_at_ms'],evidence=evidence))
                else:
                    signals.append({**signal,'stop':stop,'stop_evidence':evidence,
                                    'source_refs':signal['source_refs']+[str(OUT.joinpath('author_request.json').relative_to(ROOT))]})
        signals.sort(key=lambda x:(x['observed_at_ms'],x['symbol'],x['signal_id']))
        write(OUT/'prepared'/f'{variant}.json',dict(signals=signals,rejected=rejected,source_sha256=sources))
    if args.prepare_only:
        return
    from .research_portfolio import simulate_portfolio
    funding=[]
    for symbol in SYMBOLS:
        path=OUT/'data'/f'{symbol}_funding.json'
        document=json.loads(path.read_text(encoding='utf-8'))
        if not document['pagination_exhausted_for_requested_range'] or not document['requested_end_observed']:
            raise ValueError('funding_range_not_verified')
        sources[str(path.relative_to(ROOT))]=digest(path)
        for event in document['events']:
            funding.append(dict(symbol=symbol,observed_at_ms=event['timestamp_ms'],rate=event['funding_rate'],
                price=event['price'],price_source=event['price_source'],
                price_observed_at_ms=event['price_observed_at_ms'],source_refs=[str(path.relative_to(ROOT))]))
    for name in ('research_monthly_entries.py','research_portfolio.py','research_portfolio_report.py',
                 'scenario_prior_atr_chop.py','scenario_entry_execution.py','unified_setup_pipeline.py',
                 'daily_false_breakout_pipeline.py'):
        sources['knowledge_bot/'+name]=digest(ROOT/'knowledge_bot'/name)
    sources[str(OUT.parent.joinpath('unified_setup_candidate/model.json').relative_to(ROOT))]=digest(OUT.parent/'unified_setup_candidate/model.json')
    summaries=[]
    for variant in STOP_VARIANTS:
        prepared=json.loads((OUT/'prepared'/f'{variant}.json').read_text(encoding='utf-8'))
        for target in (3,4):
            result=simulate_portfolio(prepared['signals'],{s:data[s]['1m'] for s in SYMBOLS},
                start_ms=START,end_ms=END,initial_equity=10000,fixed_risk_money=100,
                target_r=target,fee_rate=.00055,slippage_fraction=.0001,max_gross_leverage=3,
                funding_events=funding,funding_coverage_complete=True,instrument_specs=specs)
            name=f'{variant}_{target}R'
            result.update(stop_variant=variant,source_sha256=sources,stop_rejections=prepared['rejected'],
                          author_request_sha256=digest(OUT/'author_request.json'))
            for month in result['monthly']:
                closed=[x for x in result['trades'] if datetime.fromtimestamp(
                    (x['exit_interval_start_ms'] if x['exit_interval_start_ms'] is not None else x['exit_time_ms'])/1000,
                    timezone.utc).strftime('%Y-%m')==month['month']]
                month.update(profitable_closed_trades=sum(x['net_pnl']>0 for x in closed),
                             losing_closed_trades=sum(x['net_pnl']<0 for x in closed),
                             net_win_rate=sum(x['net_pnl']>0 for x in closed)/len(closed) if closed else None)
            result['per_symbol']=[]
            for symbol in SYMBOLS:
                closed=[x for x in result['trades'] if x['symbol']==symbol]
                opened=[x for x in result['open_positions'] if x['symbol']==symbol]
                result['per_symbol'].append(dict(symbol=symbol,closed_trades=len(closed),
                    wins=sum(x['net_pnl']>0 for x in closed),
                    win_rate=sum(x['net_pnl']>0 for x in closed)/len(closed) if closed else None,
                    closed_net_pnl=sum(x['net_pnl'] for x in closed),open_positions=len(opened),
                    marked_pnl=sum(x['net_pnl'] for x in closed)+sum(x['marked_net_pnl'] for x in opened)))
            write(OUT/'results'/f'{name}.json',result)
            columns=('symbol','direction','entry_time_ms','entry','stop','target','quantity',
                     'initial_price_risk_money','exit_time_ms','exit','exit_reason','net_pnl','entry_fee','exit_fee','funding_cashflow')
            with (OUT/'results'/f'{name}_trades.csv').open('w',newline='',encoding='utf-8-sig') as stream:
                writer=csv.DictWriter(stream,fieldnames=columns,extrasaction='ignore');writer.writeheader();writer.writerows(result['trades'])
            summary={k:result[k] for k in ('closed_trades','profitable_closed_trades','losing_closed_trades','net_win_rate',
                'ending_balance','ending_marked_equity','marked_pnl','total_fees','estimated_funding_cashflow',
                'max_observed_drawdown_money','max_observed_drawdown_fraction','ambiguous_stop_target_minutes','monthly','per_symbol')}
            summary.update(name=name,stop_variant=variant,target_r=target,open_positions=len(result['open_positions']),
                stop_rejected=len(prepared['rejected']),portfolio_rejected=len(result['rejected_signals']),
                rejection_reasons=dict(Counter(x['reason'] for x in result['rejected_signals'])))
            summaries.append(summary)
            print(json.dumps({k:v for k,v in summary.items() if k not in ('monthly','per_symbol')},indent=2),flush=True)
    report=dict(status='completed_exploratory_current_candidate_replay',created_utc=datetime.now(timezone.utc).isoformat(),
        period_utc=['2026-08-01T00:00:00Z','2026-10-01T00:00:00Z'],symbols=list(SYMBOLS),initial_equity=10000,
        fixed_risk_money=100,max_gross_leverage=3,results=summaries,source_sha256=sources,
        source_manifest_sha256=digest(OUT/'data_manifest.json'),levels_source_sha256=digest(OUT/'level_run_sources.json'),
        author_request_sha256=digest(OUT/'author_request.json'),
        latest_curated_case_utc='2026-07-10T00:00:00Z',curated_cases_in_test_period=0,
        weights_retrained=False,automatic_orders=False,overall_training_goal_complete=False,
        independent_blind_evaluation=False,
        limitations=[
            'Current research execution candidate and current automatic level selector; the complete author strategy is not finished.',
            'Level methodology was developed in September 2026; zero curated August/September cases does not establish a blind holdout.',
            'Only pass levels discovered before signal D1 are used; one setup per level/side/day and one position per symbol.',
            'Rejected first signals do not retry later in the same daily cycle; no unspecified reentry or discretionary alternative is inferred.',
            'Minute-open entry sampling can miss transient intraminute touches; stop/target ordering within minute uses stop first.',
            'Fee .055 percent and adverse slippage .01 percent per side are assumptions, not historical account fill records.',
            'Funding rates are actual; valuation uses mark-hour open as an approximation to exchange settlement mark.',
            'Current tick/quantity filters are assumed applicable historically; no liquidation simulation; leverage cap applies at entry.',
            'Stop risk is at most $100 after quantity-step rounding, before fees and adverse stop slippage.',
            'Open end-of-period positions are marked separately, excluding future exit fees; drawdown is observed at minute boundaries.',
            'First level discovery on July31 has one fewer day than the nominal 18 calendar months because history starts February1.'
        ])
    write(OUT/'report.json',report)


if __name__=='__main__': main()
