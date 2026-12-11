from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_reviewed_approach import reviewed_approach_fact, SCHEMA


class ReviewedApproachTests(unittest.TestCase):
    def setUp(self):
        self.bar = dict(open_time_ms=20*DAY, close_time_ms=21*DAY,
                        open=110., high=112., low=98., close=102.)
        self.level = 100.
        self.review = dict(schema=SCHEMA, confirmed=True,
            explicit_author_supervision=True,
            market_symbol='TESTUSDT', market_category='linear',
            signal_daily_bar=deepcopy(self.bar), level=self.level,
            approach_direction='short', supports_direction='long',
            known_at_ms=self.bar['close_time_ms'],
            source_ref='author_review.json', source_sha256='a'*64)
        self.events = [dict(code='false_breakout', direction='long',
                            supports_direction=True, known_index=20)]

    def call(self, **overrides):
        args = dict(review=self.review, bar=self.bar, level=self.level,
                    false_breakout_events=self.events,
                    market_symbol='TESTUSDT', market_category='linear')
        args.update(overrides)
        return reviewed_approach_fact(**args)

    def test_no_review_produces_no_fact_without_inferring_approach(self):
        self.assertIsNone(reviewed_approach_fact(None, None, None, None))

    def test_long_support_fact_is_causal_scoped_and_not_an_automatic_detector(self):
        result = self.call()
        self.assertEqual(result['prerequisite_id'], 'D1.long_uninterrupted_approach')
        self.assertEqual(result['direction'], 'long')
        self.assertEqual(result['known_at_ms'], self.bar['close_time_ms'])
        self.assertIs(result['confirmed'], True)
        self.assertIs(result['explicit_author_supervision'], True)
        self.assertIs(result['evidence']['automatic_approach_detector_implemented'], False)
        self.assertIs(result['evidence']['generalization_validated'], False)
        self.assertEqual(result['evidence']['scope'], 'exact_reviewed_market_D1_and_level')

    def test_mirrored_approach_supports_short_with_one_fact(self):
        self.bar.update(open=90., high=102., low=88., close=98.)
        self.review.update(signal_daily_bar=deepcopy(self.bar),
                           approach_direction='long', supports_direction='short')
        self.events[0]['direction'] = 'short'
        result = self.call()
        self.assertEqual(result['direction'], 'short')
        self.assertEqual(result['evidence']['approach_direction'], 'long')
        self.assertEqual(result['prerequisite_id'], 'D1.long_uninterrupted_approach')

    def test_two_bar_false_breakout_is_an_eligible_observed_event(self):
        self.events[0]['code'] = 'false_breakout_two_bar'
        self.assertEqual(self.call()['direction'], 'long')

    def test_invalid_schema_confirmation_and_source_are_rejected(self):
        for key, value in (('schema', 'other'), ('confirmed', False), ('confirmed', 1),
                ('explicit_author_supervision', False), ('explicit_author_supervision', 1),
                ('source_ref', ''), ('source_ref', ' '), ('source_sha256', 'x'*64),
                ('source_sha256', 'a'*63)):
            with self.subTest(key=key, value=value):
                review = deepcopy(self.review)
                review[key] = value
                with self.assertRaises(ValueError):
                    self.call(review=review)

    def test_market_binding_cannot_be_transferred_or_omitted(self):
        for args in (dict(market_symbol='OTHERUSDT'), dict(market_category='spot'),
                     dict(market_symbol=None), dict(market_category=None)):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, 'market_identity'):
                self.call(**args)

    def test_review_is_bound_to_every_OHLC_and_timestamp(self):
        for key in ('open', 'high', 'low', 'close', 'open_time_ms', 'close_time_ms'):
            with self.subTest(key=key):
                review = deepcopy(self.review)
                review['signal_daily_bar'][key] += 1
                with self.assertRaisesRegex(ValueError, 'D1_(identity|OHLC)_mismatch'):
                    self.call(review=review)

    def test_level_binding_is_exact_and_finite(self):
        for level in (100.00000001, float('inf'), float('nan'), True, 0., -100.):
            with self.subTest(level=level), self.assertRaisesRegex(ValueError, 'level_mismatch'):
                self.call(level=level)
        review = deepcopy(self.review)
        review['level'] = '100'
        with self.assertRaisesRegex(ValueError, 'level_mismatch'):
            self.call(review=review)

    def test_only_closed_UTC_daily_boundaries_are_accepted(self):
        for change in (dict(open_time_ms=20*DAY+1),
                       dict(close_time_ms=21*DAY-1), dict(open_time_ms=True)):
            with self.subTest(change=change):
                bar = {**self.bar, **change}
                with self.assertRaisesRegex(ValueError, 'exact_D1_boundaries'):
                    self.call(bar=bar)

    def test_review_known_time_cannot_move_before_or_after_daily_close(self):
        for value in (self.bar['close_time_ms']-1, self.bar['close_time_ms']+1, True):
            with self.subTest(value=value):
                review = {**self.review, 'known_at_ms': value}
                with self.assertRaisesRegex(ValueError, 'known_at_D1_close'):
                    self.call(review=review)

    def test_OHLC_must_be_finite_positive_and_ordered(self):
        for change in (dict(high=float('inf')), dict(low=float('nan')),
                       dict(open=True), dict(close='102'), dict(low=0.),
                       dict(high=109.), dict(low=103.)):
            with self.subTest(change=change):
                bar = {**self.bar, **change}
                review = {**self.review, 'signal_daily_bar': deepcopy(bar)}
                with self.assertRaisesRegex(ValueError, 'OHLC'):
                    self.call(bar=bar, review=review)

    def test_support_must_be_opposite_approach(self):
        for approach, support in (('long', 'long'), ('short', 'short'),
                                  ('up', 'long'), ('short', None)):
            with self.subTest(approach=approach, support=support):
                review = {**self.review, 'approach_direction': approach,
                          'supports_direction': support}
                with self.assertRaisesRegex(ValueError, 'opposite_direction'):
                    self.call(review=review)

    def test_bar_must_start_on_incoming_side_and_close_on_support_side(self):
        for change, error in ((dict(open=100.), 'incoming_side'),
                              (dict(open=99.), 'incoming_side'),
                              (dict(close=100.), 'support_false_breakout'),
                              (dict(close=99.), 'support_false_breakout')):
            with self.subTest(change=change):
                bar = {**self.bar, **change}
                review = {**self.review, 'signal_daily_bar': deepcopy(bar)}
                with self.assertRaisesRegex(ValueError, error):
                    self.call(bar=bar, review=review)

    def test_review_cannot_supply_missing_or_wrong_side_false_breakout(self):
        for events in (None, [], [{}], [dict(code='close_on_direction_side',
                        direction='long', supports_direction=True)],
                       [dict(code='false_breakout', direction='short', supports_direction=True)],
                       [dict(code='false_breakout', direction='long', supports_direction=False)],
                       [dict(code='false_breakout', supports_direction=True)]):
            with self.subTest(events=events), self.assertRaisesRegex(ValueError, 'observed_false_breakout'):
                self.call(false_breakout_events=events)

    def test_optional_event_known_time_rejects_future_or_stale_event(self):
        for value in (self.bar['close_time_ms']+DAY, self.bar['close_time_ms']-DAY, True):
            event = {**self.events[0], 'known_at_ms': value}
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'current_D1'):
                self.call(false_breakout_events=[event])
        event = {**self.events[0], 'known_at_ms': self.bar['close_time_ms']}
        self.assertTrue(self.call(false_breakout_events=[event])['confirmed'])

    def test_returned_evidence_cannot_mutate_review_or_observed_events(self):
        before_review, before_events = deepcopy(self.review), deepcopy(self.events)
        result = self.call()
        self.assertEqual(self.review, before_review)
        self.assertEqual(self.events, before_events)
        result['evidence']['review']['signal_daily_bar']['close'] = 999.
        result['evidence']['observed_false_breakout_events'][0]['known_index'] = 999
        self.assertEqual(self.review, before_review)
        self.assertEqual(self.events, before_events)
        self.review['signal_daily_bar']['open'] = 999.
        self.events[0]['direction'] = 'short'
        self.assertEqual(result['evidence']['review']['signal_daily_bar']['open'], 110.)
        self.assertEqual(result['evidence']['observed_false_breakout_events'][0]['direction'], 'long')


if __name__ == '__main__':
    unittest.main()
