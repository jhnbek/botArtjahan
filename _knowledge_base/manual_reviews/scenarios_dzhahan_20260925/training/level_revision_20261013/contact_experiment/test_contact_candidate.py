"""Isolated source-led contact/group checks; no production imports or mutations."""
from pathlib import Path
import copy
import json
import sys
import unittest

STAGE = Path(__file__).resolve().parents[1]
ROOT = next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from contact_candidate.engine.level_discovery import Bar, DiscoveryParams
from contact_candidate.engine.level_structure import (
    StructureParams, confirming_contact, atr_series, level_profile)
from contact_candidate.engine.level_selection import (
    stopping_contexts, interaction_chopping, independent_held_limit_basis)

DAY = 86400000


def bar(i, o, h, low, c):
    return Bar(i*DAY, o, h, low, c, 0)


def reflected(bars, ceiling=2000):
    return [Bar(b.open_time, ceiling-b.open, ceiling-b.low,
                ceiling-b.high, ceiling-b.close, 0) for b in bars]


class SyntheticContactTests(unittest.TestCase):
    def setUp(self):
        self.bars = [bar(0,1010,1012,1000,1008),
                     bar(1,1003,1005,1001.8,1002.5),
                     bar(2,1002.5,1082,1002.5,1080)]
        self.p = StructureParams()

    def assess(self, bars, index=1, kind='L'):
        return confirming_contact(bars,index,1000,kind,self.p,[50]*len(bars))

    def test_requires_closed_ordinary_departure(self):
        self.assertIsNone(self.assess(self.bars[:2]))
        result = self.assess(self.bars)
        self.assertEqual(result['known_index'],2)
        self.assertEqual(result['contact_rule'],'held_contact_and_ordinary_departure')

    def test_requires_prior_ordinary_contact(self):
        bars=copy.deepcopy(self.bars)
        bars[0]=bar(0,1010,1012,1004,1008)
        self.assertIsNone(self.assess(bars))

    def test_retains_both_distance_caps(self):
        bars=copy.deepcopy(self.bars)
        bars[1]=bar(1,1003,1005,1002.1,1002.5)
        self.assertIsNone(self.assess(bars))
        self.assertIsNone(confirming_contact(self.bars,1,1000,'L',self.p,[20]*3))

    def test_ordinary_close_break_ends_prior_hold(self):
        bars=[self.bars[0],bar(1,1008,1009,987,990),
              bar(2,1003,1005,1001.8,1002.5),bar(3,1002.5,1082,1002.5,1080)]
        self.assertIsNone(self.assess(bars,index=2))

    def test_one_bar_LP_cannot_supply_departure(self):
        bars=self.bars[:2]+[bar(2,1002.5,1300,990,1290),bar(3,1290,1291,1289,1290)]
        self.assertIsNone(self.assess(bars))
        bars.append(bar(4,1290,1371,1289,1370))
        self.assertEqual(self.assess(bars)['known_index'],4)

    def test_two_bar_LP_cannot_supply_departure(self):
        bars=self.bars[:2]+[bar(2,1002.5,1005,989,990),
              bar(3,990,1081,989,1080),bar(4,1080,1161,1079,1160)]
        self.assertIsNone(self.assess(bars))
        bars.append(bar(5,1160,1171,1159,1170))
        self.assertEqual(self.assess(bars)['known_index'],5)

    def test_reflected_contact_and_LP(self):
        self.assertEqual(self.assess(self.bars),self.assess(reflected(self.bars),kind='H'))
        bars=self.bars[:2]+[bar(2,1002.5,1300,990,1290),bar(3,1290,1291,1289,1290)]
        self.assertIsNone(self.assess(reflected(bars),kind='H'))

    def test_excluded_contact_and_LP_not_reinstated(self):
        p=StructureParams(excluded_contacts=((DAY,'L',1000),))
        self.assertIsNone(confirming_contact(self.bars,1,1000,'L',p,[50]*3))
        bars=copy.deepcopy(self.bars);bars[1]=bar(1,1003,1005,999,1002.5)
        self.assertIsNone(self.assess(bars))


class RealSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=STAGE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
        rows=json.loads(source.read_text('utf-8'))['bars'][:701]
        cls.bars=[Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0) for r in rows]
        cls.atrs=atr_series(cls.bars,14)

    def test_June30_delayed_control_June26_and_July1(self):
        p=StructureParams()
        result=confirming_contact(self.bars,616,58042.6,'L',p,self.atrs)
        self.assertEqual(result['known_index'],621)
        self.assertIsNone(confirming_contact(self.bars[:621],616,58042.6,'L',p,self.atrs[:621]))
        self.assertEqual(confirming_contact(self.bars[:622],616,58042.6,'L',p,self.atrs[:622]),result)
        for i in (612,617):self.assertIsNone(confirming_contact(self.bars,i,58042.6,'L',p,self.atrs))

    def build_group(self, bars, price, kind):
        p=StructureParams();atrs=atr_series(bars,14);dp=DiscoveryParams()
        profile=level_profile(bars,price,398,kind,p,atrs)
        chop=interaction_chopping(bars,price,profile['events'],atrs,dp)
        contexts=stopping_contexts(bars,price,profile['events'],dp,chop['runs'])
        return p,atrs,profile,contexts

    def test_real_limit_is_independent_not_fake_fast_reaction(self):
        p,a,profile,contexts=self.build_group(self.bars,85211.1,'L')
        result=independent_held_limit_basis(self.bars,profile,contexts,p,a)
        self.assertEqual(result['known_index'],421)
        self.assertEqual(result['limit_pair']['indices'],[420,421])
        self.assertEqual(result['ordinary_departure']['known_index'],407)
        self.assertFalse(result['fabricated_fast_reaction'])
        self.assertIsNone(independent_held_limit_basis(self.bars[:421],profile,contexts,p,a[:421]))

    def test_LP_member_cannot_create_held_limit_basis(self):
        p,a,profile,contexts=self.build_group(self.bars,85211.1,'L')
        profile['events'].append({'index':420,'indices':[420],'entry_context_only':True})
        self.assertIsNone(independent_held_limit_basis(self.bars,profile,contexts,p,a))

    def test_mirrored_real_limit_and_future_prefix(self):
        bars=reflected(self.bars,200000);p,a,profile,ctx=self.build_group(bars,200000-85211.1,'H')
        result=independent_held_limit_basis(bars,profile,ctx,p,a)
        self.assertEqual(result['known_index'],421)
        self.assertEqual(result['limit_pair']['indices'],[420,421])
        shorter=bars[:422];p,a,profile,ctx=self.build_group(shorter,200000-85211.1,'H')
        same=independent_held_limit_basis(shorter,profile,ctx,p,a)
        self.assertEqual(same,result)

    def test_near_contact_proof_reaches_selection_causally(self):
        bars=self.bars[:622];p=StructureParams();a=self.atrs[:622]
        profile=level_profile(bars,58042.6,611,'L',p,a);dp=DiscoveryParams()
        chop=interaction_chopping(bars,58042.6,profile['events'],a,dp)
        ctx=stopping_contexts(bars,58042.6,profile['events'],dp,chop['runs'])
        result=independent_held_limit_basis(bars,profile,ctx,p,a)
        self.assertEqual(result['basis'],'held_retest_with_ordinary_departure')
        self.assertEqual(result['indices'],[611,616])
        self.assertEqual(result['known_index'],621)
        self.assertEqual(ctx[616,'L']['hold_indices'],[611,616])
        self.assertGreater(result['ordinary_departure']['LP_positive_gain_excluded'],0)
        self.assertIsNone(independent_held_limit_basis(bars[:621],profile,ctx,p,a[:621]))


if __name__=='__main__':unittest.main(verbosity=2)
