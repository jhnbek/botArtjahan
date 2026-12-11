from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_daily_uninterrupted_approach import analyze_daily_uninterrupted_approach


class DailyUninterruptedApproachTests(unittest.TestCase):
    def setUp(self):
        self.bars=[dict(open_time_ms=i*DAY,close_time_ms=(i+1)*DAY,
            open=100.,high=102.,low=98.,close=101.) for i in range(23)]
        for b,values in zip(self.bars[-3:],[(110.,111.,106.,107.),
                (107.,108.,103.,104.),(104.,105.,99.,102.)]):
            b.update(zip(('open','high','low','close'),values))
        self.known=23*DAY;self.level=100.
        self.events=[dict(code='false_breakout',direction='long',supports_direction=True,
                          known_at_ms=self.known)]

    def call(self,**overrides):
        args=dict(bars=self.bars,level=self.level,signal_daily_open=self.known-DAY,
            cutoff=self.known,false_breakout_events=self.events,
            market_symbol='TESTUSDT',market_category='linear')
        args.update(overrides)
        return analyze_daily_uninterrupted_approach(**args)

    def test_origin_ATR_and_opposite_LP_fact(self):
        r=self.call()
        self.assertTrue(r['confirmed']);self.assertEqual(r['observed_run_bars'],3)
        self.assertEqual(r['origin_to_level_ATR'],2.5)
        self.assertEqual(r['ATR']['as_of_close_time_ms'],20*DAY)
        self.assertEqual(r['ATR']['value'],4.)
        self.assertEqual(r['fact']['direction'],'long')
        self.assertFalse(r['intrabar_continuity_proven'])
        self.assertFalse(r['entry_permission_granted'])

    def test_one_and_two_bar_runs_have_no_invented_three_bar_floor(self):
        for count in (1,2):
            bars=deepcopy(self.bars)
            for b in bars[20:23-count]:b.update(open=100.,high=102.,low=98.,close=101.)
            first=bars[-count];first.update(open=110.,high=111.)
            with self.subTest(count=count):
                r=self.call(bars=bars)
                self.assertTrue(r['confirmed']);self.assertEqual(r['observed_run_bars'],count)

    def test_exact_two_ATR_and_unrounded_below_threshold(self):
        for opening,expected in ((108.,True),(107.999999,False)):
            bars=deepcopy(self.bars);bars[-3]['open']=opening
            r=self.call(bars=bars)
            self.assertEqual(r['confirmed'],expected)
            self.assertEqual(r['origin_to_level_ATR'],(opening-100)/4)

    def test_counter_colour_and_doji_start_new_run_not_old_origin(self):
        for opening,close in ((106.,107.),(107.,107.)):
            bars=deepcopy(self.bars);bars[-2].update(open=opening,close=close,high=108.,low=103.)
            r=self.call(bars=bars)
            self.assertEqual(r['observed_run_bars'],1)
            self.assertEqual(r['origin_price'],104.)
            self.assertFalse(r['confirmed'])

    def test_short_mirror(self):
        bars=[dict(b,open=200-b['open'],high=200-b['low'],low=200-b['high'],close=200-b['close']) for b in self.bars]
        r=self.call(bars=bars,false_breakout_events=[dict(self.events[0],direction='short')])
        self.assertTrue(r['confirmed']);self.assertEqual(r['fact']['direction'],'short')
        self.assertEqual(r['origin_to_level_ATR'],2.5)

    def test_missing_wrong_or_stale_false_breakout_cannot_create_vote(self):
        for e in ([],[dict(self.events[0],direction='short')],[dict(self.events[0],supports_direction=False)]):
            with self.subTest(events=e):self.assertFalse(self.call(false_breakout_events=e)['confirmed'])
        for e in (dict(self.events[0],known_at_ms=self.known-DAY),dict(self.events[0],known_at_ms=self.known+DAY)):
            with self.assertRaisesRegex(ValueError,'current_D1'):self.call(false_breakout_events=[e])

    def test_doji_signal_and_missing_identity_abstain(self):
        bars=deepcopy(self.bars);bars[-1]['close']=bars[-1]['open']
        self.assertFalse(self.call(bars=bars)['confirmed'])
        self.assertEqual(self.call(market_symbol=None)['status'],'market_identity_unavailable')
        self.assertEqual(self.call(market_category='')['status'],'market_identity_unavailable')

    def test_future_invalid_OHLC_ignored_and_result_does_not_mutate_input(self):
        before=deepcopy((self.bars,self.events));r=self.call()
        future=dict(open_time_ms=self.known,close_time_ms=self.known+DAY,
                    open=float('nan'),high=-1.,low=1000.,close='bad')
        self.assertEqual(r,self.call(bars=self.bars+[future],cutoff=self.known+DAY))
        r['fact']['evidence']['observed_daily_run'][0]['open']=999.
        self.assertEqual(before,(self.bars,self.events))

    def test_history_truncation_or_missing_warmup_abstain(self):
        self.assertEqual(self.call(bars=self.bars[-3:])['status'],'run_origin_truncated_by_available_history')
        self.assertEqual(self.call(bars=self.bars[-10:])['status'],'insufficient_prior_closed_ATR_history')

    def test_malformed_and_unclosed_history_rejected(self):
        for args in (dict(cutoff=self.known-1),dict(level=float('nan')),
                     dict(signal_daily_open=True),dict(level=10**400)):
            with self.subTest(args=str(args)[:100]),self.assertRaises(ValueError):self.call(**args)
        for key,value in [('open',True),('close',float('nan')),('high',100.),
                          ('open_time_ms',22*DAY+1)]:
            bars=deepcopy(self.bars);bars[-1][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.call(bars=bars)

    def test_unreviewed_candidate_stays_diagnostic_in_registry(self):
        from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger,AUTHOR_DAILY_SCALE
        r=build_daily_prerequisite_ledger(self.bars,self.level,self.known,self.known-DAY,
            market_symbol='TESTUSDT',market_category='linear',daily_scale_method=AUTHOR_DAILY_SCALE)
        self.assertFalse(any(f['prerequisite_id']=='D1.long_uninterrupted_approach' for f in r['facts']))
        self.assertEqual(r['automatic_daily_uninterrupted_approach']['status'],'withheld_pending_full_context_audit')
        self.assertTrue(r['automatic_daily_uninterrupted_approach']['confirmed'])
        self.assertFalse(r['automatic_daily_uninterrupted_approach']['registry_vote_applied'])

    def test_automatic_agreement_replaces_only_validated_manual_fact(self):
        from knowledge_bot.scenario_reviewed_approach import SCHEMA
        from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger,AUTHOR_DAILY_SCALE
        review=dict(schema=SCHEMA,confirmed=True,explicit_author_supervision=True,
            market_symbol='TESTUSDT',market_category='linear',level=self.level,
            signal_daily_bar=deepcopy(self.bars[-1]),approach_direction='short',
            supports_direction='long',known_at_ms=self.known,source_ref='author.json',source_sha256='a'*64)
        kwargs=dict(market_symbol='TESTUSDT',market_category='linear',daily_scale_method=AUTHOR_DAILY_SCALE,
            direction_prerequisite_review=review)
        r=build_daily_prerequisite_ledger(self.bars,self.level,self.known,self.known-DAY,**kwargs)
        votes=[f for f in r['facts'] if f['prerequisite_id']=='D1.long_uninterrupted_approach']
        self.assertEqual(len(votes),1)
        self.assertFalse(votes[0]['explicit_author_supervision'])
        self.assertIn('corroborating_author_review',votes[0]['evidence'])
        self.assertTrue(r['automatic_daily_uninterrupted_approach']['registry_vote_applied'])
        kwargs['direction_prerequisite_review']={**review,'level':100.01}
        with self.assertRaisesRegex(ValueError,'level_mismatch'):
            build_daily_prerequisite_ledger(self.bars,self.level,self.known,self.known-DAY,**kwargs)

    def test_legacy_scale_does_not_inherit_new_automatic_registry(self):
        from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
        r=build_daily_prerequisite_ledger(self.bars,self.level,self.known,self.known-DAY,
            market_symbol='TESTUSDT',market_category='linear')
        self.assertNotIn('automatic_daily_uninterrupted_approach',r)


if __name__=='__main__':unittest.main()
