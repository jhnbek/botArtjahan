"""Compare historical entries after both NEAR mirror price pairs had been observed, before scenario 222."""
from btc_may_neighbor_entries import compare, inputs
from btc_may_neighbor_capacity import main as simulate_accounts
from decimal import Decimal
from functools import reduce
from math import gcd
from pathlib import Path
from candidate_validation import HERE, TRAIN, digest, read
from december_selection import publish_record


def compare_stop_ticks():
    source=HERE/'NEAR222_fixed_price_utility.json'
    fixed=read(source)
    minute_ref=fixed['market_sources'][-1]
    minute=TRAIN.parent/minute_ref['file']
    assert digest(minute)==minute_ref['sha256']
    quotes={Decimal(str(row[k])) for row in read(minute)['bars'] for k in ('open','low','high','close')}
    exponent=max(-q.as_tuple().exponent for q in quotes)
    scale=10**exponent
    units=sorted(int(q*scale) for q in quotes)
    spacing=Decimal(reduce(gcd,(b-a for a,b in zip(units,units[1:]))))/Decimal(scale)
    assert spacing>0
    market=fixed['market']
    stock_tick=Decimal(read(inputs.data.STUDY/'level_tick_sources.json')['instruments'][market]['tick'])
    hours,daily=inputs.replay.hours(market)[0],inputs.replay.daily(market)[0]
    checks=[]
    for item in fixed['signals']:
        signal=item['signal']
        exits={}
        for variant in inputs.replay.STOP_VARIANTS:
            stop,_=inputs.dated_structural_stop(dict(market=market),signal,hours,daily,float(spacing),variant,{},False)
            result=inputs.replay.exit_for(signal,Decimal(str(stop)),market) if stop is not None else dict(result='no_causal_stop')
            exits[variant]=dict(saved={k:item['exits'][variant].get(k) for k in ('stop','result','known_utc')},
                                observed_spacing={k:result.get(k) for k in ('stop','result','known_utc')})
        checks.append(dict(price=signal['level'],utc=signal['utc'],exits=exits))
    publish_record(HERE/'NEAR222_stop_tick_sensitivity.json',dict(fixed_inputs=digest(source),minute_source=minute_ref,
        study=digest(Path(__file__)),stored_instrument_tick=str(stock_tick),observed_M1_price_increment=str(spacing),
        off_stored_grid_quotes=sum(q%stock_tick!=0 for q in quotes),distinct_OHLC_quotes=len(quotes),checks=checks,
        scope='The observed price increment provides a historical stop-buffer sensitivity check. It measures the archived price grid without assuming an exact exchange rule change date.'))



if __name__ == '__main__':
    compare(market='NEARUSDT',prices=(2.119,2.1184,2.183),start=inputs.stamp('2026-06-12'),
            end=inputs.stamp('2026-06-19'),key='NEARUSDT_2026-06-19',
            cycle_folder='NEAR222_entry_cycles',output_file='NEAR222_fixed_price_utility.json',
            scope='After the June 11 opposite mirror contact closed and before the June 19 scenario. The two prices inside one original blue band are sensitivity checks, never added together. The competitor receives identical eligibility.')
    simulate_accounts(prefix='NEAR222')
    compare_stop_ticks()
