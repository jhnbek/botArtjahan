from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_compression_review import SCHEMA, reviewed_compression_fact
from knowledge_bot.scenario_daily_prerequisite_ledger import (
    AUTHOR_DAILY_SCALE, build_daily_prerequisite_ledger)


class CompressionReviewTests(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
            open=93., high=96., low=90., close=94.) for i in range(20)]
        for b, values in zip(self.bars[-4:], [(95.,97.,93.,96.),
                (96.,98.,94.,97.), (97.,98.,92.,94.), (94.,99.,93.,98.)]):
            b.update(zip(('open','high','low','close'), values))
        self.level = 100.
        self.known = 20*DAY
        self.review = self.make_review()

    def make_review(self, side='long'):
        return dict(schema=SCHEMA, confirmed=True, explicit_author_supervision=True,
            observation_window=2, market_symbol='TESTUSDT', market_category='linear',
            level=self.level, supports_direction=side, known_at_ms=self.known,
            observed_daily_bars=deepcopy(self.bars[-2:]), source_ref='author.json',
            source_sha256='a'*64, source_quote='Confirmed two bars')

    def call(self, **overrides):
        args=dict(review=self.review,bars=self.bars,level=self.level,
            signal_daily_open=self.known-DAY,cutoff=self.known,
            market_symbol='TESTUSDT',market_category='linear')
        args.update(overrides)
        return reviewed_compression_fact(**args)

    def ledger(self, review=True, **overrides):
        args=dict(daily=self.bars,level=self.level,cutoff=self.known,
            signal_daily_open=self.known-DAY, market_symbol='TESTUSDT',
            market_category='linear',daily_scale_method=AUTHOR_DAILY_SCALE)
        if review:
            args['direction_prerequisite_review']=self.review
        args.update(overrides)
        return build_daily_prerequisite_ledger(**args)

    def test_none_no_inferred_short_window(self):
        self.assertIsNone(self.call(review=None))
        baseline=self.ledger(review=False)
        self.assertFalse(baseline['compression']['sides']['long']['confirmed'])
        self.assertFalse(any(f['prerequisite_id']=='D1.compression' for f in baseline['facts']))

    def test_review_adds_one_vote_and_keeps_four_bar_diagnostic(self):
        result=self.ledger()
        self.assertEqual(result['compression'],self.ledger(review=False)['compression'])
        self.assertEqual(result['compression']['observation_window'],4)
        votes=[f for f in result['facts'] if f['prerequisite_id']=='D1.compression']
        self.assertEqual([(f['direction'],f['confirmed']) for f in votes],[('long',True)])
        self.assertTrue(result['author_compression_review']['added_distinct_vote'])
        self.assertFalse(result['author_uninterrupted_approach_review_applied'])
        self.assertEqual(votes[0]['known_at_ms'],self.known)

    def test_generic_compression_never_gets_duplicate_review_vote(self):
        for i,b in enumerate(self.bars[-4:]):
            b.update(open=93.+i,high=97.+i,low=91.+i,close=94.+i)
        self.review=self.make_review()
        r=self.ledger()
        self.assertTrue(r['compression']['sides']['long']['confirmed'])
        self.assertEqual(len([f for f in r['facts'] if f['prerequisite_id']=='D1.compression']),1)
        self.assertFalse(r['author_compression_review']['added_distinct_vote'])
        self.assertTrue(r['author_compression_review']['fact']['explicit_author_supervision'])

    def test_short_mirror_keeps_the_same_pair_rule(self):
        for b in self.bars:
            b.update(open=200-b['open'],high=200-b['low'],low=200-b['high'],close=200-b['close'])
        self.review=self.make_review('short')
        self.assertEqual(self.call()['direction'],'short')
        votes=[f for f in self.ledger()['facts'] if f['prerequisite_id']=='D1.compression']
        self.assertEqual([f['direction'] for f in votes],['short'])

    def test_unclosed_future_stale_or_shifted_pair_rejected(self):
        for cutoff in (self.known-1,True):
            with self.subTest(cutoff=cutoff),self.assertRaisesRegex(ValueError,'closed_signal_D1'):
                self.call(cutoff=cutoff)
        for change in (-DAY,DAY,1):
            r=deepcopy(self.review);r['known_at_ms']+=change
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'known_at_D1_close'):
                self.call(review=r)
        for which in (0,1):
            for key in ('open_time_ms','close_time_ms'):
                r=deepcopy(self.review);r['observed_daily_bars'][which][key]+=DAY
                with self.subTest(which=which,key=key),self.assertRaisesRegex(ValueError,'identity_mismatch'):
                    self.call(review=r)
        with self.assertRaisesRegex(ValueError,'identity_mismatch'):
            self.call(bars=self.bars+[dict(self.bars[-1],open_time_ms=self.known,close_time_ms=self.known+DAY)])

    def test_future_daily_poison_is_ignored_by_public_ledger(self):
        future=dict(open_time_ms=self.known,close_time_ms=self.known+DAY,
                    open=float('nan'),high=-1.,low=-2.,close=float('nan'))
        a=self.ledger();b=self.ledger(daily=self.bars+[future],cutoff=self.known+HOUR)
        b['cutoff_ms']=a['cutoff_ms']
        self.assertEqual(a,b)

    def test_market_level_and_both_OHLC_bound_exactly(self):
        for args in [dict(market_symbol='OTHER'),dict(market_category='spot'),
                     dict(market_symbol=None),dict(level=100.00000001)]:
            with self.subTest(args=args),self.assertRaises(ValueError):self.call(**args)
        for which in (0,1):
            for key in ('open','high','low','close'):
                r=deepcopy(self.review);r['observed_daily_bars'][which][key]+=.001
                with self.subTest(which=which,key=key),self.assertRaises(ValueError):self.call(review=r)

    def test_malformed_sources_supervision_window_prices_fail_closed(self):
        for key,value in [('schema','wrong'),('confirmed',1),('confirmed',False),
            ('explicit_author_supervision',1),('source_ref',' '),('source_sha256','x'*64),
            ('source_quote',''),('observation_window',True),('observation_window',3),
            ('supports_direction','flat'),('level',float('nan')),('level',10**400),
            ('observed_daily_bars',[])]:
            r=deepcopy(self.review);r[key]=value
            with self.subTest(key=key,value=str(value)[:40]),self.assertRaises(ValueError):self.call(review=r)
        for value in (float('nan'),float('inf'),True,'94',-1.,10**400):
            bars=deepcopy(self.bars);bars[-1]['open']=value
            r=deepcopy(self.review);r['observed_daily_bars']=deepcopy(bars[-2:])
            with self.subTest(value=str(value)[:40]),self.assertRaises(ValueError):self.call(review=r,bars=bars)

    def test_author_confirmation_cannot_manufacture_geometry_or_equal_extreme(self):
        for low,close in [(91.,93.),(92.,98.)]:
            self.bars[-1].update(open=94.,low=low,close=close)
            self.review=self.make_review()
            with self.subTest(low=low),self.assertRaisesRegex(ValueError,'geometry_not_confirmed'):
                self.call()
        with self.assertRaisesRegex(ValueError,'geometry_not_confirmed'):
            self.call(review={**self.review,'supports_direction':'short'})

    def test_source_evidence_and_inputs_are_not_mutated(self):
        before=deepcopy((self.review,self.bars));r=self.call()
        r['evidence']['review']['observed_daily_bars'][0]['close']=999.
        self.assertEqual(before,(self.review,self.bars))
        r['evidence']['observed_geometry']['sides']['long']['pairs'][0]['current_close']=999.
        self.assertEqual(before,(self.review,self.bars))

    def test_unknown_schema_keeps_old_strict_dispatch(self):
        with self.assertRaisesRegex(ValueError,'invalid_uninterrupted_approach_review_schema'):
            self.ledger(direction_prerequisite_review={'schema':'new_unknown'})

    def test_real_215_review_source_and_existing_262_parity(self):
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        root=Path(__file__).resolve().parents[1]
        training=COLLECTION/'training';stage=training/'compression215_resume_20261008'
        reviews=json.loads((stage/'direction_review_inputs.json').read_text(encoding='utf-8'))
        old_inputs=json.loads((training/'direction_false_breakout_262_20261005/direction_review_inputs.json').read_text(encoding='utf-8'))
        self.assertEqual(reviews['262'],old_inputs['262'])
        self.assertEqual(hashlib.sha256((stage/'author_compression215.json').read_bytes()).hexdigest(),reviews['215']['source_sha256'])
        archive=stage/'source_checkpoint/scenario_daily_prerequisite_ledger.py'
        spec=importlib.util.spec_from_file_location('knowledge_bot._compression_review_prior_ledger',archive)
        previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
        cases,_,_=load_prepared_cases(COLLECTION)
        for sid in (215,262):
            c=next(c for c in cases if c['scenario_id']==sid);d=load_case_history(COLLECTION,c,'daily')
            args=dict(daily=d,level=c['level'],cutoff=c['signal_d1_open_time_ms']+DAY,
                signal_daily_open=c['signal_d1_open_time_ms'],market_symbol=c['market_symbol'],
                market_category=c['market_category'],daily_scale_method=AUTHOR_DAILY_SCALE)
            if sid==262:
                args['direction_prerequisite_review']=reviews['262']
                before=previous.build_daily_prerequisite_ledger(**args)
                after=build_daily_prerequisite_ledger(**args)
                summarize=lambda x:[(f['prerequisite_id'],f['direction'],f['confirmed']) for f in x['facts']]
                self.assertEqual(summarize(before),summarize(after))
                votes=[f for f in after['facts'] if f['prerequisite_id']=='D1.long_uninterrupted_approach']
                self.assertEqual(len(votes),1)
                self.assertIn('corroborating_author_review',votes[0]['evidence'])
            else:
                before=previous.build_daily_prerequisite_ledger(**args)
                after=build_daily_prerequisite_ledger(**args,direction_prerequisite_review=reviews['215'])
                self.assertEqual(before['compression'],after['compression'])
                self.assertFalse(before['compression']['sides']['long']['confirmed'])
                votes=[f for f in after['facts'] if f['prerequisite_id']=='D1.compression']
                self.assertEqual([f['direction'] for f in votes],['long'])


if __name__=='__main__':
    unittest.main()
