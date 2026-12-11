from copy import deepcopy
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_lp_chop_context import (
    observe_lp_chop_context, compare_observed_ATR_quote)
from knowledge_bot.scenario_reviewed_chop_atr import _first_observed_chop
from tests.corpus_fixture import load_prepared_cases


PERMISSION = 20*DAY
REAL_SOURCE_SHA256 = {}


def bar(at, interval, prices):
    return dict(open_time_ms=at, close_time_ms=at+interval,
                **dict(zip(('open', 'high', 'low', 'close'), prices)))


def history(side='long'):
    daily = [bar(i*DAY, DAY, (97.5, 98.2, 97, 97.8)) for i in range(20)]
    daily[-1].update(open=99, high=100.2, low=98.4, close=99.5)
    hourly = [bar(PERMISSION-(40-i)*HOUR, HOUR, (99, 99.4, 98.6, 99)) for i in range(40)]
    hourly[-1].update(open=99, high=99.7, low=98.9, close=99.5)
    hourly += [bar(PERMISSION+i*HOUR, HOUR, prices) for i, prices in enumerate((
        (99.5, 100.3, 99.3, 100.1), (100.1, 100.2, 99.2, 99.6),
        (99.6, 100.6, 99.4, 100.3)))]
    hourly += [bar(PERMISSION+i*HOUR, HOUR, (100.3, 100.8, 99.8, 100.3)) for i in range(3, 32)]
    if side == 'short':
        daily, hourly = [[{**b, 'open': 200-b['open'], 'high': 200-b['low'],
                          'low': 200-b['high'], 'close': 200-b['close']} for b in rows]
                         for rows in (daily, hourly)]
    return daily, hourly


def observe(side='long', hour=2, edit=None, bounds=None):
    daily, hourly = history(side)
    if edit is not None:
        edit(daily, hourly)
    return observe_lp_chop_context(daily, hourly, 100, PERMISSION+hour*HOUR,
                                   PERMISSION-DAY, level_bounds=bounds)


