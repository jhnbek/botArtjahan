from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import random
import unittest

from knowledge_bot.scenario_author_atr import closed_author_atr, SOURCE_PATH, SOURCE_SHA256
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr

ROOT = Path(__file__).resolve().parents[1]
HOUR, DAY = 3_600_000, 86_400_000


def history(ranges, interval=HOUR):
    return [dict(open_time_ms=i * interval, close_time_ms=(i + 1) * interval,
        open=1000., close=1000., high=1000 + width / 2, low=1000 - width / 2)
        for i, width in enumerate(ranges)]


def calculate(bars, interval=HOUR):
    return closed_author_atr(bars, bars[-1]['close_time_ms'], interval_ms=interval)


class AuthorAtrTests(unittest.TestCase):
    def test_source_hash_license_and_unrounded_defaults(self):
        self.assertEqual(hashlib.sha256((ROOT / SOURCE_PATH).read_bytes()).hexdigest(), SOURCE_SHA256)
        result = calculate(history([10] * 10))
        self.assertEqual(result['source']['license'], 'MPL-2.0')
        self.assertTrue(result['positive_warmup']['all_ranges_positive'])
        self.assertEqual(result['positive_warmup']['used_closed_bars'], 10)
        self.assertFalse(result['stop_multiplier_applied'])
        self.assertEqual(result['value'], 10)

    def test_rejected_older_slot_repeats_newer_passing_bar(self):
        bars = history([10, 10, 10, 10, 10, 10, 40, 10, 10, 20])
        result = calculate(bars)
        self.assertEqual(result['value'], 10)
        self.assertEqual(result['raw_last_five_mean'], 18)
        self.assertEqual(result['selected_bar_open_times_ms'], [bars[i]['open_time_ms'] for i in [8, 7, 7, 5, 4]])
        self.assertTrue(result['slots'][2]['replacement'])
        self.assertEqual(sum(slot['range'] for slot in result['slots']) / 5, result['value'])

    def test_filter_is_each_bar_own_mean_and_can_repeat_multiple_times(self):
        bars = history([10] * 5 + [1, 40, 1, 10, 200])
        result = calculate(bars)
        self.assertEqual(result['value'], 10)
        self.assertEqual(result['selected_bar_open_times_ms'], [bars[i]['open_time_ms'] for i in [8, 8, 8, 8, 4]])
        self.assertEqual(result['raw_last_five_mean'], 50.4)

    def test_rejected_previous_bar_falls_back_to_current_inclusive_mean(self):
        bars = history([10] * 8 + [50, 10])
        result = calculate(bars)
        self.assertEqual(result['value'], 18)
        self.assertIn('failed', result['branch'])
        self.assertEqual(result['selected_bar_open_times_ms'], [bars[i]['open_time_ms'] for i in range(5, 10)])
        bars[-1]['high'] += 10
        self.assertEqual(calculate(bars)['value'], 20)

    def test_filter_boundaries_are_inclusive_without_new_tolerance(self):
        for previous, common in [(12., 7.), (4., 9.)]:
            bars = history([common] * 8 + [previous, 30])
            self.assertIn('passed', calculate(bars)['branch'])
            outside = previous + .01 if previous == 12 else previous - .01
            self.assertIn('failed', calculate(history([common] * 8 + [outside, 30]))['branch'])

    def test_D1_and_H1_share_algorithm_with_only_time_units_changed(self):
        widths = [10] * 6 + [40, 10, 10, 20]
        hourly, daily = calculate(history(widths)), calculate(history(widths, DAY), DAY)
        self.assertEqual(hourly['value'], daily['value'])
        self.assertEqual(hourly['branch'], daily['branch'])
        self.assertEqual(hourly['selected_bar_ranges'], daily['selected_bar_ranges'])
        self.assertEqual(daily['timeframe'], '1D')
        self.assertTrue(all(slot['selected_bar_close_time_ms'] <= daily['as_of_close_time_ms'] for slot in daily['slots']))

    def test_existing_H1_exact_parity_across_both_branches(self):
        rng = random.Random(20261008)
        branches = set()
        for _ in range(100):
            bars = history([rng.randrange(1, 101) / 10 for _ in range(24)])
            for length in range(10, 25):
                prefix = bars[:length]
                actual, old = calculate(prefix), closed_hourly_atr(prefix, length * HOUR)
                branches.add(actual['branch'])
                for key in ['value', 'branch', 'raw_last_five_mean', 'selected_bar_ranges',
                            'selected_bar_open_times_ms', 'source_history_open_times_ms']:
                    self.assertEqual(actual[key], old[key])
        self.assertEqual(len(branches), 2)

    def test_source262_matches_independent_decimal14_64_and_last_closed_semantics(self):
        base = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
        report = json.loads((base / 'context_and_signal_resume_20261008/atr_independent_review.json').read_text(encoding='utf8'))
        cache = next(path for path in report['source_sha256'] if 'bybit_linear_BNBUSDT_1d_' in path)
        self.assertEqual(hashlib.sha256((ROOT / cache).read_bytes()).hexdigest(), report['source_sha256'][cache])
        bars = json.loads((ROOT / cache).read_text(encoding='utf8'))['bars']
        cutoff = 1780012800000  # 29May00:00: last closed bar is28May.
        result = closed_author_atr(bars, cutoff, interval_ms=DAY)
        expected = Decimal(report['on_28May']['atr'])
        self.assertLess(abs(Decimal(str(result['value'])) - expected), Decimal('1e-12'))
        self.assertAlmostEqual(result['value'], 14.64)
        self.assertNotAlmostEqual(result['value'], float(report['after_28May_close']['atr']))
        self.assertEqual(result['evaluated_bar_open_time_ms'], cutoff - DAY)
        self.assertEqual(result['selected_bar_ranges'].count(result['selected_bar_ranges'][-1]), 2)

    def test_unfinished_future_poison_cannot_change_result_or_mutate_inputs(self):
        bars = history([10] * 12)
        expected = closed_author_atr(bars, 10 * HOUR, interval_ms=HOUR)
        for bar in bars[10:]:
            bar.update(open=None, high=float('inf'), low=-1, close='poison', open_time_ms='unknown')
        before = deepcopy(bars)
        self.assertEqual(closed_author_atr(bars, 10 * HOUR, interval_ms=HOUR), expected)
        self.assertEqual(bars, before)
        self.assertEqual(calculate(history([10] * 10)), expected)

    def test_last_ten_positive_bars_do_not_depend_on_earlier_startup(self):
        bars = history([0] * 5 + [10] * 10)
        self.assertEqual(calculate(bars), calculate(bars[-10:]))

    def test_insufficient_zero_range_nonboundary_and_wrong_interval_abstain(self):
        with self.assertRaisesRegex(ValueError, 'ten_closed'):
            calculate(history([10] * 9))
        with self.assertRaisesRegex(ValueError, 'zero_range'):
            calculate(history([10] * 9 + [0]))
        with self.assertRaisesRegex(ValueError, 'ten_closed'):
            closed_author_atr(history([10] * 10), 10 * HOUR + 1, interval_ms=HOUR)
        with self.assertRaisesRegex(ValueError, 'interval_mismatch'):
            calculate(history([10] * 10), DAY)

    def test_gaps_reordered_and_duplicate_timestamps_are_rejected(self):
        for replacement in [2, 4, 8]:
            bars = history([10] * 10)
            bars[3] = deepcopy(bars[replacement])
            with self.assertRaisesRegex(ValueError, 'gap_or_order'):
                calculate(bars)

    def test_invalid_timestamp_and_price_types_are_rejected(self):
        bars = history([10] * 10)
        for cutoff in [-1, True, float(10 * HOUR), None]:
            with self.assertRaisesRegex(ValueError, 'invalid_cutoff'):
                closed_author_atr(bars, cutoff, interval_ms=HOUR)
        for interval in [0, -1, True, float(HOUR), None]:
            with self.assertRaisesRegex(ValueError, 'invalid_interval'):
                closed_author_atr(bars, 10 * HOUR, interval_ms=interval)
        for key, values in [('close_time_ms', [None, True, 'future']),
                            ('open_time_ms', [None, True, -1]),
                            ('close', [None, True, '1000', float('nan'), float('inf'), 0, -1])]:
            for value in values:
                changed = deepcopy(bars)
                changed[5][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    calculate(changed)

    def test_invalid_OHLC_and_overflow_abstain(self):
        bars = history([10] * 10)
        bars[4]['close'] = bars[4]['high'] + 1
        with self.assertRaisesRegex(ValueError, 'invalid_closed_OHLC'):
            calculate(bars)
        huge = history([10] * 10)
        for bar in huge:
            bar.update(open=1e308, close=1e308, high=1.7e308, low=1.)
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            calculate(huge)


if __name__ == '__main__':
    unittest.main()
