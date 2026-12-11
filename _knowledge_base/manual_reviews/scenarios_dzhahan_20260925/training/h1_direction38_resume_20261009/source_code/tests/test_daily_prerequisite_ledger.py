from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger


class DailyPrerequisiteLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cases, _, _ = load_prepared_cases(COLLECTION)
        cls.case = next(c for c in cases if c['scenario_id'] == 260)
        cls.daily = load_case_history(COLLECTION, cls.case, 'daily')
        cls.known = cls.case['signal_d1_open_time_ms'] + DAY

    def analyze(self, daily=None, level=None, cutoff=None):
        return build_daily_prerequisite_ledger(
            self.daily if daily is None else daily,
            self.case['level'] if level is None else level,
            self.known if cutoff is None else cutoff, self.case['signal_d1_open_time_ms'])

    def test_false_breakout_close_cannot_supply_independent_near_level_vote(self):
        result = self.analyze()
        self.assertEqual([(f['prerequisite_id'], f['direction'], f['confirmed']) for f in result['facts']],
            [('D1.compression','long',True), ('D1.false_breakout','short',True)])
        self.assertTrue(result['near_level_close']['geometry_qualifies'])
        self.assertTrue(result['near_level_close']['excluded_by_false_breakout'])
        self.assertFalse(result['complete_author_checklist'])
        self.assertEqual(result['context_bar_open_times'],
            [self.known-i*DAY for i in (4,3,2,1)])

    def test_entry_day_future_invalid_data_cannot_change_D1_ledger(self):
        history = deepcopy(self.daily)
        for b in history:
            if b['close_time_ms'] > self.known:
                b.update(open=float('nan'), high=-100., low=100., close=float('nan'))
        expected = self.analyze()
        later = self.analyze(history, cutoff=self.known+14*3600000)
        later['cutoff_ms'] = expected['cutoff_ms']
        self.assertEqual(expected,later)

    def test_mirror_260_reverses_every_distinct_vote(self):
        # Reflection keeps differences and TRs exactly symmetric; source
        # timestamps, closure and the four-bar membership stay unchanged.
        centre = 2*self.case['level']
        prefix = [b for b in self.daily if b['close_time_ms'] <= self.known]
        reflected = [{**b,'open':centre-b['open'],'high':centre-b['low'],
            'low':centre-b['high'],'close':centre-b['close']} for b in prefix]
        # Older reflected prices may be negative; the frozen geometric
        # prerequisite engine supports pixel-like OHLC, but its timed input
        # contract requires positive market prices. Translate both to positive.
        shift = max(0.,1-min(b['low'] for b in reflected))
        for b in reflected:
            for key in ('open','high','low','close'): b[key]+=shift
        r=self.analyze(reflected, level=self.case['level']+shift)
        self.assertEqual([(f['prerequisite_id'],f['direction']) for f in r['facts']],
            [('D1.compression','short'),('D1.false_breakout','long')])

    def test_close_at_either_extreme_is_a_single_direction_vote(self):
        for extreme, direction in (('low', 'short'), ('high', 'long')):
            history = deepcopy(self.daily)
            bar = next(b for b in history
                       if b['open_time_ms'] == self.case['signal_d1_open_time_ms'])
            bar['close'] = bar[extreme]
            result = self.analyze(history)
            votes = [f for f in result['facts']
                     if f['prerequisite_id'] == 'D1.close_at_extreme']
            self.assertEqual([(f['direction'], f['confirmed']) for f in votes],
                             [(direction, True)])

    def test_unclosed_signal_day_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'closed_signal_D1'):
            self.analyze(cutoff=self.known-3600000)

    def test_below_level_location_without_upward_approach_is_not_long_premise(self):
        history=deepcopy(self.daily)
        prefix=[b for b in history if b['close_time_ms']<=self.known]
        level=self.case['level']
        for b,close in zip(prefix[-4:],[level-.01,level-.02,level-.03,level-.04]):
            b.update(open=close+.002,high=close+.005,low=close-.005,close=close)
        result=self.analyze(history)
        self.assertFalse(any(f['prerequisite_id']=='D1.close_near_level'
                             and f['direction']=='long' for f in result['facts']))

    def test_near_close_without_false_breakout_remains_a_vote(self):
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cases, _, _ = load_prepared_cases(COLLECTION)
        case = next(c for c in cases if c['scenario_id'] == 3)
        daily = load_case_history(COLLECTION, case, 'daily')
        opening = case['signal_d1_open_time_ms']
        result = build_daily_prerequisite_ledger(daily, case['level'], opening+DAY, opening)
        self.assertTrue(result['near_level_close']['geometry_qualifies'])
        self.assertFalse(result['near_level_close']['excluded_by_false_breakout'])
        self.assertTrue(any(f['prerequisite_id']=='D1.close_near_level' for f in result['facts']))

    def test_author_262_review_adds_one_bound_approach_vote(self):
        import json
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
        cases, _, _ = load_prepared_cases(COLLECTION)
        case = next(c for c in cases if c['scenario_id'] == 262)
        daily = load_case_history(COLLECTION, case, 'daily')
        opening = case['signal_d1_open_time_ms']
        review = json.loads((COLLECTION / 'training/direction_false_breakout_262_20261005/direction_review_inputs.json').read_text(encoding='utf-8'))['262']
        for supplied, expected in ((None, {'long': 1, 'short': 1}),
                                   (review, {'long': 2, 'short': 1})):
            result = build_daily_prerequisite_ledger(daily, case['level'], opening+DAY,
                opening, direction_prerequisite_review=supplied,
                market_symbol=case['market_symbol'], market_category=case['market_category'])
            self.assertEqual(count_prerequisites(result['facts'], opening+DAY)['counts'], expected)
            self.assertFalse(any(f['prerequisite_id']=='D1.close_near_level' for f in result['facts']))
            self.assertEqual(result['author_uninterrupted_approach_review_applied'], supplied is not None)


if __name__=='__main__': unittest.main()
