from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot import scenario_automatic_chop_atr as module
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_daily_direction_guard import apply_daily_direction_guard, REVIEW_SCHEMA
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_lp_chop_context import observe_lp_chop_context
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from tests.corpus_fixture import load_prepared_cases
from tests.test_lp_chop_context import history, PERMISSION


ROOT = Path(__file__).resolve().parents[1]
T = COLLECTION/'training'
U = T/'automatic_reaction_context_20261008'
REAL_SOURCE_SHA256 = {}


def inputs(side='long', hour=2, elapsed=1000, counts=(1, 1)):
    daily, hourly = history(side)
    cutoff = PERMISSION+hour*HOUR
    facts = [dict(prerequisite_id=f'D1.{direction}.{i}', direction=direction,
                  confirmed=True, known_at_ms=PERMISSION, timeframe='D1')
             for direction, total in zip(('long', 'short'), counts) for i in range(total)]
    ledger = dict(facts=facts, cutoff_ms=cutoff, context_known_at_ms=PERMISSION,
        signal_daily_open_time_ms=PERMISSION-DAY, daily_scale_method=module.AUTHOR_SCALE,
        context_bar_open_times=[bar['open_time_ms'] for bar in daily[-4:]])
    opposite = 'short' if side == 'long' else 'long'
    base = dict(schema=SCHEMA, action='wait', execution_signal=False, predicts_entry=False,
        predicted_direction=opposite, selected_setup='existing_WAIT', reason='previous_reason',
        decision_time_ms=cutoff, observed_at_ms=cutoff+elapsed,
        setup_cycle=f'{PERMISSION-DAY}:{float(100).hex()}:{opposite}',
        daily_prerequisite_ledger=ledger, prerequisite_majority=count_prerequisites(facts, PERMISSION),
        daily_false_breakout=dict(daily_close_time_ms=PERMISSION),
        daily_breakout_continuation=dict(daily_close_time_ms=PERMISSION),
        execution_condition=dict(trigger=None, marker='existing_condition'),
        automatic_order_execution_allowed=False)
    return daily, hourly, base, cutoff


def call(side='long', hour=2, distance=1, elapsed=1000, edit=None, counts=(1, 1),
         quoted=True, policy=module.AUTO_POLICY, bounds=None, identity=(None, None)):
    daily, hourly, base, cutoff = inputs(side, hour, elapsed if quoted else 0, counts)
    if edit is not None:
        edit(daily, hourly, base)
    atr = closed_author_atr(hourly, cutoff, interval_ms=HOUR)['value']
    event = dict(price=100+(1 if side == 'long' else -1)*atr*distance,
                 observed_at_ms=cutoff+elapsed) if quoted else None
    return module.apply_automatic_chop_atr(base, daily, hourly, 100, cutoff, PERMISSION-DAY,
        price_event=event, entry_policy=policy, level_bounds=bounds,
        market_symbol=identity[0], market_category=identity[1])