class LPChopObservationTests(unittest.TestCase):
    def test_mirrored_closed_context_and_first_contact_not_itself_chop(self):
        for side in ('long', 'short'):
            before, first, chopped = [observe(side, hour) for hour in (0, 1, 2)]
            self.assertIsNone(before['first_contact'])
            self.assertFalse(before['original_LP_return_lost'])
            self.assertIsNotNone(first['first_contact'])
            self.assertIsNone(first['first_post_D1_chop'])
            self.assertEqual(chopped['opposite_breakout_direction'], side)
            self.assertEqual(chopped['first_post_D1_chop_known_at_ms'], PERMISSION+2*HOUR)
            self.assertTrue(chopped['chop_latched_within_original_D1_lifetime'])
            self.assertTrue(chopped['original_LP_return_lost'])
            self.assertFalse(chopped['authorizes_entry'])
            self.assertEqual(chopped['no_reaction_classification'], 'UNKNOWN')
            self.assertEqual(chopped['nearby_retest_classification'], 'UNKNOWN')
            self.assertNotIn('action', chopped)
            self.assertNotIn('entry_family', chopped)

    def test_close_equality_is_loss_but_not_strict_line_or_band_return(self):
        for side in ('long', 'short'):
            equal = observe(side, 1, edit=lambda d, h: h[40].update(close=100), bounds=[99.95, 100.05])
            self.assertTrue(equal['original_LP_return_lost'])
            self.assertTrue(equal['first_return_side_loss']['at_level_equality'])
            self.assertIsNotNone(equal['first_equal_close_at_level'])
            self.assertIsNone(equal['first_strict_close_beyond_line'])
            self.assertIsNone(equal['first_strict_close_beyond_band'])
            sign = 1 if side == 'long' else -1
            near = observe(side, 1, edit=lambda d, h: h[40].update(close=100+sign*.02), bounds=[99.95, 100.05])
            self.assertIsNotNone(near['first_strict_close_beyond_line'])
            self.assertIsNone(near['first_strict_close_beyond_band'])

    def test_chop_is_latched_after_full_H1_ends_current_chop(self):
        def full(d, h):
            h[42].update(open=100.2, high=100.8, low=100.1, close=100.5)
        result = observe(hour=3, edit=full)
        self.assertFalse(result['current_breakout_state']['chop_active'])
        self.assertEqual(result['first_post_D1_chop_known_at_ms'], PERMISSION+2*HOUR)
        self.assertTrue(result['chop_latched_within_original_D1_lifetime'])
        self.assertFalse(result['authorizes_entry'])

    def test_same_side_multiple_LP_events_remain_unique_side(self):
        daily, hourly = history()
        geometry = analyze_prerequisites_with_author_atr(daily, 100)
        event = deepcopy(geometry['evidence']['short'][0])
        event['code'] = 'false_breakout_two_bar'
        geometry['evidence']['short'].append(event)
        with patch('knowledge_bot.scenario_lp_chop_context.analyze_prerequisites_with_author_atr', return_value=geometry):
            result = observe_lp_chop_context(daily, hourly, 100, PERMISSION+2*HOUR, PERMISSION-DAY)
        self.assertEqual(result['D1_LP_sides'], ['short'])
        self.assertEqual(len(result['D1_LP_events']['short']), 2)
        self.assertEqual(result['opposite_breakout_direction'], 'long')
        self.assertIsNotNone(result['first_post_D1_chop'])

    def test_absent_or_opposed_LP_sides_abstain_without_assigning_direction(self):
        daily, hourly = history()
        original = analyze_prerequisites_with_author_atr(daily, 100)
        for sides in ({'long': [], 'short': []},
                      {'long': deepcopy(original['evidence']['short']), 'short': original['evidence']['short']}):
            geometry = {**original, 'evidence': sides}
            with patch('knowledge_bot.scenario_lp_chop_context.analyze_prerequisites_with_author_atr', return_value=geometry):
                result = observe_lp_chop_context(daily, hourly, 100, PERMISSION+2*HOUR, PERMISSION-DAY)
            self.assertIsNone(result['opposite_breakout_direction'])
            self.assertIsNone(result['original_LP_return_lost'])
            self.assertIsNone(result['first_post_D1_chop'])
            quote = compare_observed_ATR_quote(result, dict(price=102, observed_at_ms=result['cutoff_ms']))
            self.assertIsNone(quote['threshold_met'])
            self.assertIsNone(quote['band_held'])
            self.assertFalse(quote['authorizes_entry'])
        real_no_lp = observe(edit=lambda d, h: d[-1].update(high=99.9))
        self.assertEqual(real_no_lp['D1_LP_sides'], [])

    def test_mirrored_quote_point999_exact_one_and_one001_ATR(self):
        for side in ('long', 'short'):
            result = observe(side)
            atr = result['current_closed_H1_author_ATR']['value']
            sign = 1 if side == 'long' else -1
            for fraction, expected in ((.999, False), (1., True), (1.001, True), (-1., False)):
                event = dict(price=100+sign*fraction*atr, observed_at_ms=result['cutoff_ms']+1000)
                quote = compare_observed_ATR_quote(result, event)
                self.assertEqual(quote['threshold_met'], expected)
                self.assertEqual(quote['band_held'], fraction > 0)
                self.assertFalse(quote['authorizes_entry'])
            self.assertIsNone(compare_observed_ATR_quote(result, None)['threshold_met'])

    def test_band_equality_is_not_held_even_if_threshold_is_met(self):
        for side in ('long', 'short'):
            sign = 1 if side == 'long' else -1
            result = observe(side)
            atr = result['current_closed_H1_author_ATR']['value']
            edge = 100+sign*atr
            result = observe(side, bounds=sorted([100, edge]))
            quote = compare_observed_ATR_quote(result, dict(price=edge, observed_at_ms=result['cutoff_ms']))
            self.assertTrue(quote['threshold_met'])
            self.assertFalse(quote['band_held'])
            self.assertFalse(quote['authorizes_entry'])

    def test_numerical_threshold_is_not_chop_or_entry_eligibility(self):
        result = observe(hour=1)
        quote = compare_observed_ATR_quote(result, dict(price=110, observed_at_ms=result['cutoff_ms']))
        self.assertTrue(quote['threshold_met'])
        self.assertIsNone(result['first_post_D1_chop'])
        self.assertFalse(quote['authorizes_entry'])

    def test_30h_deadline_never_restarts_and_late_first_chop_does_not_latch(self):
        before, exact, after = [observe(hour=hour) for hour in (29, 30, 31)]
        self.assertFalse(before['expiry_information']['expired'])
        for result in (exact, after):
            self.assertTrue(result['expiry_information']['expired'])
            self.assertEqual(result['expiry_information']['deadline_ms'], PERMISSION+30*HOUR)
            self.assertTrue(result['chop_latched_within_original_D1_lifetime'])
            self.assertFalse(result['authorizes_entry'])
        def late(d, h):
            for row in h[40:68]:
                row.update(open=99.5, high=99.8, low=99.2, close=99.5)
        late_result = observe(hour=30, edit=late)
        self.assertEqual(late_result['first_post_D1_chop_known_at_ms'], PERMISSION+30*HOUR)
        self.assertFalse(late_result['chop_latched_within_original_D1_lifetime'])
        quote = compare_observed_ATR_quote(exact, dict(price=110, observed_at_ms=exact['cutoff_ms']))
        self.assertTrue(quote['threshold_met'])
        self.assertTrue(quote['expiry_information']['expired'])
        self.assertFalse(quote['authorizes_entry'])

    def test_future_OHLC_and_metadata_never_enter_observations(self):
        daily, hourly = history()
        baseline = observe_lp_chop_context(daily, hourly, 100, PERMISSION+2*HOUR, PERMISSION-DAY)
        for row in hourly:
            row.update(scenario_id=999, teacher_direction='short', author_review={'known_at_ms': 0})
            if row['close_time_ms'] > PERMISSION+2*HOUR:
                row.update(open_time_ms='future', open=None, high=float('nan'), low=-1, close='unseen')
        daily.append(dict(close_time_ms=PERMISSION+DAY, high='future_unavailable'))
        self.assertEqual(observe_lp_chop_context(daily, hourly, 100, PERMISSION+2*HOUR, PERMISSION-DAY), baseline)
        with self.assertRaises(TypeError):
            observe_lp_chop_context(daily, hourly, 100, PERMISSION+2*HOUR, PERMISSION-DAY, direction='long')

    def test_invalid_closed_history_and_quote_boundary_are_rejected(self):
        edits = [lambda d, h: h.pop(40), lambda d, h: h[41].update(high=float('nan')),
                 lambda d, h: h[41].update(open_time_ms=h[41]['open_time_ms']+1),
                 lambda d, h: h.insert(40, deepcopy(h[40])), lambda d, h: d.pop()]
        for edit in edits:
            with self.assertRaises(ValueError):
                observe(edit=edit)
        daily, hourly = history()
        for cutoff in (PERMISSION-1, PERMISSION+HOUR+1, True):
            with self.assertRaises(ValueError):
                observe_lp_chop_context(daily, hourly, 100, cutoff, PERMISSION-DAY)
        result = observe()
        for at in (result['cutoff_ms']-1, result['cutoff_ms']+HOUR, True):
            with self.assertRaises(ValueError):
                compare_observed_ATR_quote(result, dict(price=102, observed_at_ms=at))
        bad = deepcopy(result)
        bad['current_closed_H1_author_ATR']['as_of_close_time_ms'] += HOUR
        with self.assertRaises(ValueError):
            compare_observed_ATR_quote(bad, dict(price=102, observed_at_ms=result['cutoff_ms']))

    def test_inputs_and_context_are_immutable_and_ATR_is_current_closed_hour(self):
        daily, hourly = history()
        snapshot = deepcopy((daily, hourly))
        context = observe_lp_chop_context(daily, hourly, 100, PERMISSION+2*HOUR, PERMISSION-DAY)
        expected = closed_author_atr(hourly, PERMISSION+2*HOUR, interval_ms=HOUR)
        self.assertEqual(context['current_closed_H1_author_ATR'], expected)
        self.assertEqual(context['D1_geometry']['frozen_at_ms'], PERMISSION)
        self.assertEqual(context['D1_geometry']['scale_evidence']['as_of_close_time_ms'], PERMISSION-DAY)
        saved = deepcopy(context)
        compare_observed_ATR_quote(context, dict(price=102, observed_at_ms=PERMISSION+2*HOUR))
        self.assertEqual((daily, hourly), snapshot)
        self.assertEqual(context, saved)


class RealLPChopObserverParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]
                     if c['scenario_id'] in (185, 307)}

    def test_real185_307_first_closed_chop_matches_existing_prefix_replay(self):
        root = Path(__file__).resolve().parents[1]
        for sid, first_hour in ((185, 2), (307, 4)):
            case = self.cases[sid]
            daily, hourly = [load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')]
            for tf in ('daily', 'hourly'):
                path = COLLECTION/case['source_'+tf+'_cache']
                actual = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertEqual(actual, case['source_'+tf+'_cache_sha256'])
                REAL_SOURCE_SHA256[path.relative_to(root).as_posix()] = actual
            permission = case['signal_d1_open_time_ms']+DAY
            for hour in (first_hour-1, first_hour, first_hour+3):
                cutoff = permission+hour*HOUR
                result = observe_lp_chop_context(daily, hourly, case['level'], cutoff,
                                                case['signal_d1_open_time_ms'])
                self.assertEqual(result['opposite_breakout_direction'], 'long')
                expected = _first_observed_chop(hourly, case['level'], cutoff, permission, 'long')
                self.assertEqual(result['first_post_D1_chop_known_at_ms'],
                                 None if expected is None else expected['known_at_ms'])
                if hour >= first_hour:
                    self.assertEqual(result['first_post_D1_chop_known_at_ms'], permission+first_hour*HOUR)
                    self.assertEqual(result['first_contact'], expected['first_contact'])
                self.assertFalse(result['authorizes_entry'])


if __name__ == '__main__':
    unittest.main()
