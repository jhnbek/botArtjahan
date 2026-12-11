"""No future support, no invented origins, and only actually pierced wicks."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

STAGE=Path(__file__).resolve().parent
ROOT=next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(STAGE)]
from historical_protection import DAY,historical_false_breakouts,discover_historical_origins


def bars(values,mirror=False):
    result=[]
    for i,(o,h,l,c) in enumerate(values):
        if mirror:o,h,l,c=200-o,200-l,200-h,200-c
        result.append(SimpleNamespace(open_time=(100+i)*DAY,open=o,high=h,low=l,close=c))
    return result


def origin(known=0,mirror=False):
    return dict(index=0,kind='L' if mirror else 'H',price=100.,known_index=known,
                evidence={'status':'independently_verified_fixture'})


class HistoricalProtectionTests(unittest.TestCase):
    def test_one_bar_LP_is_mirrored_and_never_strength(self):
        for mirror in (False,True):
            b=bars([(99,100,98,99),(99,100.05,98,99)],mirror)
            constraints,events=historical_false_breakouts(b,[origin(mirror=mirror)])
            self.assertEqual(len(events),1)
            event=events[0]
            self.assertEqual(event['kind'],'L' if mirror else 'H')
            self.assertEqual(event['role'],'false_breakout')
            self.assertEqual(event['known_at_ms'],b[1].open_time+DAY)
            self.assertFalse(event['confirms_level'])
            self.assertFalse(event['positive_strength_contribution'])
            self.assertEqual(len(constraints),1)

    def test_exact_point_zero_three_percent_and_below(self):
        for mirror in (False,True):
            for wick,expected in [(100.029999,False),(100.03,True),(100.031,True)]:
                b=bars([(99,100,98,99),(99,wick,98,99)],mirror)
                _,events=historical_false_breakouts(b,[origin(mirror=mirror)])
                self.assertEqual(bool(events),expected,(mirror,wick))

    def test_two_bar_requires_observed_return_close(self):
        b=bars([(99,100,98,99),(99,100.05,98,100.02),(100.02,100.025,98,99)])
        self.assertEqual(historical_false_breakouts(b[:2],[origin()]),((),[]))
        constraints,events=historical_false_breakouts(b,[origin()])
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['role'],'false_breakout_two_bar')
        self.assertEqual(events[0]['participating_indices'],[1,2])
        self.assertEqual(events[0]['known_index'],2)
        self.assertEqual(events[0]['indices'],[1])
        self.assertEqual(constraints,((b[1].open_time,'H',b[1].high),))

    def test_two_bar_return_wick_excluded_only_if_it_really_pierces(self):
        for mirror in (False,True):
            b=bars([(99,100,98,99),(99,100.05,98,100.02),(100.02,100.06,98,99)],mirror)
            constraints,events=historical_false_breakouts(b,[origin(mirror=mirror)])
            self.assertEqual(len(constraints),2)
            self.assertEqual(events[0]['indices'],[1,2])

    def test_no_retroactive_protection_before_or_on_origin_known_bar(self):
        b=bars([(99,100,98,99),(99,100.1,98,99),(99,100.2,98,99),(99,100.3,98,99)])
        constraints,events=historical_false_breakouts(b,[origin(known=2)])
        self.assertEqual([e['index'] for e in events],[3])
        self.assertEqual([c[0] for c in constraints],[b[3].open_time])
        self.assertEqual(historical_false_breakouts(b[:2],[origin(known=2)]),((),[]))

    def test_continuation_is_not_LP(self):
        b=bars([(99,100,98,99),(99,102,98,101),(101,103,100.5,102),(102,104,101,103)])
        self.assertEqual(historical_false_breakouts(b,[origin()]),((),[]))

    def test_ordinary_crossing_preserves_history_for_reverse_side_LP(self):
        for mirror in (False,True):
            b=bars([(99,100,98,99),(99,102,98,101),(101,103,100.5,102),
                    (102,103,99.9,101)],mirror)
            constraints,events=historical_false_breakouts(b,[origin(mirror=mirror)])
            self.assertEqual([e['index'] for e in events],[3])
            self.assertEqual(events[0]['kind'],'H' if mirror else 'L')
            self.assertNotEqual(events[0]['kind'],events[0]['origin_kind'])
            self.assertEqual(len(constraints),1)

    def test_events_known_on_prefix_equal_filtered_full_history_events(self):
        b=bars([(99,100,98,99),(99,100.1,98,99),(99,102,98,101),
                (101,102,98,99),(99,102,98,101),(101,103,100.5,102),
                (102,103,99.9,101)])
        _,all_events=historical_false_breakouts(b,[origin()])
        for length in range(1,len(b)+1):
            _,prefix=historical_false_breakouts(b[:length],[origin()])
            self.assertEqual(prefix,[e for e in all_events if e['known_index']<length],length)

    def test_intraday_unclosed_and_poisoned_future_cannot_supply_return(self):
        b=bars([(99,100,98,99),(99,100.05,98,100.02),(100.02,100.025,98,99)])
        halfway=b[2].open_time+DAY//2
        self.assertEqual(historical_false_breakouts(b,[origin()],as_of_ms=halfway),((),[]))
        poisoned=deepcopy(b)
        poisoned[2].high='unobserved';poisoned[2].close=float('nan')
        self.assertEqual(historical_false_breakouts(poisoned,[origin()],as_of_ms=halfway),((),[]))
        self.assertTrue(historical_false_breakouts(b,[origin()],as_of_ms=b[2].open_time+DAY)[1])

    def test_zero_body_side_is_unresolved_not_an_assumed_direction(self):
        b=bars([(99,100,98,99),(100,101,99,99)])
        self.assertEqual(historical_false_breakouts(b,[origin()]),((),[]))

    def test_rejects_bad_origin_prices_indices_and_closed_data(self):
        b=bars([(99,100,98,99),(99,100.1,98,99)])
        for update in [dict(price=100.01),dict(known_index=-1),dict(index=-1),dict(kind='long')]:
            candidate={**origin(),**update}
            with self.assertRaises(ValueError):historical_false_breakouts(b,[candidate])
        bad=deepcopy(b);bad[1].high=97.
        with self.assertRaises(ValueError):historical_false_breakouts(bad,[origin()])

    def test_origin_selection_is_explicitly_unimplemented(self):
        with self.assertRaises(NotImplementedError):discover_historical_origins([])

    def test_multiple_origins_keep_provenance_but_deduplicate_constraints(self):
        b=bars([(99,100,98,99),(99,100,98,99),(99,100.1,98,99)])
        origins=[origin(),dict(index=1,kind='H',price=100.,known_index=1)]
        constraints,events=historical_false_breakouts(b,origins)
        self.assertEqual(len(constraints),1)
        self.assertEqual(len(events),2)
        self.assertEqual({e['origin_index'] for e in events},{0,1})

if __name__=='__main__':unittest.main(verbosity=2)
