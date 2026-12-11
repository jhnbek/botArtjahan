"""Projection must preserve identities and dates while moving coordinates once."""
from copy import deepcopy
from datetime import datetime,timezone
from types import SimpleNamespace
import unittest
from run_research import context

DAY=86400000

class ProjectionTest(unittest.TestCase):
    def setUp(self):
        self.full=[SimpleNamespace(open_time=(19000+i)*DAY,high=100.+i,low=90.+i) for i in range(8)]
        self.local=self.full[3:]
        def origin(i,k):return dict(index=i,kind='H',price=self.full[i].high,
            time=datetime.fromtimestamp(self.full[i].open_time/1000,timezone.utc).isoformat(),
            known_index=k,known_at_ms=self.full[k].open_time+DAY,lineage_node_id=f'PN:{i}:H:opaque',
            evidence={'confirmation':{'index':k,'known_index':k},'prefix_checks':[{'closed_count':k+1}]})
        self.origins=[origin(1,2),origin(4,6)]
        self.cutoff=self.full[-1].open_time+DAY
    def project(self,origins=None,**kw):
        return context.project_retained_origins(self.origins if origins is None else origins,
            offset=3,full_bars=self.full,local_bars=self.local,cutoff_ms=kw.get('cutoff_ms',self.cutoff))
    def test_old_origin_not_new_veto_and_indices_moved_once(self):
        before=deepcopy(self.origins);result=self.project()
        self.assertEqual(len(result),1);r=result[0]
        self.assertEqual((r['index'],r['known_index']),(1,3))
        self.assertEqual(r['evidence']['confirmation']['index'],3)
        self.assertEqual(r['known_at_ms'],self.origins[1]['known_at_ms'])
        self.assertEqual(r['lineage_node_id'],self.origins[1]['lineage_node_id'])
        self.assertEqual(r['evidence']['prefix_checks'][0]['closed_count'],7)
        self.assertEqual(before,self.origins)
    def test_future_admission_is_not_made_current(self):
        with self.assertRaisesRegex(ValueError,'future_PN_admission'):self.project(cutoff_ms=self.full[5].open_time+DAY)
    def test_known_close_cannot_be_backdated(self):
        bad=deepcopy(self.origins);bad[1]['known_at_ms']-=DAY
        with self.assertRaisesRegex(ValueError,'known_time'):self.project(bad)
    def test_price_identity_not_rounded_or_substituted(self):
        bad=deepcopy(self.origins);bad[1]['price']+=.1
        with self.assertRaisesRegex(ValueError,'price_identity'):self.project(bad)
    def test_wrong_window_is_rejected(self):
        self.local=self.full[2:7]
        with self.assertRaisesRegex(ValueError,'same_bar_sequence'):self.project()
    def test_expanding_window_recovers_origin_not_new_identity(self):
        result=context.project_retained_origins(self.origins,offset=0,full_bars=self.full,
            local_bars=self.full,cutoff_ms=self.cutoff)
        self.assertEqual([r['index'] for r in result],[1,4])
        self.assertEqual([r['known_at_ms'] for r in result],[r['known_at_ms'] for r in self.origins])

if __name__=='__main__':unittest.main()
