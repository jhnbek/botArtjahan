"""Current High-Low1.8 authorATR rule in level and CLI paths."""
import math
from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'knowledge_bot'))
from detector_prototype import (is_paranormal_body, is_paranormal_range, detect_false_breakout_reversal,
                                validate_level_strength, DISABLED_LEVEL_BASIS)
from level_discovery import Bar, DiscoveryParams, is_paranormal
from level_structure import paranormal_bar
from approach_context import ApproachParams, approach_motion
from scn002_spec_driven_backtest import SpecParams, approach_features
from scn002_strict_kb_backtest import Params
from build_level_feedback_statistics import LEVEL_TYPES


class ParanormalBodyTests(unittest.TestCase):
    def test_range_boundary_inclusive_and_symmetric(self):
        for scale in (.001, 1, 1000):
            low=100*scale
            self.assertTrue(is_paranormal_range(low+18*scale,low,10*scale))
            self.assertFalse(is_paranormal_range(low+17.999*scale,low,10*scale))
            self.assertFalse(is_paranormal_range(low+(18-1e-9)*scale,low,10*scale))
        self.assertFalse(is_paranormal_range(100,100,10))
        with self.assertRaisesRegex(ValueError,'retired'):
            is_paranormal_body(100,150,10)

    def test_missing_volatility_and_invalid_numbers_cannot_qualify(self):
        for atr in (0,-1,math.inf,math.nan,None,True,10**400):
            self.assertFalse(is_paranormal_range(150,100,atr))
        for high,low in [(math.nan,100),(99,100),(math.inf,100),(150,-1),(True,1)]:
            self.assertFalse(is_paranormal_range(high,low,10))

    def test_decimal_boundary_has_no_price_size_tolerance(self):
        self.assertFalse(is_paranormal_range(1e20,1e20,1.))
        # str(1e20-16384) denotes a decimal width20000, below1.8*13000.
        self.assertFalse(is_paranormal_range(1e20,1e20-16384,13000.))
        self.assertFalse(is_paranormal_range(10**20,10**20-16384,10000))
        self.assertTrue(is_paranormal_range(1.18,1.,.1))
        below=math.nextafter(1.18,-math.inf)
        self.assertFalse(is_paranormal_range(below,1.,.1))
        for high,low,expected in ((1.18,1.,True),(below,1.,False)):
            mirrored_high=float(Decimal('4')-Decimal(str(low)))
            mirrored_low=float(Decimal('4')-Decimal(str(high)))
            self.assertEqual(is_paranormal_range(mirrored_high,mirrored_low,.1),expected)

    def test_small_body_long_wicks_use_author_scale_in_every_path(self):
        for width,expected in ((17.999,False),(18,True),(25,True)):
            for close in (100.,101.,99.):
                with self.subTest(width=width,close=close):
                    bars=[Bar(i*86400000,100,105,95,100,1) for i in range(20)]
                    bars.append(Bar(20*86400000,100,100+width/2,100-width/2,close,1))
                    # Deliberately contradictory old scale must never classify PN.
                    for old_atr in (.001,100000.):
                        self.assertEqual(paranormal_bar(bars,20,old_atr),expected)
                        self.assertEqual(is_paranormal(bars,20,old_atr,DiscoveryParams()),expected)
                        motion=approach_motion(bars,100,old_atr,'long',True,ApproachParams())
                        self.assertEqual(motion['paranormal_bar_to_level'],expected)
                        self.assertEqual(motion['paranormal_ATR_observation']['value'],10.)
                        backtest=approach_features(bars,20,100,old_atr,'long',SpecParams())
                        self.assertEqual(backtest['paranormal_approach_candle'],expected)
                    config={'direction':'long','level_price':100,'atr':100000.,
                            'paranormal_bar_to_level':True,
                            'candles':[dict(time=str(b.open_time),open=b.open,high=b.high,low=b.low,close=b.close) for b in bars]}
                    detection=detect_false_breakout_reversal(config,'TEST')['false_breakout_features']
                    self.assertEqual(detection['paranormal_bar_to_level'],expected)
                    self.assertEqual(detection['paranormal_ATR_observation']['value'],10.)
                    self.assertAlmostEqual(detection['paranormal_range_ATR'],width/10)
        self.assertEqual(Params().paranormal_atr_mult,1.8)
        self.assertEqual(SpecParams().paranormal_atr_mult,1.8)

    def test_gap_consolidation_and_lp_cannot_create_or_strengthen_levels(self):
        base={'level_price':100,'nearest_level':True,'touch_count':3}
        accepted=validate_level_strength({**base,'basis_tags':['limit_level']},'TEST')
        for disabled in DISABLED_LEVEL_BASIS:
            with self.subTest(disabled=disabled):
                rejected=validate_level_strength({**base,'basis_tags':[disabled]},'TEST')
                self.assertIn('no_structural_level_basis',rejected['hard_rejects'])
                self.assertEqual(rejected['level_validation']['basis_tags'],[])
                mixed=validate_level_strength({**base,'basis_tags':['limit_level',disabled]},'TEST')
                self.assertEqual(mixed['score'],accepted['score'])
                self.assertEqual(mixed['level_validation']['basis_tags'],['limit_level'])
        self.assertNotIn('проторговка',LEVEL_TYPES)
        self.assertNotIn('ложный_пробой',LEVEL_TYPES)


if __name__=='__main__':unittest.main()