class AutomaticChopATRTests(unittest.TestCase):
    def test_mirrored_positive_tie_first_chop_and_actual_ATR_without_review(self):
        for side in ('long', 'short'):
            self.assertEqual(call(side, hour=1)['action'], 'wait')
            result = call(side)
            self.assertEqual(result['action'], side)
            self.assertEqual(result['selected_setup'], 'automatic_tied_D1_chop_ATR')
            self.assertEqual(result['execution_condition']['trigger'], module.ENTRY_FAMILY)
            self.assertEqual(result['automatic_chop_atr']['market_observation']['first_post_D1_chop_known_at_ms'], PERMISSION+2*HOUR)
            self.assertFalse(result['automatic_chop_atr']['prerequisite_votes_changed'])
            self.assertFalse(result['automatic_chop_atr']['per_case_family_review_required'])
            self.assertTrue(result['automatic_chop_atr']['final_daily_direction_guard_required'])
            self.assertFalse(result['automatic_order_execution_allowed'])
            self.assertEqual(result['prerequisite_majority']['counts'], {'long': 1, 'short': 1})

    def test_zero_tie_and_either_strict_majority_cannot_select_route(self):
        for side in ('long', 'short'):
            for counts in ((0, 0), (2, 1), (1, 2), (1, 0), (0, 1)):
                result = call(side, counts=counts)
                self.assertEqual(result['action'], 'wait')
                self.assertEqual(result['reason'], 'previous_reason')
            self.assertEqual(call(side, counts=(2, 2))['action'], side)

    def test_distinct_causal_D1_votes_are_recounted_and_H1_votes_rejected(self):
        def repeat_and_future(d, h, b):
            facts = b['daily_prerequisite_ledger']['facts']
            facts.append(deepcopy(facts[0]))
            facts.append(dict(known_at_ms=PERMISSION+HOUR, ignored_future_payload='unread'))
            b['prerequisite_majority'] = count_prerequisites(facts, PERMISSION)
        self.assertEqual(call(edit=repeat_and_future)['action'], 'long')
        def hourly_vote(d, h, b):
            b['daily_prerequisite_ledger']['facts'][0]['timeframe'] = 'H1'
            b['prerequisite_majority'] = count_prerequisites(b['daily_prerequisite_ledger']['facts'], PERMISSION)
        with self.assertRaisesRegex(ValueError, 'rejects_H1'):
            call(edit=hourly_vote)
        with self.assertRaisesRegex(ValueError, 'recount'):
            call(edit=lambda d, h, b: b['prerequisite_majority'].update(counts=dict(long=3, short=3)))

    def test_threshold_mirrors_missing_quote_and_strict_band_boundary(self):
        for side in ('long', 'short'):
            for distance, expected in ((.999, 'wait'), (1, side), (1.001, side), (-1, 'wait')):
                self.assertEqual(call(side, distance=distance)['action'], expected)
            self.assertEqual(call(side, quoted=False)['action'], 'wait')
            daily, hourly = history(side)
            atr = closed_author_atr(hourly, PERMISSION+2*HOUR, interval_ms=HOUR)['value']
            edge = 100+(1 if side == 'long' else -1)*atr
            self.assertEqual(call(side, bounds=sorted([100, edge]))['action'], 'wait')

    def test_existing_execution_including_full_H1_zone_and_retest_is_never_delayed(self):
        for side in ('long', 'short'):
            for family in ('post_chop_full_bar_confirmation', 'confirmed_H1_zone_entry',
                           'extended_first_confirmation_closed_retest', 'other_existing_family'):
                def existing(d, h, b):
                    b.update(action=side, execution_signal=True, predicts_entry=True, selected_setup=family,
                             execution_condition=dict(trigger='existing_trigger', execution_signal=True))
                result = call(side, distance=.1, edit=existing)
                self.assertEqual(result['action'], side)
                self.assertEqual(result['selected_setup'], family)
                self.assertEqual(result['execution_condition'], dict(trigger='existing_trigger', execution_signal=True))
                self.assertEqual(result['reason'], 'previous_reason')
                self.assertTrue(result['automatic_chop_atr']['existing_execution_preserved'])

    def test_pending_explicit_and_automatic_zone_retest_obligations_preserved(self):
        edits = [
            lambda d, h, b: b.update(confirmation_zone_policy=dict(entry_policy='after_full_H1_zone')),
            lambda d, h, b: b.update(automatic_confirmation_zone_selection=dict(selected_policy='after_full_H1_zone')),
            lambda d, h, b: b.update(reviewed_confirmation_zone=dict(applies=True)),
            lambda d, h, b: b.update(execution_condition=dict(full_H1_or_ATR_alone_sufficient=False)),
            lambda d, h, b: b.update(execution_condition=dict(one_ATR_entry_permitted=False)),
            lambda d, h, b: b.update(extended_confirmation_retest=dict(applies=True)),
        ]
        for edit in edits:
            result = call(distance=3, edit=edit)
            self.assertEqual(result['action'], 'wait')
            self.assertEqual(result['selected_setup'], 'existing_WAIT')
            self.assertEqual(result['reason'], 'previous_reason')
        self.assertEqual(call(policy='after_full_H1_zone')['action'], 'wait')

    def test_prior195_restriction_and_released_pending_zone_are_both_preserved(self):
        for side in ('long', 'short'):
            for blocked in (True, False):
                def inherited(d, h, b):
                    b['prior_atr_chop'] = dict(direction=side, applies=True, block_ATR_entry=blocked)
                self.assertEqual(call(side, edit=inherited)['action'], 'wait')
                d, h = history(side)
                observed = module._observe_directional_chop(h, 100, PERMISSION+2*HOUR,
                    PERMISSION-DAY, side, level_bounds=[100, 100])
                observed['prior_ATR_chop'].update(applies=True, block_ATR_entry=blocked,
                                                released_at_ms=None if blocked else PERMISSION+HOUR)
                with patch('knowledge_bot.scenario_automatic_chop_atr._observe_directional_chop', return_value=observed):
                    result = call(side)
                self.assertEqual(result['action'], 'wait')
                self.assertEqual(result['automatic_chop_atr']['status'], 'prior_ATR_confirmation_obligation_preserved')
            self.assertEqual(call(side, edit=lambda d, h, b: b.update(
                prior_atr_chop=dict(direction=side, block_ATR_entry=True)))['action'], 'wait')

    def test_general_tie_chop_rule_does_not_require_LP_or_loss_of_its_return_side(self):
        def no_lp(d, h, b):
            d[-1].update(high=99.9)
            geometry = observe_lp_chop_context(d, h, 100, PERMISSION+2*HOUR, PERMISSION-DAY)
            self.assertEqual(geometry['D1_LP_sides'], [])
        self.assertEqual(call(edit=no_lp)['action'], 'long')
        def not_lost(d, h, b):
            for row in h[40:42]:
                row.update(close=99.7)
        result = call(edit=not_lost)
        self.assertEqual(result['action'], 'long')
        self.assertFalse(result['automatic_chop_atr']['original_LP_or_return_loss_required'])
        self.assertEqual(call(hour=1)['automatic_chop_atr']['status'], 'wait_causally_observed_post_D1_chop')

    def test_current_price_can_select_original_LP_side_instead_of_forced_opposite(self):
        daily, hourly, base, cutoff = inputs(hour=3)
        lp = observe_lp_chop_context(daily, hourly, 100, cutoff, PERMISSION-DAY)
        self.assertEqual(lp['original_LP_direction'], 'short')
        atr = closed_author_atr(hourly, cutoff, interval_ms=HOUR)['value']
        result = module.apply_automatic_chop_atr(base, daily, hourly, 100, cutoff, PERMISSION-DAY,
            price_event=dict(price=100-atr, observed_at_ms=cutoff+1000))
        self.assertEqual(result['action'], 'short')
        self.assertEqual(result['automatic_chop_atr']['market_observation']['observed_price_direction'], 'short')
        self.assertEqual(result['automatic_chop_atr']['market_observation']['first_post_D1_chop_known_at_ms'], PERMISSION+3*HOUR)

    def test_price_exactly_at_level_selects_no_direction(self):
        self.assertEqual(call(distance=0)['action'], 'wait')
        self.assertEqual(call(distance=0)['automatic_chop_atr']['status'], 'observed_price_is_at_level')

    def test_full_H1_ending_chop_keeps_evidence_without_replacing_other_family(self):
        def full(d, h, b):
            h[42].update(open=100.2, high=100.8, low=100.1, close=100.5)
        result = call(hour=3, edit=full)
        self.assertEqual(result['action'], 'long')
        observation = result['automatic_chop_atr']['market_observation']
        self.assertFalse(observation['current_breakout_state']['chop_active'])
        self.assertEqual(observation['first_post_D1_chop_known_at_ms'], PERMISSION+2*HOUR)

    def test_final_confirmed_daily_direction_guard_still_blocks_opposite_route(self):
        for side in ('long', 'short'):
            daily, hourly, base, cutoff = inputs(side)
            atr = closed_author_atr(hourly, cutoff, interval_ms=HOUR)['value']
            event = dict(price=100+(1 if side == 'long' else -1)*atr, observed_at_ms=cutoff+1000)
            result = module.apply_automatic_chop_atr(base, daily, hourly, 100, cutoff, PERMISSION-DAY, price_event=event)
            review = dict(schema=REVIEW_SCHEMA, explicit_author_supervision=True,
                scope='exact_reviewed_original_D1_episode',
                confirmed_direction='short' if side == 'long' else 'long',
                market_symbol='UNITUSDT', market_category='linear', level=100,
                known_at_ms=PERMISSION, signal_daily_bar=deepcopy(daily[-1]),
                source_ref='synthetic_unit_review', source_sha256='a'*64, source_quote='Resolved original D1')
            final = apply_daily_direction_guard(result, daily, 100, cutoff, PERMISSION-DAY,
                daily_direction_review=review, price_event=event, market_symbol='UNITUSDT', market_category='linear')
            self.assertEqual(result['action'], side)
            self.assertEqual(final['action'], 'wait')
            self.assertEqual(final['daily_prerequisite_ledger'], base['daily_prerequisite_ledger'])
            self.assertEqual(final['prerequisite_majority'], base['prerequisite_majority'])

    def test_original30h_and_consume_once_do_not_become_second_attempt_policy(self):
        self.assertEqual(call(hour=29, elapsed=HOUR-1)['action'], 'long')
        self.assertEqual(call(hour=30)['action'], 'wait')
        first, state = consume_once(call(), None)
        again, _ = consume_once(call(elapsed=2000), state)
        self.assertEqual(first['action'], 'long')
        self.assertEqual(again['action'], 'wait')
        self.assertEqual(call(edit=lambda d, h, b: b.update(duplicate_signal_suppressed=True))['action'], 'wait')
        result = call(edit=lambda d, h, b: b.update(selected_setup='no_reaction_breakout',
            setup_cycle=f'{PERMISSION}:100:long:reviewed_no_reaction_breakout'))
        self.assertEqual(result['action'], 'wait')
        self.assertEqual(result['automatic_chop_atr']['status'], 'existing_reviewed_cycle_and_deduplication_preserved')

    def test_context_times_scale_cycle_and_market_metadata_scope(self):
        edits = [lambda d, h, b: b['daily_prerequisite_ledger'].update(daily_scale_method='legacy_prior_TR14'),
                 lambda d, h, b: b['daily_prerequisite_ledger'].update(context_known_at_ms=PERMISSION+HOUR),
                 lambda d, h, b: b.update(setup_cycle='different_day'),
                 lambda d, h, b: b.update(observed_at_ms=PERMISSION+2*HOUR),
                 lambda d, h, b: b['daily_false_breakout'].update(daily_close_time_ms=PERMISSION+DAY)]
        for edit in edits:
            with self.assertRaises(ValueError):
                call(edit=edit)
        self.assertEqual(call(identity=('ARBITRARY1', 'linear')), call(identity=('ARBITRARY2', 'spot')))
        with self.assertRaises(TypeError):
            d, h, b, cutoff = inputs()
            module.apply_automatic_chop_atr(b, d, h, 100, cutoff, PERMISSION-DAY, scenario_id=307)

    def test_future_OHLC_no_fill_inputs_immutable_and_source_bound_general_rule(self):
        def poison(d, h, b):
            for row in h:
                if row['close_time_ms'] > PERMISSION+2*HOUR:
                    row.update(open_time_ms='future', high=float('nan'), low=-1, close=None)
            d.append(dict(close_time_ms=PERMISSION+DAY, high='future'))
        self.assertEqual(call(), call(edit=poison))
        daily, hourly, base, cutoff = inputs()
        before = deepcopy((daily, hourly, base))
        module.apply_automatic_chop_atr(base, daily, hourly, 100, cutoff, PERMISSION-DAY,
                                      price_event=dict(price=102, observed_at_ms=cutoff+1000))
        self.assertEqual((daily, hourly, base), before)
        self.assertEqual(hashlib.sha256((ROOT/module.SOURCE_PATH).read_bytes()).hexdigest(), module.SOURCE_SHA256)
        self.assertEqual(hashlib.sha256((ROOT/module.SCOPE_APPLICATION_PATH).read_bytes()).hexdigest(), module.SCOPE_APPLICATION_SHA256)


