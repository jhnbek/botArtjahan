"""Paired historical opportunities on three fixed D1 levels, using only observations before the dated comparison."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import virtual_entries as replay_inputs
from virtual_entries import replay, data, dated_structural_stop, read, stamp, utc, digest, HERE, REVIEW
from december_selection import publish_record

PRICES = (85007.7, 85211.1, 86113.6)
MARKET = 'BTCUSDT'
FIRST = stamp('2025-12-03')
END = stamp('2026-01-14')

def main():
    replay_inputs.MARKET = MARKET
    replay_inputs.PRICES = PRICES
    replay_inputs.FIRST, replay_inputs.END = FIRST, END
    replay_inputs.RUNS = HERE/'BTC_Jan14_trade_cycles'
    replay_inputs.setup()
    clocks, windows = replay_inputs.jobs()
    minute_spans = data.inventory()[MARKET,'1m']
    assert all(replay_inputs.covers(a,b,minute_spans) for a,b in windows)
    for job in clocks:
        replay.run(job)
    by_event = {}
    files = {}
    for job in clocks:
        file = replay.path_for(job)
        record = read(file)
        assert (record['market'],record['level'],record['permission']) == job
        files[file.name] = digest(file)
        signal = record['first_signal']
        if signal:
            assert FIRST <= signal['observed_at_ms'] < END
            identity = (signal['level'],signal['observed_at_ms'],signal['direction'],signal['entry'])
            by_event.setdefault(identity,signal)
    specs = read(data.STUDY/'level_tick_sources.json')['instruments'][MARKET]
    hours, daily = replay.hours(MARKET)[0], replay.daily(MARKET)[0]
    assert hours[-1]['close_time_ms'] == END and daily[-1]['close_time_ms'] == END
    rows = []
    for _,signal in sorted(by_event.items()):
        exits = {}
        for variant in replay.STOP_VARIANTS:
            stop,proof = dated_structural_stop(dict(market=MARKET),signal,hours,daily,float(specs['tick']),variant,{},False)
            exit_record = replay.exit_for(signal,Decimal(str(stop)),MARKET) if stop is not None else dict(result='no_causal_stop')
            assert not exit_record.get('known_utc') or stamp(exit_record['known_utc']) <= END
            exits[variant] = {**exit_record,'stop_proof':proof}
        rows.append(dict(signal=signal,exits=exits))
    prior_path = REVIEW/'entry_results.json'
    old = {(r['signal']['utc'],r['signal']['direction'],r['signal']['entry']):r for r in read(prior_path)['signals']
           if r['signal']['market']==MARKET and r['signal']['level']==85211.1 and FIRST<=r['signal']['observed_at_ms']<END}
    benchmark = {k:r for r in rows if r['signal']['level']==85211.1
                 for k in [(r['signal']['utc'],r['signal']['direction'],r['signal']['entry'])]}
    assert benchmark.keys()==old.keys()
    for k,r in old.items():
        for variant,e in r['exits'].items():
            result = e['result'] if not e.get('known_utc') or stamp(e['known_utc'])<=END else 'open'
            assert benchmark[k]['exits'][variant]['result']==result
    counts = {str(price):{v:Counter(r['exits'][v]['result'] for r in rows if r['signal']['level']==price)
                          for v in replay.STOP_VARIANTS} for price in PRICES}
    publish_record(HERE/'BTC_Jan14_level_utility.json',dict(
        market=MARKET,prices=PRICES,from_utc=utc(FIRST),cutoff_exclusive=utc(END),cycles=len(clocks),
        minute_days=len(windows),counts=counts,signals=rows,cycle_files=files,
        reference_sha256=digest(prior_path),reference_signals_reproduced=len(benchmark),
        version=digest(Path(__file__)),target_R=3,
        interpretation='Equal hypothetical eligibility for three preselected D1 prices. Signals only assess historical utility, and are not inputs to level formation. Multiple levels may describe the same underlying move.'))
    print('cycles',len(clocks),'prior signals reproduced',len(benchmark),counts,flush=True)

if __name__=='__main__':
    main()
