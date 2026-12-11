"""Forward barrier check on the first actual model signal on each local-line D1 cycle."""
from collections import Counter, defaultdict
from decimal import Decimal
from entry_cases import HERE, DAY, HOUR, MINUTE, market_range, inputs, read, save, utc


def dec(value):
    return Decimal(str(value))


def barrier(bar, stop, target, side):
    low, high = dec(bar['low']), dec(bar['high'])
    stopped = low <= stop if side == 'long' else high >= stop
    reached = high >= target if side == 'long' else low <= target
    if stopped and reached:
        return 'intrabar_order_unknown'
    if stopped:
        return 'stop'
    if reached:
        return 'target'
    return None


def resolve(bar, step, stop, target, side, symbol, sources):
    result = barrier(bar, stop, target, side)
    if not result:
        return None
    at = bar['open_time_ms']
    if result == 'intrabar_order_unknown' and step > MINUTE:
        subdivision, interval = (HOUR, '1h') if step == DAY else (MINUTE, '1m')
        finer, ref = market_range(symbol, interval, at, at+step)
        sources[ref['file']] = ref['sha256']
        assert min(row['low'] for row in finer) == bar['low'] and max(row['high'] for row in finer) == bar['high']
        for smaller in finer:
            first = resolve(smaller, subdivision, stop, target, side, symbol, sources)
            if first:
                return first
        raise AssertionError('The finer interval failed to reproduce the outer barrier.')
    return dict(result=result, interval_open_utc=utc(at), interval_end_exclusive_utc=utc(at+step),
                resolution_minutes=step//MINUTE, bar_low=bar['low'], bar_high=bar['high'])


def follow(job, signal, stop, multiple, daily, minutes, sources):
    entry = dec(signal['entry'])
    target = entry + multiple*(entry-stop)
    side = signal['direction']
    assert (stop < entry < target) if side == 'long' else (target < entry < stop)
    at = signal['observed_at_ms']
    assert job['start'] <= at < job['end']
    cursor = at
    def advance(rows, step):
        nonlocal cursor
        for row in rows:
            assert row['open_time_ms'] == cursor
            cursor += step
            touched = resolve(row, step, stop, target, side, job['market'], sources)
            if touched:
                return touched
        return None
    result = advance([b for b in minutes if b['open_time_ms'] >= at], MINUTE)
    if result is None and cursor % DAY:
        remaining, ref = market_range(job['market'], '1h', cursor, (cursor//DAY+1)*DAY)
        sources[ref['file']] = ref['sha256']
        result = advance(remaining, HOUR)
    if result is None:
        result = advance([b for b in daily if b['open_time_ms'] >= cursor], DAY)
    if result is None:
        result = dict(result='still_open_at_source_end', checked_until_exclusive_utc=utc(cursor))
    return dict(entry=float(entry), stop=float(stop), target=float(target), R=multiple, **result)


def main():
    from knowledge_bot.research_portfolio_report import STOP_VARIANTS
    from level_entry_summary import dated_structural_stop
    specs = read(HERE/'level_tick_sources.json')['instruments']
    plan = read(HERE/'entry_plan.json')['jobs']
    episodes, counts = [], defaultdict(Counter)
    for job in (j for j in plan if j['local']):
        row = read(HERE/'entries'/(job['key']+'.json'))
        assert row['job'] == job
        daily, hourly, minutes, refs = inputs(job)
        assert refs == row['sources']
        sources = {r['file']:r['sha256'] for r in refs.values()}
        signal = row['first_signal']
        record = dict(key=job['key'], level=job['level'], role=job['role'], D1_LP_direction=job['side'],
                      first_signal=signal, stop_evidence={}, original_cached_stops=row['stops'], outcomes={}, sources=sources)
        counts[job['role']]['D1_cycles'] += 1
        counts[job['role']]['first_signals'] += signal is not None
        if signal:
            for variant in STOP_VARIANTS:
                stop, evidence = dated_structural_stop(job,signal,hourly,daily,float(specs[job['market']]['tick']),
                                                       variant,sources,False)
                record['stop_evidence'][variant] = dict(stop=stop,source=evidence)
                outcomes = [] if stop is None else [follow(job,signal,dec(stop),rr,daily,minutes,sources) for rr in (2,3)]
                record['outcomes'][variant] = outcomes
                for out in outcomes:
                    counts[job['role']][f"{variant}_{out['R']}R_{out['result']}"] += 1
        episodes.append(record)
    save(HERE/'local_outcomes.json',dict(episodes=episodes, counts=counts,
        scope='Isolated historical barrier observations. One prospective first model signal per supplied line and D1 LP. '
              'The rejected line is a counterfactual. Same-bar stop/target remains indeterminate if M1 cannot resolve it. '
              'Gross targets, no fee, fill or portfolio assumption. No opening new trades after the 30-hour setup life.'))
    print({k:dict(v) for k,v in counts.items()})


if __name__ == '__main__':
    main()
