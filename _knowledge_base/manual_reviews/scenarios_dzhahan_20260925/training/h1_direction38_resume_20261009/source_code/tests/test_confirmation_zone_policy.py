from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_confirmation_zone_policy import (
    apply_confirmation_zone_policy, predict_with_confirmation_zone_policy)
from knowledge_bot.scenario_entry_execution import assess_daily_breakout_continuation, consume_once, SCHEMA
from tests.corpus_fixture import load_prepared_cases


PERMISSION = 20*DAY


def history():
    d = [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
              open=99., high=99.6, low=98.5, close=99.) for i in range(20)]
    d[-1].update(open=99., high=100.6, low=98.9, close=100.5)
    h = [dict(open_time_ms=PERMISSION-(20-i)*HOUR, close_time_ms=PERMISSION-(19-i)*HOUR,
              open=99., high=99.5, low=98.8, close=99.) for i in range(20)]
    h[-2].update(open=99., high=100.4, low=98.9, close=100.1)
    h[-1].update(open=100.1, high=100.6, low=99.9, close=100.5)
    h.append(dict(open_time_ms=PERMISSION, close_time_ms=PERMISSION+HOUR,
                  open=100.5, high=101.2, low=100.4, close=101.))
    return d, h


def mirror(bars):
    return [{**b, 'open': 200-b['open'], 'close': 200-b['close'],
             'high': 200-b['low'], 'low': 200-b['high']} for b in bars]


def base(d, h, at, event=None):
    condition = assess_daily_breakout_continuation(d, h, 100., at, PERMISSION-DAY, price_event=event)
    side = condition['direction']
    return dict(schema=SCHEMA, selected_setup='daily_breakout_continuation', predicted_direction=side,
        action=side if condition['execution_signal'] else 'wait', execution_signal=condition['execution_signal'],
        predicts_entry=condition['execution_signal'], execution_condition=condition,
        setup_cycle='daily:level:side', observed_at_ms=at if event is None else event['observed_at_ms'],
        automatic_order_execution_allowed=False)


def apply(d, h, at, event=None, **kw):
    return apply_confirmation_zone_policy(base(d, h, at, event), h, 100., at, PERMISSION-DAY,
        entry_policy='after_full_H1_zone', price_event=event, **kw)


class ConfirmationZonePolicyTests(unittest.TestCase):
    def test_zone_or_ATR_price_cannot_enter_before_full_H1_closes(self):
        d, h = history()
        for price in (100.25, 102.):
            event = dict(price=price, observed_at_ms=PERMISSION+1)
            result = apply(d, h, PERMISSION, event)
            self.assertFalse(result['execution_signal'])
            self.assertEqual(result['reason'], 'wait_closed_full_H1_before_zone')

    def test_long_short_wait_at_distant_close_then_enter_current_or_late_zone(self):
        d, h = history(); at = PERMISSION+HOUR
        for short in (False, True):
            daily, hourly = (mirror(d), mirror(h)) if short else (d, h)
            self.assertFalse(apply(daily, hourly, at)['execution_signal'])
            price = 99.75 if short else 100.25
            for delta in (0, 30*60_000):
                result = apply(daily, hourly, at, dict(price=price, observed_at_ms=at+delta))
                self.assertTrue(result['execution_signal'])
                self.assertEqual(result['action'], 'short' if short else 'long')
                self.assertFalse(result['execution_condition']['qualifying_half_ATR_body_required'])

    def test_signed_zone_boundaries_are_inclusive_but_nearby_outside_prices_are_not(self):
        d, h = history(); at = PERMISSION+HOUR
        for short in (False, True):
            daily, hourly = (mirror(d), mirror(h)) if short else (d, h)
            for fraction, expected in ((.002, True), (.003, True), (.00199, False), (.00301, False)):
                price = 100*(1-fraction if short else 1+fraction)
                self.assertEqual(apply(daily, hourly, at,
                    dict(price=price, observed_at_ms=at+1))['execution_signal'], expected)

    def test_future_low_does_not_authorize_entry_and_closed_branch_cancellation_stays_cancelled(self):
        d, h = history(); at = PERMISSION+HOUR
        expected = apply(d, h, at)
        future = deepcopy(h)
        future.append(dict(open_time_ms=at, close_time_ms=at+HOUR,
            open=101., high=float('inf'), low=-1., close=float('nan')))
        self.assertEqual(apply(d, future, at), expected)
        cancelled = base(d, h, at)
        cancelled.update(selected_setup='wait', action='wait', execution_signal=False, predicts_entry=False)
        cancelled['execution_condition'] = dict(applies=False, setup_ready=False,
                                                full_H1_known_at_ms=at)
        result = apply_confirmation_zone_policy(cancelled, h, 100., at, PERMISSION-DAY,
            entry_policy='after_full_H1_zone', price_event=dict(price=100.25, observed_at_ms=at+1))
        self.assertFalse(result['execution_signal'])
        self.assertFalse(result['confirmation_zone_policy']['applies'])

    def test_confirmation_must_clear_band_and_must_be_closed(self):
        d, h = history(); at = PERMISSION+HOUR
        original = base(d, h, at)
        with self.assertRaises(ValueError):
            apply_confirmation_zone_policy(original, h, 100., at, PERMISSION-DAY,
                entry_policy='after_full_H1_zone', level_bounds=[99.5, 100.5])
        future = deepcopy(original)
        future['execution_condition']['full_H1_known_at_ms'] = at+HOUR
        with self.assertRaises(ValueError):
            apply_confirmation_zone_policy(future, h, 100., at, PERMISSION-DAY,
                                           entry_policy='after_full_H1_zone')

    def test_wait_does_not_consume_cycle_zone_signal_is_emitted_only_once(self):
        d, h = history(); at = PERMISSION+HOUR
        wait = apply(d, h, at); _, memory = consume_once(wait)
        self.assertEqual(memory['emitted_cycles'], [])
        event = dict(price=100.25, observed_at_ms=at+1)
        pending = apply(d, h, at, event)
        first, memory = consume_once(pending, memory)
        again, _ = consume_once(pending, memory)
        self.assertTrue(first['execution_signal'])
        self.assertFalse(again['execution_signal'])
        self.assertTrue(again['duplicate_signal_suppressed'])
        self.assertEqual(wait['setup_cycle'], first['setup_cycle'])

    def test_default_preserves_base_and_invalid_policy_or_quote_rejected(self):
        d, h = history(); at = PERMISSION+HOUR; original = base(d, h, at)
        saved = deepcopy(original)
        result = apply_confirmation_zone_policy(original, h, 100., at, PERMISSION-DAY)
        self.assertEqual({k: result[k] for k in original}, original)
        self.assertEqual(original, saved)
        for event in (dict(price=float('nan'), observed_at_ms=at),
                      dict(price=100.25, observed_at_ms=at-1),
                      dict(price=100.25, observed_at_ms=at+HOUR)):
            with self.assertRaises(ValueError):
                apply(d, h, at, event)
        with self.assertRaises(ValueError):
            apply_confirmation_zone_policy(original, h, 100., at, PERMISSION-DAY, entry_policy='automatic')


class RealConfirmationZonePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Path(COLLECTION); t = c/'training'
        cases, _, _ = load_prepared_cases(c)
        cls.cases = {x['scenario_id']: x for x in cases if x['scenario_id'] in (103, 129, 159, 195, 283)}
        cls.histories = {sid: {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
                         for sid, case in cls.cases.items()}
        model_path = t/'unified_setup_candidate/model.json'
        source = json.loads((t/'observed_entry_candidate/report.json').read_text(encoding='utf-8'))['source']
        if digest(model_path) != source['model_sha256']:
            raise ValueError('frozen_model_changed')
        cls.model = json.loads(model_path.read_text(encoding='utf-8'))
        cls.bounds = {}
        for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text().splitlines():
            state = json.loads(line)
            if state['scenario_id'] in cls.cases:
                cls.bounds[state['scenario_id']] = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        cls.minutes283 = verify_minutes(t/'author_283_zone_20261002/minutes/283.json',
                                       cls.cases[283], cls.histories[283]['hourly'])

    def predict(self, sid, at, price, policy='at_confirmation'):
        case = self.cases[sid]; history = self.histories[sid]
        return predict_with_confirmation_zone_policy(history['daily'], history['hourly'], case['level'],
            at//HOUR*HOUR, case['signal_d1_open_time_ms'], self.model, entry_policy=policy,
            level_bounds=self.bounds[sid], price_event=dict(price=price, observed_at_ms=at))

    def test_real_283_selected_zone_policy_waits_for_full_H1_then_actual_0103_quote(self):
        dc = self.cases[283]['signal_d1_open_time_ms']+DAY
        actual_at = dc+HOUR+3*60_000
        self.assertTrue(any((b['open_time_ms'] == actual_at and b['open'] == 25.930)
                            or (b['close_time_ms'] == actual_at and b['close'] == 25.930)
                            for b in self.minutes283['bars']))
        self.assertEqual(self.predict(283, dc+1000, 25.930, 'after_full_H1_zone')['action'], 'wait')
        at_close = self.predict(283, dc+HOUR, 25.988, 'after_full_H1_zone')
        self.assertEqual(at_close['action'], 'wait')
        entered = self.predict(283, actual_at, 25.930, 'after_full_H1_zone')
        self.assertEqual(entered['action'], 'long')
        self.assertEqual(entered['execution_condition']['confirmation_known_at_ms'], dc+HOUR)
        self.assertEqual(entered['execution_condition']['policy_source'], 'explicit_caller_choice')

    def test_default_129_and_195_keep_their_accepted_full_close_entries(self):
        for sid, price in ((129, 517.46), (195, .2705)):
            at = self.cases[sid]['decision_time_ms']
            self.assertEqual(self.predict(sid, at, price)['action'], 'long')
            # Choosing the other policy really changes these cases. It must
            # not silently masquerade as an automatically inferred rule.
            explicit = self.predict(sid, at, price, 'after_full_H1_zone')
            self.assertEqual(explicit['action'], 'wait')

    def test_real_283_closed_return_at_0200_cancels_pending_continuation(self):
        dc = self.cases[283]['signal_d1_open_time_ms']+DAY
        # By 02:00 the 01:00-02:00 H1 really closed below the level. A later
        # hypothetical quote inside the zone cannot revive that cancelled
        # continuation, even though its full confirmation existed at 01:00.
        result = self.predict(283, dc+2*HOUR+1000, 25.930, 'after_full_H1_zone')
        self.assertFalse(result['confirmation_zone_policy']['applies'])
        self.assertFalse(result['execution_signal'])

    def test_103_immediate_chop_confirmation_and_159_existing_zone_keep_their_own_families(self):
        for sid, delay, price in ((103, 0, 39.157), (159, 8*60_000, .2881)):
            at = self.cases[sid]['decision_time_ms']+delay
            normal = self.predict(sid, at, price)
            requested = self.predict(sid, at, price, 'after_full_H1_zone')
            self.assertEqual(normal['action'], 'long')
            self.assertEqual(requested['action'], normal['action'])
            self.assertEqual(requested['selected_setup'], normal['selected_setup'])
            self.assertFalse(requested['confirmation_zone_policy']['applies'])


if __name__ == '__main__':
    unittest.main()
