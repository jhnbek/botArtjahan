from copy import deepcopy
from types import SimpleNamespace
import unittest

from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_author_piercing import (
    classify_level_piercing, LUFT_MAX_FRACTION, BREAKOUT_MIN_FRACTION,
)
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger, AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.level_structure import StructureParams, level_events


LEVEL = 100.
MID = (LUFT_MAX_FRACTION + BREAKOUT_MIN_FRACTION) / 2


def history(fraction=BREAKOUT_MIN_FRACTION, *, prior_span=2.):
    center = LEVEL + 2 * prior_span + 2
    rows = [dict(open_time_ms=(100 + i) * DAY, close_time_ms=(101 + i) * DAY,
        open=center, close=center, high=center + prior_span / 2,
        low=center - prior_span / 2) for i in range(20)]
    for bar, price in zip(rows[-4:-1], [101.2, 100.9, 100.6]):
        bar.update(open=price, close=price, high=price + .3, low=price - .3)
    rows[-1].update(open=100.6, close=100.2, high=100.8, low=LEVEL * (1 - fraction))
    return rows


def mirror(rows):
    return [{**bar, 'open': 2 * LEVEL - bar['open'], 'close': 2 * LEVEL - bar['close'],
             'high': 2 * LEVEL - bar['low'], 'low': 2 * LEVEL - bar['high']} for bar in rows]


def geometry(rows, **kwargs):
    return analyze_prerequisites_with_author_atr(rows, LEVEL, **kwargs)


def ledger(rows):
    return build_daily_prerequisite_ledger(rows, LEVEL, rows[-1]['close_time_ms'],
        rows[-1]['open_time_ms'], daily_scale_method=AUTHOR_DAILY_SCALE)


def primitive_events(rows, *, author=False):
    observed = [SimpleNamespace(**{k: b[k] for k in ('open', 'high', 'low', 'close')},
                                open_time=b['open_time_ms']) for b in rows]
    params = StructureParams()
    if author:
        def classifier(level, extreme, side):
            result = classify_level_piercing(level, extreme, side)
            return result['status'] == 'breakout'
        params = SimpleNamespace(**vars(params), wick_piercing_classifier=classifier)
    return level_events(observed, LEVEL, params, [100.] * len(observed))


