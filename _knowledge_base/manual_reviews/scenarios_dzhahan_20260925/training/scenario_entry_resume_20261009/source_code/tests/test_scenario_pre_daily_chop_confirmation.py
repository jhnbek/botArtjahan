from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import consume_once, execution_from_inputs
from knowledge_bot.scenario_pre_daily_chop_confirmation import (
    apply_pre_daily_chop_confirmation, assess_pre_daily_chop_confirmation)
from tests.corpus_fixture import load_prepared_cases


class PreDailyChopConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Path(COLLECTION); t = c/'training'
        cases, _, _ = load_prepared_cases(c)
        cls.cases = {x['scenario_id']: x for x in cases if x['scenario_id'] in (103, 159, 311)}
        cls.history = {sid: {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
                       for sid, case in cls.cases.items()}
        cls.states = {(x['scenario_id'], x['cutoff_ms']): x for x in
                      (json.loads(line) for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text(encoding='utf-8').splitlines())
                      if x['scenario_id'] in cls.cases}
        cls.model = json.loads((t/'unified_setup_candidate/model.json').read_text(encoding='utf-8'))
        source = json.loads((t/'observed_entry_candidate/report.json').read_text(encoding='utf-8'))['source']
        if digest(t/'unified_setup_candidate/model.json') != source['model_sha256']:
            raise ValueError('frozen_model_changed')
        if digest(t/'unified_setup_candidate/feature_states.jsonl') != source['features_sha256']:
            raise ValueError('frozen_features_changed')

    def arguments(self, sid):
        case = self.cases[sid]; at = case['decision_time_ms']
        st = self.states[(sid, at)]
        bounds = st['snapshot']['sides']['long']['confirmation']['level_bounds']
        return case, at, st, bounds

    def baseline(self, sid, event=None):
        case, at, st, bounds = self.arguments(sid)
        history = self.history[sid]
        return execution_from_inputs(history['daily'], history['hourly'], case['level'], at,
            case['signal_d1_open_time_ms'], self.model, st['features'], st['snapshot'],
            level_bounds=bounds, price_event=event)

    def apply(self, sid, base=None, event=None):
        case, at, _, bounds = self.arguments(sid)
        return apply_pre_daily_chop_confirmation(self.baseline(sid, event) if base is None else base,
            self.history[sid]['hourly'], case['level'], at, case['signal_d1_open_time_ms'],
            level_bounds=bounds, price_event=event)

    def test_real_103_selected_full_close_enters_at_0300_without_waiting_for_zone(self):
        base = self.baseline(103)
        self.assertEqual(base['selected_setup'], 'full_bar_confirmation')
        self.assertFalse(base['execution_signal'])
        result = self.apply(103, base)
        self.assertTrue(result['execution_signal'])
        self.assertEqual(result['action'], 'long')
        self.assertEqual(result['execution_condition']['confirmation_known_at_ms'], 1749524400000)
        self.assertEqual(result['execution_condition']['observed_price'], 39.157)
        self.assertEqual(base['setup_cycle'], result['setup_cycle'])
        self.assertFalse(base['execution_signal'])

    def test_159_optional_zone_and_311_existing_chop_close_remain_unchanged(self):
        for sid in (159, 311):
            base = self.baseline(sid)
            result = self.apply(sid, base)
            self.assertEqual({key: result[key] for key in base}, base)
        self.assertFalse(self.baseline(159)['execution_signal'])
        self.assertTrue(self.baseline(311)['execution_signal'])
        case, at, _, _ = self.arguments(159)
        event = dict(price=.2881, observed_at_ms=at+8*60_000)
        self.assertTrue(self.apply(159, event=event)['execution_signal'])

    def test_real_103_geometry_is_symmetric_when_model_selects_short(self):
        case, at, _, bounds = self.arguments(103)
        pivot = 2*case['level']
        h = [{**b, 'open': pivot-b['open'], 'high': pivot-b['low'],
              'low': pivot-b['high'], 'close': pivot-b['close']}
             for b in self.history[103]['hourly']]
        base = deepcopy(self.baseline(103))
        base['predicted_direction'] = 'short'
        base['model_readiness']['predicted_direction'] = 'short'
        result = apply_pre_daily_chop_confirmation(base, h, case['level'], at,
            case['signal_d1_open_time_ms'], level_bounds=[pivot-bounds[1], pivot-bounds[0]])
        self.assertEqual(result['action'], 'short')
        self.assertTrue(result['execution_signal'])

    def test_unclosed_future_extremes_do_not_affect_confirmation(self):
        case, at, _, bounds = self.arguments(103)
        h = deepcopy(self.history[103]['hourly'])
        expected = self.apply(103)
        for b in h:
            if b['open_time_ms'] >= at:
                b.update(open=-1., high=float('inf'), low=-1., close=float('nan'))
        result = apply_pre_daily_chop_confirmation(self.baseline(103), h, case['level'], at,
            case['signal_d1_open_time_ms'], level_bounds=bounds)
        self.assertEqual(result, expected)

    def test_late_quote_cannot_create_immediate_confirmation_signal(self):
        _, at, _, _ = self.arguments(103)
        late = dict(price=39.157, observed_at_ms=at+1)
        self.assertFalse(self.apply(103, event=late)['execution_signal'])
        current = dict(price=39.157, observed_at_ms=at)
        self.assertTrue(self.apply(103, event=current)['execution_signal'])
        # A price observed back on the incoming side cannot be treated as
        # the old confirming close simply because timestamps coincide.
        self.assertFalse(self.apply(103, event=dict(price=38., observed_at_ms=at))['execution_signal'])

    def test_existing_full_before_D1_or_whole_incoming_after_D1_ends_old_episode(self):
        case, at, _, bounds = self.arguments(103)
        dc = case['signal_d1_open_time_ms']+DAY
        for before in (True, False):
            h = deepcopy(self.history[103]['hourly'])
            b = next(b for b in h if b['open_time_ms'] == (dc-2*HOUR if before else dc))
            if before:
                b.update(open=39., high=39.8, low=38.9, close=39.2)
            else:
                b.update(open=38.6, high=38.7, low=38.3, close=38.5)
            result = apply_pre_daily_chop_confirmation(self.baseline(103), h, case['level'], at,
                case['signal_d1_open_time_ms'], level_bounds=bounds)
            self.assertFalse(result['execution_signal'])

    def test_other_families_model_disagreement_and_prior_restrictions_are_not_overridden(self):
        original = self.baseline(103)
        variants = [dict(selected_setup=setup) for setup in ('wait', 'daily_false_breakout',
                     'daily_breakout_continuation', 'post_chop_full_bar_confirmation')]
        variants += [dict(model_readiness=dict(predicted_direction='short')),
                     dict(prior_atr_chop=dict(block_ATR_entry=True)),
                     dict(daily_false_breakout=dict(applies=True))]
        for change in variants:
            base = {**original, **change}
            result = self.apply(103, base)
            self.assertEqual({key: result[key] for key in base}, base)

    def test_same_cycle_deduplicates_later_proximity_signal(self):
        first, memory = consume_once(self.apply(103))
        self.assertTrue(first['execution_signal'])
        _, at, _, _ = self.arguments(103)
        event = dict(price=38.917, observed_at_ms=at+29*60_000)
        later = self.apply(103, event=event)
        self.assertTrue(later['execution_signal'])
        repeated, _ = consume_once(later, memory)
        self.assertFalse(repeated['execution_signal'])
        self.assertTrue(repeated['duplicate_signal_suppressed'])

    def test_invalid_quote_and_invalid_closed_H1_are_rejected(self):
        case, at, _, bounds = self.arguments(103)
        with self.assertRaises(ValueError):
            self.apply(103, event=dict(price=39.157, observed_at_ms=at+HOUR))
        h = deepcopy(self.history[103]['hourly'])
        next(b for b in h if b['close_time_ms'] == at)['low'] = float('nan')
        with self.assertRaises(ValueError):
            assess_pre_daily_chop_confirmation(h, case['level'], at,
                case['signal_d1_open_time_ms'], 'long', level_bounds=bounds)
        with self.assertRaises(TypeError):
            assess_pre_daily_chop_confirmation(h, case['level'], at,
                case['signal_d1_open_time_ms'], 'long', scenario_id=103)


if __name__ == '__main__':
    unittest.main()
