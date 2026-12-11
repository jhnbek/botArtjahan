"""Verify the normal BTC level selector at every permission that produced a fixed-price May entry."""
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from btc_utility_clock_availability import measure
from candidate_validation import HERE, digest, read
from december_selection import publish_record


def main():
    source = HERE / 'BTC_May20_fixed_price_utility.json'
    fixed = read(source)
    cycle_clocks = defaultdict(list)
    for name, signature in fixed['cycle_receipts'].items():
        file = HERE / 'BTC_May20_entry_cycles' / name
        assert digest(file) == signature
        cycle = read(file)
        s = cycle['first_signal']
        if s:
            cycle_clocks[s['level'],s['observed_at_ms'],s['direction']].append(cycle['permission'])
    folder = HERE / 'BTC_May20_utility_permissions'
    dates = sorted({at for visits in cycle_clocks.values() for at in visits})
    receipts = {}
    observations = []
    for at in dates:
        snapshot = measure(at,fixed['prices'],folder)
        day = datetime.fromtimestamp(at/1000,timezone.utc).date().isoformat()
        receipts[day] = digest(folder / (day+'.json'))
        for row in fixed['signals']:
            s = row['signal']
            if at not in cycle_clocks[s['level'],s['observed_at_ms'],s['direction']]:
                continue
            assert snapshot['configuration']['clock'] == at <= s['observed_at_ms']
            observations.append(dict(level=s['level'],entry=s['utc'],direction=s['direction'],permission_utc=day,
                **snapshot['named'][str(s['level'])]))
        publish_record(HERE/'BTC_May20_native_permissions.json',dict(study=digest(Path(__file__)),
            fixed_price_cycle_source=digest(source),planned=len(dates),finished=len(receipts),receipts=receipts,
            observations=observations,scope='Working and displayed prices from the unmodified D1 selector on 365 closed bars at each permission.'))
        print(day,[(r['level'],r['working'],r['public']) for r in observations if r['permission_utc']==day],flush=True)
    assert {(r['level'],r['entry'],r['direction']) for r in observations} == {
        (r['signal']['level'],r['signal']['utc'],r['signal']['direction']) for r in fixed['signals']}


if __name__ == '__main__':
    main()
