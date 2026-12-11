"""Small resolution tests only; price geometry remains frozen in Q."""
from copy import deepcopy
from pathlib import Path
import importlib.util
import io
import json
import sys
import unittest

OUT=Path(__file__).resolve().parent;T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(T/'level_chop_context_20261014'),str(ROOT)]
spec=importlib.util.spec_from_file_location('_temporal_PN_under_test',OUT.parent/'candidate/engine/historical_PN_lineage.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

testpath=T/'level_causal_lineage_20261014/test_pn_causal_lineage.py'
s=importlib.util.spec_from_file_location('_old_PN_contract_tests',testpath)
old=importlib.util.module_from_spec(s);sys.modules[s.name]=old;s.loader.exec_module(old)
old.m=m

class PreservedContracts(old.CoreTests):
    def test_late_external_reclassification_blocks_combined_outputs(self):
        """The OLD guard test is deliberately superseded by explicit replay."""
        result=old.run_core(self.rows,[(2,'H',[(3,3)])],[old.external(self.rows,known=4)])
        node=old.node(result,2)
        self.assertFalse(result['blocked_external_late_reclassification'])
        self.assertEqual(result['retained_origins'],[])
        self.assertEqual(result['proposed_retained_origins_if_combined_blocked'],[])
        self.assertEqual(node['status'],'suppressed')
        self.assertFalse(node['active_parent'])
        self.assertEqual(node['admission_history'][0]['known_index'],3)
        self.assertEqual(node['admission_history'][0]['valid_until_index'],4)
        self.assertEqual(result['resolved_late_role_withdrawals'][0]['known_index'],4)

class ReplayTests(unittest.TestCase):
    def rows(self):
        return old.bars([(99,100,95,99),(99,100,98,99),
            (101,102,100,101),(101,102,100,101),
            (101,103,100,101),(102,103,101,102),
            (103,104,102,103),(101,102,100,101)])
    def late(self,rows,known=6):
        return old.external(rows,start=3,known=known,parent_known=0,contacts=[3])
    def test_confirmation_revocation_releases_suppressed_child_at_current_close(self):
        rows=self.rows();specs=[(2,'H',[(3,3)]),(4,'H',[(5,5)])]
        before=old.run_core(rows[:6],specs,[self.late(rows)])
        self.assertEqual(old.node(before,2)['status'],'retained')
        self.assertEqual(old.node(before,4)['status'],'suppressed')
        after=old.run_core(rows,specs,[self.late(rows)])
        parent,child=old.node(after,2),old.node(after,4)
        self.assertEqual(parent['status'],'pending')
        self.assertEqual(parent['admission_history'][0]['valid_until_index'],6)
        self.assertEqual(child['status'],'retained')
        self.assertEqual(child['accepted_known_index'],6)
        self.assertEqual(child['admission_history'][0]['original_option_known_index'],5)
        self.assertFalse(any(e['origin_index']==2 for e in after['events']))
        self.assertFalse(any(e['parent_id']==parent['id'] for e in after['relations']))
    def test_revoked_confirmation_can_wait_for_clean_later_alternative(self):
        rows=self.rows();specs=[(2,'H',[(3,3),(7,7)]),(4,'H',[(5,5)])]
        result=old.run_core(rows,specs,[self.late(rows)])
        node=old.node(result,2)
        self.assertEqual(node['status'],'retained')
        self.assertEqual(node['accepted_known_index'],7)
        self.assertEqual([a['known_index'] for a in node['admission_history']],[3,7])
        self.assertEqual([a['valid_until_index'] for a in node['admission_history']],[6,None])
    def test_future_role_does_not_mutate_earlier_prefix_or_input(self):
        rows=self.rows();event=self.late(rows);copy=deepcopy(event)
        specs=[(2,'H',[(3,3)]),(4,'H',[(5,5)])]
        clean=old.run_core(rows[:6],specs)
        poisoned=old.run_core(rows[:6],specs,[event])
        self.assertEqual(clean['nodes'],poisoned['nodes'])
        self.assertEqual(event,copy)
    def test_released_parent_not_preknown_at_same_close(self):
        rows=self.rows();specs=[(2,'H',[(3,3)]),(4,'H',[(5,5)]),(6,'H',[(7,7)])]
        result=old.run_core(rows,specs,[self.late(rows)])
        child=old.node(result,4)
        self.assertEqual(child['accepted_known_index'],6)
        self.assertFalse(any(e['parent_id']==child['id'] and e['pierced_wick_index']<=6 for e in result['relations']))
    def test_mirrored_revocation_and_release(self):
        rows=self.rows();mirror=old.bars([(400-b.open,400-b.low,400-b.high,400-b.close) for b in rows])
        e=self.late(rows)
        e.update(origin_price=mirror[0].low,origin_kind='L',kind='L')
        e['suppressed_contacts']=[dict(index=3,kind='L',price=mirror[3].low,timestamp=mirror[3].open_time)]
        result=old.run_core(mirror,[(2,'L',[(3,3)]),(4,'L',[(5,5)])],[e])
        self.assertEqual(old.node(result,2,'L')['status'],'pending')
        self.assertEqual(old.node(result,4,'L')['accepted_known_index'],6)

if __name__=='__main__':
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(PreservedContracts),
                             unittest.defaultTestLoader.loadTestsFromTestCase(ReplayTests)])
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    print(stream.getvalue())
    (OUT/'temporal_tests.json').write_text(json.dumps(dict(tests=result.testsRun,failures=len(result.failures),
        errors=len(result.errors),successful=result.wasSuccessful(),output=stream.getvalue(),
        changed_contract='Old late-conflict fail-closed test superseded by explicit forward withdrawal with immutable earlier admission interval.'),indent=2)+'\n',encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)
