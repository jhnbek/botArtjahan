from copy import deepcopy
import hashlib
import json
import unittest

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_direction_review import apply_reviewed_daily_tie
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites


class AuthorDailyDirectionTieTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from knowledge_bot.train_corrected_action_candidate import execute
        from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
        training = COLLECTION / 'training'
        cases, _, _ = load_prepared_cases(COLLECTION)
        cls.case = next(c for c in cases if c['scenario_id'] == 145)
        cls.histories = {tf: load_case_history(COLLECTION, cls.case, tf)
                         for tf in ('daily', 'hourly')}
        cls.review = json.loads((training / 'direction_accumulation_reviews_20261002' /
                                'review_inputs.json').read_text(encoding='utf-8'))['145']
        cls.opening = cls.case['signal_d1_open_time_ms']
        cls.known = cls.opening + DAY
        cls.level = cls.case['level']
        cls.ledger = build_daily_prerequisite_ledger(cls.histories['daily'], cls.level,
            cls.known, cls.opening, intraday_accumulation_review=cls.review,
            market_symbol=cls.case['market_symbol'], market_category=cls.case['market_category'])
        cls.assessment = count_prerequisites(cls.ledger['facts'], cls.known)
        model = json.loads((training / 'unified_setup_candidate/model.json').read_text(encoding='utf-8'))
        states = [json.loads(line) for line in
                  (training / 'confirmation_distance_20261002/training_states.jsonl').read_text(
                      encoding='utf-8').splitlines()]
        cls.bases = {}
        cls.bounds = {}
        for at in (cls.known, cls.known + HOUR):
            state = next(s for s in states if s['scenario_id'] == 145 and s['cutoff_ms'] == at)
            bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
            base = execute(cls.case, cls.histories, state, model, 'at_confirmation')
            cls.bases[at] = apply_pre_daily_reclaim(base, cls.histories['hourly'], cls.level,
                at, cls.opening, level_bounds=bounds,
                price_event=dict(price=state['snapshot']['last_closed_price'], observed_at_ms=at))
            cls.bounds[at] = bounds

    def apply(self, base=None, assessment=None, hourly=None, at=None, ledger=None):
        at = self.known + HOUR if at is None else at
        return apply_reviewed_daily_tie(
            self.bases[self.known+HOUR] if base is None else base,
            self.ledger if ledger is None else ledger,
            self.assessment if assessment is None else assessment,
            self.histories['hourly'] if hourly is None else hourly,
            self.level, at, self.opening, level_bounds=self.bounds[self.known+HOUR])

    def test_bound_author_source_and_real_D1_counts(self):
        for source in (self.review, self.review['daily_direction_review']):
            digest = hashlib.sha256((COLLECTION / source['source_ref']).read_bytes()).hexdigest()
            self.assertEqual(digest, source['source_sha256'])
        self.assertIs(self.ledger['close_at_extreme']['confirmed'], False)
        self.assertEqual(self.assessment['counts'], {'long': 1, 'short': 1})
        votes = {(fact['prerequisite_id'], fact['direction']) for fact in self.assessment['votes']}
        self.assertEqual(votes, {('D1.close_beyond_level', 'long'),
                                 ('D1.paranormal_approach', 'short')})

    def test_real_closed_H1_resolves_tie_at_01_UTC_without_new_vote_or_clock(self):
        base = self.bases[self.known+HOUR]
        self.assertEqual(base['action'], 'long')
        result = self.apply()
        self.assertEqual(result['action'], 'long')
        self.assertEqual(result['chosen_direction'], 'long')
        self.assertTrue(result['daily_tie_H1_review']['applied'])
        self.assertEqual(result['prerequisite_majority']['counts'], {'long': 1, 'short': 1})
        self.assertEqual(result['setup_cycle'], base['setup_cycle'])
        self.assertEqual(result['setup_expiry'], base['setup_expiry'])
        self.assertEqual(result['execution_condition'], base['execution_condition'])

    def test_D1_close_cannot_use_the_next_H1(self):
        base = self.bases[self.known]
        result = self.apply(base=base, at=self.known)
        self.assertEqual(result['action'], 'wait')
        self.assertFalse(result['daily_tie_H1_review']['applied'])

    def test_zero_votes_or_strict_opposite_majority_cannot_be_overridden(self):
        cases = [count_prerequisites([], self.known)]
        facts = self.ledger['facts'] + [dict(prerequisite_id='other_confirmed_short',
            direction='short', confirmed=True, known_at_ms=self.known)]
        cases.append(count_prerequisites(facts, self.known))
        for assessment in cases:
            with self.subTest(counts=assessment['counts']):
                result = self.apply(assessment=assessment)
                self.assertEqual(result['action'], 'wait')
                self.assertFalse(result['daily_tie_H1_review']['applied'])

    def test_no_author_review_leaves_generic_tie_waiting(self):
        ledger = {**self.ledger, 'author_daily_direction_review': None}
        result = self.apply(ledger=ledger)
        self.assertEqual(result['action'], 'wait')
        self.assertNotIn('daily_tie_H1_review', result)

    def test_expired_base_WAIT_is_preserved_without_reading_H1(self):
        at = self.known + 30*HOUR
        base = deepcopy(self.bases[self.known+HOUR])
        base.update(action='wait', execution_signal=False, predicts_entry=False,
                    decision_time_ms=at, observed_at_ms=at, reason='scenario_expired')
        base['setup_expiry'] = {'expired': True, 'deadline_ms': at}
        base['execution_condition'] = {'execution_signal': False, 'trigger': None}
        result = self.apply(base=base, hourly=[], at=at)
        self.assertEqual(result['action'], 'wait')
        self.assertEqual(result['reason'], 'scenario_expired')
        self.assertEqual(result['setup_expiry'], base['setup_expiry'])
        self.assertFalse(result['daily_tie_H1_review']['applied'])

    def test_future_H1_OHLC_cannot_change_result(self):
        hourly = deepcopy(self.histories['hourly'])
        for bar in hourly:
            if bar['close_time_ms'] > self.known + HOUR:
                bar.update(open=float('nan'), high=-1., low=100., close=float('nan'))
        self.assertEqual(self.apply(), self.apply(hourly=hourly))

    def test_wrong_level_or_nested_review_type_is_rejected(self):
        for replacement in ([], {**self.review['daily_direction_review'], 'level': self.level+.01}):
            review = deepcopy(self.review)
            review['daily_direction_review'] = replacement
            with self.subTest(review=replacement), self.assertRaises(ValueError):
                build_daily_prerequisite_ledger(self.histories['daily'], self.level, self.known,
                    self.opening, intraday_accumulation_review=review,
                    market_symbol=self.case['market_symbol'], market_category=self.case['market_category'])

    def test_mirrored_review_swaps_D1_votes_and_closed_H1_entry(self):
        daily = [b for b in self.histories['daily'] if b['close_time_ms'] <= self.known][-80:]
        hourly = [b for b in self.histories['hourly'] if b['close_time_ms'] <= self.known+HOUR][-80:]
        centre = max(b['high'] for b in daily+hourly) + 100.

        def mirror(bar):
            return {**bar, 'open': centre-bar['open'], 'high': centre-bar['low'],
                    'low': centre-bar['high'], 'close': centre-bar['close']}

        review = deepcopy(self.review)
        review['signal_daily_bar'] = mirror(review['signal_daily_bar'])
        review['direction'] = 'short'
        direction_review = review['daily_direction_review']
        direction_review['level'] = centre-self.level
        for fact in direction_review['premises']:
            fact['direction'] = 'short' if fact['direction'] == 'long' else 'long'
        ledger = build_daily_prerequisite_ledger([mirror(b) for b in daily], centre-self.level,
            self.known, self.opening, intraday_accumulation_review=review,
            market_symbol=self.case['market_symbol'], market_category=self.case['market_category'])
        assessment = count_prerequisites(ledger['facts'], self.known)
        self.assertEqual(assessment['counts'], {'long': 1, 'short': 1})
        self.assertEqual({(f['prerequisite_id'], f['direction']) for f in assessment['votes']},
                         {('D1.close_beyond_level', 'short'), ('D1.paranormal_approach', 'long')})
        base = deepcopy(self.bases[self.known+HOUR])
        base.update(action='short', predicted_direction='short')
        bounds = self.bounds[self.known+HOUR]
        result = apply_reviewed_daily_tie(base, ledger, assessment, [mirror(b) for b in hourly],
            centre-self.level, self.known+HOUR, self.opening,
            level_bounds=(centre-bounds[1], centre-bounds[0]))
        self.assertEqual(result['action'], 'short')
        self.assertTrue(result['daily_tie_H1_review']['applied'])


if __name__ == '__main__':
    unittest.main()