class AuthorDailyPiercingTests(unittest.TestCase):
    def test_inclusive_luft_and_breakout_bounds_do_not_depend_on_daily_ATR(self):
        scales = []
        for span in (1., 20.):
            for fraction, is_lp in [(LUFT_MAX_FRACTION, False), (BREAKOUT_MIN_FRACTION, True)]:
                result = geometry(history(fraction, prior_span=span))
                self.assertEqual(bool(result['evidence']['long']), is_lp)
                self.assertEqual(result['evidence']['short'], [])
                self.assertEqual(result['uncertain_false_breakouts'], [])
                if is_lp:
                    self.assertEqual(result['evidence']['long'][0]['piercing']['status'], 'breakout')
                    scales.append(result['scale_value'])
        self.assertGreater(max(scales), min(scales) * 5)

    def test_percentage_policy_mirrors_false_breakout_direction(self):
        for fraction in (LUFT_MAX_FRACTION, MID, BREAKOUT_MIN_FRACTION):
            first = geometry(history(fraction))
            second = geometry(mirror(history(fraction)))
            self.assertEqual(bool(first['evidence']['long']), bool(second['evidence']['short']))
            self.assertEqual(first['evidence']['short'], [])
            self.assertEqual(second['evidence']['long'], [])
            self.assertEqual(len(first['uncertain_false_breakouts']), len(second['uncertain_false_breakouts']))
            if second['evidence']['short']:
                self.assertEqual(second['evidence']['short'][0]['piercing']['direction'], 'long')

    def test_author_exact_boundary_and_previously_intermediate_cases(self):
        for fraction, confirmed in [(0.0002712990724628408,False),
                (0.0002715608663702825,False),(0.0002800449254465294,False),
                (0.00029999,False),(0.0003,True),(MID,True)]:
            for data, direction in [(history(fraction),'long'),(mirror(history(fraction)),'short')]:
                result=geometry(data)
                self.assertEqual(bool(result['evidence'][direction]),confirmed)
                self.assertEqual(result['uncertain_false_breakouts'],[])
                facts=ledger(data)['facts']
                self.assertEqual(any(f['prerequisite_id']=='D1.false_breakout' for f in facts),confirmed)
                self.assertEqual(any(f['prerequisite_id']=='D1.close_near_level' for f in facts),not confirmed)

    def test_confirmed_LP_excludes_near_close_but_confirmed_luft_does_not(self):
        breakout = ledger(history(BREAKOUT_MIN_FRACTION))
        luft = ledger(history(LUFT_MAX_FRACTION))
        self.assertTrue(breakout['near_level_close']['excluded_by_false_breakout'])
        self.assertFalse(any(f['prerequisite_id'] == 'D1.close_near_level' for f in breakout['facts']))
        self.assertFalse(luft['near_level_close']['excluded_by_false_breakout'])
        self.assertFalse(luft['near_level_close']['excluded_by_uncertain_false_breakout'])
        self.assertTrue(any(f['prerequisite_id'] == 'D1.close_near_level' for f in luft['facts']))

    def test_body_return_two_bar_LP_survives_small_wick_luft_both_sides(self):
        rows = history()
        rows[-2].update(open=100.1, close=99.99, high=100.2, low=99.98)
        rows[-1].update(open=99.99, close=100.1, high=100.2, low=99.98)
        for data, direction in [(rows, 'long'), (mirror(rows), 'short')]:
            result = geometry(data)
            event = result['evidence'][direction][0]
            self.assertEqual(event['code'], 'false_breakout_two_bar')
            self.assertEqual(event['bar_indices'], [18, 19])
            self.assertEqual(event['known_at_ms'], data[-1]['close_time_ms'])
            self.assertEqual(event['piercing']['status'], 'luft')
            self.assertEqual(result['uncertain_false_breakouts'], [])
            before = geometry(data, decision_index=18)
            self.assertFalse(any(e['code'] == 'false_breakout_two_bar' for e in before['evidence'][direction]))

    def test_adjacent_confirmed_wick_returns_remain_chop_not_two_LPs(self):
        rows = history()
        rows[-2].update(low=LEVEL * (1 - BREAKOUT_MIN_FRACTION))
        for data in (rows, mirror(rows)):
            result = geometry(data)
            self.assertEqual(result['evidence'], {'long': [], 'short': []})
            self.assertEqual(result['uncertain_false_breakouts'], [])
            events = primitive_events(data, author=True)
            self.assertTrue(any(e['role'] == 'chop' and e['indices'][-1] == 19 for e in events))
            self.assertFalse(any(e['role'].startswith('false_breakout') and e['known_index'] == 19 for e in events))

    def test_shallower_luft_then_confirmed_pierce_is_isolated_LP(self):
        rows=history(0.0003)
        rows[-2].update(low=LEVEL*(1-0.00028))
        for data,direction in [(rows,'long'),(mirror(rows),'short')]:
            result=geometry(data)
            self.assertEqual(result['evidence'][direction][0]['bar_indices'],[19])
            self.assertEqual(result['evidence'][direction][0]['code'],'false_breakout')
            self.assertEqual(result['uncertain_false_breakouts'],[])

    def test_luft_following_confirmed_pierce_does_not_create_a_new_LP(self):
        rows=history(0.00028)
        rows[-2].update(low=LEVEL*(1-0.0003))
        for data in (rows,mirror(rows)):
            result=geometry(data)
            self.assertEqual(result['evidence'],{'long':[],'short':[]})
            self.assertEqual(result['uncertain_false_breakouts'],[])

    def test_optional_callback_does_not_change_legacy_shared_structure(self):
        rows = history(BREAKOUT_MIN_FRACTION)
        # Fixed large ATR makes legacy0.01ATR larger than this shallow piercing.
        legacy = primitive_events(rows)
        author = primitive_events(rows, author=True)
        self.assertFalse(any(e['role'] == 'false_breakout' and e['known_index'] == 19 for e in legacy))
        self.assertTrue(any(e['role'] == 'false_breakout' and e['known_index'] == 19 for e in author))
        self.assertEqual(primitive_events(rows), legacy)

    def test_future_rows_cannot_change_geometry_or_daily_ledger(self):
        rows = history(MID)
        expected_geometry, expected_ledger = geometry(rows), ledger(rows)
        future = dict(open_time_ms=rows[-1]['close_time_ms'],
            close_time_ms=rows[-1]['close_time_ms'] + DAY,
            open=None, high=float('inf'), low=-1, close='invalid future')
        extended = deepcopy(rows) + [future]
        self.assertEqual(geometry(extended, decision_index=19), expected_geometry)
        self.assertEqual(build_daily_prerequisite_ledger(extended, LEVEL, rows[-1]['close_time_ms'],
            rows[-1]['open_time_ms'], daily_scale_method=AUTHOR_DAILY_SCALE), expected_ledger)
        self.assertTrue(all(e['as_of_close_time_ms'] <= e['subject_bar_open_time_ms']
                            for e in expected_geometry['scale_series_evidence']))



if __name__ == '__main__':
    unittest.main()
