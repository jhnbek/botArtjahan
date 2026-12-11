"""PN scale is supplied author ATR, independent of structural/risk TR14."""
from copy import deepcopy
from pathlib import Path
from datetime import datetime,timezone
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'knowledge_bot'))
from scn002_strict_kb_backtest import Bar,atr_at
from paranormal_scale import prior_author_atr_observation,prior_author_atr_for_bar
from detector_prototype import detect_false_breakout_reversal

DAY=86400000


class ParanormalScaleTests(unittest.TestCase):
    def fixture(self,interval=DAY):
        return [Bar(i*interval,100+500*(i%2),105+500*(i%2),95+500*(i%2),100+500*(i%2),1) for i in range(21)]

    def test_author_not_TR14_even_when_gaps_are_large(self):
        bars=self.fixture()
        self.assertGreater(atr_at(bars,20,14),400)
        obs=prior_author_atr_observation(bars,20)
        self.assertEqual(obs['value'],10.)
        self.assertEqual(obs['known_at_ms'],20*DAY)
        self.assertEqual(obs['source_open_times_ms'],[i*DAY for i in range(10,20)])
        self.assertFalse(obs['legacy_ATR_fallback_used'])

    def test_subject_future_poison_and_mirror_do_not_change_scale(self):
        for interval in (DAY,3600000):
            bars=self.fixture(interval);expected=prior_author_atr_observation(bars,20)
            changed=deepcopy(bars);changed[20].high=float('nan')
            changed.append(Bar(21*interval,float('nan'),float('nan'),float('nan'),float('nan'),0))
            self.assertEqual(prior_author_atr_observation(changed,20),expected)
            mirror=[Bar(b.open_time,1000-b.open,1000-b.low,1000-b.high,1000-b.close,0) for b in bars]
            self.assertEqual(prior_author_atr_for_bar(mirror,20),expected['value'])

    def test_missing_gap_invalid_zero_ranges_are_unknown_without_fallback(self):
        bars=self.fixture()
        self.assertIsNone(prior_author_atr_for_bar(bars,9))
        for alter in ('gap','zero','malformed'):
            modified=deepcopy(bars)
            if alter=='gap':modified[15].open_time+=1
            elif alter=='zero':modified[15].high=modified[15].low=modified[15].open=modified[15].close
            else:modified[15].high=float('nan')
            obs=prior_author_atr_observation(modified,20)
            with self.subTest(alter=alter):
                self.assertEqual(obs['status'],'unknown');self.assertIsNone(obs['value'])
                self.assertFalse(obs['legacy_ATR_fallback_used'])

    def test_short_detector_input_cannot_use_unverified_supplied_ATR_for_PN(self):
        raw=dict(direction='long',level_price=100,atr=.001,paranormal_bar_to_level=True,
                 candles=[dict(time='2026-01-01T00:00:00Z',open=100,high=180,low=10,close=100)])
        r=detect_false_breakout_reversal(raw,'TEST')['false_breakout_features']
        self.assertFalse(r['paranormal_bar_to_level'])
        self.assertEqual(r['paranormal_ATR_observation']['status'],'unknown')

    def test_strict_CLI_backtest_classifies_with_author_not_trade_risk_scale(self):
        import scn002_strict_kb_backtest as strict
        bars=self.fixture();bars[20]=Bar(20*DAY,100,109,91,100,1)
        observations=[]
        def inspect(symbol,rows,index,levels,risk_atr,pn,params,used):
            observations.append((index,risk_atr,pn))
            return None
        with patch.object(strict,'_try_short',side_effect=inspect),patch.object(strict,'_try_long',return_value=None):
            self.assertEqual(strict.backtest_symbol('TEST',bars,strict.Params()),[])
        current=next(row for row in observations if row[0]==20)
        self.assertGreater(current[1],400)
        self.assertTrue(current[2])

    def test_Monday_weekly_phase_keeps_actual_source_times(self):
        week=7*DAY
        monday=int(datetime(2025,1,6,tzinfo=timezone.utc).timestamp()*1000)
        bars=[Bar(monday+i*week,100,105,95,100,1) for i in range(11)]
        result=prior_author_atr_observation(bars,10)
        self.assertEqual(result['value'],10.)
        self.assertNotEqual(result['phase_ms'],0)
        self.assertEqual(result['known_at_ms'],monday+10*week)
        self.assertEqual(result['source_open_times_ms'],[b.open_time for b in bars[:-1]])
        self.assertFalse(result['formula_time_coordinates_normalized'])
        missing=deepcopy(bars);missing[5].open_time+=DAY
        self.assertIsNone(prior_author_atr_for_bar(missing,10))

    def test_custom_multiplier_cannot_redefine_common_PN_classification(self):
        import scn002_strict_kb_backtest as strict
        import scn002_spec_driven_backtest as spec
        bars=self.fixture();bars[20]=Bar(20*DAY,100,109.5,90.5,100,1)
        self.assertTrue(spec.approach_features(bars,20,100,999,'long',spec.SpecParams())['paranormal_approach_candle'])
        for multiplier in (1.6,2.5,float('nan'),float('inf'),True,'1.8'):
            with self.subTest(multiplier=multiplier):
                with self.assertRaisesRegex(ValueError,'fixed_at_1_8'):
                    strict.backtest_symbol('TEST',bars,strict.Params(paranormal_atr_mult=multiplier))
                with self.assertRaisesRegex(ValueError,'fixed_at_1_8'):
                    spec.approach_features(bars,20,100,999,'long',spec.SpecParams(paranormal_atr_mult=multiplier))

    def test_calendar_months_include_leap_February_and_preserve_provenance(self):
        opens=[int(datetime(2023+i//12,i%12+1,1,tzinfo=timezone.utc).timestamp()*1000) for i in range(7,18)]
        bars=[Bar(t,100,105,95,100,1) for t in opens]
        result=prior_author_atr_observation(bars,10)
        self.assertEqual(result['value'],10.)
        self.assertEqual(result['cadence'],'calendar_month_UTC')
        self.assertTrue(result['formula_time_coordinates_normalized'])
        self.assertEqual(result['source_open_times_ms'],opens[:-1])
        self.assertEqual(result['source_close_times_ms'],opens[1:])
        self.assertEqual(result['known_at_ms'],opens[-1])
        self.assertIsNone(result['interval_ms'])
        # Explicit D1/H1 claims cannot reinterpret sparse rows as monthly.
        for interval in (DAY,3600000):
            self.assertIsNone(prior_author_atr_for_bar(bars,10,interval_ms=interval))
        skipped=deepcopy(bars);skipped[5].open_time=skipped[6].open_time
        self.assertIsNone(prior_author_atr_for_bar(skipped,10))
        unaligned=deepcopy(bars);unaligned[5].open_time+=DAY
        self.assertIsNone(prior_author_atr_for_bar(unaligned,10))


if __name__=='__main__':unittest.main()
