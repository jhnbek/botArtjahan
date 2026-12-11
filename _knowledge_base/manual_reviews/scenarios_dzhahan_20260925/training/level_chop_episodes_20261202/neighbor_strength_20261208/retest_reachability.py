"""Count every raw price pair that could invoke the PN retest preference at each frozen cutoff."""
from collections import Counter
from functools import lru_cache
from candidate_validation import HERE, market_input, jobs, get_frame, save, digest, version
from frames import PARAMS
from d1_review import geometry, discovery, OWN
from preexisting_retest import retest_preference


def screen(rows, raw):
    dates = [b['open_time'][:10] for b in raw]
    indices = {day: i for i, day in enumerate(dates)}
    bars = [discovery.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0) for b in raw]
    atrs = geometry.atr_series(bars, discovery.DiscoveryParams().atr_period)
    by_price = {row['price']: row for row in rows}
    by_origin = {p: indices[row['origin']] for p, row in by_price.items()}

    @lru_cache(maxsize=None)
    def profile(price):
        return dict(bsu_index=by_origin[price], events=geometry.level_events(bars, price, OWN, atrs))

    pairs = []
    for later, row in by_price.items():
        j = by_origin[later]
        k = j - 1
        if k <= 0 or not atrs[k] or not geometry.paranormal_bar(bars, k, atrs[k]):
            continue
        prior, after = bars[k], bars[j]
        lower = (after.low == later and prior.low < after.low and prior.close < prior.open
                 and after.close > after.open and after.close >= prior.open)
        upper = (after.high == later and prior.high > after.high and prior.close > prior.open
                 and after.close < after.open and after.close <= prior.open)
        if not lower and not upper:
            continue
        for earlier, old in by_price.items():
            i = by_origin[earlier]
            if i >= k or not geometry.same_price_zone(old['zone'], row['zone'], PARAMS):
                continue
            if not ((lower and earlier < later and earlier == bars[i].low)
                    or (upper and earlier > later and earlier == bars[i].high)):
                continue
            profiles = {p: profile(p) for p in (earlier, later)}
            proof = retest_preference(bars, profiles, earlier, later, OWN, atrs, geometry)
            if proof:
                pairs.append(dict(earlier=earlier, later=later, origin=dates[i],
                                  pn=dates[k], reversal=dates[j], side=proof['side'],
                                  earlier_movements=len(proof['preferred_intervals']),
                                  later_movements=len(proof['other_intervals']),
                                  earlier_final=old['decision'], later_final=row['decision']))
    return pairs


def main():
    configs = jobs()
    possible = {}
    counts = Counter()
    for i, (key, item) in enumerate(sorted(configs.items()), 1):
        raw, clock, config, refs = market_input(key)
        raw = raw[-365:]
        frame = get_frame(key, [key] if item['shared'] else [])
        assert frame['closed_days'] == len(raw) and frame['history_start'] == raw[0]['open_time'][:10]
        assert frame['job']['source_sha256'] == refs[0]['sha256'] and raw[-1]['close_time_ms'] == clock
        pairs = screen(frame['rows'], raw)
        counts.update(dates=1, origins=len(frame['rows']), possible_pairs=len(pairs), possible_dates=int(bool(pairs)))
        if pairs:
            possible[key] = pairs
        if i % 100 == 0:
            print(i, dict(counts), flush=True)
    save(HERE/'retest_reachability.json', dict(counts=counts, possible_dates=possible, candidate=version(),
         rule_sha256=digest(HERE/'preexisting_retest.py'), screen_sha256=digest(HERE/'retest_reachability.py'),
         scope='All raw origins in the frozen 365-D1 panel, before admission or traversal. A possible pair still needs a native end-to-end replay.'))
    print(dict(counts), flush=True)


if __name__ == '__main__':
    main()
