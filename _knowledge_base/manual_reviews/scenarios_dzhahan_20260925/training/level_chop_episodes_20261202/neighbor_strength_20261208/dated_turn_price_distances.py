"""Compare distances to the drawn D1 lines where the candidate changes a working or displayed quote."""
from collections import Counter, defaultdict
from math import ceil, isclose
from pathlib import Path
from statistics import median

from archived_line_rejections import current_sets
from candidate_validation import HERE, digest, read
from combined_daily_validation import algorithm
from current_BTC_pair_choices import verified_quiet_panel
from december_selection import publish_record


def nearest(quotes, low, high):
    distances = []
    for price in quotes:
        edge = min(max(price, low), high)
        distances.append((abs(price - edge) * 100 / edge, price))
    if not distances:
        return None
    gap, quote = min(distances)
    return dict(quote=quote, gap_percent=gap)


def movement(before, after):
    if before is None:
        return 'first_quote' if after else 'unchanged'
    if after is None:
        return 'no_remaining_quote'
    old, new = before['gap_percent'], after['gap_percent']
    if isclose(new, old, rel_tol=0, abs_tol=1e-10):
        return 'unchanged'
    return 'closer' if new < old else 'farther'


def distance_summary(gaps):
    finite = sorted(gap for gap in gaps if gap is not None)
    return dict(bands=len(gaps), no_selected_level=len(gaps) - len(finite),
                exact=sum(gap == 0 for gap in finite),
                median_gap_percent=median(finite) if finite else None,
                p90_gap_percent=finite[ceil(0.9 * len(finite)) - 1] if finite else None)


def report():
    file = HERE / 'daily_chart_price_coverage.json'
    queue_file = HERE / 'dated_turn_panel_queue.json'
    schedule = read(queue_file)['dates']
    bands = defaultdict(list)
    for line in read(file)['lines']:
        bands[line['key']].append(line)
    counts, records, receipts = defaultdict(Counter), [], {}
    observed_gaps = defaultdict(lambda: defaultdict(list))
    quiet = verified_quiet_panel()
    versions = {name:algorithm(name)[1] for name in ('trial', 'visits', 'confirmed_returns')}
    pending = []
    for key, task in schedule.items():
        native = HERE / 'dated_turn_transfer' / (key + '.json')
        row = read(native) if native.is_file() else None
        if row:
            receipts[key] = digest(native)
        elif task['status'] == 'native_check':
            pending.append(key)
        changed = row is not None and any(row['changes'].values())
        measured = row is not None or task['status'] != 'native_check'
        if measured:
            stock = current_sets(key, quiet, versions)
        if changed:
            assert all(sorted(set(row[f]) - stock[f]) == row['changes'][f + '_added'] and
                       sorted(stock[f] - set(row[f])) == row['changes'][f + '_removed']
                       for f in ('working','public'))
        for line in bands[key]:
            low, high = line['band']
            assert 0 < low <= high
            for field in ('working','public'):
                groups = ('all/' + field, line['split'] + '/' + field)
                if measured:
                    before = nearest(stock[field], low, high)
                    after = nearest(row[field], low, high) if changed else before
                    direction = movement(before, after)
                    if direction != 'unchanged':
                        records.append(dict(key=key,scenario=line['scenario'],split=line['split'],field=field,
                            band=[low,high],movement=direction,before=before,after=after))
                    for group in groups:
                        for arm, nearest_quote in (('baseline', before), ('trial', after)):
                            gap = nearest_quote['gap_percent'] if nearest_quote is not None else None
                            observed_gaps[group][arm].append(gap)
                else:
                    direction = 'pending'
                for group in groups:
                    counts[group][direction] += 1
    assert sum(counts['all/working'].values()) == 833 and sum(counts['test/public'].values()) == 154
    output = dict(files={p.name:digest(p) for p in (file,queue_file,Path(__file__))},receipts=receipts,
                  pending=pending,counts=counts,moves=records,
                  distance_distribution={group:{arm:distance_summary(gaps) for arm,gaps in arms.items()}
                                         for group,arms in observed_gaps.items()},
                  scope='Nearest price in each real working/displayed set to either edge of a measured band. Inside counts as zero. Distances, in percent of the relevant band edge, do not define additional matches or entry permissions.')
    publish_record(HERE / 'dated_turn_price_distances.json',output)
    print({k:dict(counts[k]) for k in ('all/working','test/working','all/public','test/public')},flush=True)


if __name__ == '__main__':
    report()
