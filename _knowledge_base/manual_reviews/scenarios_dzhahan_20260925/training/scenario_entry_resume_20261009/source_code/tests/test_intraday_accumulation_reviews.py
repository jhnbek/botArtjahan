from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_close_at_extreme import analyze_close_at_extreme
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites


class IntradayAccumulationReviewTests(unittest.TestCase):
    def bar(self, mirror=False, wick=1.):
        bar = dict(open_time_ms=20*DAY, close_time_ms=21*DAY,
                   open=100., high=110.+wick, low=98., close=110.)
        if mirror:
            bar.update(open=200., high=202., low=190.-wick, close=190.)
        return bar

    def review(self, bar, present=True):
        return dict(schema='author_intraday_accumulation_review_v1',
            accumulation_present=present, explicit_author_supervision=True,
            market_symbol='TESTUSDT', market_category='linear',
            signal_daily_bar=deepcopy(bar),
            direction='long' if bar['close'] > bar['open'] else 'short',
            evidence_window=dict(start_ms=bar['open_time_ms'],
                                 end_ms_exclusive=bar['close_time_ms']),
            known_at_ms=bar['close_time_ms'],
            source_ref='author_review.json', source_sha256='a'*64)

    def analyze(self, bar, review=None, prior_atr=5.):
        return analyze_close_at_extreme(bar, prior_atr,
            intraday_accumulation_review=review,
            market_symbol='TESTUSDT', market_category='linear')

    def test_true_false_unknown_in_both_directions(self):
        for mirror in (False, True):
            bar = self.bar(mirror)
            self.assertIsNone(self.analyze(bar)['confirmed'])
            for present in (True, False):
                with self.subTest(mirror=mirror, present=present):
                    result = self.analyze(bar, self.review(bar, present))
                    self.assertIs(result['confirmed'], present)
                    self.assertIs(result['intraday_accumulation_confirmed'], present)
                    self.assertTrue(result['author_accumulation_review_applied'])
                    self.assertFalse(result['intraday_accumulation_detector_implemented'])
                    self.assertEqual(result['direction'], 'short' if mirror else 'long')

    def test_review_cannot_bypass_wick_geometry_or_reject_a_normal_bar(self):
        for mirror in (False, True):
            bar = self.bar(mirror, wick=1.01)
            result = self.analyze(bar, self.review(bar))
            self.assertIs(result['confirmed'], False)
            self.assertFalse(result['author_accumulation_review_applied'])
            bar = self.bar(mirror)
            result = self.analyze(bar, self.review(bar, False), prior_atr=10.)
            self.assertIs(result['confirmed'], True)
            self.assertFalse(result['author_accumulation_review_applied'])

    def test_invalid_source_or_market_binding_is_rejected(self):
        bar = self.bar()
        changes = [('schema', 'other'), ('accumulation_present', 1),
                   ('explicit_author_supervision', False), ('market_symbol', 'OTHERUSDT'),
                   ('market_category', 'spot'), ('direction', 'short'),
                   ('source_ref', ' '), ('source_sha256', 'x'*64)]
        for key, value in changes:
            with self.subTest(key=key):
                review = self.review(bar)
                review[key] = value
                with self.assertRaises(ValueError):
                    self.analyze(bar, review)
        with self.assertRaisesRegex(ValueError, 'market_identity'):
            analyze_close_at_extreme(bar, 5., intraday_accumulation_review=self.review(bar))

    def test_review_must_describe_exact_bar_and_no_future_evidence(self):
        bar = self.bar()
        for key in ('open', 'high', 'low', 'close', 'open_time_ms', 'close_time_ms'):
            with self.subTest(key=key):
                review = self.review(bar)
                review['signal_daily_bar'][key] += 1
                with self.assertRaises(ValueError):
                    self.analyze(bar, review)
        for path in ('known_at_ms', 'start_ms', 'end_ms_exclusive'):
            with self.subTest(path=path):
                review = self.review(bar)
                if path == 'known_at_ms':
                    review[path] += 3600000
                else:
                    review['evidence_window'][path] += 3600000
                with self.assertRaisesRegex(ValueError, 'evidence_must_match'):
                    self.analyze(bar, review)

    def test_review_evidence_is_not_aliased_to_mutable_input(self):
        bar = self.bar()
        review = self.review(bar)
        result = self.analyze(bar, review)
        review['signal_daily_bar']['close'] = 999.
        self.assertEqual(result['intraday_accumulation_review']['signal_daily_bar']['close'], 110.)


class RealAccumulationLedgerTests(unittest.TestCase):
    review = IntradayAccumulationReviewTests.review

    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cases, _, _ = load_prepared_cases(COLLECTION)
        cls.examples = []
        for scenario_id, present in ((145, False), (273, True)):
            case = next(c for c in cases if c['scenario_id'] == scenario_id)
            daily = load_case_history(COLLECTION, case, 'daily')
            cls.examples.append((case, daily, present))

    def test_author_reviews_change_one_fact_without_extra_accumulation_vote(self):
        for case, daily, present in self.examples:
            with self.subTest(scenario_id=case['scenario_id']):
                opening = case['signal_d1_open_time_ms']
                bar = next(b for b in daily if b['open_time_ms'] == opening)
                review = self.review(bar, present)
                # The helper uses caller-supplied market identity, never scenario ID.
                symbol = 'ZECUSDT' if case['scenario_id'] == 145 else 'XAUTUSDT'
                review['market_symbol'] = symbol
                result = build_daily_prerequisite_ledger(daily, case['level'], opening+DAY,
                    opening, intraday_accumulation_review=review,
                    market_symbol=symbol, market_category='linear')
                extreme_facts = [f for f in result['facts'] if f['prerequisite_id'] == 'D1.close_at_extreme']
                self.assertEqual(len(extreme_facts), 1)
                fact = extreme_facts[0]
                self.assertEqual(fact['prerequisite_id'], 'D1.close_at_extreme')
                self.assertIs(fact['confirmed'], present)
                counts = count_prerequisites(extreme_facts, opening+DAY)['counts']
                self.assertEqual(counts, dict(long=int(present), short=0))
                self.assertFalse(any(f['prerequisite_id'] == 'D1.accumulation' for f in result['facts']))
                with self.assertRaisesRegex(ValueError, 'closed_signal_D1'):
                    build_daily_prerequisite_ledger(daily, case['level'], opening+DAY-3600000,
                        opening, intraday_accumulation_review=review,
                        market_symbol=symbol, market_category='linear')


if __name__ == '__main__':
    unittest.main()
