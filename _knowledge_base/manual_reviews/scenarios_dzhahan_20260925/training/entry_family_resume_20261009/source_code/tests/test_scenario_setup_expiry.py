from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_confirmation_zone_policy import (
    apply_confirmation_zone_policy, predict_with_confirmation_zone_policy)
from knowledge_bot.scenario_entry_execution import SCHEMA
from knowledge_bot.scenario_entry_revision import predict_entry_revision
from knowledge_bot.scenario_setup_expiry import apply_setup_expiry
from tests.corpus_fixture import load_prepared_cases
from tests.test_confirmation_zone_policy import history, base, PERMISSION


def signal(at, side='long', cycle='original-scenario', setup='daily_breakout_continuation'):
    return dict(schema=SCHEMA, setup_cycle=cycle, observed_at_ms=at,
        decision_time_ms=at//HOUR*HOUR, action=side, predicted_direction=side,
        execution_signal=True, predicts_entry=True, setup_ready=True,
        selected_setup=setup, execution_condition=dict(trigger='observed_entry', execution_signal=True),
        automatic_order_execution_allowed=False)


class SetupExpiryTests(unittest.TestCase):
    def test_one_millisecond_before_at_and_after_deadline_are_symmetric(self):
        deadline = PERMISSION+30*HOUR
        for side in ('long', 'short'):
            for offset, allowed in ((-6*HOUR, True), (-5*HOUR, True), (-1, True),
                                    (0, False), (1, False), (DAY, False)):
                original = signal(deadline+offset, side)
                saved = deepcopy(original)
                result = apply_setup_expiry(original, setup_known_at_ms=PERMISSION)
                self.assertEqual(result['execution_signal'], allowed)
                self.assertEqual(result['action'], side if allowed else 'wait')
                self.assertEqual(result['setup_expiry']['expired'], not allowed)
                self.assertEqual(result['setup_expiry']['deadline_ms'], deadline)
                self.assertEqual(original, saved)

    def test_same_cycle_confirmation_zone_and_side_changes_cannot_extend_clock(self):
        first = apply_setup_expiry(signal(PERMISSION), setup_known_at_ms=PERMISSION)
        for setup, side in (('full_bar_confirmation', 'long'), ('confirmed_H1_zone_entry', 'long'),
                            ('post_chop_full_bar_confirmation', 'short')):
            later = {**first, **signal(PERMISSION+30*HOUR, side, setup=setup)}
            expired = apply_setup_expiry(later, setup_known_at_ms=PERMISSION)
            self.assertFalse(expired['execution_signal'])
            self.assertEqual(expired['setup_cycle'], first['setup_cycle'])
            self.assertEqual(expired['setup_expiry']['deadline_ms'], PERMISSION+30*HOUR)
            with self.assertRaisesRegex(ValueError, 'cannot_reset_formation_time'):
                apply_setup_expiry(later, setup_known_at_ms=PERMISSION+HOUR)

    def test_truly_new_cycle_may_have_its_own_formation_and_deadline(self):
        expired = apply_setup_expiry(signal(PERMISSION+30*HOUR), setup_known_at_ms=PERMISSION)
        next_known = PERMISSION+2*DAY
        new = {**expired, **signal(next_known, cycle='new-independently-formed-scenario')}
        result = apply_setup_expiry(new, setup_known_at_ms=next_known)
        self.assertTrue(result['execution_signal'])
        self.assertEqual(result['setup_expiry']['deadline_ms'], next_known+30*HOUR)
        self.assertNotEqual(result['setup_expiry']['setup_cycle'], expired['setup_expiry']['setup_cycle'])

    def test_expiry_suppresses_all_entry_families_without_closing_position(self):
        for setup in ('daily_false_breakout', 'daily_breakout_continuation', 'post_chop_retouch',
                      'pre_daily_chop_full_bar_confirmation', 'confirmed_H1_zone_entry',
                      'extended_first_confirmation_closed_retest'):
            original = signal(PERMISSION+30*HOUR, setup=setup)
            original['position'] = dict(open=True, direction='long', quantity=1.)
            result = apply_setup_expiry(original, setup_known_at_ms=PERMISSION)
            self.assertEqual(result['action'], 'wait')
            self.assertFalse(result['setup_ready'])
            self.assertFalse(result['setup_expiry']['existing_positions_closed'])
            self.assertEqual(result['position'], original['position'])
            self.assertIsNone(result['execution_condition']['trigger'])

    def test_before_formation_and_invalid_times_are_not_tradable(self):
        before = apply_setup_expiry(signal(PERMISSION-1), setup_known_at_ms=PERMISSION)
        self.assertFalse(before['execution_signal'])
        self.assertEqual(before['reason'], 'scenario_not_yet_formed')
        for bad in (True, -1, 1.5, None):
            with self.assertRaises(ValueError):
                apply_setup_expiry(signal(PERMISSION), setup_known_at_ms=bad)
        for bad in (True, -1, 1.5):
            with self.assertRaises(ValueError):
                apply_setup_expiry(signal(PERMISSION), setup_known_at_ms=PERMISSION, observed_at_ms=bad)
        with self.assertRaises(TypeError):
            apply_setup_expiry(signal(PERMISSION), setup_known_at_ms=PERMISSION, scenario_id=283)

    def test_explicit_observation_time_controls_deadline_even_with_older_base_snapshot(self):
        original = signal(PERMISSION)
        result = apply_setup_expiry(original, setup_known_at_ms=PERMISSION, observed_at_ms=PERMISSION+30*HOUR)
        self.assertFalse(result['execution_signal'])
        self.assertEqual(result['setup_expiry']['observed_at_ms'], PERMISSION+30*HOUR)

    def test_zone_wait_does_not_refresh_lifetime_and_default_other_family_is_also_expired(self):
        daily, hourly = history()
        while hourly[-1]['close_time_ms'] < PERMISSION+30*HOUR:
            at = hourly[-1]['close_time_ms']
            hourly.append(dict(open_time_ms=at, close_time_ms=at+HOUR,
                open=101., high=101.4, low=100.4, close=101.))
        for at, expected in ((PERMISSION+30*HOUR-1, True), (PERMISSION+30*HOUR, False)):
            cutoff = at//HOUR*HOUR
            event = dict(price=100.25, observed_at_ms=at)
            original = base(daily, hourly, cutoff, event)
            result = apply_confirmation_zone_policy(original, hourly, 100., cutoff, PERMISSION-DAY,
                entry_policy='after_full_H1_zone', price_event=event)
            self.assertEqual(result['execution_signal'], expected)
            self.assertEqual(result['setup_expiry']['setup_known_at_ms'], PERMISSION)
            self.assertEqual(result['setup_expiry']['deadline_ms'], PERMISSION+30*HOUR)
        cutoff = PERMISSION+30*HOUR
        for entry_policy in ('at_confirmation', 'after_full_H1_zone'):
            original = signal(cutoff, side='short', setup='post_chop_full_bar_confirmation')
            result = apply_confirmation_zone_policy(original, hourly, 100., cutoff, PERMISSION-DAY,
                                                    entry_policy=entry_policy)
            self.assertFalse(result['execution_signal'])
            self.assertTrue(result['setup_expiry']['expired'])


class RealSetupExpiryIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Path(COLLECTION); t = c/'training'
        cases, _, _ = load_prepared_cases(c)
        cls.cases = {x['scenario_id']: x for x in cases if x['scenario_id'] in (129, 256)}
        cls.histories = {sid: {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
                         for sid, case in cls.cases.items()}
        model_path = t/'unified_setup_candidate/model.json'
        source = json.loads((t/'observed_entry_candidate/report.json').read_text(encoding='utf-8'))['source']
        if digest(model_path) != source['model_sha256']:
            raise ValueError('frozen_model_changed')
        cls.model = json.loads(model_path.read_text(encoding='utf-8'))
        cls.bounds = {}
        for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text(encoding='utf-8').splitlines():
            state = json.loads(line)
            if state['scenario_id'] in cls.cases:
                cls.bounds[state['scenario_id']] = state['snapshot']['sides']['long']['confirmation']['level_bounds']

    def decisions(self, sid):
        case = self.cases[sid]; history = self.histories[sid]; at = case['decision_time_ms']
        args = (history['daily'], history['hourly'], case['level'], at, case['signal_d1_open_time_ms'], self.model)
        event = dict(price=next(b for b in history['hourly'] if b['close_time_ms'] == at)['close'], observed_at_ms=at)
        original = predict_entry_revision(*args, level_bounds=self.bounds[sid], price_event=event)
        current = predict_with_confirmation_zone_policy(*args, level_bounds=self.bounds[sid], price_event=event)
        return original, current

    def test_real_256_short_after_25_hours_is_restored_in_default_integrated_path(self):
        original, current = self.decisions(256)
        self.assertEqual(original['action'], 'short')
        self.assertEqual(original['selected_setup'], 'post_chop_full_bar_confirmation')
        self.assertEqual(current['action'], 'short')
        self.assertFalse(current['setup_expiry']['expired'])
        self.assertEqual(current['setup_expiry']['remaining_ms'], 5*HOUR)
        self.assertEqual(current['setup_expiry']['setup_known_at_ms'],
                         self.cases[256]['signal_d1_open_time_ms']+DAY)
        self.assertEqual(current['setup_cycle'], original['setup_cycle'])

    def test_real_129_long_after_two_hours_is_preserved(self):
        original, current = self.decisions(129)
        self.assertEqual(original['action'], 'long')
        self.assertEqual(current['action'], 'long')
        self.assertFalse(current['setup_expiry']['expired'])
        self.assertEqual(current['setup_expiry']['remaining_ms'], 28*HOUR)


if __name__ == '__main__':
    unittest.main()
