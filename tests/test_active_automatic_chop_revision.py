"""Real closed-market regression checks of the active general chop/ATR route.

These use the hash-bound author model and public entrypoint, with no old185/307
family review. The frozen pre-change mapping supplies unrelated author context.
Historical data are supervised fixtures, not a fresh profitability test.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr
from tests.corpus_fixture import load_prepared_cases


ROOT = Path(__file__).resolve().parents[1]
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
U = T / 'automatic_reaction_context_20261008'
S = T / 'reaction_retest_resume_20261008'


class ActiveAutomaticChopRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = json.loads((T / 'ACTIVE_SCENARIO_MODEL.json').read_text(encoding='utf8'))
        cls.model_sha = hashlib.sha256((ROOT / manifest['model_path']).read_bytes()).hexdigest()
        assert cls.model_sha == manifest['model_sha256']
        state = json.loads((U / 'source_checkpoint/TRAINING_STATE.json').read_text(encoding='utf-8'))
        cls.maps = {key: json.loads((T / name).read_text(encoding='utf-8'))
                    for key, name in state['current_context_review_inputs'].items()}
        cls.maps['reverse_lp_atr_review'] = {}
        cls.cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
        labels = [json.loads(line) for line in (T / state['latest_training_label_view']['path']).read_bytes().splitlines()]
        cls.bounds = {s['scenario_id']: s['snapshot']['sides']['long']['confirmation']['level_bounds'] for s in labels}
        cls.history = {}
        cls.broad = {r['scenario_id']: r for r in json.loads((U / 'broad_geometry_matches.json').read_text(encoding='utf-8'))['matches']}
        cls.old_boundaries = json.loads((S / 'chop_boundary_predictions.json').read_text(encoding='utf-8'))

    def bars(self, sid):
        if sid not in self.history:
            c = self.cases[sid]
            self.history[sid] = {tf: load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')}
            for tf in ('daily', 'hourly'):
                path = COLLECTION / c[f'source_{tf}_cache']
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), c[f'source_{tf}_cache_sha256'])
        return self.history[sid]

    def call(self, sid, cutoff, price, *, at=None, history=None):
        c = self.cases[sid]
        h = self.bars(sid) if history is None else history
        context = {key: mapping.get(str(sid)) for key, mapping in self.maps.items()}
        self.assertIsNone(context['reverse_lp_atr_review'])
        result = predict_active_scenario(h['daily'], h['hourly'], c['level'], cutoff,
            c['signal_d1_open_time_ms'], level_bounds=self.bounds[sid],
            price_event=dict(price=price, observed_at_ms=cutoff if at is None else at),
            market_symbol=c['market_symbol'], market_category=c['market_category'], **context)
        self.assertEqual(result['active_model']['model_sha256'], self.model_sha)
        self.assertFalse(result['active_model']['legacy_fallback_used'])
        self.assertFalse(result['automatic_order_execution_allowed'])
        self.assertEqual(result['setup_expiry']['deadline_ms'], c['signal_d1_open_time_ms'] + DAY + 30*HOUR)
        return result

    def test185_and307_use_closed_chop_and_actual_ATR_without_family_reviews(self):
        for sid, hour in ((185, 2), (307, 4)):
            c, h = self.cases[sid], self.bars(sid)
            cutoff = c['signal_d1_open_time_ms'] + DAY + hour*HOUR
            atr = closed_author_atr(h['hourly'], cutoff, interval_ms=HOUR)['value']
            before = self.call(sid, cutoff, c['level'] + .999*atr, at=cutoff+1000)
            exact = self.call(sid, cutoff, c['level'] + atr, at=cutoff+1000)
            self.assertFalse(before['execution_signal'], (sid, before['selected_setup']))
            self.assertEqual(exact['action'], 'long')
            self.assertTrue(exact['execution_signal'])
            self.assertEqual(exact['execution_condition']['trigger'], 'observed_one_H1_ATR_after_chop')
            self.assertEqual(before['daily_prerequisite_ledger']['facts'], exact['daily_prerequisite_ledger']['facts'])

    def test201_and376_are_real_short_mirrors(self):
        for sid in (201, 376):
            point = self.broad[sid]['first_broad_geometry_match']
            self.assertFalse(point['current_public_decision']['execution_signal'])
            result = self.call(sid, point['cutoff_ms'], point['price'])
            self.assertEqual(result['action'], 'short')
            self.assertTrue(result['execution_signal'])
            self.assertEqual(result['execution_condition']['trigger'], 'observed_one_H1_ATR_after_chop')

    def test311_full_H1_confirms_short_but_entry_requires_an_admissible_price(self):
        old = next(r for r in self.old_boundaries
                   if r['scenario_id'] == 311 and r['current']['execution_signal'])
        cutoff = old['cutoff_ms']
        price = next(b['close'] for b in self.bars(311)['hourly'] if b['close_time_ms'] == cutoff)
        result = self.call(311, cutoff, price)
        level = self.cases[311]['level']
        self.assertGreater((level-price)/level, .003)
        self.assertFalse(result['execution_signal'])
        self.assertEqual(result['reason'], 'breakout_entry_too_far_from_level')
        self.assertEqual(result['selected_setup'], old['current']['selected_setup'])
        self.assertTrue(result['execution_condition']['setup_confirmed'])
        near = self.call(311, cutoff, level * .9975, at=cutoff+1000)
        self.assertEqual(near['action'], old['current']['action'])
        self.assertTrue(near['execution_signal'])
        self.assertEqual(near['setup_cycle'], result['setup_cycle'])

    def test195_zone_obligation_remains_wait_then_actual_zone_entry(self):
        sid = 195
        c, h = self.cases[sid], self.bars(sid)
        cutoff = c['signal_d1_open_time_ms'] + DAY + HOUR
        close = next(b['close'] for b in h['hourly'] if b['close_time_ms'] == cutoff)
        self.assertGreater(close/c['level']-1, .003)
        far = self.call(sid, cutoff, close)
        near = self.call(sid, cutoff, c['level']*1.0025, at=cutoff+1000)
        self.assertFalse(far['execution_signal'])
        self.assertEqual(far['action'], 'wait')
        self.assertEqual(near['action'], 'long')
        self.assertTrue(near['execution_signal'])
        self.assertNotEqual(near['selected_setup'], 'automatic_tied_D1_chop_ATR')

    def test_original30h_deadline_applies_to_long_and_short(self):
        for sid, sign in ((185, 1), (307, 1), (201, -1), (376, -1)):
            c, h = self.cases[sid], self.bars(sid)
            cutoff = c['signal_d1_open_time_ms'] + DAY + 30*HOUR
            atr = closed_author_atr(h['hourly'], cutoff, interval_ms=HOUR)['value']
            result = self.call(sid, cutoff, c['level']+sign*2*atr)
            self.assertFalse(result['execution_signal'])
            self.assertEqual(result['action'], 'wait')
            self.assertTrue(result['setup_expiry']['expired'])

    def test307_selected_D1_LONG_still_forbids_H1_SHORT(self):
        sid = 307
        c, h = self.cases[sid], self.bars(sid)
        cutoff = c['signal_d1_open_time_ms'] + DAY + 6*HOUR
        atr = closed_author_atr(h['hourly'], cutoff, interval_ms=HOUR)['value']
        result = self.call(sid, cutoff, c['level']-2*atr, at=cutoff+1000)
        self.assertNotEqual(result['action'], 'short')
        self.assertEqual(result['daily_direction_guard']['confirmed_daily_direction'], 'long')

    def test_future_poison_cannot_change_current_ATR_or_context(self):
        for sid in (185, 201):
            c, h = self.cases[sid], self.bars(sid)
            cutoff = self.broad[sid]['first_broad_geometry_match']['cutoff_ms']
            price = self.broad[sid]['first_broad_geometry_match']['price']
            original = self.call(sid, cutoff, price)
            future = deepcopy(h)
            for tf in future:
                for bar in future[tf]:
                    if bar['close_time_ms'] > cutoff:
                        bar.update(open=None, high=float('nan'), low=-1, close='future')
                future[tf].append(dict(close_time_ms=cutoff+2*DAY))
            self.assertEqual(original, self.call(sid, cutoff, price, history=future))


if __name__ == '__main__':
    unittest.main()
