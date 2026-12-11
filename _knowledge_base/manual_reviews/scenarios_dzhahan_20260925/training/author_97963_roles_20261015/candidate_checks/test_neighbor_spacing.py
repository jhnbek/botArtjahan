"""Behavioral contracts for the isolated post-selection hypothesis."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

OUT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('neighbor_spacing_under_test',OUT/'candidate/engine/neighbor_spacing.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class NeighborSpacingTests(unittest.TestCase):
    def setUp(self):
        self.bars=[SimpleNamespace(open_time=i*86400000) for i in range(12)]
    def fixture(self,values):
        levels=[SimpleNamespace(price=p,bsu_index=i,bsu_time=str(i),structure={'strong':True}) for i,(p,s) in enumerate(values)]
        records={p:dict(price=p,decision='kept',reasons=[],strength_score=s,
            confirmed_inflection=True,geometry={'unchanged':p}) for p,s in values}
        return levels,records
    def call(self,levels,records,atr=10):
        return module.prune_nearby_selected_levels(self.bars,levels,records,atr)
    def test_stronger_on_either_price_side_wins(self):
        for values,winner in [([(100,1),(109,2)],109), ([(100,2),(109,1)],100)]:
            levels,records=self.fixture(values)
            self.assertEqual([x.price for x in self.call(levels,records)],[winner])
    def test_equal_scores_do_not_manufacture_preference(self):
        levels,records=self.fixture([(100,2),(109,2)])
        self.assertEqual(self.call(levels,records),levels)
        self.assertTrue(all(r['decision']=='kept' for r in records.values()))
    def test_exact_ATR_boundary_is_allowed_below_is_not(self):
        levels,records=self.fixture([(100,3),(110,2)])
        self.assertEqual(self.call(levels,records),levels)
        levels,records=self.fixture([(100,3),(109.9,2)])
        self.assertEqual([x.price for x in self.call(levels,records)],[100])
    def test_no_fallback_resurrection_and_no_input_geometry_mutation(self):
        levels,records=self.fixture([(100,3),(109,2),(118,1)])
        records[118].update(decision='rejected',reasons=['earlier_filter'])
        excluded=deepcopy(records[118]);before=deepcopy([vars(lv) for lv in levels])
        selected=self.call(levels[:2],records)
        self.assertEqual([x.price for x in selected],[100])
        self.assertEqual(records[118],excluded)
        self.assertEqual([vars(lv) for lv in levels],before)
        self.assertEqual(records[109]['geometry'],{'unchanged':109})
        self.assertTrue(records[109]['confirmed_inflection'])
    def test_only_already_selected_levels_accepted(self):
        levels,records=self.fixture([(100,3),(109,2)]);records[109]['decision']='rejected'
        with self.assertRaises(ValueError):self.call(levels,records)
    def test_survivors_keep_original_order(self):
        levels,records=self.fixture([(200,1),(100,4),(300,3)])
        self.assertEqual(self.call(levels,records),levels)
    def test_price_scale_invariance(self):
        for factor in (1e-12,1e-6,1,1e6,1e12):
            levels,records=self.fixture([(100*factor,3),(109*factor,2),(110*factor,1)])
            survivors=self.call(levels,records,10*factor)
            self.assertEqual([lv.price for lv in survivors],[100*factor,110*factor])
    def test_known_time_is_prior_but_selection_uses_closed_history(self):
        levels,records=self.fixture([(100,3),(109,2)])
        self.call(levels,records)
        e=records[109]['neighbor_ATR_postfilter']
        self.assertEqual(e['ATR_known_at_ms'],11*86400000)
        self.assertEqual(e['ATR_latest_input_close_ms'],11*86400000)
        self.assertEqual(e['evidence_available_after_last_bar_close_ms'],12*86400000)
        self.assertFalse(e['universal_author_numeric_rule'])
    def test_missing_warmup_is_noop_invalid_numeric_rejected(self):
        levels,records=self.fixture([(100,3),(109,2)]);before=deepcopy(records)
        self.assertEqual(self.call(levels,records,None),levels);self.assertEqual(records,before)
        for atr in (0,-1,float('nan'),float('inf'),True):
            with self.assertRaises(ValueError):self.call(levels,records,atr)
    def test_invalid_price_and_score_rejected(self):
        for price,score in [(float('nan'),3),(-100,3),(100,float('inf')),(100,True)]:
            levels,records=self.fixture([(price,score)])
            with self.assertRaises(ValueError):self.call(levels,records)

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(NeighborSpacingTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    (OUT/'candidate_checks/tests.json').write_text(json.dumps(dict(tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),successful=result.wasSuccessful(),
        scope='Isolated helper behavior; full selector integration tested separately.'),indent=2)+'\n',encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
