"""Count comparable pre-May-20 entry opportunities for the two BTC prices being reviewed."""
from collections import Counter
from decimal import Decimal
from pathlib import Path

import virtual_entries as inputs
from candidate_validation import HERE, digest, market_input, read
from december_selection import publish_record

MARKET = 'BTCUSDT'
PRICES = (92757.6, 94000.0)
START = inputs.stamp('2025-04-23')
END = inputs.stamp('2025-05-20')


def compare(*, market, prices, start, end, key, cycle_folder, output_file, scope):
    daily, clock, _, daily_refs = market_input(key)
    assert clock == end
    inputs.MARKET, inputs.PRICES = market, prices
    inputs.FIRST, inputs.END = start, end
    inputs.RUNS = HERE / cycle_folder
    inputs.daily_sources = lambda symbol: (daily, daily_refs)
    inputs.setup()
    replay = inputs.replay
    hourly, hour_ref = inputs.data.history(market, '1h', start - 31 * inputs.DAY, end)
    minute_start = start - inputs.MINUTE
    minutes, minute_ref = inputs.data.history(market, '1m', minute_start, end)
    assert len(minutes) == (end-minute_start) // inputs.MINUTE
    hourly_index = hourly, [r['close_time_ms'] for r in hourly], {r['open_time_ms']:r for r in hourly}, hour_ref
    def bounded(symbol, timeframe, begin, until):
        assert symbol == market and timeframe == '1m' and minute_start <= begin < until <= end
        rows = minutes[(begin-minute_start)//inputs.MINUTE:(until-minute_start)//inputs.MINUTE]
        assert rows[0]['open_time_ms'] == begin and rows[-1]['close_time_ms'] == until
        return rows, minute_ref

    replay.hours = lambda symbol: hourly_index
    replay.history = bounded
    clocks, windows = inputs.jobs()
    receipts, signals = {}, {}
    for job in clocks:
        replay.run(job)
        file = replay.path_for(job)
        record = read(file)
        assert (record['market'],record['level'],record['permission']) == job
        assert hour_ref in record['sources'] and all(ref in record['sources'] for ref in daily_refs)
        if record['checked_in_band']:
            assert minute_ref in record['sources']
        receipts[file.name] = digest(file)
        s = record['first_signal']
        if s:
            assert start <= s['observed_at_ms'] < end
            signals.setdefault((s['level'],s['observed_at_ms'],s['direction'],s['entry']),s)
    tick = read(inputs.data.STUDY / 'level_tick_sources.json')['instruments'][market]['tick']
    outcomes = []
    for _, signal in sorted(signals.items()):
        exits = {}
        for variant in replay.STOP_VARIANTS:
            stop, proof = inputs.dated_structural_stop(dict(market=market),signal,hourly,daily,float(tick),variant,{},False)
            exit_record = replay.exit_for(signal,Decimal(str(stop)),market) if stop is not None else dict(result='no_causal_stop')
            assert not exit_record.get('known_utc') or inputs.stamp(exit_record['known_utc']) <= end
            exits[variant] = {**exit_record,'stop_proof':proof}
        outcomes.append(dict(signal=signal, exits=exits))
    counts = {str(price):{variant:Counter(r['exits'][variant]['result'] for r in outcomes if r['signal']['level']==price)
                          for variant in replay.STOP_VARIANTS} for price in prices}
    publish_record(HERE / output_file,dict(
        market=market,prices=prices,from_utc=inputs.utc(start),cutoff_exclusive=inputs.utc(end),
        target_R=3,cycles=len(clocks),minute_dates=len(windows),counts=counts,signals=outcomes,cycle_receipts=receipts,
        market_sources=[*daily_refs,hour_ref,minute_ref],study=digest(Path(__file__)),
        scope=scope))
    print('cycles',len(clocks),'distinct signals',len(outcomes),counts,flush=True)


def main():
    compare(market=MARKET,prices=PRICES,start=START,end=END,key='BTCUSDT_2025-05-20',
            cycle_folder='BTC_May20_entry_cycles',output_file='BTC_May20_fixed_price_utility.json',
            scope='Fixed historical prices with identical eligibility, starting after the April 22 daily anchor closed. Fixed-price outcomes can inform the author comparison but do not grant trading permission.')


if __name__ == '__main__':
    main()
