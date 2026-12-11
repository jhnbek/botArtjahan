"""Apply the user's saved portfolio terms separately to the two fixed May BTC lines."""
from collections import Counter
from datetime import datetime
from inspect import getfile
from pathlib import Path

from candidate_validation import HERE, TRAIN, digest, read
from december_selection import publish_record
from knowledge_bot.research_portfolio import simulate_portfolio


def main(admission='fixed', *, prefix='BTC_May20'):
    source = HERE / (prefix+'_fixed_price_utility.json')
    fixed = read(source)
    terms = TRAIN/'portfolio_sep_3r_current_20261014'/'request.json'
    policy = read(terms)
    start, end = [int(datetime.fromisoformat(fixed[k]).timestamp()*1000) for k in ('from_utc','cutoff_exclusive')]
    ref = fixed['market_sources'][-1]
    minute = TRAIN.parent / ref['file']
    assert '_1m_' in minute.name and digest(minute) == ref['sha256']
    bars = [r for r in read(minute)['bars'] if start <= r['open_time_ms'] and r['close_time_ms'] <= end]
    assert bars[0]['open_time_ms'] == start and bars[-1]['close_time_ms'] == end
    options = dict(initial_equity=policy['initial_equity'],fixed_risk_money=policy['fixed_price_risk_money'],
                   max_gross_leverage=policy['max_gross_leverage'],target_r=fixed['target_R'],
                   fee_rate=policy['fee_rate_each_side'],slippage_fraction=policy['adverse_slippage_each_side'])
    evidence = HERE / (prefix+'_native_permissions.json')
    granted = None
    if admission != 'fixed':
        selections = read(evidence)
        assert selections['finished'] == selections['planned'] and selections['fixed_price_cycle_source'] == digest(source)
        granted = {(row['level'],row['entry'],row['direction']) for row in selections['observations'] if row[admission]}
    results = {}
    for quote, variants in fixed['counts'].items():
        signals = [item for item in fixed['signals'] if item['signal']['level'] == float(quote)]
        unavailable = []
        if granted is not None:
            allowed = []
            for item in signals:
                s = item['signal']
                if (s['level'],s['utc'],s['direction']) in granted:
                    allowed.append(item)
                else:
                    unavailable.append(s['utc']+'_'+s['direction'])
            assert len(allowed)+len(unavailable)==len(signals)
            signals = allowed
        by_stop = {}
        for variant in variants:
            proposals, missing = [], []
            for item in signals:
                s, outcome = item['signal'], item['exits'][variant]
                name = s['utc'] + '_' + s['direction']
                if outcome['result'] == 'no_causal_stop':
                    missing.append(name)
                    continue
                proposals.append(dict(symbol=fixed['market'],observed_at_ms=s['observed_at_ms'],entry=s['entry'],
                    stop=outcome['stop'],direction=s['direction'],signal_id=name,source_refs=[source.name]))
            sim = simulate_portfolio(proposals,{fixed['market']:bars},start_ms=start,end_ms=end,**options)
            assert len(proposals) == len(sim['trades'])+len(sim['rejected_signals'])+len(sim['open_positions'])
            by_stop[variant] = {k:sim[k] for k in ('closed_trades','profitable_closed_trades','losing_closed_trades',
                'ending_balance','ending_marked_equity','total_fees','open_positions','rejected_signals','trades')}
            by_stop[variant]['not_selected_at_permission'] = unavailable
            by_stop[variant]['missing_structural_stop'] = missing
            by_stop[variant]['exits'] = Counter(t['exit_reason'] for t in sim['trades'])
        results[quote] = by_stop
    files = [source,terms,minute,Path(getfile(simulate_portfolio)),Path(__file__)]
    if granted is not None:
        files.append(evidence)
    output = prefix + '_' + admission + '_risk_capacity.json'
    publish_record(HERE/output,dict(terms=options,results=results,admission=admission,
        files={f.name:digest(f) for f in files},
        scope='Independent accounts per line and stop. Fixed uses all hypothetical signals. Working and public restrict signals before position sizing. Fees and slippage included; funding and exchange lot sizes omitted.'))
    print({q:{k:dict(r['exits']) for k,r in v.items()} for q,v in results.items()},flush=True)


if __name__ == '__main__':
    from argparse import ArgumentParser
    parser=ArgumentParser()
    parser.add_argument('--admission',choices=['fixed','working','public'],default='fixed')
    main(parser.parse_args().admission)
