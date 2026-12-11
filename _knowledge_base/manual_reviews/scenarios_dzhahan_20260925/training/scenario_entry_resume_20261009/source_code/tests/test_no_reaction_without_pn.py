"""The author's PN removal changes premises, not H1 execution or old reviews."""
from copy import deepcopy
import importlib.util
import json
import unittest

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_automatic_confirmation_zone import predict_with_automatic_confirmation_zone
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_no_reaction_review import SCHEMA, SCHEMA_WITHOUT_PN, validate_no_reaction_review
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from tests.corpus_fixture import load_prepared_cases
from tests import test_no_reaction_review as old_fixtures


class NoReactionWithoutPNContractTests(unittest.TestCase):
    def setUp(self):
        self.f = old_fixtures.NoReactionReviewTests('test_absent_review_does_not_infer_context')
        self.f.setUp()
        self.old_review = deepcopy(self.f.review)
        self.f.review.update(schema=SCHEMA_WITHOUT_PN, daily_counts=dict(long=1, short=1),
                             prior_PN_confirmed=False, no_pullback_after_PN_confirmed=False)

    def test_v2_keeps_only_independent_prior_near_close_fact(self):
        before = deepcopy(self.f.review)
        result = self.f.call()
        self.assertEqual([(f['prerequisite_id'], f['direction']) for f in result['facts']],
                         [('D1.prior_approach_close_near_level', 'long')])
        fact = result['facts'][0]
        self.assertEqual(fact['known_at_ms'], self.f.opening+DAY)
        self.assertTrue(fact['confirmed'])
        self.assertFalse(fact['evidence']['observation']['prior_PN_author_confirmation'])
        self.assertFalse(result['observation']['prior_PN_label_disagrees_with_numeric_proxy'])
        self.assertTrue(result['hourly_market_validation_pending'])
        self.assertEqual(self.f.review, before)

    def test_v2_requires_both_PN_flags_explicitly_false(self):
        for key in ('prior_PN_confirmed', 'no_pullback_after_PN_confirmed'):
            for value in (True, 0, 1, None, 'false'):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    self.f.call(review={**self.f.review, key: value})
            missing = deepcopy(self.f.review); del missing[key]
            with self.assertRaises(ValueError):
                self.f.call(review=missing)

    def test_v2_requires_true_near_close_and_exact_integer_one_to_one_counts(self):
        for value in (False, 1, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.f.call(review={**self.f.review, 'prior_close_near_level_confirmed': value})
        for counts in (None, {}, dict(long=2, short=2), dict(long=1, short=0),
                       dict(long=True, short=True), dict(long=1., short=1.),
                       dict(long=1, short=1, extra=0)):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                self.f.call(review={**self.f.review, 'daily_counts': counts})

    def test_v1_still_requires_PN_flags_and_keeps_three_facts(self):
        self.assertEqual(SCHEMA, 'author_no_reaction_breakout_review_v1')
        old = self.f.call(review=self.old_review)
        self.assertEqual(len(old['facts']), 3)
        self.assertTrue(old['observation']['prior_PN_author_confirmation'])
        with self.assertRaises(ValueError):
            self.f.call(review={**self.f.review, 'schema': SCHEMA})
        with self.assertRaises(ValueError):
            self.f.call(review={**self.old_review, 'schema': SCHEMA_WITHOUT_PN})

    def test_v1_manual_premises_preserved_while_current_numeric_PN_uses_author_range(self):
        path = COLLECTION/'training/remove_pn264_20261008/source_checkpoint/scenario_no_reaction_review.py'
        self.assertEqual(digest(path), '6e90995702697aaa2f356c2dd55986f523dcd5e93f8b112df4c2f494a32d9632')
        spec = importlib.util.spec_from_file_location('knowledge_bot._frozen_no_reaction_review_v1', path)
        old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
        args = (self.old_review, self.f.daily, self.f.level, self.f.opening)
        kw = dict(market_symbol='TESTUSDT', market_category='linear')
        current = validate_no_reaction_review(*args, **kw)
        historical = old.validate_no_reaction_review(*args, **kw)
        self.assertEqual(current['review'], historical['review'])
        keys = ('prerequisite_id', 'direction', 'confirmed', 'known_at_ms', 'timeframe')
        self.assertEqual([{k:f[k] for k in keys} for f in current['facts']],
                         [{k:f[k] for k in keys} for f in historical['facts']])
        self.assertEqual(current['hourly_confirmation_known_at_ms'], historical['hourly_confirmation_known_at_ms'])
        self.assertEqual(current['observation']['paranormal_minimum_range_ATR'], 1.8)
        self.assertFalse(current['observation']['body_used_for_PN_classification'])
        self.assertNotIn('prior_PN_numeric_1_6_ATR', current['observation'])

    def test_v2_mirrors_without_reintroducing_either_PN_fact(self):
        def reflect(b):
            return {**b, 'open': 200-b['open'], 'close': 200-b['close'],
                    'high': 200-b['low'], 'low': 200-b['high']}
        original = self.f.call()
        self.f.daily = [reflect(b) for b in self.f.daily]
        self.f.review.update(approach_direction='short', prior_daily_bar=deepcopy(self.f.daily[-2]),
                             signal_daily_bar=deepcopy(self.f.daily[-1]))
        self.f.review['hourly_review']['direction'] = 'short'
        self.f.review['hourly_review']['adhesion_bars'] = [reflect(b)
            for b in self.f.review['hourly_review']['adhesion_bars']]
        result = self.f.call()
        self.assertEqual([(f['prerequisite_id'], f['direction']) for f in result['facts']],
                         [('D1.prior_approach_close_near_level', 'short')])
        self.assertEqual(result['observation'], original['observation'])

    def test_numeric_PN_cannot_override_explicit_author_removal(self):
        self.f.daily[-2].update(open=92., low=91.9)
        self.f.review['prior_daily_bar'] = deepcopy(self.f.daily[-2])
        result = self.f.call()
        self.assertTrue(result['observation']['prior_PN_numeric_range_1_8_ATR'])
        self.assertFalse(result['observation']['prior_PN_author_confirmation'])
        self.assertTrue(result['observation']['prior_PN_label_disagrees_with_numeric_proxy'])
        self.assertEqual(len(result['facts']), 1)

    def test_D1_facts_never_include_future_H1_and_future_D1_does_not_change_scale(self):
        result = self.f.call()
        for field in ('hourly_review', 'adhesion_bars', 'adhesion_confirmed',
                      'no_false_breakout_reaction_confirmed'):
            self.assertNotIn(field, json.dumps(result['facts']))
        future = dict(open_time_ms=self.f.opening+DAY, close_time_ms=self.f.opening+2*DAY,
                      open=None, high=-1, low=float('nan'), close=float('inf'))
        self.assertEqual(result, self.f.call(daily=self.f.daily+[future]))

    def test_v2_retains_market_source_and_false_breakout_geometry_validation(self):
        for kw in (dict(market_symbol='OTHER'), dict(level=99.),
                   dict(review={**self.f.review, 'source_sha256': 'invalid'}),
                   dict(review={**self.f.review, 'known_at_ms': self.f.opening+DAY+1})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.f.call(**kw)
        history = deepcopy(self.f.daily); history[-1]['high'] = 99.9
        review = {**self.f.review, 'signal_daily_bar': deepcopy(history[-1])}
        with self.assertRaisesRegex(ValueError, 'observed_opposite'):
            self.f.call(daily=history, review=review)


class RealNoReactionWithoutPNTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 264)
        cls.daily, cls.hourly = [load_case_history(COLLECTION, cls.case, tf) for tf in ('daily', 'hourly')]
        t = COLLECTION/'training'
        cls.old = json.loads((t/'no_reaction_264_20261006/review_inputs.json').read_text(encoding='utf8'))['264']
        cls.review = json.loads((t/'remove_pn264_20261008/review_inputs.json').read_text(encoding='utf8'))['264']
        source = COLLECTION/cls.review['source_ref']
        assert digest(source) == cls.review['source_sha256']
        cls.model = json.loads((t/'unified_setup_candidate/model.json').read_text(encoding='utf8'))
        for line in (t/'confirmation_distance_20261002/training_states.jsonl').read_text().splitlines():
            state = json.loads(line)
            if state['scenario_id'] == 264:
                cls.bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']; break
        cls.minutes = verify_minutes(t/'no_reaction_264_20261006/minutes/264.json', cls.case, cls.hourly)
        cls.permission = cls.case['signal_d1_open_time_ms']+DAY

    def predict(self, at, *, review=None, price=None, previous=None, daily=None, hourly=None):
        event = None if price is None else dict(price=price, observed_at_ms=at)
        if previous is not None:
            event['previous_price'] = previous
        return predict_with_automatic_confirmation_zone(
            self.daily if daily is None else daily, self.hourly if hourly is None else hourly,
            self.case['level'], at//HOUR*HOUR, self.case['signal_d1_open_time_ms'], self.model,
            no_reaction_review=self.review if review is None else review, price_event=event,
            level_bounds=self.bounds, market_symbol=self.case['market_symbol'],
            market_category=self.case['market_category'])

    def test_real_264_ledger_removes_exactly_two_dependent_votes_and_keeps_independent_LP(self):
        c = self.case
        common = dict(market_symbol=c['market_symbol'], market_category=c['market_category'])
        old = build_daily_prerequisite_ledger(self.daily, c['level'], self.permission,
            c['signal_d1_open_time_ms'], no_reaction_review=self.old, **common)
        new = build_daily_prerequisite_ledger(self.daily, c['level'], self.permission,
            c['signal_d1_open_time_ms'], no_reaction_review=self.review, **common)
        self.assertEqual(count_prerequisites(old['facts'], self.permission)['counts'], dict(long=2, short=2))
        self.assertEqual(count_prerequisites(new['facts'], self.permission)['counts'], dict(long=1, short=1))
        self.assertEqual({f['prerequisite_id'] for f in new['facts']},
                         {'D1.false_breakout', 'D1.prior_approach_close_near_level'})
        self.assertEqual(next(f for f in new['facts'] if f['prerequisite_id'] == 'D1.false_breakout'),
                         next(f for f in old['facts'] if f['prerequisite_id'] == 'D1.false_breakout'))
        context = new['author_no_reaction_context']
        self.assertFalse(context['observation']['prior_PN_author_confirmation'])
        # Author ATR18.88 is frozen before the assessed20April D1. The
        # historical TR14 descriptor is no longer a PN calculation scale.
        self.assertAlmostEqual(context['observation']['prior_body_ATR'], .7044491525423714)
        self.assertAlmostEqual(context['observation']['prior_range_ATR'], .8580508474576247)
        self.assertFalse(context['observation']['prior_PN_numeric_range_1_8_ATR'])

    def test_real_264_still_waits_for_two_closed_H1_and_then_an_observed_crossing(self):
        for hours in (0, 1, 2):
            at = self.permission+hours*HOUR
            old, new = self.predict(at, review=self.old), self.predict(at)
            self.assertEqual(new['action'], 'wait')
            self.assertEqual(new['reason'], old['reason'])
            self.assertEqual(new['prerequisite_majority']['counts'], dict(long=1, short=1))
        at = self.permission+2*HOUR+11*60_000
        b = next(b for b in self.minutes['bars'] if b['close_time_ms'] == at)
        self.assertEqual(b['close'], 634.1)
        old = self.predict(at, review=self.old, price=b['close'], previous=b['open'])
        new = self.predict(at, price=b['close'], previous=b['open'])
        self.assertEqual(new['action'], 'long')
        for key in ('action', 'selected_setup', 'reason', 'setup_cycle', 'setup_expiry'):
            self.assertEqual(new[key], old[key])
        for key in new['execution_condition']:
            if key not in ('source_ref', 'source_sha256'):
                self.assertEqual(new['execution_condition'][key], old['execution_condition'][key])
        self.assertEqual(new['execution_condition']['source_ref'], self.review['source_ref'])
        self.assertEqual(new['execution_condition']['source_sha256'], self.review['source_sha256'])

    def test_real_v2_future_prices_do_not_change_entry_and_original_30h_expires(self):
        at = self.permission+2*HOUR+11*60_000
        b = next(b for b in self.minutes['bars'] if b['close_time_ms'] == at)
        expected = self.predict(at, price=b['close'], previous=b['open'])
        d, h = deepcopy(self.daily), deepcopy(self.hourly)
        for bars, known in ((d, self.permission), (h, self.permission+2*HOUR)):
            for row in bars:
                if row['close_time_ms'] > known:
                    row.update(open=float('nan'), high=-1, low=1e9, close=float('nan'))
        self.assertEqual(self.predict(at, price=b['close'], previous=b['open'], daily=d, hourly=h), expected)
        deadline = self.permission+30*HOUR
        expired = self.predict(deadline, price=634.1, previous=632.1)
        self.assertEqual(expired['action'], 'wait')
        self.assertEqual(expired['reason'], 'scenario_expired_after_30h')
        self.assertEqual(expired['setup_expiry']['deadline_ms'], deadline)


if __name__ == '__main__':
    unittest.main()
