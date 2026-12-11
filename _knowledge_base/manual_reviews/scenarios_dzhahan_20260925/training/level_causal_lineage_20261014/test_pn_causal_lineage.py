"""Isolated lineage invariants; synthetic fixtures test resolution, not discovery."""
from copy import deepcopy
from pathlib import Path
import importlib.util
import io
import json
import sys
import time
import unittest

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
sys.path[:0] = [str(HERE),str(ROOT)]
import pn_causal_lineage as m
DAY = m.DAY
SOURCE = HERE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
REAL = {}


def bars(values):
    return [m.producer.Bar(i*DAY,*v,0.) for i,v in enumerate(values)]


def run_core(rows, specs, external=()):
    candidates, options = [], []
    for index, kind, contacts in specs:
        candidate = dict(index=index,kind=kind,price=getattr(rows[index],'high' if kind=='H' else 'low'))
        candidates.append(candidate)
        for contact, known in contacts:
            options.append(dict(node_id=m._id(candidate),known_index=known,prefix_checks=[],
                confirmation=dict(index=contact,kind=kind,known_index=known,
                                  price=getattr(rows[contact],'high' if kind=='H' else 'low'))))
    return m._resolve(rows,{'PN_candidates':candidates},options,{},external)


def node(result,index,kind='H'):
    return next(v for v in result['nodes'] if v['origin']['index']==index and v['origin']['kind']==kind)


