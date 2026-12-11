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
from knowledge_bot.scenario_author_daily_atr import apply_author_piercing_guard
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


def primitive_events(rows, *, author=False, hypothetical_unknown_cutoff=None):
    observed = [SimpleNamespace(**{k: b[k] for k in ('open', 'high', 'low', 'close')},
                                open_time=b['open_time_ms']) for b in rows]
    params = StructureParams()
    if author:
        def classifier(level, extreme, side):
            result = classify_level_piercing(level, extreme, side)
            return result['status'] == 'breakout' or (
                result['status'] == 'uncertain' and hypothetical_unknown_cutoff is not None
                and result['penetration_fraction'] >= hypothetical_unknown_cutoff)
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

    def test_intermediate_depth_is_not_a_confirmed_LP(self):
        result = geometry(history(MID))
        self.assertEqual(result['evidence'], {'long': [], 'short': []})
        self.assertEqual(result['uncertain_false_breakouts'], [dict(
            direction='long', role='false_breakout', bar_indices=[19], confirmed=None)])

    def test_uncertain_LP_excludes_near_close_and_adds_no_LP_vote(self):
        result = ledger(history(MID))
        self.assertTrue(result['near_level_close']['geometry_qualifies'])
        self.assertFalse(result['near_level_close']['excluded_by_false_breakout'])
        self.assertTrue(result['near_level_close']['excluded_by_uncertain_false_breakout'])
        self.assertFalse(any(f['prerequisite_id'] == 'D1.close_near_level' for f in result['facts']))
        lp = [f for f in result['facts'] if f['prerequisite_id'] == 'D1.false_breakout']
        self.assertEqual(len(lp), 1)
        self.assertIsNone(lp[0]['confirmed'])
        votes = count_prerequisites(result['facts'], result['context_known_at_ms'])['votes']
        self.assertFalse(any(f['prerequisite_id'] == 'D1.false_breakout' for f in votes))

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

    def test_unknown_previous_tail_makes_otherwise_confirmed_current_LP_uncertain(self):
        rows = history(BREAKOUT_MIN_FRACTION)
        rows[-2].update(low=LEVEL * (1 - MID))
        for data, direction in [(rows, 'long'), (mirror(rows), 'short')]:
            result = geometry(data)
            self.assertEqual(result['evidence'], {'long': [], 'short': []})
            self.assertEqual(result['uncertain_false_breakouts'], [dict(
                direction=direction, role='false_breakout', bar_indices=[19], confirmed=None)])
            self.assertTrue(ledger(data)['near_level_close']['excluded_by_uncertain_false_breakout'])

    def test_two_unknown_adjacent_tails_retain_mixed_assignment_uncertainty(self):
        # The first depth is SMALLER than the second, so a common intermediate
        # cutoff can make first=luft, second=breakout. Checking only all-luft
        # and all-breakout would incorrectly lose that admissible LP option.
        rows = history(MID)
        smaller_unknown = (LUFT_MAX_FRACTION + MID) / 2
        rows[-2].update(low=LEVEL * (1 - smaller_unknown))
        for data in (rows, mirror(rows)):
            possible = primitive_events(data, author=True,
                hypothetical_unknown_cutoff=(smaller_unknown + MID) / 2)
            self.assertTrue(any(e['role'] == 'false_breakout' and e['indices'] == [19] for e in possible))
            result = geometry(data)
            self.assertEqual(result['evidence'], {'long': [], 'short': []})
            self.assertTrue(result['uncertain_false_breakouts'])
            self.assertTrue(ledger(data)['near_level_close']['excluded_by_uncertain_false_breakout'])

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

    def test_uncertain_guard_only_suppresses_preserving_clocks_and_direction(self):
        context = ledger(history(MID))
        known = context['context_known_at_ms']
        base = dict(action='long', predicts_entry=True, execution_signal=True, setup_ready=True,
            predicted_direction='long', chosen_direction='long', setup_cycle='D1:level:long',
            observed_at_ms=known + 1000, decision_time_ms=known,
            setup_expiry=dict(setup_known_at_ms=known, deadline_ms=known + 30 * 3_600_000),
            execution_condition=dict(execution_signal=True, trigger='observed_one_H1_ATR', observed_price=101.),
            daily_prerequisite_ledger=context, automatic_order_execution_allowed=False, research_only=True)
        before = deepcopy(base)
        result = apply_author_piercing_guard(base)
        self.assertEqual(base, before)
        self.assertEqual(result['action'], 'wait')
        self.assertFalse(result['execution_signal'])
        self.assertFalse(result['execution_condition']['execution_signal'])
        self.assertIsNone(result['execution_condition']['trigger'])
        for key in ('setup_cycle', 'setup_expiry', 'observed_at_ms', 'decision_time_ms',
                    'predicted_direction', 'chosen_direction'):
            self.assertEqual(result[key], before[key])
        self.assertTrue(result['author_piercing_guard']['wait_is_conservative_project_choice'])
        self.assertFalse(result['author_piercing_guard']['author_intermediate_threshold_defined'])
        already_wait = {**base, 'action': 'wait', 'execution_signal': False, 'predicts_entry': False}
        self.assertFalse(apply_author_piercing_guard(already_wait)['execution_signal'])
        unambiguous = {**base, 'daily_prerequisite_ledger': ledger(history())}
        self.assertEqual(apply_author_piercing_guard(unambiguous), unambiguous)


if __name__ == '__main__':
    unittest.main()
