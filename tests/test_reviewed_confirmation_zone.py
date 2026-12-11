from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_reviewed_confirmation_zone import REVIEW_SCHEMA, apply_reviewed_confirmation_zone
from knowledge_bot.scenario_setup_expiry import apply_setup_expiry
from tests.corpus_fixture import load_prepared_cases


PERMISSION = 20 * DAY
KNOWN = PERMISSION + 3 * HOUR
STAGE = COLLECTION / 'training/compression215_resume_20261008'


def fixture(side='long', cutoff=KNOWN, price_event=None):
    def bar(start, interval, o, high, low, close):
        return dict(open_time_ms=start, close_time_ms=start+interval,
                    open=o, high=high, low=low, close=close)
    daily = [bar(i*DAY, DAY, 99., 100., 98., 99.5) for i in range(20)]
    hourly = [bar(PERMISSION+(i-20)*HOUR, HOUR, 99., 99.5, 98.5, 99.) for i in range(20)]
    hourly += [bar(PERMISSION, HOUR, 99., 100.5, 98.9, 100.4),
               bar(PERMISSION+HOUR, HOUR, 100.4, 100.5, 99.9, 100.1),
               bar(PERMISSION+2*HOUR, HOUR, 100.1, 100.9, 100.05, 100.6)]
    for i in range(3, 31):
        hourly.append(bar(PERMISSION+i*HOUR, HOUR, 100.6, 101., 100.25, 100.8))
    if side == 'short':
        daily, hourly = [[{**b, 'open': 200-b['open'], 'high': 200-b['low'],
                          'low': 200-b['high'], 'close': 200-b['close']} for b in rows]
                         for rows in (daily, hourly)]
    review = dict(schema=REVIEW_SCHEMA, explicit_author_supervision=True,
        decision='wait_observed_0_2_to_0_3_percent_after_full_H1',
        scope='exact_reviewed_D1_confirmation_episode', direction=side,
        market_symbol='TESTUSDT', market_category='linear', level=100., level_bounds=[100., 100.],
        daily_known_at_ms=PERMISSION, known_at_ms=KNOWN, signal_daily_bar=deepcopy(daily[-1]),
        hourly_bars=deepcopy(hourly[20:23]), source_ref='test/author.json',
        source_sha256='a'*64, source_quote='Ждать зону 0,2–0,3%')
    at = cutoff if price_event is None else price_event['observed_at_ms']
    base = dict(schema=SCHEMA, action=side, predicted_direction=side, chosen_direction=side,
        execution_signal=True, predicts_entry=True, selected_setup='post_chop_full_bar_confirmation',
        reason='closed_full_H1_ended_chop', setup_cycle=f'{PERMISSION-DAY}:{float(100).hex()}:{side}',
        decision_time_ms=cutoff, observed_at_ms=at, automatic_order_execution_allowed=False,
        execution_condition=dict(execution_signal=True, trigger='full_closed_H1_ending_chop'),
        daily_prerequisite_ledger={'unchanged': True}, prerequisite_majority={'counts': {side: 1}})
    return daily, hourly, apply_setup_expiry(base, setup_known_at_ms=PERMISSION, observed_at_ms=at), review


def apply(data, *, cutoff=KNOWN, price_event=None, **kwargs):
    d, h, base, review = data
    return apply_reviewed_confirmation_zone(base, d, h, 100., cutoff, PERMISSION-DAY,
        confirmation_zone_review=review, level_bounds=[100., 100.], price_event=price_event,
        market_symbol='TESTUSDT', market_category='linear', **kwargs)


