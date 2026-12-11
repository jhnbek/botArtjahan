from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import assess_daily_breakout_continuation, consume_once, SCHEMA
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr
from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop, apply_prior_atr_chop
from tests.corpus_fixture import load_prepared_cases


class PriorATRChopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        collection = Path(COLLECTION)
        cases, _, _ = load_prepared_cases(collection)
        cls.cases = {c['scenario_id']: c for c in cases if c['scenario_id'] in (173, 195)}
        cls.history = {sid: {tf: load_case_history(collection, c, tf)
                            for tf in ('daily', 'hourly')}
                       for sid, c in cls.cases.items()}
        cls.bounds = {}
        for line in (collection/'training/unified_setup_candidate/feature_states.jsonl').read_text(encoding='utf-8').splitlines():
            state = json.loads(line)
            if state['scenario_id'] in cls.cases:
                cls.bounds[state['scenario_id']] = state['snapshot']['sides']['long']['confirmation']['level_bounds']

    def args(self, sid, hours=0, short=False):
        c = self.cases[sid]
        dc = c['signal_d1_open_time_ms']+DAY
        h = deepcopy(self.history[sid]['hourly'])
        bounds = self.bounds[sid]
        if short:
            pivot = 2*c['level']
            h = [{**b, 'open': pivot-b['open'], 'high': pivot-b['low'],
                  'low': pivot-b['high'], 'close': pivot-b['close']} for b in h]
            bounds = [pivot-bounds[1], pivot-bounds[0]]
        return h, c['level'], dc+hours*HOUR, c['signal_d1_open_time_ms'], 'short' if short else 'long', bounds

    def rule(self, sid, hours=0, short=False):
        h, level, at, signal, side, bounds = self.args(sid, hours, short)
        return assess_prior_atr_chop(h, level, at, signal, side, level_bounds=bounds)

    def base(self, sid, hours=0, event=None):
        c = self.cases[sid]
        at = c['signal_d1_open_time_ms']+DAY+hours*HOUR
        rule = assess_daily_breakout_continuation(self.history[sid]['daily'], self.history[sid]['hourly'],
            c['level'], at, c['signal_d1_open_time_ms'], level_bounds=self.bounds[sid], price_event=event)
        return dict(schema=SCHEMA, selected_setup='daily_breakout_continuation', predicted_direction='long',
            action='long' if rule['execution_signal'] else 'wait', predicts_entry=rule['execution_signal'],
            execution_signal=rule['execution_signal'], execution_condition=rule, setup_cycle='daily:level:long',
            observed_at_ms=event['observed_at_ms'] if event else at, automatic_order_execution_allowed=False)

    def apply(self, sid, base, hours=0, event=None):
        h, level, at, signal, _, bounds = self.args(sid, hours)
        return apply_prior_atr_chop(base, h, level, at, signal, level_bounds=bounds, price_event=event)

    def test_real_195_latches_historical_frozen_ATR_instead_of_remeasuring(self):
        result = self.rule(195)
        self.assertTrue(result['block_ATR_entry'])
        self.assertTrue(result['extended_approach'])
        self.assertTrue(result['unresolved_chop_at_D1'])
        first = result['prior_ATR_hits'][0]
        self.assertEqual(first['bar_open_time_ms'], 1773612000000)
        self.assertAlmostEqual(first['atr_at_bar_open'], .00248)
        self.assertAlmostEqual(first['excursion_atr'], 1.3777842552850765)
        h, level, at, _, _, _ = self.args(195)
        historical_high = max(x['observed_extreme'] for x in result['prior_ATR_hits'])
        self.assertLess((historical_high-level)/closed_hourly_atr(h, at)['value'], 1)

    def test_real_173_old_unrelated_history_does_not_block_fresh_ATR(self):
        result = self.rule(173)
        self.assertTrue(result['extended_approach'])
        self.assertTrue(result['unresolved_chop_at_D1'])
        self.assertFalse(result['prior_ATR_reached'])
        self.assertFalse(result['block_ATR_entry'])
        self.assertEqual(result['episode_start_ms'], 1757192400000)
        # The archived August history contains old >1 ATR excursions; only
        # the current September approach is eligible for this restriction.
        h, level, _, _, _, _ = self.args(173)
        self.assertTrue(any((b['high']-level) >= closed_hourly_atr(h, b['open_time_ms'])['value']
            for b in h[10:] if b['close_time_ms'] < result['episode_start_ms']))

    def test_both_real_examples_mirror_to_short(self):
        for sid in (173, 195):
            original, reflected = self.rule(sid), self.rule(sid, short=True)
            for key in ('block_ATR_entry', 'episode_start_ms', 'extended_approach', 'unresolved_chop_at_D1'):
                self.assertEqual(original[key], reflected[key])
            self.assertEqual(len(original['prior_ATR_hits']), len(reflected['prior_ATR_hits']))

    def test_prior_full_outgoing_discharges_old_approach_before_rechop(self):
        h, level, at, signal, side, bounds = self.args(195)
        first = next(b for b in h if b['open_time_ms'] == at-2*HOUR)
        first.update(open=.269, low=.2685)
        result = assess_prior_atr_chop(h, level, at, signal, side, level_bounds=bounds)
        self.assertEqual(result['status'], 'earlier_full_H1_already_discharged_approach')
        self.assertFalse(result['block_ATR_entry'])

    def test_full_incoming_ends_old_episode_without_inheriting_its_hit(self):
        h, level, at, signal, side, bounds = self.args(195)
        old = next(b for b in h if b['open_time_ms'] == at-4*HOUR)
        old['high'] = .28
        # Last fully incoming bar remains at -3h; the new two contact bars
        # do not reach their own frozen ATR thresholds.
        for b in h:
            if b['open_time_ms'] in (at-2*HOUR, at-HOUR):
                b.update(open=.2679, high=.2685, low=.267, close=.2682)
        result = assess_prior_atr_chop(h, level, at, signal, side, level_bounds=bounds)
        self.assertEqual(result['episode_start_ms'], at-2*HOUR)
        self.assertFalse(result['prior_ATR_reached'])

    def test_unclosed_confirmation_and_extreme_cannot_release_or_create_hit(self):
        h, level, at, signal, side, bounds = self.args(195)
        expected = assess_prior_atr_chop(h, level, at, signal, side, level_bounds=bounds)
        for b in h:
            if b['open_time_ms'] >= at:
                b.update(open=-1., high=float('inf'), low=-100., close=float('nan'))
        self.assertEqual(assess_prior_atr_chop(h, level, at, signal, side, level_bounds=bounds), expected)

    def test_context_stays_frozen_after_D1_and_releases_only_after_whole_bar(self):
        before, after = self.rule(195), self.rule(195, hours=1)
        self.assertEqual(before['prior_ATR_hits'], after['prior_ATR_hits'])
        self.assertFalse(after['block_ATR_entry'])
        self.assertEqual(after['release_side'], 'outgoing')
        self.assertEqual(after['released_at_ms'], before['daily_close_time_ms']+HOUR)

    def test_wrapper_blocks_195_ATR_and_preserves_173_first_fresh_ATR(self):
        for sid, hours, wanted in ((195, 0, False), (173, 1, True)):
            old = self.base(sid, hours)
            at = self.cases[sid]['signal_d1_open_time_ms']+DAY+hours*HOUR
            event = dict(price=old['execution_condition']['one_atr_price'], observed_at_ms=at+1000)
            base = self.base(sid, hours, event)
            self.assertTrue(base['execution_signal'])
            saved = deepcopy(base)
            result = self.apply(sid, base, hours, event)
            self.assertEqual(result['execution_signal'], wanted)
            self.assertEqual(base, saved)
            self.assertEqual(result['setup_cycle'], base['setup_cycle'])

    def test_waiting_does_not_consume_cycle_and_full_H1_emits_once(self):
        base = self.base(195)
        at = self.cases[195]['signal_d1_open_time_ms']+DAY
        event = dict(price=base['execution_condition']['one_atr_price'], observed_at_ms=at+1000)
        waiting = self.apply(195, self.base(195, event=event), event=event)
        _, memory = consume_once(waiting)
        self.assertEqual(memory['emitted_cycles'], [])
        full = self.apply(195, self.base(195, hours=1), hours=1)
        self.assertEqual(full['execution_condition']['trigger'], 'full_closed_H1')
        first, memory = consume_once(full, memory)
        self.assertTrue(first['execution_signal'])
        repeated, _ = consume_once(full, memory)
        self.assertFalse(repeated['execution_signal'])

    def test_other_selected_families_are_unchanged(self):
        for setup in ('daily_false_breakout', 'post_chop_full_bar_confirmation',
                      'full_bar_confirmation', 'post_chop_repeat_touch'):
            base = {**self.base(195), 'selected_setup': setup, 'execution_signal': True,
                    'predicts_entry': True, 'action': 'long'}
            result = self.apply(195, base)
            self.assertEqual({k: result[k] for k in base}, base)
            self.assertIsNone(result['prior_atr_chop'])

    def test_invalid_closed_price_or_quote_is_rejected(self):
        h, level, at, signal, side, bounds = self.args(195)
        next(b for b in h if b['close_time_ms'] == at)['high'] = float('nan')
        with self.assertRaises(ValueError):
            assess_prior_atr_chop(h, level, at, signal, side, level_bounds=bounds)
        for bad in (at-1, at+HOUR):
            with self.assertRaises(ValueError):
                self.apply(195, self.base(195), event=dict(price=level, observed_at_ms=bad))
        with self.assertRaises(TypeError):
            assess_prior_atr_chop(h, level, at, signal, side, scenario_id=195)


if __name__ == '__main__':
    unittest.main()
