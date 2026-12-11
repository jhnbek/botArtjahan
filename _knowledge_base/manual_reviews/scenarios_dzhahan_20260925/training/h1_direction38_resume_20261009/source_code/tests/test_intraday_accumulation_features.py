from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_intraday_accumulation_features import describe_intraday_accumulation


class IntradayAccumulationFeatureTests(unittest.TestCase):
    def setUp(self):
        self.open = 10*DAY
        self.bars = []
        price = 100.
        for i in range(80):
            start = self.open+(i-56)*HOUR
            close = price+(.5 if i % 4 != 1 else -.25)
            self.bars.append(dict(open_time_ms=start, close_time_ms=start+HOUR,
                open=price, close=close, high=max(price, close)+.125, low=min(price, close)-.125))
            price = close

    def describe(self, bars=None, **kwargs):
        return describe_intraday_accumulation(self.bars if bars is None else bars,
                                              self.open, self.open+DAY, **kwargs)

    def test_complete_day_windows_have_no_automatic_vote(self):
        result = self.describe()
        self.assertEqual(len(result['windows']), 20+17)
        self.assertIsNone(result['accumulation_confirmed'])
        self.assertEqual(result['reason'], 'detector_not_validated')
        self.assertTrue(all(self.open <= w['start_ms'] < w['end_ms_exclusive'] <= self.open+DAY
                            for w in result['windows']))

    def test_future_poison_and_later_cutoff_do_not_change_descriptions(self):
        bars = deepcopy(self.bars)
        for i in range(24):
            start = self.open+DAY+i*HOUR
            bars.append(dict(open_time_ms=start, close_time_ms=start+HOUR,
                             open=float('nan'), high=-99, low=99, close=float('inf')))
        self.assertEqual(self.describe(), describe_intraday_accumulation(bars, self.open, self.open+2*DAY))

    def test_gap_unclosed_day_and_insufficient_prior_history_rejected(self):
        with self.assertRaises(ValueError):
            describe_intraday_accumulation(self.bars, self.open, self.open+DAY-HOUR)
        with self.assertRaises(ValueError):
            self.describe(self.bars[:64]+self.bars[65:])
        with self.assertRaises(ValueError):
            self.describe(self.bars[-38:])

    def test_mirroring_preserves_direction_aligned_features(self):
        reflected = [{**b, 'open':300-b['open'], 'close':300-b['close'],
                      'high':300-b['low'], 'low':300-b['high']} for b in self.bars]
        original, mirrored = self.describe(), self.describe(reflected)
        self.assertEqual((original['daily_direction'], mirrored['daily_direction']), ('long', 'short'))
        self.assertEqual(original['final_directional_body_suffix'], mirrored['final_directional_body_suffix'])
        for a, b in zip(original['windows'], mirrored['windows']):
            a, b = dict(a), dict(b)
            a['bullish_bodies'], a['bearish_bodies'] = a['bearish_bodies'], a['bullish_bodies']
            self.assertEqual(a, b)

    def test_positive_price_rescaling_preserves_features(self):
        scaled = [{**b, **{k:8*b[k] for k in ('open', 'high', 'low', 'close')}} for b in self.bars]
        self.assertEqual(self.describe(), self.describe(scaled))

    def test_zero_range_pairs_are_missing_not_zero_evidence(self):
        bars = deepcopy(self.bars)
        for b in bars:
            b.update(open=100., high=100., low=100., close=100.)
        result = self.describe(bars)
        window = result['windows'][0]
        self.assertIsNone(window['mean_adjacent_overlap_over_smaller_range'])
        self.assertEqual(window['zero_range_adjacent_pairs'], 4)
        self.assertIn('mean_adjacent_overlap_over_smaller_range', window['missing_features'])
        self.assertIsNone(result['accumulation_confirmed'])
        self.assertEqual(result['final_directional_body_suffix']['duration_H1'], 0)

    def test_real_273_marked_core_and_145_have_descriptions_only(self):
        root = Path(__file__).resolve().parents[1]/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
        for identifier in (273, 145):
            source = json.loads((root/f'training/author_{identifier}_accumulation_20261002.json').read_text(encoding='utf-8'))
            cache = next(p for p in source['source_sha256_relative_to_collection'] if '_1h_' in p)
            bars = json.loads((root/cache).read_text(encoding='utf-8'))['bars']
            daily = source['signal_daily_bar']
            result = describe_intraday_accumulation(bars, daily['open_time_ms'], daily['close_time_ms'])
            self.assertIsNone(result['accumulation_confirmed'])
            if identifier == 273:
                core = next(w for w in result['windows'] if w['size_H1'] == 5
                            and w['start_ms'] == daily['open_time_ms']+9*HOUR)
                self.assertAlmostEqual(core['mean_adjacent_overlap_over_smaller_range'], .9976635514018819)
                self.assertAlmostEqual(core['body_efficiency'], .24458204334366127)


if __name__ == '__main__':
    unittest.main()
