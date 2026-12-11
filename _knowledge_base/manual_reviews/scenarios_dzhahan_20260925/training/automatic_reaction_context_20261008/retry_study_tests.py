"""Focused tests for research waves and causal attempt selection, not runtime."""
import importlib.util
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('retry_study',HERE/'retry_study.py')
study=importlib.util.module_from_spec(spec);spec.loader.exec_module(study)
from knowledge_bot.research_portfolio_report import structural_stop


class WaveTests(unittest.TestCase):
    def counter(self,side='long',rearm=None):
        return study.WaveCounter(100.,side,0,30*study.HOUR,rearm or study.REARMS[0])

    def sequence(self,prices,atrs=None,side='long',rearm=None):
        c=self.counter(side,rearm);events=[]
        for i,p in enumerate(prices):
            e=c.observe(observed_at_ms=i*60_000,price=p,ATR=(atrs or [1.]*len(prices))[i],context_eligible=True)
            if e:events.append(e)
        return events

    def test_plateau_is_one_wave(self):
        self.assertEqual(len(self.sequence([100.9,101.,101.2,101.2,102.])),1)

    def test_return_then_actual_fresh_cross(self):
        es=self.sequence([101.,101.2,100.8,100.9,101.1])
        self.assertEqual([e['wave'] for e in es],[1,2]);self.assertEqual(es[1]['rearm_evidence']['price'],100.8)

    def test_ATR_shrink_alone_cannot_emit_repeat(self):
        es=self.sequence([101.,100.8,100.8,100.9],atrs=[1.,1.,.5,.5])
        self.assertEqual(len(es),1)

    def test_ATR_shrink_still_requires_a_later_real_cross(self):
        es=self.sequence([101.,100.8,100.8,100.4,100.6],atrs=[1.,1.,.5,.5,.5])
        self.assertEqual(len(es),2);self.assertEqual(es[-1]['price'],100.6)

    def test_mirror_short(self):
        long=self.sequence([101.,100.8,101.1,100.7,101.2])
        short=self.sequence([99.,99.2,98.9,99.3,98.8],side='short')
        self.assertEqual([e['observed_at_ms'] for e in long],[e['observed_at_ms'] for e in short])

    def test_strict_level_rearm_is_distinct(self):
        prices=[101.,100.8,101.1,99.9,101.2]
        self.assertEqual(len(self.sequence(prices)),3)
        self.assertEqual(len(self.sequence(prices,rearm=study.REARMS[1])),2)

    def test_context_block_and_original_expiry(self):
        c=self.counter()
        self.assertIsNone(c.observe(observed_at_ms=0,price=102.,ATR=1.,context_eligible=False))
        self.assertIsNotNone(c.observe(observed_at_ms=60_000,price=102.,ATR=1.,context_eligible=True))
        c.observe(observed_at_ms=120_000,price=100.,ATR=1.,context_eligible=True)
        self.assertIsNone(c.observe(observed_at_ms=30*study.HOUR,price=102.,ATR=1.,context_eligible=True))

    def test_duplicate_and_time_reversal(self):
        c=self.counter();args=dict(observed_at_ms=60_000,price=101.,ATR=1.,context_eligible=True)
        self.assertIsNotNone(c.observe(**args));self.assertIsNone(c.observe(**args))
        with self.assertRaises(ValueError):c.observe(**{**args,'price':102.})
        with self.assertRaises(ValueError):c.observe(**{**args,'observed_at_ms':0})

    def test_future_suffix_cannot_change_prefix(self):
        first=self.sequence([100.,101.,100.8,101.1])
        other=self.sequence([100.,101.,100.8,101.1,98.,150.])
        self.assertEqual(first,other[:2])

    def test_stop2_ATR_alias_uses_last_closed_H1(self):
        h=[dict(open_time_ms=0,close_time_ms=study.HOUR,open=99.,high=101.,low=98.,close=100.),
           dict(open_time_ms=study.HOUR,close_time_ms=2*study.HOUR,open=102.,high=104.,low=101.5,close=103.),
           dict(open_time_ms=2*study.HOUR,close_time_ms=3*study.HOUR,open=100.,high=200.,low=1.,close=100.)]
        event=dict(observed_at_ms=2*study.HOUR,wave=1,price=104.,direction='long')
        signal=study.atr_stop_signal(event,symbol='TESTUSDT',level=100.,permission=0,source_refs=['test'])
        stop1,e1=structural_stop(signal,h,[],.1,'last_level_interaction')
        stop2,e2=structural_stop(signal,h,[],.1,'confirmation_or_last_H1')
        self.assertAlmostEqual(stop1,97.9);self.assertAlmostEqual(stop2,101.4)
        self.assertEqual(e2['reason'],'last_closed_H1_before_observed_ATR')
        self.assertNotIn(2*study.HOUR,e1['anchor_open_times_ms']+e2['anchor_open_times_ms'])


class SelectionTests(unittest.TestCase):
    def waves(self):return [dict(wave=i,observed_at_ms=i*60_000) for i in range(1,5)]

    def test_skip_second_does_not_condition_on_first_loss(self):
        called=[]
        def one(w,b):
            called.append(w['wave']);return dict(trades=[],open_positions=[],rejections=[],ending_equity=b)
        r=study.simulate_policy(self.waves(),'B_second_wave_only',one)
        self.assertEqual(called,[2]);self.assertEqual(r['skipped_wave_ids'],[1])

    def test_retry_only_after_stop_became_known_and_no_same_timestamp(self):
        called=[]
        def one(w,b):
            called.append(w['wave']);return dict(trades=[dict(exit_reason='stop',exit_time_ms=120_000)],
                open_positions=[],rejections=[],ending_equity=b-100)
        r=study.simulate_policy(self.waves(),'D_after_stop_max_2',one)
        self.assertEqual(called,[1,3]);self.assertEqual(r['ending_equity'],9800.)

    def test_target_does_not_authorize_retry(self):
        called=[]
        def one(w,b):
            called.append(w['wave']);return dict(trades=[dict(exit_reason='target',exit_time_ms=61_000)],
                open_positions=[],rejections=[],ending_equity=b+200)
        study.simulate_policy(self.waves(),'E_after_stop_max_3',one);self.assertEqual(called,[1])

    def test_censored_position_does_not_authorize_retry(self):
        called=[]
        def one(w,b):
            called.append(w['wave']);return dict(trades=[],open_positions=[dict(status='open')],rejections=[],ending_equity=b)
        study.simulate_policy(self.waves(),'E_after_stop_max_3',one);self.assertEqual(called,[1])

    def test_three_entries_preserve_sequential_equity_and_cap(self):
        called=[]
        def one(w,b):
            called.append((w['wave'],b));return dict(trades=[dict(exit_reason='stop',exit_time_ms=w['observed_at_ms']+1)],
                open_positions=[],rejections=[],ending_equity=b-100)
        r=study.simulate_policy(self.waves(),'E_after_stop_max_3',one)
        self.assertEqual(called,[(1,10000.),(2,9900.),(3,9800.)]);self.assertEqual(r['ending_equity'],9700.)

    def test_rejected_first_signal_is_not_an_implicit_retry(self):
        called=[]
        def one(w,b):
            called.append(w['wave']);return dict(trades=[],open_positions=[],rejections=[dict(reason='fixed_risk_exceeds_available_gross_cap')],ending_equity=b)
        study.simulate_policy(self.waves(),'E_after_stop_max_3',one);self.assertEqual(called,[1])


if __name__=='__main__':unittest.main(verbosity=2)
