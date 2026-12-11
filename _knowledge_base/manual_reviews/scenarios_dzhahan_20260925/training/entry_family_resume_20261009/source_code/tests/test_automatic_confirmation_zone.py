from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_automatic_confirmation_zone import (
    AUTO_POLICY, predict_with_automatic_confirmation_zone, select_automatic_confirmation_policy)
from knowledge_bot.scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from knowledge_bot.scenario_entry_execution import SCHEMA, assess_daily_breakout_continuation, consume_once
from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
from knowledge_bot.scenario_reviewed_h1_lp_veto import predict_with_reviewed_h1_lp_veto
from tests.corpus_fixture import load_prepared_cases


class AutomaticConfirmationZoneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]
                     if c['scenario_id'] in (103, 129, 173, 195, 283)}
        cls.hist = {sid: [load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')]
                    for sid, c in cls.cases.items()}
        t = COLLECTION/'training'
        model_path = t/'unified_setup_candidate/model.json'
        source = json.loads((t/'observed_entry_candidate/report.json').read_text(encoding='utf8'))['source']
        assert digest(model_path) == source['model_sha256']
        cls.model = json.loads(model_path.read_text(encoding='utf8'))
        cls.bounds = {}
        for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text().splitlines():
            s = json.loads(line)
            if s['scenario_id'] in cls.cases:
                cls.bounds[s['scenario_id']] = s['snapshot']['sides']['long']['confirmation']['level_bounds']
        cls.minutes283 = verify_minutes(t/'author_283_zone_20261002/minutes/283.json',
                                       cls.cases[283], cls.hist[283][1])

    def args(self, sid=195, hours=1, *, hourly=None, short=False):
        c = self.cases[sid]
        d, h = deepcopy(self.hist[sid])
        if hourly is not None:
            h = deepcopy(hourly)
        bounds = list(self.bounds[sid])
        if short:
            pivot = 2*c['level']
            def reflected(bars):
                return [{**b, 'open': pivot-b['open'], 'high': pivot-b['low'],
                         'low': pivot-b['high'], 'close': pivot-b['close']} for b in bars]
            d, h = reflected(d), reflected(h)
            bounds = [pivot-bounds[1], pivot-bounds[0]]
        return (d, h, c['level'], c['signal_d1_open_time_ms']+DAY+hours*HOUR,
                c['signal_d1_open_time_ms'], self.model), dict(level_bounds=bounds)

    def base(self, args, kw):
        d, h, level, cutoff, signal, _ = args
        condition = assess_daily_breakout_continuation(d, h, level, cutoff, signal, **kw)
        side = condition['direction']
        at = (kw.get('price_event') or {}).get('observed_at_ms', cutoff)
        base = dict(schema=SCHEMA, action=side if condition['execution_signal'] else 'wait',
            selected_setup='daily_breakout_continuation', predicted_direction=side,
            execution_signal=condition['execution_signal'], predicts_entry=condition['execution_signal'],
            execution_condition=condition, daily_breakout_continuation=condition,
            decision_time_ms=cutoff, observed_at_ms=at,
            setup_cycle=f'{signal}:{float(level).hex()}:{side}',
            prior_atr_chop=assess_prior_atr_chop(h, level, cutoff, signal, side,
                                               level_bounds=kw.get('level_bounds')))
        return apply_confirmation_zone_policy(base, h, level, cutoff, signal, **kw)

    def select(self, args, kw, base=None):
        _, h, level, cutoff, signal, _ = args
        return select_automatic_confirmation_policy(self.base(args, kw) if base is None else base,
                                                      h, level, cutoff, signal, **kw)

    def controlled_history(self, fractions):
        """Keep real pre-D1 approach; supply explicitly synthetic post-D1 bars."""
        c = self.cases[195]; permission = c['signal_d1_open_time_ms']+DAY; level = c['level']
        h = deepcopy([b for b in self.hist[195][1] if b['close_time_ms'] <= permission])
        for i, fraction in enumerate(fractions):
            price = level*(1+fraction)
            h.append(dict(open_time_ms=permission+i*HOUR, close_time_ms=permission+(i+1)*HOUR,
                open=price, high=price+level*.0001, low=price-level*.0001, close=price))
        return h

    def test_real_129_195_select_from_first_full_bar_and_preserve_original_clock(self):
        for sid, hours, distance in ((129, 2, .01575086859141228), (195, 1, .009015506750562619)):
            args, kw = self.args(sid, hours)
            old = predict_with_reviewed_h1_lp_veto(*args, **kw)
            result = predict_with_automatic_confirmation_zone(*args, **kw)
            selection = result['automatic_confirmation_zone_selection']
            self.assertEqual(old['action'], 'long')
            self.assertEqual(result['action'], 'wait')
            self.assertTrue(selection['applies'])
            self.assertAlmostEqual(selection['first_full_H1_distance_fraction'], distance)
            self.assertEqual(selection['first_full_H1_known_at_ms'], args[3])
            self.assertEqual(result['setup_expiry'], old['setup_expiry'])
            self.assertEqual(result['setup_cycle'], old['setup_cycle'])

    def test_real_283_uses_actual_0103_quote_only_after_closed_confirmation(self):
        args, kw = self.args(283, 1)
        result = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual(result['action'], 'wait')
        self.assertTrue(result['automatic_confirmation_zone_selection']['applies'])
        at = args[3]+3*60_000
        self.assertTrue(any((b['open_time_ms'] == at and b['open'] == 25.930)
                            or (b['close_time_ms'] == at and b['close'] == 25.930)
                            for b in self.minutes283['bars']))
        kw['price_event'] = dict(price=25.930, observed_at_ms=at)
        entered = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual(entered['action'], 'long')
        self.assertEqual(entered['automatic_confirmation_zone_selection']['first_full_H1_known_at_ms'], args[3])
        first, memory = consume_once(entered)
        second, _ = consume_once(entered, memory)
        self.assertTrue(first['execution_signal'])
        self.assertFalse(second['execution_signal'])

    def test_real_103_same_prior_chop_obligation_filters_distant_pre_daily_adapter(self):
        args, kw = self.args(103, 3)
        old = predict_with_reviewed_h1_lp_veto(*args, **kw)
        self.assertEqual(old['selected_setup'], 'pre_daily_chop_full_bar_confirmation')
        self.assertEqual(old['action'], 'long')
        result = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual(result['action'], 'wait')
        self.assertTrue(result['automatic_confirmation_zone_selection']['applies'])
        self.assertTrue(result['automatic_confirmation_zone_filter']['blocked'])
        self.assertAlmostEqual(result['automatic_confirmation_zone_selection']['first_full_H1_distance_fraction'],
                               .00846906275448056)
        # Hypothetical current quote tests execution, not a historical fill.
        kw['price_event'] = dict(price=args[2]*1.0025, observed_at_ms=args[3]+60_000)
        old_zone = predict_with_reviewed_h1_lp_veto(*args, **kw)
        new_zone = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual(old_zone['selected_setup'], 'full_bar_confirmation')
        self.assertEqual(old_zone['action'], 'long')
        self.assertEqual(new_zone['action'], 'long')
        self.assertEqual(new_zone['prerequisite_majority_guard'], old_zone['prerequisite_majority_guard'])

    def test_real_103_earlier_crossing_close_does_not_release_later_retained_ATR_from_zone(self):
        args, kw = self.args(103, 5)
        kw['price_event'] = dict(price=39.535, observed_at_ms=args[3])
        old = predict_with_reviewed_h1_lp_veto(*args, **kw)
        self.assertEqual(old['selected_setup'], 'retained_D1_chop_breakout')
        self.assertEqual(old['action'], 'long')
        new = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual(new['action'], 'wait')
        self.assertTrue(new['automatic_confirmation_zone_selection']['applies'])
        self.assertEqual(new['automatic_confirmation_zone_selection']['first_full_H1_known_at_ms'], args[4]+DAY+3*HOUR)
        self.assertEqual(new['setup_cycle'], old['setup_cycle'])
        self.assertEqual(new['setup_expiry'], old['setup_expiry'])

    def test_before_full_bar_keep_prior_chop_wait_even_for_ATR_or_zone_quote(self):
        args, kw = self.args(195, 0)
        for multiple in (1.0025, 1.1):
            kw['price_event'] = dict(price=args[2]*multiple, observed_at_ms=args[3]+60_000)
            old = predict_with_reviewed_h1_lp_veto(*args, **kw)
            result = predict_with_automatic_confirmation_zone(*args, **kw)
            self.assertEqual(result['action'], 'wait')
            self.assertEqual(result['execution_condition'], old['execution_condition'])
            self.assertEqual(result['automatic_confirmation_zone_selection']['selected_policy'], 'at_confirmation')

    def test_173_first_later_ATR_is_not_subject_to_prior_ATR_rule(self):
        args, kw = self.args(173, 1)
        base = self.base(args, kw)
        kw['price_event'] = dict(price=base['daily_breakout_continuation']['one_atr_price'],
                                 observed_at_ms=args[3]+60_000)
        old = predict_with_reviewed_h1_lp_veto(*args, **kw)
        result = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual({k: result[k] for k in old}, old)
        self.assertFalse(result['automatic_confirmation_zone_selection']['applies'])

    def test_mirror_threshold_inclusive_and_no_minimum_0_2_for_immediate_policy(self):
        for short in (False, True):
            for fraction, selected in ((.001, False), (.002, False), (.003, False),
                                       (.003+1e-13, False), (.00301, True)):
                args, kw = self.args(hourly=self.controlled_history([fraction]), short=short)
                result = self.select(args, kw)
                self.assertEqual(result['applies'], selected, (short, fraction))
                self.assertEqual(result['direction'], 'short' if short else 'long')

    def test_first_bar_latches_policy_despite_later_confirmation_and_quote_distance(self):
        for distances, wanted in (([.01, .001], 'after_full_H1_zone'),
                                  ([.001, .01], 'at_confirmation')):
            args, kw = self.args(hours=2, hourly=self.controlled_history(distances))
            for price in (args[2]*1.0025, args[2]*1.03):
                kw['price_event'] = dict(price=price, observed_at_ms=args[3]+60_000)
                result = self.select(args, kw)
                self.assertEqual(result['selected_policy'], wanted)
                self.assertEqual(result['first_full_H1_known_at_ms'], args[4]+DAY+HOUR)

    def test_first_whole_incoming_bar_cannot_be_replaced_by_later_outgoing_bar(self):
        args, kw = self.args(hours=2, hourly=self.controlled_history([-.01, .01]))
        b = self.base(args, kw)
        b.update(selected_setup='retained_D1_chop_breakout')
        b['retained_chop_breakout'] = dict(prior_atr_chop=b['prior_atr_chop'])
        result = self.select(args, kw, b)
        self.assertFalse(result['applies'])
        self.assertEqual(result['reason'], 'first_complete_H1_ended_episode_on_incoming_side')

    def test_retained_same_D1_ATR_cannot_bypass_previously_selected_zone(self):
        args, kw = self.args(hours=2, hourly=self.controlled_history([.01, -.001]))
        kw['price_event'] = dict(price=args[2]*1.03, observed_at_ms=args[3]+60_000)
        old = predict_with_reviewed_h1_lp_veto(*args, **kw)
        self.assertEqual(old['selected_setup'], 'retained_D1_chop_breakout')
        self.assertEqual(old['action'], 'long')
        result = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual(result['action'], 'wait')
        self.assertEqual(result['automatic_confirmation_zone_selection']['selected_policy'], 'after_full_H1_zone')
        self.assertEqual(result['retained_chop_breakout']['status'], 'explicit_full_H1_zone_policy_preserved')
        self.assertEqual(result['setup_expiry'], old['setup_expiry'])

    def test_cancelled_or_independent_family_never_revived(self):
        args, kw = self.args()
        b = self.base(args, kw)
        for family in ('daily_false_breakout', 'reviewed_reverse_LP_ATR', 'post_chop_repeat_touch'):
            changed = {**b, 'selected_setup': family}
            self.assertFalse(self.select(args, kw, changed)['applies'])
        b['daily_breakout_continuation'] = {**b['daily_breakout_continuation'], 'applies': False}
        self.assertFalse(self.select(args, kw, b)['applies'])

    def test_closed_band_contact_is_not_full_bar_and_fabricated_metadata_rejected(self):
        args, kw = self.args(hourly=self.controlled_history([.01]))
        args[1][-1]['low'] = kw['level_bounds'][1]
        b = self.base(args, kw)
        self.assertFalse(self.select(args, kw, b)['applies'])
        b['prior_atr_chop'] = {**b['prior_atr_chop'], 'released_at_ms': args[3], 'release_side': 'outgoing'}
        with self.assertRaises(ValueError):
            self.select(args, kw, b)

    def test_stale_observation_context_and_first_confirmation_rejected(self):
        args, kw = self.args()
        changes = [lambda b: b.update(decision_time_ms=args[3]-HOUR),
                   lambda b: b.update(observed_at_ms=args[3]+1),
                   lambda b: b['setup_expiry'].update(deadline_ms=args[4]+DAY+31*HOUR),
                   lambda b: b['daily_breakout_continuation'].update(full_H1_known_at_ms=args[3]+HOUR),
                   lambda b: b['prior_atr_chop'].update(prior_ATR_hits=[]),
                   lambda b: b.update(setup_cycle='foreign-cycle')]
        for change in changes:
            b = deepcopy(self.base(args, kw)); change(b)
            with self.assertRaises(ValueError):
                self.select(args, kw, b)

    def test_future_OHLC_poison_cannot_select_or_execute_and_inputs_unchanged(self):
        args, kw = self.args()
        b = self.base(args, kw); saved = deepcopy((args, kw, b))
        expected = self.select(args, kw, b)
        self.assertEqual((args, kw, b), saved)
        args[1].append(dict(open_time_ms=args[3], close_time_ms=args[3]+HOUR,
                            open=float('nan'), high=-1, low=1e9, close=float('nan')))
        # Remove all later original rows first so the future poison has no
        # duplicate timestamp; a forming H1 is never inspected for a fill.
        args = (args[0], [x for x in args[1][:-1] if x['close_time_ms'] <= args[3]]+[args[1][-1]], *args[2:])
        self.assertEqual(self.select(args, kw, b), expected)

    def test_original_30_hour_deadline_wins_over_zone_and_full_confirmation(self):
        h = self.controlled_history([.01]*30)
        args, kw = self.args(hours=30, hourly=h)
        kw['price_event'] = dict(price=args[2]*1.0025, observed_at_ms=args[3])
        result = predict_with_automatic_confirmation_zone(*args, **kw)
        self.assertEqual(result['action'], 'wait')
        self.assertTrue(result['setup_expiry']['expired'])
        self.assertFalse(result['automatic_confirmation_zone_selection']['applies'])
        self.assertEqual(result['setup_expiry']['deadline_ms'], args[4]+DAY+30*HOUR)

    def test_explicit_policies_are_exact_old_output_plus_selection_metadata(self):
        args, kw = self.args()
        for policy in ('at_confirmation', 'after_full_H1_zone'):
            old = predict_with_reviewed_h1_lp_veto(*args, entry_policy=policy, **kw)
            new = predict_with_automatic_confirmation_zone(*args, entry_policy=policy, **kw)
            self.assertEqual({k: new[k] for k in old}, old)
        with self.assertRaises(ValueError):
            predict_with_automatic_confirmation_zone(*args, entry_policy='unknown', **kw)

    def test_zone_rerun_forwards_every_review_and_keeps_final_guard_result(self):
        args, kw = self.args(); old = self.base(args, kw)
        guarded = {**old, 'action': 'wait', 'execution_signal': False, 'reason': 'daily_guard_rejection'}
        reviews = {key: {'marker': key} for key in ('h1_false_breakout_review', 'reverse_lp_atr_review',
                   'intraday_accumulation_review', 'direction_prerequisite_review', 'no_reaction_review')}
        reviews.update(market_symbol='TEST', market_category='linear')
        with patch('knowledge_bot.scenario_automatic_confirmation_zone.predict_with_reviewed_h1_lp_veto',
                   side_effect=[old, guarded]) as run:
            result = predict_with_automatic_confirmation_zone(*args, **kw, **reviews)
        self.assertEqual(run.call_count, 2)
        self.assertEqual([c.kwargs['entry_policy'] for c in run.call_args_list],
                         ['at_confirmation', 'after_full_H1_zone'])
        for call in run.call_args_list:
            for key, value in reviews.items():
                self.assertEqual(call.kwargs[key], value)
        self.assertEqual(result['action'], 'wait')
        self.assertEqual(result['reason'], 'daily_guard_rejection')


if __name__ == '__main__':
    unittest.main()
