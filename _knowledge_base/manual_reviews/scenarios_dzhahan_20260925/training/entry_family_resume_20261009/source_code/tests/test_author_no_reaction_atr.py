"""The author ATR must reach source-bound D1 review validation and diagnostics."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot import scenario_no_reaction_review as review_module
from knowledge_bot.prepare_market_training import closed_prefix, DAY
from knowledge_bot.scenario_author_atr import closed_author_atr


ROOT = Path(__file__).resolve().parents[1]
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
STAGE = T / 'daily_author_atr_20261008'
AUTHOR = 'author_prior_closed_D1_ATR5'


class AuthorNoReactionATRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = json.loads((T / 'remove_pn264_20261008/review_inputs.json').read_text(encoding='utf-8'))['264']
        cls.history = json.loads((T / 'bybit_history/bybit_linear_BNBUSDT_1d_1704067200000_1790467200000.json').read_text(encoding='utf-8'))['bars']
        cls.signal_open = cls.review['signal_daily_bar']['open_time_ms']
        cls.kwargs = dict(market_symbol=cls.review['market_symbol'], market_category=cls.review['market_category'])
        spec = importlib.util.spec_from_file_location('knowledge_bot._no_reaction_before_author_ATR',
            STAGE / 'source_checkpoint/scenario_no_reaction_review.py')
        cls.previous = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.previous)

    def call(self, *, method=None, history=None):
        kwargs = dict(self.kwargs)
        if method is not None:
            kwargs['daily_scale_method'] = method
        return review_module.validate_no_reaction_review(self.review,
            self.history if history is None else history, self.review['level'], self.signal_open, **kwargs)

    def test_legacy_geometry_preserved_but_PN_uses_author_scale(self):
        previous = self.previous.validate_no_reaction_review(self.review, self.history,
            self.review['level'], self.signal_open, **self.kwargs)
        current = self.call()
        self.assertEqual(self.call(method='legacy_prior_TR14'), current)

        def without_PN_observation(value):
            if isinstance(value, dict):
                return {k: without_PN_observation(v) for k, v in value.items() if k != 'observation'}
            if isinstance(value, list):
                return [without_PN_observation(v) for v in value]
            return value

        self.assertEqual(without_PN_observation(current), without_PN_observation(previous))
        observation = current['observation']
        prefix = closed_prefix(self.history, self.signal_open + DAY, DAY)
        expected = closed_author_atr(prefix[:-2], prefix[-2]['open_time_ms'], interval_ms=DAY)
        self.assertEqual(observation['prior_scale_evidence'], expected)
        self.assertAlmostEqual(observation['prior_scale'], 18.88)
        self.assertEqual(observation['PN_daily_scale_method'], AUTHOR)
        self.assertFalse(observation['body_used_for_PN_classification'])
        self.assertEqual(observation['paranormal_minimum_range_ATR'], 1.8)
        self.assertFalse(observation['prior_PN_numeric_range_1_8_ATR'])
        self.assertFalse(observation['author_PN_label_overridden_by_numeric_observation'])

    def test_author_mode_does_not_call_legacy_geometry(self):
        with patch.object(review_module, 'analyze_prerequisites', side_effect=AssertionError('legacy geometry called')):
            observed = self.call(method=AUTHOR)
        self.assertTrue(observed['observed_false_breakout_events'])
        for event in observed['observed_false_breakout_events']:
            self.assertEqual(event['known_at_ms'], self.signal_open + DAY)
            self.assertEqual(event['scale_method'], AUTHOR)

    def test_prior_diagnostic_excludes_both_reviewed_bars(self):
        result = self.call(method=AUTHOR)['observation']
        prefix = closed_prefix(self.history, self.signal_open + DAY, DAY)
        expected = closed_author_atr(prefix[:-2], prefix[-2]['open_time_ms'], interval_ms=DAY)
        self.assertEqual(result['prior_scale_evidence'], expected)
        self.assertAlmostEqual(result['prior_scale'], 18.88)
        self.assertEqual(expected['as_of_close_time_ms'], self.signal_open - DAY)
        self.assertTrue(all(t < self.signal_open - DAY for t in expected['source_history_open_times_ms']))

    def test_removed_PN_does_not_return_as_author_fact(self):
        observed = self.call(method=AUTHOR)
        self.assertEqual([(f['prerequisite_id'], f['direction'], f['confirmed']) for f in observed['facts']],
            [('D1.prior_approach_close_near_level', 'long', True)])
        self.assertFalse(observed['review']['prior_PN_confirmed'])
        self.assertFalse(observed['review']['no_pullback_after_PN_confirmed'])
        self.assertFalse(observed['observation']['author_PN_label_overridden_by_numeric_observation'])

    def test_future_OHLC_does_not_enter_review(self):
        prefix = closed_prefix(self.history, self.signal_open + DAY, DAY)
        expected = self.call(method=AUTHOR, history=prefix)
        self.assertEqual(expected, self.call(method=AUTHOR,
            history=prefix + [dict(close_time_ms=self.signal_open + 2*DAY)]))

    def test_inputs_are_not_mutated(self):
        before = deepcopy((self.history, self.review))
        self.call(method=AUTHOR)
        self.assertEqual((self.history, self.review), before)

    def test_unknown_method_rejected_even_for_missing_review(self):
        with self.assertRaisesRegex(ValueError, 'unknown_no_reaction_daily_scale_method'):
            self.call(method='unknown')
        with self.assertRaisesRegex(ValueError, 'unknown_no_reaction_daily_scale_method'):
            review_module.validate_no_reaction_review(None, [], 100., self.signal_open, daily_scale_method='unknown')


if __name__ == '__main__':
    unittest.main()