def external(rows, *, start=2, known=2, parent_known=1, status='confirmed', contacts=None):
    return dict(index=start,known_index=known,origin_index=0,origin_known_index=parent_known,
        origin_price=rows[0].high,kind='H',origin_status=status,role='false_breakout',
        suppressed_contacts=[dict(index=i,kind='H',price=rows[i].high,timestamp=rows[i].open_time)
                             for i in (contacts if contacts is not None else [start])])


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.rows=bars([(99,100,95,99),(99,100,98,99),(99,101,98,99),
                        (100.5,101,100.2,100.5),(100.5,102,100.2,100.5),
                        (101,102,100.5,101)])

    def test_suppressed_parent_never_creates_descendant_constraint(self):
        result=run_core(self.rows,[(0,'H',[(1,1)]),(2,'H',[(3,3)]),(4,'H',[(5,5)])])
        self.assertEqual([node(result,i)['status'] for i in (0,2,4)],['retained','suppressed','retained'])
        self.assertFalse(any(e['origin_index']==2 for e in result['events']))
        self.assertFalse(any(r['parent_id']==node(result,2)['id'] for r in result['relations']))

    def test_mirror(self):
        mirrored=bars([(300-b.open,300-b.low,300-b.high,300-b.close) for b in self.rows])
        result=run_core(mirrored,[(0,'L',[(1,1)]),(2,'L',[(3,3)]),(4,'L',[(5,5)])])
        self.assertEqual([node(result,i,'L')['status'] for i in (0,2,4)],['retained','suppressed','retained'])

    def test_parent_known_after_child_wick_cannot_rewrite_it(self):
        result=run_core(self.rows,[(0,'H',[(1,3)]),(2,'H',[(3,3)])])
        self.assertEqual(node(result,2)['status'],'retained')
        self.assertFalse(result['relations'])

    def test_suppressed_confirmation_can_wait_for_clean_alternative(self):
        rows=bars([(99,100,95,99),(99,100,98,99),(101,102,100.5,101),
                   (99,102,98,99),(101,102,100.5,101)])
        result=run_core(rows,[(0,'H',[(1,1)]),(2,'H',[(3,3),(4,4)])])
        n=node(result,2)
        self.assertEqual(n['status'],'retained')
        self.assertEqual(n['accepted_known_index'],4)
        self.assertEqual(n['attempts'][0]['status'],'suppressed_confirmation')

    def test_LP2_confirmation_pending_until_next_close(self):
        rows=bars([(99,100,95,99),(99,100,98,99),(101,102,100.5,101),(99,102,98,100.5)])
        specs=[(0,'H',[(1,1)]),(2,'H',[(3,3)])]
        pending=run_core(rows,specs)
        self.assertEqual(node(pending,2)['status'],'pending')
        returning=rows+bars([(99,100.2,98,99)])
        returning[-1]=m.producer.Bar(4*DAY,99,100.2,98,99,0.)
        result=run_core(returning,specs)
        self.assertEqual(node(result,2)['status'],'pending')
        self.assertIn('suppressed_confirmation',[a['status'] for a in node(result,2)['attempts']])
        continuing=rows+[m.producer.Bar(4*DAY,100.5,101,100.1,100.4,0.)]
        result=run_core(continuing,specs)
        self.assertEqual(node(result,2)['accepted_known_index'],4)
        self.assertTrue(result['retained_origins'][-1]['evidence']['contact_LP2_resolution_deferred'])

    def test_external_known_after_own_close_before_admission_blocks(self):
        event=external(self.rows,known=3)
        result=run_core(self.rows,[(2,'H',[(3,3)])],[event])
        self.assertEqual(node(result,2)['status'],'suppressed')
        self.assertEqual(result['relations'][0]['parent_scope'],'external_market_producer')
        self.assertFalse(result['blocked_external_late_reclassification'])

    def test_pending_external_role_does_not_create_confirmed_parent(self):
        result=run_core(self.rows,[(2,'H',[(3,3)])],[external(self.rows,status='pending')])
        self.assertEqual(node(result,2)['status'],'pending')
        self.assertFalse(result['retained_origins'])
        self.assertTrue(all(r['parent_origin_status']=='pending' for r in result['relations']))

    def test_unobserved_external_poison_ignored_without_mutating_input(self):
        event={'known_index':999,'origin_price':float('nan'),'suppressed_contacts':None}
        result=run_core(self.rows,[(2,'H',[(3,3)])],[event])
        self.assertEqual(node(result,2)['status'],'retained')
        self.assertEqual(result['external_observed_role_count'],0)

    def test_external_retrospective_role_known_before_admission_not_backdated(self):
        result=run_core(self.rows,[(2,'H',[(3,3)])],[external(self.rows,parent_known=2)])
        self.assertEqual(node(result,2)['status'],'suppressed')
        edge=result['relations'][0]
        self.assertFalse(edge['parent_preknown_at_pierced_wick'])
        self.assertEqual(edge['evidence_use'],'external_role_known_by_admission_not_new_historical_parent')

    def test_nonpiercing_return_and_opposite_wick_not_banned(self):
        rows=self.rows+[m.producer.Bar(6*DAY,99,99.99,97,98,0.)]
        e=external(rows,known=6,contacts=[2,6])
        pairs,_=m._external_roles(rows,[e])
        self.assertEqual([c['index'] for c in pairs[0][1]['suppressed_contacts']],[2])
        result=run_core(rows,[(2,'L',[(3,3)])],[external(rows)])
        self.assertEqual(node(result,2,'L')['status'],'retained')

    def test_late_external_reclassification_blocks_combined_outputs(self):
        result=run_core(self.rows,[(2,'H',[(3,3)])],[external(self.rows,known=4)])
        self.assertTrue(result['blocked_external_late_reclassification'])
        self.assertEqual(result['retained_origins'],[])
        self.assertEqual(result['events'],[])
        self.assertEqual(result['constraints'],())
        self.assertEqual(result['proposed_retained_origins_if_combined_blocked'][0]['known_index'],3)

    def test_observed_external_mismatch_rejected(self):
        for field,value in [('origin_price',99.),('origin_status','author_teacher')]:
            e=external(self.rows);e[field]=value
            with self.assertRaises(ValueError):run_core(self.rows,[(2,'H',[(3,3)])],[e])
        e=external(self.rows);e['suppressed_contacts'][0]['price']=101.1
        with self.assertRaises(ValueError):run_core(self.rows,[(2,'H',[(3,3)])],[e])


class RealTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=json.loads(SOURCE.read_text('utf8'))['bars']
        cls.result=m.discover_PN_lineage(cls.rows,as_of_ms=1790143200000)
        REAL['full']=cls.result

    def test_full_701_finite_DAG_and_no_suppressed_parents(self):
        r=self.result
        self.assertEqual(r['closed_count'],701)
        self.assertEqual(r['diagnostics']['source_local_origin_count'],97)
        self.assertEqual(r['diagnostics']['source_PN_edge_count'],152)
        self.assertEqual(r['diagnostics']['counts'],{'retained':58,'suppressed':55,'pending':39})
        active={n['id'] for n in r['nodes'] if n['status']=='retained'}
        self.assertTrue(all(e['parent_id'] in active and e['parent_known_index']<e['pierced_wick_index']
                            <=e['LP_known_index']<=e['child_decision_index'] for e in r['relations']))
        self.assertLessEqual(sum(len(n['attempts']) for n in r['nodes']),
                            r['diagnostics']['finite_bound']['contact_attempts_at_most']+152)

    def test_named_contexts_have_independent_closed_evidence(self):
        r=self.result
        accepted=node(r,261)
        self.assertEqual(accepted['origin']['price'],117896.7)
        self.assertEqual(accepted['accepted_known_index'],291)
        self.assertEqual(node(r,182)['origin']['price'],94000)
        self.assertEqual(node(r,182)['accepted_known_index'],184)
        pending=node(r,449,'L')
        self.assertEqual(pending['origin']['price'],94509)
        self.assertEqual(pending['status'],'pending')
        role=[x for x in r['contact_role_audit'] if x['node_id']==pending['id'] and x['contact_index'] in (414,441)]
        self.assertEqual(len(role),2)
        self.assertTrue(all(x['status']=='suppressed_LP_wick' for x in role))
        self.assertTrue(all(any(e['parent_price']==94000 for e in x['evidence']) for x in role))

    def test_prefix_future_poison_no_backdating(self):
        cutoff=self.rows[291]['open_time_ms']+DAY
        clean=m.discover_PN_lineage(self.rows[:292],as_of_ms=cutoff)
        poisoned=deepcopy(self.rows)
        for row in poisoned[292:]:row.update(open=None,high='future',low=float('nan'),close={})
        self.assertEqual(clean,m.discover_PN_lineage(poisoned,as_of_ms=cutoff))
        before=m.discover_PN_lineage(self.rows[:291],as_of_ms=cutoff-DAY)
        self.assertNotEqual(node(before,261)['status'],'retained')
        self.assertEqual(node(clean,261)['accepted_known_index'],291)
        REAL['prefix_117896']=clean

    def test_invalid_observed_data_and_gap_rejected(self):
        rows=deepcopy(self.rows[:20]);rows[19]['high']=0
        with self.assertRaises(ValueError):m.discover_PN_lineage(rows,as_of_ms=rows[-1]['open_time_ms']+DAY)
        rows=deepcopy(self.rows[:20]);del rows[10]
        with self.assertRaises(ValueError):m.discover_PN_lineage(rows,as_of_ms=rows[-1]['open_time_ms']+DAY)


if __name__=='__main__':
    start=time.perf_counter()
    output=io.StringIO()
    result=unittest.TextTestRunner(stream=output,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    text=output.getvalue();print(text)
    (HERE/'pn_lineage_tests.log').write_text(text,'utf8')
    (HERE/'pn_lineage_diagnostic.json').write_text(json.dumps(REAL,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    (HERE/'pn_lineage_test_result.json').write_text(json.dumps(dict(passed=result.wasSuccessful(),tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),seconds=time.perf_counter()-start),indent=2)+'\n','utf8')
    sys.exit(0 if result.wasSuccessful() else 1)
