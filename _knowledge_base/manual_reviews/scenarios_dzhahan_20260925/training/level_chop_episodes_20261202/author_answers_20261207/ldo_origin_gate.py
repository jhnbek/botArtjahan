"""Isolate the preceding-wick veto on the known June 2 candidate in the original June 4 snapshot."""
from datetime import datetime, timezone
from unittest.mock import patch

from ldo_author_bars import CASE_CUTOFF, HERE, LEVEL, as_of, save
from candidate.engine import level_selection


def main():
    origin = int(datetime(2026,6,2,tzinfo=timezone.utc).timestamp()*1000)
    original = level_selection.previous_wick_passed_level
    overridden = set()

    def allow_this_origin(bars,index,price,kind):
        passed = original(bars,index,price,kind)
        if passed and price==LEVEL and kind=='H' and bars[index].open_time==origin:
            overridden.add((bars[index-1].open_time,bars[index-1].high))
            return False
        return passed

    with patch.object(level_selection,'previous_wick_passed_level',allow_this_origin):
        trial = as_of(CASE_CUTOFF)
    assert len(overridden)==1
    previous,price = overridden.pop()
    assert price==0.3347
    save(HERE/'ldo_origin_gate.json',dict(market='LDOUSDT',date=CASE_CUTOFF,
        purpose='Single diagnostic intervention using author-known coordinates. No change to autonomous rules.',
        preceding_day=datetime.fromtimestamp(previous/1000,timezone.utc).date().isoformat(),
        preceding_high=price,trial=trial))
    print(trial.get('decision'),trial.get('reasons'),trial.get('reaction_episodes'))


if __name__=='__main__':
    main()
