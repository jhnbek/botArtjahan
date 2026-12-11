"""Author High-Low1.8 migration: scale provenance, reviews and causal gates."""
from copy import deepcopy
import json
import unittest

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.daily_false_breakout_pipeline import assess_daily_false_breakout
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_daily_direction_guard import apply_daily_direction_guard
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_entry_execution import SCHEMA as EXECUTION_SCHEMA
from knowledge_bot.scenario_no_reaction_review import SCHEMA_WITHOUT_PN
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_setup_expiry import apply_setup_expiry
from tests.test_daily_false_breakout_pipeline import data, mirror, SIGNAL, CLOSE
from tests import test_no_reaction_review as no_reaction_fixtures


class DailyPNRangeScaleTests(unittest.TestCase):
    def call(self, d, h, *, geometry='legacy_prior_TR14', pn='D1'):
        return assess_daily_false_breakout(d, h, 100., CLOSE, SIGNAL,
            near_close_fraction=.003, pn_timeframe=pn, daily_scale_method=geometry)

    def test_full_range_threshold_and_mirror_do_not_require_large_body(self):
        for geometry in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5'):
            for reflect in (False, True):
                d, h = data(close=100.2, opening=100.3)
                d[-1].update(high=101.7, low=99.)
                if reflect:
                    d, h = mirror(d), mirror(h)
                result = self.call(d, h, geometry=geometry)
                self.assertTrue(result['pn_daily'])
                self.assertAlmostEqual(result['daily_range_prior_ATR'], 1.8)
                self.assertLess(result['daily_body_prior_ATR'], .1)
                self.assertEqual(result['pn_daily_ATR_evidence']['as_of_close_time_ms'], SIGNAL)
                self.assertFalse(result['execution_signal'])
                self.assertFalse(result['body_used_for_PN_classification'])

    def test_legacy_geometry_does_not_feed_gap_true_range_to_PN(self):
        d, h = data(close=100.2, opening=100.3)
        for i, b in enumerate(d[:-1]):
            centre = 110.+30*(i % 2)
            b.update(open=centre, close=centre, high=centre+1., low=centre-1.)
        d[-1].update(high=102.6, low=99.)
        results = [self.call(d, h, geometry=g) for g in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5')]
        for result in results:
            self.assertTrue(result['pn_daily'])
            self.assertEqual(result['pn_daily_ATR_evidence']['value'], 2.)
            self.assertAlmostEqual(result['daily_range_prior_ATR'], 1.8)
        self.assertEqual(results[0]['pn_daily_ATR_evidence'], results[1]['pn_daily_ATR_evidence'])

    def test_subject_range_and_future_OHLC_never_enter_its_prior_ATR(self):
        d, h = data(close=100.2, opening=100.3)
        d[-1].update(high=101.69, low=99.)
        before = self.call(d, h)
        self.assertFalse(before['pn_daily'])
        changed = deepcopy(d)
        changed[-1]['high'] = 130.
        widened = self.call(changed, h)
        self.assertTrue(widened['pn_daily'])
        self.assertEqual(before['pn_daily_ATR_evidence'], widened['pn_daily_ATR_evidence'])
        changed.append(dict(open_time_ms=CLOSE, close_time_ms=CLOSE+DAY,
            open='future', high=None, low=-1, close=float('nan')))
        hh = deepcopy(h)+[dict(open_time_ms=CLOSE, close_time_ms=CLOSE+HOUR,
            open='future', high=None, low=-1, close=float('nan'))]
        self.assertEqual(widened, self.call(changed, hh))

    def test_hourly_PN_uses_full_range_and_its_own_prior_author_scale(self):
        for reflect in (False, True):
            d, h = data()
            h[-1].update(open=100.2, close=100.2, high=100.5, low=99.9)
            if reflect:
                d, h = mirror(d), mirror(h)
            result = self.call(d, h, pn='H1')
            self.assertTrue(result['pn_hourly'])
            evidence = result['pn_hourly_evidence']
            self.assertEqual(evidence['known_at_ms'], CLOSE)
            self.assertEqual(evidence['body_prior_ATR'], 0.)
            self.assertAlmostEqual(evidence['range_prior_ATR'], 2.)
            self.assertAlmostEqual(evidence['prior_author_ATR']['value'], .3)
            self.assertEqual(evidence['prior_author_ATR']['as_of_close_time_ms'], CLOSE-HOUR)


class NoReactionRangeScaleTests(unittest.TestCase):
    def setUp(self):
        self.f = no_reaction_fixtures.NoReactionReviewTests('test_absent_review_does_not_infer_context')
        self.f.setUp()

    def test_tail_only_numeric_PN_keeps_explicit_withdrawal_and_removes_both_dependent_votes(self):
        self.f.daily[-2]['low'] = 91.8
        self.f.review.update(schema=SCHEMA_WITHOUT_PN, daily_counts={'long': 1, 'short': 1},
            prior_PN_confirmed=False, no_pullback_after_PN_confirmed=False,
            prior_daily_bar=deepcopy(self.f.daily[-2]))
        for geometry in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5'):
            result = self.f.call(daily_scale_method=geometry)
            observation = result['observation']
            self.assertEqual(observation['prior_body_ATR'], 1.)
            self.assertTrue(observation['prior_PN_numeric_range_1_8_ATR'])
            self.assertFalse(observation['prior_PN_author_confirmation'])
            self.assertTrue(observation['prior_PN_label_disagrees_with_numeric_proxy'])
            self.assertFalse(observation['author_PN_label_overridden_by_numeric_observation'])
            self.assertEqual([f['prerequisite_id'] for f in result['facts']], ['D1.prior_approach_close_near_level'])

    def test_legacy_geometry_still_uses_author_scale_excluding_both_reviewed_D1s(self):
        for i, b in enumerate(self.f.daily[:-2]):
            centre = 60.+20*(i % 2)
            b.update(open=centre, close=centre, high=centre+2., low=centre-2.)
        results = [self.f.call(daily_scale_method=g) for g in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5')]
        for result in results:
            observation = result['observation']
            self.assertEqual(observation['prior_scale'], 4.)
            self.assertEqual(observation['prior_body_ATR'], 1.)
            self.assertEqual(observation['PN_daily_scale_method'], 'author_prior_closed_D1_ATR5')
            self.assertEqual(observation['prior_scale_evidence']['as_of_close_time_ms'], self.f.opening-DAY)
            self.assertFalse(observation['prior_PN_numeric_range_1_8_ATR'])
        self.assertEqual(results[0]['observation']['prior_scale_evidence'], results[1]['observation']['prior_scale_evidence'])


class RealReviewedRangePNTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Historical prepared feature vectors are verified against their
        # archived producer, never accepted as newly computed W features.
        from tests.corpus_fixture import load_prepared_cases
        cls.cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
        cls.history = {}
        for sid in (38, 145, 264, 273, 307):
            c = cls.cases[sid]
            cls.history[sid] = load_case_history(COLLECTION, c, 'daily')
            assert digest(COLLECTION/c['source_daily_cache']) == c['source_daily_cache_sha256']
        t = COLLECTION/'training'
        cls.accumulation = json.loads((t/'general_chop_minute_audit_20261008/accumulation_review_inputs.json').read_text(encoding='utf-8'))
        cls.direction = json.loads((t/'general_chop_minute_audit_20261008/direction_review_inputs.json').read_text(encoding='utf-8'))
        cls.no_reaction = json.loads((t/'remove_pn264_20261008/review_inputs.json').read_text(encoding='utf-8'))
        cls.day_direction = json.loads((t/'compression215_resume_20261008/reviewed_daily_direction_inputs.json').read_text(encoding='utf-8'))
        for mapping in (cls.accumulation, cls.direction, cls.no_reaction, cls.day_direction):
            for review in mapping.values():
                path = COLLECTION/review['source_ref']
                if not path.exists():
                    path = COLLECTION.parents[2]/review['source_ref']
                assert digest(path) == review['source_sha256']

    def ledger(self, sid, geometry='author_prior_closed_D1_ATR5'):
        c = self.cases[sid]
        return build_daily_prerequisite_ledger(self.history[sid], c['level'],
            c['signal_d1_open_time_ms']+DAY, c['signal_d1_open_time_ms'],
            daily_scale_method=geometry, market_symbol=c['market_symbol'], market_category=c['market_category'],
            intraday_accumulation_review=self.accumulation.get(str(sid)),
            direction_prerequisite_review=self.direction.get(str(sid)),
            no_reaction_review=self.no_reaction.get(str(sid)))

    def test_145_absent_273_present_38_wick_failure_and_new_range_PN(self):
        for sid, accumulation, confirmed in ((145, False, False), (273, True, True), (38, True, False)):
            for geometry in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5'):
                with self.subTest(sid=sid, geometry=geometry):
                    ledger = self.ledger(sid, geometry)
                    extreme = ledger['close_at_extreme']
                    self.assertTrue(extreme['paranormal'])
                    self.assertGreaterEqual(extreme['range_prior_ATR'], 1.8)
                    self.assertEqual(extreme['intraday_accumulation_confirmed'], accumulation)
                    self.assertEqual(extreme['confirmed'], confirmed)
                    self.assertFalse(extreme['body_used_for_PN_classification'])
                    self.assertEqual(extreme['paranormal_minimum_range_ATR'], 1.8)
                    if sid == 38:
                        self.assertGreater(extreme['wick_body_fraction'], .1)
                        self.assertFalse(extreme['body_wick_qualifies'])
                    if sid == 145:
                        pn = next(f for f in ledger['facts'] if f['prerequisite_id'] == 'D1.paranormal_approach')
                        self.assertEqual(pn['direction'], 'short')
                        self.assertGreaterEqual(pn['evidence']['range_prior_ATR'], 1.8)

    def test_264_manual_PN_removal_stays_one_to_one(self):
        ledger = self.ledger(264)
        counts = count_prerequisites(ledger['facts'], self.cases[264]['signal_d1_open_time_ms']+DAY)['counts']
        self.assertEqual(counts, {'long': 1, 'short': 1})
        observation = ledger['author_no_reaction_context']['observation']
        self.assertFalse(observation['prior_PN_author_confirmation'])
        self.assertFalse(observation['prior_PN_numeric_range_1_8_ATR'])
        self.assertAlmostEqual(observation['prior_range_ATR'], .8580508474576247)
        self.assertFalse(any('paranormal' in f['prerequisite_id'] for f in ledger['facts']))

    def test_307_explicit_D1_LONG_still_blocks_an_opposite_H1_trigger_without_reusing_it(self):
        sid = 307
        c = self.cases[sid]
        opening = c['signal_d1_open_time_ms']
        known = opening+DAY
        ledger = self.ledger(sid)
        base = dict(schema=EXECUTION_SCHEMA, action='short', execution_signal=True, predicts_entry=True,
            predicted_direction='short', selected_setup='independent_H1_guard_probe',
            reason='existing_short_trigger', decision_time_ms=known, observed_at_ms=known,
            setup_cycle=f'{opening}:{float(c["level"]).hex()}:short', daily_prerequisite_ledger=ledger,
            research_only=True, automatic_order_execution_allowed=False)
        base = apply_setup_expiry(base, setup_known_at_ms=known, observed_at_ms=known)
        result = apply_daily_direction_guard(base, self.history[sid], c['level'], known, opening,
            daily_direction_review=self.day_direction['307'], price_event=None,
            market_symbol=c['market_symbol'], market_category=c['market_category'])
        self.assertEqual(result['action'], 'wait')
        self.assertFalse(result['execution_signal'])
        self.assertEqual(result['predicted_direction'], 'short')
        self.assertEqual(result['daily_direction_guard']['confirmed_daily_direction'], 'long')
        self.assertEqual(result['setup_cycle'], base['setup_cycle'])
        self.assertEqual(result['setup_expiry'], base['setup_expiry'])


if __name__ == '__main__':
    unittest.main()
