"""Apply the saved portfolio sizing convention to the XAUT fixed-price shadow signals."""
from datetime import datetime
from inspect import getfile
from pathlib import Path
from candidate_validation import HERE, TRAIN, read, digest
from december_selection import publish_record
from knowledge_bot.research_portfolio import simulate_portfolio


def main():
    source=HERE/'XAUT275_successful_entries.json'
    fixed=read(source)
    terms=TRAIN/'portfolio_sep_3r_current_20261014'/'request.json'
    policy=read(terms)
    minute=TRAIN.parent/fixed['M1']['file']
    assert digest(minute)==fixed['M1']['sha256']
    start,end=(int(datetime.fromisoformat(fixed[k]).timestamp()*1000) for k in ('utc_start','cutoff'))
    market=fixed['market']
    bars=[b for b in read(minute)['bars'] if start<=b['open_time_ms'] and b['close_time_ms']<=end]
    assert bars[0]['open_time_ms']==start and bars[-1]['close_time_ms']==end
    options=dict(initial_equity=policy['initial_equity'],fixed_risk_money=policy['fixed_price_risk_money'],
        target_r=fixed['target_R'],fee_rate=policy['fee_rate_each_side'],slippage_fraction=policy['adverse_slippage_each_side'],
        max_gross_leverage=policy['max_gross_leverage'])
    output={}
    for price in fixed['completed_prices']:
        runs={}
        for variant in price['counts']:
            proposals=[]
            missing=[]
            wanted={}
            for item in price['signals']:
                s=item['signal']
                result=item['exits'][variant]
                sid=s['utc']+'_'+s['direction']
                if result['result']=='no_causal_stop':
                    missing.append(sid)
                    continue
                entry,stop=s['entry'],result['stop']
                fill=entry*(1+(1 if s['direction']=='long' else -1)*options['slippage_fraction'])
                wanted[sid]=dict(entry=entry,stop=stop,
                    quoted_notional_without_slippage=entry*options['fixed_risk_money']/abs(entry-stop),
                    requested_notional=entry*options['fixed_risk_money']/abs(fill-stop),
                    fixed_price_outcome=result['result'])
                proposals.append(dict(symbol=market,observed_at_ms=s['observed_at_ms'],direction=s['direction'],
                    entry=entry,stop=stop,signal_id=sid,source_refs=[source.name,terms.name]))
            r=simulate_portfolio(proposals,{market:bars},start_ms=start,end_ms=end,**options)
            assert not r['open_positions'] and len(missing)+len(r['rejected_signals'])+len(r['trades'])==len(price['signals'])
            runs[variant]=dict(requested=wanted,missing_stop=missing,rejected=r['rejected_signals'],
                trades=[{k:t[k] for k in ('signal_id','exit_reason','entry','stop','target','quantity','entry_time_ms','exit_time_ms')} for t in r['trades']])
        output[str(price['price'])]=runs
    fees=options['fee_rate'];slip=options['slippage_fraction']
    assert fees==.00055 and slip==.0001
    publish_record(HERE/'XAUT275_fixed_risk_capacity.json',dict(inputs=options,
        comparison='Separate hypothetical accounts for each fixed price and stop, with the historical fee and slippage assumptions. Continuous quantity; funding and exchange lot limits omitted. Evaluates capacity and exits only.',
        input_hashes={p.name:digest(p) for p in (source,minute,terms,Path(getfile(simulate_portfolio)),Path(__file__))},results=output))
    for q,r in output.items():
        print(q,[(v,[t['exit_reason'] for t in run['trades']],[j['reason'] for j in run['rejected']]) for v,run in r.items()],flush=True)

if __name__=='__main__':
    main()
