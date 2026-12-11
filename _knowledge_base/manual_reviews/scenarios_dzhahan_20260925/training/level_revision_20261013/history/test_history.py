from copy import deepcopy
import unittest
import build_history as build
import snapshot_evaluator as ev

def record(rid,kind,price=100,origin='2025-08-29',**kwargs):
    return dict(id=rid,kind=kind,status='active',price=price,origin_date=origin,source_evidence=[],**kwargs)
def registry(records):
    return dict(schema='BTC_all_history_benchmark_v1',records=records,instrument={},as_of_ms=0,
        diagnostic_neighborhood_fraction=.002,snapshot_history_binding={})
def snap(rows): return dict(selection_audit=rows,levels=[])
def candidate(price=100,date='2025-08-29',tags=None,**kwargs):
    r=dict(price=price,bsu_time=date,decision='kept',**kwargs)
    if tags is not None:r['basis_tags']=tags
    return r

class ScopeTests(unittest.TestCase):
    def test_j193_explicit_local_line(self):
        self.assertEqual(build.journal_scope(dict(action='hide_robot_level',review_mode='mirror_limit',note='Это локальный уровень внутри канала. Он слабый и не годится для точки входа на дневке'))[0],'line_origin')
    def test_inflection_not_blanket_line(self):
        self.assertEqual(build.journal_scope(dict(action='hide_robot_level',review_mode='inflection',note='Это другой уровень'))[0],'type')
    def test_manual_mode_explicit_type_narrows(self):
        self.assertEqual(build.journal_scope(dict(action='hide_robot_level',review_mode='manual_candidates',note='Это не уровень излома тренда'))[0],'type')
    def test_blank_mirror_stays_group(self):
        self.assertEqual(build.journal_scope(dict(action='hide_robot_level',review_mode='mirror_limit',note=''))[0],'type_group')
    def test_missing_mode_unknown(self):
        self.assertEqual(build.journal_scope(dict(action='hide_robot_level'))[0],'historical_hidden_line_unknown_origin_or_scope')
    def test_remove_manual_not_robot_negative(self):
        self.assertEqual(build.journal_scope(dict(action='remove_manual_level'))[0],'manual_line_removal')

class EvaluationTests(unittest.TestCase):
    def test_same_price_different_origin_not_negative(self):
        r=registry([record('N','negative_robot_origin')]); out=ev.evaluate(snap([]),snap([candidate(date='2025-05-27')]),registry=r)
        self.assertFalse(out['after']['negative_robot_origins'][0]['exact_rejected_origin_selected'])
    def test_neighbor_is_diagnostic_only(self):
        r=registry([record('N','negative_robot_origin')]);out=ev.evaluate(snap([]),snap([candidate(price=100.1)]),registry=r)
        self.assertEqual(out['after']['summary']['exact_rejected_origins_selected'],0)
    def test_type_rejection_does_not_reject_limit(self):
        r=registry([record('T','negative_type',rejected_types=['inflection'])]);out=ev.evaluate(snap([]),snap([candidate(tags=['limit_level','mirror_level'])]),registry=r)
        self.assertFalse(out['after']['type_scoped_decisions'][0]['rejected_type_observed'])
    def test_rejected_type_detected(self):
        r=registry([record('T','negative_type',rejected_types=['inflection'])]);out=ev.evaluate(snap([]),snap([candidate(tags=['inflection'])]),registry=r)
        self.assertEqual(len(out['type_review_findings']),1)
    def test_missing_types_unknown(self):
        r=registry([record('T','negative_type',rejected_types=['inflection'])]);out=ev.evaluate(snap([]),snap([candidate()]),registry=r)
        self.assertIsNone(out['after']['type_scoped_decisions'][0]['rejected_type_observed'])
    def test_superseded_negative_not_active(self):
        x=record('N','negative_robot_origin');x['status']='superseded';r=registry([x]);out=ev.evaluate(snap([]),snap([candidate()]),registry=r)
        self.assertEqual(out['after']['negative_robot_origins'],[])
    def test_marker_scoped_to_level_date_kind(self):
        r=registry([record('M','negative_confirmation_link',rejected_bar_open_time_ms=1756425600000,rejected_marker_kind='L')])
        c=candidate();c['confirmation_links']=[dict(time='2025-08-29',kind='H',confirms_level=True)]
        out=ev.evaluate(snap([]),snap([c]),registry=r);self.assertIsNone(out['after']['negative_confirmation_links'][0]['exact_forbidden_link_reused'])
        c['confirmation_links'][0]['kind']='L';out=ev.evaluate(snap([]),snap([c]),registry=r)
        self.assertTrue(out['after']['negative_confirmation_links'][0]['exact_forbidden_link_reused'])
    def test_lp_context_not_confirmation(self):
        r=registry([record('M','negative_confirmation_link',rejected_bar_open_time_ms=1756425600000,rejected_marker_kind='L')])
        c=candidate();c['confirmation_links']=[dict(time='2025-08-29',kind='L',confirms_level=True,entry_context_only=True)]
        out=ev.evaluate(snap([]),snap([c]),registry=r);self.assertIsNone(out['after']['negative_confirmation_links'][0]['exact_forbidden_link_reused'])
    def test_no_input_mutation(self):
        r=registry([record('N','negative_robot_origin')]);s=snap([candidate()]);old=deepcopy((r,s));ev.evaluate(s,s,registry=r);self.assertEqual((r,s),old)
    def test_duplicate_sources_one_fact(self):
        r=registry([record('J','negative_robot_origin'),record('S','negative_robot_origin')]);out=ev.evaluate(snap([]),snap([candidate()]),registry=r)
        self.assertEqual(out['after']['summary']['distinct_rejected_line_facts_selected'],1)
    def test_unknown_not_negative(self):
        r=registry([record('U','unresolved_historical_deletion',origin=None)]);out=ev.evaluate(snap([]),snap([candidate()]),registry=r)
        self.assertEqual(out['after']['summary']['exact_rejected_origins_selected'],0);self.assertEqual(len(out['active_unresolved_records']),1)

class ActualHistoryTests(unittest.TestCase):
    def test_entire_inventory_and_sources(self):
        r=ev.load_registry();i=build.read(build.OUT/'inventory.json');self.assertEqual(len(i['records']),385)
        self.assertEqual(i['counts'],dict(journal_event=246,preserved_review_summary=108,preserved_stage_summary_not_original_user_quote=31))
    def test_J97_replaced_J246_not_J240(self):
        r=ev.load_registry();m={x['id']:x for x in r['records']};self.assertEqual(m['LEVEL-J0097']['status'],'superseded')
        self.assertEqual(m['LEVEL-J0240']['status'],'active');self.assertEqual(m['M14']['required_origin_dates'],['2025-08-29'])
    def test_restore_then_rehide(self):
        i={x['id']:x for x in build.read(build.OUT/'inventory.json')['records']}
        self.assertIn('LEVEL-J0094',i['LEVEL-J0093']['superseded_by'])
        self.assertEqual(i['LEVEL-J0095']['superseded_by'],[])
    def test_git_history_covers_pre_rebase(self):
        g=build.read(build.OUT/'git_history.json');self.assertIn('4d6a2d9e151d64d75a7f4c2645faa56b9fe5bd64',[x['commit'] for x in g['commits']])
        self.assertEqual(sorted(x['journal_count'] for x in g['versions'] if 'journal_count' in x),[99,246])
        self.assertTrue(all(not x.get('additional_or_changed_records') for x in g['versions']))

if __name__=='__main__':unittest.main(verbosity=2)
