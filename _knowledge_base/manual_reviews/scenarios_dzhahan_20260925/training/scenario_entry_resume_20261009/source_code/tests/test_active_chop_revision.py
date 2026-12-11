"""Public active-model dispatch of the author-reviewed chop/ATR family."""
from copy import deepcopy
from contextlib import ExitStack
import hashlib
import importlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr
from tests.corpus_fixture import load_prepared_cases


ROOT = Path(__file__).resolve().parents[1]
T = COLLECTION / 'training'
S = T / 'reaction_retest_resume_20261008'


class ActiveChopRevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        state = json.loads((S / 'source_checkpoint/TRAINING_STATE.json').read_text(encoding='utf8'))
        cls.maps = {k: json.loads((T / v).read_text(encoding='utf8'))
                    for k, v in state['current_context_review_inputs'].items()}
        cls.maps['reverse_lp_atr_review'] = json.loads((S / 'review_inputs.json').read_text(encoding='utf8'))
        cls.cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]
                     if c['scenario_id'] in (185, 307)}
        cls.history = {sid: [load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')]
                       for sid, c in cls.cases.items()}
        for review in cls.maps['reverse_lp_atr_review'].values():
            assert hashlib.sha256((ROOT / review['source_ref']).read_bytes()).hexdigest() == review['source_sha256']

    def predict(self, sid, hour, *, atr_multiple=None, price=None, minute=1,
                poison=False, daily_review=None):
        c = self.cases[sid]
        d, h = deepcopy(self.history[sid])
        cutoff = c['signal_d1_open_time_ms'] + DAY + hour * HOUR
        if atr_multiple is not None:
            price = c['level'] + closed_author_atr(h, cutoff, interval_ms=HOUR)['value'] * atr_multiple
        if poison:
            for bars, boundary in ((d, c['signal_d1_open_time_ms'] + DAY), (h, cutoff)):
                for bar in bars:
                    if bar['close_time_ms'] > boundary:
                        for key in ('open', 'high', 'low', 'close'):
                            bar[key] *= 9.0
        context = {k: v.get(str(sid)) for k, v in self.maps.items()}
        if daily_review is not None:
            context['daily_direction_review'] = daily_review
        review = context['reverse_lp_atr_review']
        return predict_active_scenario(d, h, c['level'], cutoff, c['signal_d1_open_time_ms'],
            manifest_path=S / 'source_checkpoint/ACTIVE_SCENARIO_MODEL.json',
            price_event=dict(price=price, observed_at_ms=cutoff + minute * 60000),
            level_bounds=review['level_bounds'], market_symbol=c['market_symbol'],
            market_category=c['market_category'], **context)

    def test_hypothetical_quote_after_observed_chop_requires_one_ATR(self):
        # Quotes at these early hours are deliberately synthetic, not history.
        for sid, hour in ((185, 2), (307, 4)):
            with self.subTest(scenario=sid):
                self.assertEqual(self.predict(sid, hour, atr_multiple=.999)['action'], 'wait')
                result = self.predict(sid, hour, atr_multiple=1.001)
                self.assertEqual(result['action'], 'long')
                self.assertEqual(result['selected_setup'], 'reviewed_chop_ATR')
                self.assertFalse(result['reviewed_chop_atr']['review']['H1_arming_time_supplied_by_review'])
                self.assertFalse(result['post_D1_LP_response_trace']['authorizes_entry'])
                self.assertFalse(result['active_model']['legacy_fallback_used'])
                self.assertFalse(result['automatic_order_execution_allowed'])

    def test_real_previously_verified_minute_quotes_still_enter(self):
        for sid, hour, minute, price in ((185, 3, 22, .09922), (307, 6, 1, 305.42)):
            result = self.predict(sid, hour, minute=minute, price=price)
            self.assertEqual(result['action'], 'long')
            self.assertTrue(result['execution_signal'])
            self.assertEqual(result['setup_expiry']['deadline_ms'],
                             self.cases[sid]['signal_d1_open_time_ms'] + DAY + 30 * HOUR)

    def test_public_path_is_causal(self):
        for sid, hour in ((185, 2), (307, 4)):
            self.assertEqual(self.predict(sid, hour, atr_multiple=1.001),
                             self.predict(sid, hour, atr_multiple=1.001, poison=True))

    def test_daily_guard_runs_after_new_chop_entry(self):
        # An opposite selected D1 must veto this LONG, never relabel it SHORT.
        opposite = deepcopy(self.maps['daily_direction_review']['307'])
        opposite['confirmed_direction'] = 'short'
        result = self.predict(307, 4, atr_multiple=1.001, daily_review=opposite)
        self.assertEqual(result['action'], 'wait')
        self.assertFalse(result['execution_signal'])
        self.assertTrue(result['daily_direction_guard']['blocked_existing_signal'])

    def test_new_active_branch_never_uses_legacy_ATR(self):
        from knowledge_bot import scenario_reviewed_chop_atr as route
        forbidden = {
            'scenario_prerequisites': ('analyze_prerequisites', 'prerequisite_features_from_ohlc'),
            'daily_false_breakout_pipeline': ('analyze_prerequisites',),
            'scenario_daily_prerequisite_ledger': ('analyze_prerequisites',),
            'scenario_no_reaction_review': ('analyze_prerequisites',),
            'scenario_hourly_false_breakout': ('analyze_prerequisites',),
            'unified_setup_pipeline': ('context_features', 'entry_features'),
            'level_structure': ('atr_series',),
        }
        original = route.assess_daily_false_breakout
        calls = []

        def guarded(*args, **kwargs):
            self.assertEqual(kwargs['daily_scale_method'], 'author_prior_closed_D1_ATR5')
            calls.append(kwargs['daily_scale_method'])
            return original(*args, **kwargs)

        with ExitStack() as stack:
            for module, names in forbidden.items():
                obj = importlib.import_module('knowledge_bot.' + module)
                for name in names:
                    stack.enter_context(patch.object(obj, name,
                        side_effect=AssertionError('legacy active ATR call: ' + module + '.' + name)))
            stack.enter_context(patch.object(route, 'assess_daily_false_breakout', side_effect=guarded))
            for sid, hour in ((185, 2), (307, 4)):
                self.assertEqual(self.predict(sid, hour, atr_multiple=1.001)['action'], 'long')
        self.assertEqual(len(calls), 2)


if __name__ == '__main__':
    unittest.main()
