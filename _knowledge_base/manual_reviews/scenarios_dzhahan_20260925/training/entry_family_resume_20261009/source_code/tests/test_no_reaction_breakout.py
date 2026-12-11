"""Causal contracts for a synthetically reviewed no-reaction breakout.

These fixtures explicitly supply supervision. They do not measure automatic
adhesion detection or infer a universal distance threshold from example 264.
"""
from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout


class FutureOHLCMustNotBeRead(dict):
    def __getitem__(self, key):
        if key in ('open', 'high', 'low', 'close'):
            raise AssertionError('future OHLC was accessed')
        return super().__getitem__(key)

    def get(self, key, default=None):
        if key in ('open', 'high', 'low', 'close'):
            raise AssertionError('future OHLC was accessed')
        return super().get(key, default)


class ReviewedNoReactionBreakoutTests(unittest.TestCase):
    def setUp(self):
        self.signal_open = 100 * DAY
        self.formation = self.signal_open + DAY
        self.cutoff = self.formation + 2 * HOUR
        self.level = 100.
        self.hourly = []
        for offset in range(-20, 32):
            opened = self.formation + offset * HOUR
            self.hourly.append(dict(open_time_ms=opened, close_time_ms=opened+HOUR,
                open=99.7, high=99.95, low=99.5, close=99.8))
        adhesion = [deepcopy(b) for b in self.hourly
                    if self.formation <= b['open_time_ms'] < self.cutoff]
        self.ledger = dict(author_no_reaction_context=dict(direction='long', review=dict(
            source_ref='synthetic_author_review_not_market_evidence', source_sha256='a'*64,
            hourly_review=dict(known_at_ms=self.cutoff, adhesion_bars=adhesion))))
        self.assessment = dict(counts=dict(long=2, short=2))
        self.base = dict(schema=SCHEMA, action='short', predicts_entry=True,
            predicted_direction='short', chosen_direction=None,
            execution_signal=True, setup_ready=True, reason='old_short_proximity_entry',
            decision_time_ms=self.cutoff, observed_at_ms=self.cutoff,
            setup='daily_false_breakout', selected_setup='daily_false_breakout',
            setup_cycle='synthetic_original_SHORT_cycle',
            execution_condition=dict(trigger='observed_level_proximity', direction='short',
                                     execution_signal=True),
            setup_expiry=dict(setup_cycle='synthetic_original_SHORT_cycle',
                setup_known_at_ms=self.formation, deadline_ms=self.formation+30*HOUR),
            research_only=True, automatic_order_execution_allowed=False)

    def apply(self, *, base=None, ledger=None, assessment=None, hourly=None,
              cutoff=None, event=None, bounds=None):
        return apply_reviewed_no_reaction_breakout(
            self.base if base is None else base,
            self.ledger if ledger is None else ledger,
            self.assessment if assessment is None else assessment,
            self.hourly if hourly is None else hourly, self.level,
            self.cutoff if cutoff is None else cutoff, self.signal_open,
            level_bounds=bounds, price_event=event)

    def event(self, price=100.1, previous=99.8, *, at=None):
        return dict(price=price, previous_price=previous,
                    observed_at_ms=self.cutoff+60_000 if at is None else at)

    def test_before_two_closed_H1s_waits_without_reading_future_review_or_prices(self):
        ledger = deepcopy(self.ledger)
        review = ledger['author_no_reaction_context']['review']['hourly_review']
        review['adhesion_bars'] = [FutureOHLCMustNotBeRead(b) for b in review['adhesion_bars']]
        hourly = [FutureOHLCMustNotBeRead(b) for b in self.hourly]
        for offset in (0, 1):
            with self.subTest(offset=offset):
                at = self.formation + offset*HOUR
                result = self.apply(ledger=ledger, hourly=hourly, cutoff=at,
                                    event=self.event(at=at+60_000))
                self.assertEqual(result['action'], 'wait')
                self.assertEqual(result['reason'], 'waiting_for_closed_adhesion_bars')
                self.assertFalse(result['execution_signal'])

    def test_closed_adhesion_is_readiness_and_does_not_reuse_existing_SHORT_entry(self):
        result = self.apply()
        self.assertEqual(result['action'], 'wait')
        self.assertFalse(result['execution_signal'])
        self.assertEqual(result['reason'], 'waiting_for_observed_breakout_price')
        self.assertIsNone(result['execution_condition']['trigger'])
        self.assertFalse(result['execution_condition']['original_entry_trigger_reused'])

    def test_quote_at_line_or_below_is_not_a_breakout(self):
        for price in (99.9, 100.):
            with self.subTest(price=price):
                result = self.apply(event=self.event(price=price))
                self.assertEqual(result['action'], 'wait')
                self.assertFalse(result['execution_condition']['observed_crossing'])

    def test_observed_crossing_creates_own_LONG_condition_and_cycle_without_resetting_deadline(self):
        original = deepcopy(self.base)
        assessment = deepcopy(self.assessment)
        result = self.apply(event=self.event())
        self.assertEqual(result['action'], 'long')
        self.assertEqual(result['chosen_direction'], 'long')
        self.assertEqual(result['setup'], 'no_reaction_breakout')
        self.assertEqual(result['selected_setup'], 'no_reaction_breakout')
        self.assertTrue(result['execution_signal'])
        self.assertEqual(result['execution_condition']['trigger'],
                         'observed_breakout_after_reviewed_adhesion')
        self.assertEqual(result['execution_condition']['direction'], 'long')
        self.assertFalse(result['execution_condition']['original_entry_trigger_reused'])
        self.assertFalse(result['execution_condition']['exact_fill_assumed'])
        self.assertFalse(result['automatic_order_execution_allowed'])
        self.assertNotEqual(result['setup_cycle'], self.base['setup_cycle'])
        self.assertEqual(result['previous_setup_cycle'], self.base['setup_cycle'])
        self.assertEqual(result['setup_expiry']['setup_known_at_ms'], self.formation)
        self.assertEqual(result['setup_expiry']['deadline_ms'], self.formation+30*HOUR)
        self.assertFalse(result['setup_expiry']['confirmation_or_zone_resets_clock'])
        self.assertEqual(self.base, original)
        self.assertEqual(self.assessment, assessment)

    def test_future_third_H1_OHLC_cannot_affect_observed_crossing(self):
        poisoned = [FutureOHLCMustNotBeRead(b) if b['close_time_ms'] > self.cutoff
                    else deepcopy(b) for b in self.hourly]
        self.assertEqual(self.apply(event=self.event()),
                         self.apply(event=self.event(), hourly=poisoned))

    def test_source_bound_closed_H1_OHLC_mismatch_is_rejected(self):
        for field, value in (('open', 99.6), ('high', 99.99), ('low', 99.4), ('close', 99.7)):
            with self.subTest(field=field):
                history = deepcopy(self.hourly)
                bar = next(b for b in history if b['open_time_ms'] == self.formation)
                bar[field] = value
                with self.assertRaisesRegex(ValueError, 'reviewed_adhesion_H1_market_data_mismatch'):
                    self.apply(hourly=history, event=self.event())

    def test_short_mirror_uses_own_lower_band_breakout(self):
        def mirror(b):
            return {**b, 'open': 200-b['open'], 'high': 200-b['low'],
                    'low': 200-b['high'], 'close': 200-b['close']}
        ledger = deepcopy(self.ledger)
        context = ledger['author_no_reaction_context']
        context['direction'] = 'short'
        review = context['review']['hourly_review']
        review['adhesion_bars'] = [mirror(b) for b in review['adhesion_bars']]
        base = deepcopy(self.base)
        base.update(action='long', predicted_direction='long', setup_cycle='old_LONG_cycle')
        base['setup_expiry']['setup_cycle'] = 'old_LONG_cycle'
        base['execution_condition'] = dict(direction='long', trigger='old_long_condition')
        result = self.apply(base=base, ledger=ledger, hourly=[mirror(b) for b in self.hourly],
                            event=self.event(price=99.9, previous=100.2), bounds=(99.95, 100.05))
        self.assertEqual(result['action'], 'short')
        self.assertEqual(result['execution_condition']['trigger_price'], 99.95)
        self.assertEqual(result['execution_condition']['direction'], 'short')
        self.assertEqual(result['previous_setup_cycle'], 'old_LONG_cycle')
        self.assertNotEqual(result['setup_cycle'], 'old_LONG_cycle')

    def test_expiry_is_strict_at_original_thirty_hour_deadline(self):
        deadline = self.formation + 30*HOUR
        before = self.apply(cutoff=deadline-HOUR, event=self.event(at=deadline-1))
        self.assertEqual(before['action'], 'long')
        self.assertEqual(before['setup_expiry']['remaining_ms'], 1)
        for at in (deadline, deadline+60_000):
            with self.subTest(at=at):
                result = self.apply(cutoff=deadline, event=self.event(at=at), hourly=[])
                self.assertEqual(result['action'], 'wait')
                self.assertFalse(result['execution_signal'])
                self.assertTrue(result['setup_expiry']['expired'])
                self.assertEqual(result['setup_expiry']['deadline_ms'], deadline)

    def test_crossing_farther_than_point_three_percent_is_blocked(self):
        result = self.apply(event=self.event(price=100.3001))
        self.assertEqual(result['action'], 'wait')
        self.assertEqual(result['reason'], 'observed_breakout_price_too_far_from_level')
        self.assertTrue(result['execution_condition']['observed_crossing'])
        self.assertFalse(result['execution_signal'])
        boundary = self.apply(event=self.event(price=100.3))
        self.assertEqual(boundary['action'], 'long')

    def test_consume_once_suppresses_repeated_signal_without_implying_fill(self):
        decision = self.apply(event=self.event())
        first, memory = consume_once(decision)
        second, repeated_memory = consume_once(decision, memory)
        self.assertTrue(first['execution_signal'])
        self.assertFalse(first['fill_confirmed'])
        self.assertEqual(second['action'], 'wait')
        self.assertTrue(second['duplicate_signal_suppressed'])
        self.assertFalse(second['fill_confirmed'])
        self.assertEqual(repeated_memory, memory)
        self.assertEqual(memory['emitted_cycles'], [decision['setup_cycle']])

    def test_no_review_zero_votes_and_strict_majorities_leave_base_untouched(self):
        self.assertIs(self.apply(ledger={}), self.base)
        for counts in (dict(long=0, short=0), dict(long=3, short=2), dict(long=1, short=2)):
            with self.subTest(counts=counts):
                self.assertIs(self.apply(assessment=dict(counts=counts)), self.base)

    def test_price_already_beyond_trigger_does_not_invent_new_crossing(self):
        result = self.apply(event=self.event(price=100.2, previous=100.1))
        self.assertEqual(result['action'], 'wait')
        self.assertFalse(result['execution_condition']['observed_crossing'])

    def test_band_requires_crossing_far_edge_not_just_centre(self):
        bounds = (99.95, 100.05)
        for price in (100.025, 100.05):
            self.assertEqual(self.apply(event=self.event(price=price), bounds=bounds)['action'], 'wait')
        self.assertEqual(self.apply(event=self.event(price=100.1), bounds=bounds)['action'], 'long')

    def test_omitted_previous_quote_uses_only_last_closed_price(self):
        event = dict(price=100.1, observed_at_ms=self.cutoff+60_000)
        result = self.apply(event=event)
        self.assertEqual(result['action'], 'long')
        self.assertEqual(result['execution_condition']['previous_observed_price'], 99.8)

    def test_price_event_must_be_valid_and_belong_to_current_observation_hour(self):
        invalid = [self.event(price=float('nan')), self.event(previous=float('inf')),
                   self.event(at=self.cutoff-1), self.event(at=self.cutoff+HOUR)]
        for event in invalid:
            with self.subTest(event=event):
                with self.assertRaisesRegex(ValueError, 'invalid_execution_price_event'):
                    self.apply(event=event)


if __name__ == '__main__':
    unittest.main()
