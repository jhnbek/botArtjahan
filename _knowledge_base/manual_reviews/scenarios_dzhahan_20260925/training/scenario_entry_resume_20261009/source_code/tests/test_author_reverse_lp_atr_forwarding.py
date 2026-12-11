"""Repeated D1 LP validation must use the same ATR as its causal ledger."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import importlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot import scenario_reviewed_reverse_lp_atr as route
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
from knowledge_bot.scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE, LEGACY_DAILY_SCALE
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from tests.corpus_fixture import load_prepared_cases
from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA
from tests.test_reviewed_reverse_lp_atr import fixture, PERMISSION


ROOT = Path(__file__).resolve().parents[1]
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'


def probe(side='long', *, method=AUTHOR_DAILY_SCALE, explicit=None, change=None):
    cutoff = PERMISSION + 3*HOUR
    d, h, review, base = fixture(side, cutoff, cutoff+1000)
    if method is not None:
        base['daily_prerequisite_ledger']['daily_scale_method'] = method
        base['daily_false_breakout']['daily_scale_method'] = method
    if change:
        change(d, h, review, base)
    event = dict(price=100+(1 if side == 'long' else -1)*closed_hourly_atr(h, cutoff)['value'],
                 observed_at_ms=cutoff+1000)
    with patch.object(route, 'assess_daily_false_breakout',
                      wraps=route.assess_daily_false_breakout) as spy:
        result = route.apply_reviewed_reverse_lp_atr(base, d, h, 100, cutoff, PERMISSION-DAY,
            reverse_lp_atr_review=review, price_event=event, market_symbol='UNITUSDT',
            market_category='linear', daily_scale_method=explicit)
    return result, spy


class AuthorReverseLPATRForwardingTests(unittest.TestCase):
    def test_fast_helper_inherits_author_scale_and_mirrors_direction(self):
        for side in ('long', 'short'):
            result, spy = probe(side)
            self.assertEqual(result['action'], side)
            self.assertEqual(spy.call_count, 1)
            self.assertEqual(spy.call_args.kwargs['daily_scale_method'], AUTHOR_DAILY_SCALE)

    def test_real_geometry_difference_cannot_reuse_legacy_LP(self):
        def minor_piercing(d, h, review, base):
            d[-1]['high'] = 100.026
            review['signal_daily_bar'] = deepcopy(d[-1])
        legacy, legacy_spy = probe(method=None, change=minor_piercing)
        author, author_spy = probe(change=minor_piercing)
        self.assertEqual(legacy['action'], 'long')
        self.assertEqual(author['action'], 'wait')
        self.assertEqual(author['reviewed_reverse_lp_atr']['status'],
                         'reviewed_opposite_D1_LP_failure_not_reproduced')
        self.assertEqual(legacy_spy.call_args.kwargs['daily_scale_method'], LEGACY_DAILY_SCALE)
        self.assertEqual(author_spy.call_args.kwargs['daily_scale_method'], AUTHOR_DAILY_SCALE)

    def test_unknown_and_cross_context_scales_fail_before_assessment(self):
        for method, explicit in ((AUTHOR_DAILY_SCALE, LEGACY_DAILY_SCALE),
                                  (LEGACY_DAILY_SCALE, AUTHOR_DAILY_SCALE),
                                  ('unknown', None), (AUTHOR_DAILY_SCALE, 'unknown')):
            with self.subTest(method=method, explicit=explicit), self.assertRaises(ValueError):
                probe(method=method, explicit=explicit)
        def conflict(d, h, review, base):
            base['daily_false_breakout']['daily_scale_method'] = LEGACY_DAILY_SCALE
        with self.assertRaisesRegex(ValueError, 'must_match_original_LP'):
            probe(change=conflict)
        def stale(d, h, review, base):
            base['daily_prerequisite_ledger']['context_known_at_ms'] -= DAY
        with self.assertRaisesRegex(ValueError, 'exact_causal_D1_ledger'):
            probe(change=stale)

    def test_unmarked_historical_helper_retains_explicit_legacy_parity(self):
        implicit, _ = probe(method=None)
        explicit, spy = probe(method=None, explicit=LEGACY_DAILY_SCALE)
        self.assertEqual(implicit, explicit)
        self.assertEqual(spy.call_args.kwargs['daily_scale_method'], LEGACY_DAILY_SCALE)

    def test_public_predictor_forwards_selected_mode_to_helper(self):
        d, h, review, base = fixture()
        for method in (AUTHOR_DAILY_SCALE, LEGACY_DAILY_SCALE):
            with patch.object(route, 'predict_with_retained_chop_breakout', return_value=base) as prior, \
                    patch.object(route, 'apply_reviewed_reverse_lp_atr', return_value=base) as helper:
                result = route.predict_with_reviewed_reverse_lp_atr(d, h, 100,
                    PERMISSION+3*HOUR, PERMISSION-DAY, {}, daily_scale_method=method)
            self.assertIs(result, base)
            self.assertEqual(prior.call_args.kwargs['daily_scale_method'], method)
            self.assertEqual(helper.call_args.kwargs['daily_scale_method'], method)


class PublicAuthorChainNoLegacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((T/'d1_tie260_quarantine_20261008/model.json').read_text(encoding='utf-8'))
        assert cls.model['feature_schema'] == AUTHOR_ATR_SCHEMA
        state = json.loads((T/'TRAINING_STATE.json').read_text(encoding='utf-8'))
        cls.maps = {key: json.loads((T/value).read_text(encoding='utf-8'))
                    for key, value in state['current_context_review_inputs'].items()}
        # Keep this regression bound to the V1 repeated-assessment path it
        # protects. V2 causal chop has its own active-path instrumentation.
        cls.maps['reverse_lp_atr_review'] = json.loads(
            (T/'direction_entry_260_307_20261007/review_inputs.json').read_text(encoding='utf-8'))
        cls.cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]
                     if c['scenario_id'] in (185, 307)}

    def test_public_author_model_never_calls_legacy_ATR_geometry_or_features(self):
        # Patch imported aliases too: changing only the defining module would
        # miss the exact repeated-call regression this test is intended to stop.
        forbidden = {
            'scenario_prerequisites': ('analyze_prerequisites', 'prerequisite_features_from_ohlc'),
            'daily_false_breakout_pipeline': ('analyze_prerequisites',),
            'scenario_daily_prerequisite_ledger': ('analyze_prerequisites',),
            'scenario_no_reaction_review': ('analyze_prerequisites',),
            'scenario_hourly_false_breakout': ('analyze_prerequisites',),
            'unified_setup_pipeline': ('context_features', 'entry_features'),
            'level_structure': ('atr_series',),
        }
        calls = []
        original = route.assess_daily_false_breakout
        def guarded(*args, **kwargs):
            self.assertEqual(kwargs.get('daily_scale_method'), AUTHOR_DAILY_SCALE)
            calls.append(kwargs['daily_scale_method'])
            return original(*args, **kwargs)
        with ExitStack() as stack:
            for module, names in forbidden.items():
                obj = importlib.import_module('knowledge_bot.'+module)
                for name in names:
                    stack.enter_context(patch.object(obj, name,
                        side_effect=AssertionError('legacy active call: '+module+'.'+name)))
            stack.enter_context(patch.object(route, 'assess_daily_false_breakout', side_effect=guarded))
            for sid, hour, minute, price in ((185,3,22,.09922),(307,6,1,305.42)):
                case = self.cases[sid]
                history = {tf: load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')}
                cutoff = case['signal_d1_open_time_ms']+DAY+hour*HOUR
                kwargs = {key: mapping.get(str(sid)) for key, mapping in self.maps.items()}
                review = kwargs['reverse_lp_atr_review']
                source = ROOT/review['source_ref']
                self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), review['source_sha256'])
                result = predict_with_author_daily_atr(history['daily'], history['hourly'],
                    case['level'], cutoff, case['signal_d1_open_time_ms'], self.model,
                    **kwargs, level_bounds=review['level_bounds'],
                    market_symbol=case['market_symbol'], market_category=case['market_category'],
                    price_event=dict(price=price,observed_at_ms=cutoff+minute*60_000))
                self.assertEqual(result['daily_prerequisite_ledger']['daily_scale_method'], AUTHOR_DAILY_SCALE)
                self.assertEqual(result['action'], 'long')
        self.assertGreaterEqual(len(calls), 2)


if __name__ == '__main__':
    unittest.main()