class RealAutomaticChopCases(unittest.TestCase):
    def test_185_307_derive_family_without_their_family_review_or_H1_clock(self):
        checkpoint_path = U/'source_checkpoint/TRAINING_STATE.json'
        checkpoint = json.loads(checkpoint_path.read_text(encoding='utf-8'))
        REAL_SOURCE_SHA256[checkpoint_path.relative_to(ROOT).as_posix()] = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
        names = ('intraday_accumulation_review', 'direction_prerequisite_review', 'no_reaction_review')
        maps = {}
        for name in names:
            path = T/checkpoint['current_context_review_inputs'][name]
            maps[name] = json.loads(path.read_text(encoding='utf-8'))
            REAL_SOURCE_SHA256[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] in (185, 307)}
        for sid, hour in ((185, 2), (307, 4)):
            case = cases[sid]
            daily, hourly = [load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')]
            for tf in ('daily', 'hourly'):
                path = COLLECTION/case['source_'+tf+'_cache']
                actual = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertEqual(actual, case['source_'+tf+'_cache_sha256'])
                REAL_SOURCE_SHA256[path.relative_to(ROOT).as_posix()] = actual
            permission = case['signal_d1_open_time_ms']+DAY
            cutoff = permission+hour*HOUR
            ledger = build_daily_prerequisite_ledger(daily, case['level'], cutoff,
                case['signal_d1_open_time_ms'], daily_scale_method=module.AUTHOR_SCALE,
                market_symbol=case['market_symbol'], market_category=case['market_category'],
                **{name: mapping.get(str(sid)) for name, mapping in maps.items()})
            assessment = count_prerequisites(ledger['facts'], permission)
            self.assertEqual(assessment['counts']['long'], assessment['counts']['short'])
            self.assertGreater(assessment['counts']['long'], 0)
            base = dict(schema=SCHEMA, action='wait', execution_signal=False, predicts_entry=False,
                predicted_direction='short', selected_setup='previous_wait', reason='tie',
                decision_time_ms=cutoff, observed_at_ms=cutoff+1000,
                setup_cycle=f"{case['signal_d1_open_time_ms']}:{float(case['level']).hex()}:short",
                daily_prerequisite_ledger=ledger, prerequisite_majority=assessment,
                execution_condition=None, automatic_order_execution_allowed=False)
            atr = closed_author_atr(hourly, cutoff, interval_ms=HOUR)['value']
            event = dict(price=case['level']+atr, observed_at_ms=cutoff+1000)
            result = module.apply_automatic_chop_atr(base, daily, hourly, case['level'], cutoff,
                case['signal_d1_open_time_ms'], price_event=event)
            self.assertEqual(result['action'], 'long')
            self.assertEqual(result['automatic_chop_atr']['market_observation']['first_post_D1_chop_known_at_ms'], cutoff)
            self.assertFalse(result['automatic_chop_atr']['per_case_family_review_required'])


if __name__ == '__main__':
    unittest.main()
