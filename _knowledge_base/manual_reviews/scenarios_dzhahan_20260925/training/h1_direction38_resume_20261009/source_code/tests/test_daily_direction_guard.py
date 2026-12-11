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
from knowledge_bot.scenario_daily_direction_guard import REVIEW_SCHEMA, apply_daily_direction_guard
from knowledge_bot.scenario_entry_execution import consume_once
from tests.corpus_fixture import load_prepared_cases
from tests import test_reviewed_confirmation_zone as zone_fixture

PERMISSION = zone_fixture.PERMISSION
CUTOFF = zone_fixture.KNOWN
STAGE = COLLECTION/'training/compression215_resume_20261008'


def fixture(side='short', counts=(2, 1), cutoff=CUTOFF, price_event=None):
    daily, _, base, _ = zone_fixture.fixture(side, cutoff, price_event)
    facts = [dict(prerequisite_id=f'D1.{direction}.{i}', direction=direction,
                  confirmed=True, known_at_ms=PERMISSION, timeframe='D1')
             for direction, count in zip(('long', 'short'), counts) for i in range(count)]
    base['daily_prerequisite_ledger'] = dict(facts=facts, cutoff_ms=cutoff,
        context_known_at_ms=PERMISSION, signal_daily_open_time_ms=PERMISSION-DAY)
    return daily, base


def review(daily, side='long'):
    return dict(schema=REVIEW_SCHEMA, explicit_author_supervision=True,
        scope='exact_reviewed_original_D1_episode', confirmed_direction=side,
        market_symbol='TESTUSDT', market_category='linear', level=100., known_at_ms=PERMISSION,
        signal_daily_bar=deepcopy(daily[-1]), source_ref='test/author307.json',
        source_sha256='a'*64, source_quote='Confirmed D1 direction')


def apply(daily, base, source=None, *, cutoff=CUTOFF, price_event=None):
    return apply_daily_direction_guard(base, daily, 100., cutoff, PERMISSION-DAY,
        daily_direction_review=source, price_event=price_event,
        market_symbol='TESTUSDT', market_category='linear')


class DailyDirectionGuardTests(unittest.TestCase):
    def test_resolved_D1_majority_blocks_opposite_entry_in_every_family_symmetrically(self):
        families = ('daily_false_breakout', 'full_bar_confirmation', 'post_chop_full_bar_confirmation',
            'pre_daily_chop_full_bar_confirmation', 'daily_breakout_continuation', 'confirmed_H1_zone_entry',
            'retained_D1_chop_breakout', 'reviewed_reverse_LP_ATR', 'post_chop_repeat_touch',
            'no_reaction_breakout', 'new_independent_H1_family')
        for side, counts in (('short', (2, 1)), ('long', (1, 2))):
            for family in families:
                with self.subTest(side=side, family=family):
                    daily, base = fixture(side, counts)
                    base['selected_setup'] = family
                    before = deepcopy(base)
                    result = apply(daily, base)
                    self.assertEqual(result['action'], 'wait')
                    self.assertFalse(result['execution_signal'])
                    self.assertFalse(result['setup_ready'])
                    self.assertEqual(result['daily_direction_guard']['confirmed_daily_direction'],
                                     'long' if side == 'short' else 'short')
                    for key in ('predicted_direction', 'chosen_direction', 'prerequisite_majority',
                                'daily_prerequisite_ledger', 'setup_cycle', 'setup_expiry'):
                        self.assertEqual(result[key], before[key])
                    self.assertEqual(base, before)

    def test_one_opposing_premise_does_not_override_majority_and_ties_keep_H1_routes(self):
        for side, counts in (('long', (2, 1)), ('short', (1, 2)), ('short', (1, 1)),
                             ('long', (1, 1)), ('long', (0, 0)), ('short', (0, 0))):
            daily, base = fixture(side, counts)
            self.assertEqual(apply(daily, base), base)
        daily, base = fixture('short', (2, 1))
        base.update(action='wait', execution_signal=False, predicts_entry=False, reason='existing_guard')
        self.assertEqual(apply(daily, base), base)

    def test_author_context_resolves_partial_registry_without_votes_or_trigger_flip(self):
        for side in ('long', 'short'):
            opposite = 'short' if side == 'long' else 'long'
            daily, base = fixture(opposite, (1, 1))
            result = apply(daily, base, review(daily, side))
            self.assertEqual(result['action'], 'wait')
            self.assertEqual(result['daily_direction_guard']['confirmed_daily_direction'], side)
            self.assertEqual(result['daily_direction_guard']['direction_source'], 'explicit_author_D1_context')
            self.assertEqual(result['daily_direction_guard']['daily_assessment']['counts'], {'long': 1, 'short': 1})
            self.assertEqual(result['daily_prerequisite_ledger']['facts'], base['daily_prerequisite_ledger']['facts'])
            # Exact author context has priority over a partial opposite majority.
            daily, base = fixture(opposite, (0, 2) if side == 'long' else (2, 0))
            self.assertEqual(apply(daily, base, review(daily, side))['action'], 'wait')
            daily, base = fixture(side, (1, 1))
            self.assertEqual(apply(daily, base, review(daily, side)), base)

    def test_D1_counts_are_frozen_and_future_or_duplicate_facts_do_not_vote(self):
        daily, base = fixture('long', (1, 1))
        facts = base['daily_prerequisite_ledger']['facts']
        facts.append(deepcopy(facts[1]))
        facts.append(dict(known_at_ms=PERMISSION+HOUR, corrupt_future_payload=True))
        self.assertEqual(apply(daily, base), base)
        facts[0]['timeframe'] = 'H1'
        with self.assertRaisesRegex(ValueError, 'rejects_H1_votes'):
            apply(daily, base)

    def test_exact_review_market_day_level_and_source_binding(self):
        changes = (
            lambda r: r.update(market_symbol='OTHER'), lambda r: r.update(market_category='spot'),
            lambda r: r.update(level=100.01), lambda r: r.update(known_at_ms=PERMISSION+DAY),
            lambda r: r.update(source_sha256='bad'), lambda r: r.update(source_quote=''),
            lambda r: r.update(explicit_author_supervision=1),
            lambda r: r['signal_daily_bar'].update(close=100.),
        )
        for change in changes:
            daily, base = fixture()
            source = review(daily)
            change(source)
            with self.subTest(change=change), self.assertRaises(ValueError):
                apply(daily, base, source)
        daily, base = fixture()
        source = review(daily)
        expected = apply(daily, base, source)
        daily.append(dict(open_time_ms=PERMISSION, close_time_ms=PERMISSION+DAY,
                          corrupt_future_payload=True))
        self.assertEqual(apply(daily, base, source), expected)

    def test_original_identity_and_expiry_cannot_be_reset(self):
        for field, delta in (('context_known_at_ms', HOUR), ('signal_daily_open_time_ms', DAY), ('cutoff_ms', HOUR)):
            daily, base = fixture()
            base['daily_prerequisite_ledger'][field] += delta
            with self.assertRaisesRegex(ValueError, 'original_D1_ledger'):
                apply(daily, base)
        daily, base = fixture()
        base['setup_cycle'] = 'other_day_or_level'
        with self.assertRaisesRegex(ValueError, 'original_D1_cycle'):
            apply(daily, base)
        daily, base = fixture()
        base['setup_expiry']['deadline_ms'] += HOUR
        with self.assertRaisesRegex(ValueError, 'original_D1_cycle'):
            apply(daily, base)
        at = PERMISSION+30*HOUR
        daily, base = fixture(cutoff=at)
        result = apply(daily, base, review(daily), cutoff=at)
        self.assertFalse(result['execution_signal'])
        self.assertEqual(result['reason'], 'scenario_expired_after_30h')
        self.assertEqual(result['setup_expiry']['deadline_ms'], at)

    def test_existing_adhesion_cycle_and_retained_original_side_cycle_are_preserved(self):
        daily, base = fixture('long', (1, 1))
        base['selected_setup'] = 'no_reaction_breakout'
        base['setup_cycle'] = f'{PERMISSION}:100:long:reviewed_no_reaction_breakout'
        base['setup_expiry']['setup_cycle'] = base['setup_cycle']
        base['predicted_direction'] = 'short'
        self.assertEqual(apply(daily, base), base)
        daily, base = fixture('long', (2, 1))
        base['predicted_direction'] = 'short'
        self.assertEqual(apply(daily, base), base)

    def test_blocked_direction_does_not_consume_or_reverse_trade_cycle(self):
        daily, base = fixture('short', (2, 1))
        blocked = apply(daily, base)
        decision, memory = consume_once(blocked)
        self.assertFalse(decision['execution_signal'])
        self.assertEqual(memory['emitted_cycles'], [])
        self.assertEqual(blocked['predicted_direction'], 'short')