class ReviewedConfirmationZoneTests(unittest.TestCase):
    def test_far_confirmation_and_later_confirmation_cannot_bypass_zone_both_sides(self):
        for side in ('long', 'short'):
            for cutoff in (KNOWN, KNOWN+3*HOUR):
                with self.subTest(side=side, cutoff=cutoff):
                    data = fixture(side, cutoff)
                    before = deepcopy(data)
                    result = apply(data, cutoff=cutoff)
                    self.assertEqual(result['action'], 'wait')
                    self.assertFalse(result['execution_signal'])
                    self.assertEqual(result['reason'], 'wait_observed_zone_after_reviewed_full_H1')
                    self.assertEqual(result['reviewed_confirmation_zone']['review']['known_at_ms'], KNOWN)
                    for key in ('setup_cycle', 'setup_expiry', 'chosen_direction', 'daily_prerequisite_ledger', 'prerequisite_majority'):
                        self.assertEqual(result[key], data[2][key])
                    self.assertEqual(data, before)

    def test_current_quote_and_inclusive_zone_boundaries_only(self):
        for side in ('long', 'short'):
            sign = 1 if side == 'long' else -1
            for fraction, expected in ((.002, True), (.0025, True), (.003, True),
                                       (.0019, False), (.0031, False), (-.0025, False)):
                with self.subTest(side=side, fraction=fraction):
                    event = dict(price=100*(1+sign*fraction), observed_at_ms=KNOWN+120000)
                    result = apply(fixture(side, price_event=event), price_event=event)
                    self.assertEqual(result['execution_signal'], expected)
                    self.assertEqual(result['reviewed_confirmation_zone']['observed_price'], event['price'])
                    self.assertFalse(result['reviewed_confirmation_zone']['exact_fill_assumed'])

    def test_future_bar_low_does_not_fill_or_change_decision(self):
        data = fixture()
        expected = apply(data)
        # The unclosed next bar already contains 100.25; this is never a quote.
        self.assertEqual(data[1][23]['low'], 100.25)
        self.assertFalse(expected['execution_signal'])
        data[1][23].update(low=1., high=100000., close=10000.)
        self.assertEqual(apply(data), expected)
        self.assertEqual(apply((data[0], data[1][:23], data[2], data[3])), expected)

    def test_unclosed_reviewed_confirmation_has_no_effect(self):
        cutoff = KNOWN-HOUR
        d, h, base, review = fixture(cutoff=cutoff)
        review['hourly_bars'][-1] = {'future_payload_must_not_be_read': True}
        result = apply((d, h[:22], base, review), cutoff=cutoff)
        self.assertEqual(result, base)

    def test_no_review_and_unrelated_or_blocked_decisions_are_preserved(self):
        data = fixture()
        self.assertEqual(apply((*data[:3], None)), data[2])
        d, h, base, review = data
        base['selected_setup'] = 'daily_false_breakout'
        result = apply((d, h, base, review))
        self.assertTrue(result['execution_signal'])
        self.assertEqual(result['reviewed_confirmation_zone']['status'], 'independent_execution_family_preserved')
        event = dict(price=100.25, observed_at_ms=KNOWN+120000)
        d, h, base, review = fixture(price_event=event)
        base.update(action='wait', execution_signal=False, predicts_entry=False, reason='direction_guard')
        result = apply((d, h, base, review), price_event=event)
        self.assertFalse(result['execution_signal'])
        self.assertEqual(result['reason'], 'direction_guard')

    def test_original_30h_deadline_and_deduplication_are_preserved(self):
        deadline = PERMISSION+30*HOUR
        for offset, expected in ((-1, True), (0, False)):
            at = deadline+offset
            cutoff = at//HOUR*HOUR
            event = dict(price=100.25, observed_at_ms=at)
            result = apply(fixture(cutoff=cutoff, price_event=event), cutoff=cutoff, price_event=event)
            self.assertEqual(result['execution_signal'], expected)
            self.assertEqual(result['setup_expiry']['deadline_ms'], deadline)
        waiting, memory = consume_once(apply(fixture()))
        self.assertFalse(waiting['execution_signal'])
        event = dict(price=100.25, observed_at_ms=KNOWN+120000)
        triggered = apply(fixture(price_event=event), price_event=event)
        first, memory = consume_once(triggered, memory)
        second, _ = consume_once(triggered, memory)
        self.assertTrue(first['execution_signal'])
        self.assertFalse(second['execution_signal'])

    def test_review_is_bound_to_market_level_D1_and_complete_closed_H1(self):
        mutations = (
            lambda r: r.update(market_symbol='OTHER'),
            lambda r: r.update(market_category='spot'),
            lambda r: r.update(level=100.01),
            lambda r: r.update(level_bounds=[99.9, 100.]),
            lambda r: r.update(daily_known_at_ms=PERMISSION+DAY),
            lambda r: r.update(source_sha256='bad'),
            lambda r: r.update(source_quote=''),
            lambda r: r.update(explicit_author_supervision=1),
            lambda r: r['signal_daily_bar'].update(close=99.4),
            lambda r: r['hourly_bars'][0].update(close=100.3),
            lambda r: r.update(hourly_bars=r['hourly_bars'][:-1]),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                d, h, base, review = fixture()
                mutation(review)
                with self.assertRaises(ValueError):
                    apply((d, h, base, review))
        d, h, base, review = fixture()
        h[22]['low'] = review['hourly_bars'][2]['low'] = 100.
        with self.assertRaisesRegex(ValueError, 'first_full_H1_mismatch'):
            apply((d, h, base, review))
        d, h, base, review = fixture()
        base['setup_expiry']['deadline_ms'] += HOUR
        with self.assertRaisesRegex(ValueError, 'original_D1_lifetime'):
            apply((d, h, base, review))


class RealReviewedConfirmationZone215Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 215)
        cls.daily, cls.hourly = [load_case_history(COLLECTION, cls.case, tf) for tf in ('daily', 'hourly')]
        cls.review = json.loads((STAGE/'reviewed_confirmation_zone_inputs.json').read_text(encoding='utf-8'))['215']
        source = Path(__file__).resolve().parents[1]/cls.review['source_ref']
        assert hashlib.sha256(source.read_bytes()).hexdigest() == cls.review['source_sha256']
        cls.direction_review = json.loads((STAGE/'direction_review_inputs.json').read_text(encoding='utf-8'))['215']
        cls.model = json.loads((COLLECTION/'training/unified_setup_candidate/model.json').read_text())

    def predict(self, hour, fraction=None, reviewed=True, old=False):
        c = self.case
        cutoff = c['signal_d1_open_time_ms']+DAY+hour*HOUR
        event = None if fraction is None else dict(price=c['level']*(1+fraction), observed_at_ms=cutoff+120000)
        kwargs = dict(level_bounds=self.review['level_bounds'], price_event=event,
            direction_prerequisite_review=self.direction_review,
            market_symbol=c['market_symbol'], market_category=c['market_category'])
        predictor = predict_with_author_daily_atr
        if old:
            spec = importlib.util.spec_from_file_location('knowledge_bot._before_215_zone',
                STAGE/'source_checkpoint/scenario_author_daily_atr.py')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            predictor = module.predict_with_author_daily_atr
        elif reviewed:
            kwargs['confirmation_zone_review'] = self.review
        return predictor(self.daily, self.hourly, c['level'], cutoff,
                         c['signal_d1_open_time_ms'], self.model, **kwargs)

    def test_public_no_review_parity_at_unchanged_observations(self):
        for hour, fraction in ((8, None), (9, None), (9, .0025), (12, .0025)):
            current = self.predict(hour, fraction, reviewed=False)
            observation = current.pop('automatic_chop_atr')
            self.assertFalse(observation['applies'])
            self.assertFalse(observation['execution_signal'])
            self.assertEqual(current, self.predict(hour, fraction, old=True))

    def test_real_09_waits_for_observed_zone_and_12_far_close_no_longer_bypasses(self):
        self.assertEqual(self.predict(9)['action'], 'wait')
        self.assertEqual(self.predict(9, .0025)['action'], 'long')
        previous = self.predict(12, old=True)
        self.assertEqual(previous['action'], 'long')
        unreviewed = self.predict(12, reviewed=False)
        self.assertEqual(unreviewed['action'], 'wait')
        self.assertEqual(unreviewed['reason'], 'breakout_entry_too_far_from_level')
        self.assertGreater(unreviewed['breakout_entry_distance']['distance_fraction'], .003)
        self.assertEqual(unreviewed['execution_condition']['confirmed_trigger'], previous['execution_condition'])
        result = self.predict(12)
        self.assertEqual(result['action'], 'wait')
        self.assertEqual(result['reason'], 'wait_observed_zone_after_reviewed_full_H1')
        self.assertEqual(result['reviewed_confirmation_zone']['review']['known_at_ms'], self.review['known_at_ms'])
        self.assertEqual(self.predict(12, .0025)['action'], 'long')
        # A close back below the level cancels the currently active generic
        # confirmation; the review cannot recreate entry from that WAIT.
        self.assertEqual(self.predict(10, .0025)['action'], 'wait')


if __name__ == '__main__':
    unittest.main()
