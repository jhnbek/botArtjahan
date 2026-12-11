from copy import deepcopy
import json
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_no_reaction_review import SCHEMA, validate_no_reaction_review


class NoReactionReviewTests(unittest.TestCase):
    def setUp(self):
        self.level = 100.
        self.daily = [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
            open=94., high=96., low=92., close=94.) for i in range(20)]
        self.daily[-2].update(open=95., high=99.5, low=94., close=99.)
        self.daily[-1].update(open=99., high=102., low=97., close=99.2)
        self.opening = self.daily[-1]['open_time_ms']
        known = self.opening + DAY
        self.review = dict(schema=SCHEMA, market_symbol='TESTUSDT', market_category='linear',
            level=self.level, source_ref='author.json', source_sha256='a'*64,
            explicit_author_supervision=True, approach_direction='long',
            prior_daily_bar=deepcopy(self.daily[-2]), signal_daily_bar=deepcopy(self.daily[-1]),
            daily_counts={'long': 2, 'short': 2}, prior_PN_confirmed=True,
            no_pullback_after_PN_confirmed=True, prior_close_near_level_confirmed=True,
            known_at_ms=known, hourly_review=dict(direction='long',
                adhesion_bars=[dict(open_time_ms=known+i*HOUR,
                    close_time_ms=known+(i+1)*HOUR, open=99.2, high=99.8,
                    low=99., close=99.4) for i in range(2)],
                adhesion_confirmed=True, no_false_breakout_reaction_confirmed=True,
                known_at_ms=known+2*HOUR))

    def call(self, **overrides):
        args = dict(review=self.review, daily=self.daily, level=self.level,
            signal_daily_open=self.opening, market_symbol='TESTUSDT', market_category='linear')
        args.update(overrides)
        return validate_no_reaction_review(**args)

    def test_absent_review_does_not_infer_context(self):
        self.assertIsNone(validate_no_reaction_review(None, None, None, None))

    def test_three_distinct_D1_facts_preserve_manual_PN_disagreement(self):
        result = self.call()
        self.assertEqual([(f['prerequisite_id'], f['direction']) for f in result['facts']], [
            ('D1.paranormal_approach', 'short'),
            ('D1.no_pullback_after_paranormal_approach', 'long'),
            ('D1.prior_approach_close_near_level', 'long')])
        self.assertTrue(all(f['known_at_ms'] == self.opening+DAY for f in result['facts']))
        self.assertTrue(all(f['explicit_author_supervision'] is True for f in result['facts']))
        self.assertTrue(result['observation']['prior_PN_label_disagrees_with_numeric_proxy'])
        self.assertAlmostEqual(result['observation']['prior_body_ATR'], 1.)
        self.assertFalse(result['automatic_detector_implemented'])
        self.assertTrue(result['hourly_market_validation_pending'])

    def test_H1_supervision_is_not_a_D1_vote_or_D1_evidence(self):
        result = self.call()
        serialized = json.dumps(result['facts'])
        for forbidden in ('hourly_review', 'adhesion_bars', 'adhesion_confirmed',
                          'no_false_breakout_reaction_confirmed'):
            self.assertNotIn(forbidden, serialized)
        self.assertEqual(result['hourly_confirmation_known_at_ms'], self.opening+DAY+2*HOUR)
        self.assertEqual(result['review']['hourly_review'], self.review['hourly_review'])

    def test_mirror_reverses_all_votes_and_preserves_observations(self):
        original = self.call()
        def mirror(bar):
            return {**bar, 'open': 200.-bar['open'], 'high': 200.-bar['low'],
                    'low': 200.-bar['high'], 'close': 200.-bar['close']}
        self.daily = [mirror(bar) for bar in self.daily]
        self.review.update(approach_direction='short', prior_daily_bar=deepcopy(self.daily[-2]),
                           signal_daily_bar=deepcopy(self.daily[-1]))
        self.review['hourly_review']['direction'] = 'short'
        self.review['hourly_review']['adhesion_bars'] = [mirror(b)
            for b in self.review['hourly_review']['adhesion_bars']]
        result = self.call()
        opposite = {'long': 'short', 'short': 'long'}
        self.assertEqual([f['direction'] for f in result['facts']],
                         [opposite[f['direction']] for f in original['facts']])
        self.assertEqual(result['observation'], original['observation'])

    def test_future_daily_prices_do_not_change_review_or_prior_scale(self):
        before = self.call()
        future = dict(open_time_ms=self.opening+DAY, close_time_ms=self.opening+2*DAY,
                      open=float('nan'), high=-999., low=float('inf'), close=None)
        self.assertEqual(before, self.call(daily=self.daily+[future]))

    def test_unrelated_market_level_or_D1_cannot_reuse_review(self):
        for args in (dict(market_symbol='OTHER'), dict(market_category='spot'),
                     dict(market_symbol=None), dict(market_category=None),
                     dict(level=100.001), dict(level=float('nan')), dict(level=True),
                     dict(signal_daily_open=self.opening+1), dict(signal_daily_open=True)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.call(**args)

    def test_invalid_schema_source_counts_and_confirmations_are_rejected(self):
        changes = [('schema', 'other'), ('explicit_author_supervision', 1),
            ('source_ref', ' '), ('source_sha256', 'x'*64), ('source_sha256', 'a'*63),
            ('daily_counts', {'long': 3, 'short': 2}), ('daily_counts', None),
            ('approach_direction', 'up'), ('known_at_ms', self.opening+DAY-1),
            ('known_at_ms', True)]
        changes += [(key, value) for key in ('prior_PN_confirmed',
            'no_pullback_after_PN_confirmed', 'prior_close_near_level_confirmed')
            for value in (False, 1, None)]
        for key, value in changes:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.call(review={**self.review, key: value})

    def test_both_reviewed_daily_bars_are_bound_to_actual_OHLC_and_times(self):
        for name in ('prior_daily_bar', 'signal_daily_bar'):
            for key in ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close'):
                review = deepcopy(self.review)
                review[name][key] += .1
                with self.subTest(name=name, key=key), self.assertRaises(ValueError):
                    self.call(review=review)

    def test_closed_daily_history_requires_positive_finite_ordered_prices(self):
        for change in (dict(open=True), dict(high=float('inf')), dict(low=0.),
                       dict(close='94'), dict(high=90.), dict(low=99.)):
            history = deepcopy(self.daily)
            history[2].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'OHLC'):
                self.call(daily=history)

    def test_daily_gaps_and_non_integer_boundaries_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'gap'):
            self.call(daily=self.daily[:4]+self.daily[5:])
        history = deepcopy(self.daily)
        for row in history:
            row['open_time_ms'] = float(row['open_time_ms'])
            row['close_time_ms'] = float(row['close_time_ms'])
        with self.assertRaisesRegex(ValueError, 'time_boundary'):
            self.call(daily=history)

    def test_prior_body_and_close_must_match_incoming_approach_geometry(self):
        for change, message in ((dict(open=99.1), 'body'),
                                (dict(close=100., high=101.), 'incoming_side')):
            history = deepcopy(self.daily)
            history[-2].update(change)
            review = {**self.review, 'prior_daily_bar': deepcopy(history[-2])}
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                self.call(daily=history, review=review)

    def test_author_review_cannot_manufacture_false_breakout_geometry(self):
        for change in (dict(high=99.9), dict(close=101.)):
            history = deepcopy(self.daily)
            history[-1].update(change)
            review = {**self.review, 'signal_daily_bar': deepcopy(history[-1])}
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'observed_opposite'):
                self.call(daily=history, review=review)

    def test_H1_review_direction_flags_and_known_time_are_checked(self):
        for key, value in (('direction', 'short'), ('direction', None),
                ('adhesion_confirmed', 1), ('no_false_breakout_reaction_confirmed', False),
                ('known_at_ms', self.opening+DAY+HOUR),
                ('known_at_ms', self.opening+DAY+3*HOUR), ('known_at_ms', True)):
            review = deepcopy(self.review)
            review['hourly_review'][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.call(review=review)

    def test_only_first_two_exact_H1_bars_are_accepted(self):
        for bars in ([], self.review['hourly_review']['adhesion_bars'][:1],
                     self.review['hourly_review']['adhesion_bars']*2):
            review = deepcopy(self.review)
            review['hourly_review']['adhesion_bars'] = bars
            with self.subTest(length=len(bars)), self.assertRaisesRegex(ValueError, 'first_two'):
                self.call(review=review)
        for index in (0, 1):
            for key, value in (('open_time_ms', self.opening+DAY+3*HOUR),
                    ('close_time_ms', self.opening+DAY+3*HOUR), ('open', True),
                    ('high', float('nan')), ('low', 100.), ('close', 101.)):
                review = deepcopy(self.review)
                review['hourly_review']['adhesion_bars'][index][key] = value
                with self.subTest(index=index, key=key), self.assertRaises(ValueError):
                    self.call(review=review)

    def test_result_and_individual_facts_do_not_alias_input_or_each_other(self):
        before = deepcopy(self.review)
        result = self.call()
        result['review']['hourly_review']['adhesion_bars'][0]['close'] = 999.
        result['facts'][0]['evidence']['prior_daily_bar']['close'] = 998.
        result['observation']['prior_body_ATR'] = 997.
        self.assertEqual(self.review, before)
        self.assertEqual(result['facts'][1]['evidence']['prior_daily_bar']['close'], 99.)
        self.assertEqual(result['facts'][0]['evidence']['observation']['prior_body_ATR'], 1.)


if __name__ == '__main__':
    unittest.main()