class Real307DailyDirectionGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] == 307)
        cls.daily, cls.hourly = [load_case_history(COLLECTION, cls.case, tf) for tf in ('daily', 'hourly')]
        cls.model = json.loads((COLLECTION/'training/unified_setup_candidate/model.json').read_text())
        cls.reverse = json.loads((COLLECTION/'training/direction_entry_260_307_20261007/review_inputs.json').read_text())['307']
        cls.review = json.loads((STAGE/'reviewed_daily_direction_inputs.json').read_text(encoding='utf-8'))['307']
        assert hashlib.sha256((Path(__file__).resolve().parents[1]/cls.review['source_ref']).read_bytes()).hexdigest() == cls.review['source_sha256']
        spec = importlib.util.spec_from_file_location('knowledge_bot._before_D1_guard',
            STAGE/'before_latest_307_guard/knowledge_bot/scenario_author_daily_atr.py')
        cls.previous = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.previous)

    def test_real_short_is_forbidden_but_separate_reviewed_long_is_preserved(self):
        c = self.case
        for cutoff, at, price, expected in ((1745118000000, 1745119800000, 297.87, 'wait'),
                                           (1745128800000, 1745128860000, 305.42, 'long')):
            args = (self.daily, self.hourly, c['level'], cutoff, c['signal_d1_open_time_ms'], self.model)
            kwargs = dict(reverse_lp_atr_review=self.reverse, level_bounds=self.reverse['level_bounds'],
                price_event=dict(price=price, observed_at_ms=at),
                market_symbol=c['market_symbol'], market_category=c['market_category'])
            before = self.previous.predict_with_author_daily_atr(*args, **kwargs)
            result = predict_with_author_daily_atr(*args, daily_direction_review=self.review, **kwargs)
            self.assertEqual(result['action'], expected)
            if expected == 'wait':
                self.assertEqual(before['action'], 'short')
                self.assertEqual(result['reason'], 'H1_entry_opposes_resolved_D1_direction')
                self.assertEqual(result['daily_direction_guard']['confirmed_daily_direction'], 'long')
            else:
                observation = result.pop('automatic_chop_atr')
                self.assertFalse(observation['applies'])
                self.assertEqual(observation['status'], 'existing_execution_preserved')
                self.assertEqual(result, before)


if __name__ == '__main__':
    unittest.main()
