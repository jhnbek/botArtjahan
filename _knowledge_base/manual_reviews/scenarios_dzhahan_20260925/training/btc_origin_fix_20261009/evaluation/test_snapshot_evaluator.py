from copy import deepcopy
from pathlib import Path
import importlib.util
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('btc_snapshot_evaluator_test_target',HERE/'snapshot_evaluator.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def registry():
    return dict(schema='BTC_author_origin_evaluation_registry_v1',as_of_ms=1800000000000,
        diagnostic_neighborhood_fraction=.002,records=[
            dict(id='positive',source_event_id='J246',kind='positive_manual_line',status='active',
                 price=107433.76267693672,required_origin_dates=['2025-08-29'],expected_origin_dates=['2025-08-29']),
            dict(id='negativeMay',source_event_id='J240',kind='negative_robot_origin',status='active',
                 price=107421.7,origin_date='2025-05-27'),
            dict(id='oldNegativeAug',source_event_id='J97',kind='negative_robot_origin',status='superseded',
                 price=107432.6,origin_date='2025-08-29'),
            dict(id='link',kind='negative_confirmation_link',status='active',price=107432.6,
                 rejected_bar_open_time_ms=1756512000000,rejected_marker_kind='L')],
        supersession_edges=[dict(older='J97',newer='J246')])


def row(price=107432.6,date='2025-08-29',decision='kept',**kw):
    return dict(price=price,bsu_time=date+'T00:00:00Z',decision=decision,reasons=[],**kw)
def snap(*rows,nearby=None):return dict(as_of_ms=1800000000000,selection_audit=list(rows),levels=nearby or [])


class EvaluationIdentityTests(unittest.TestCase):
    def test_same_neighborhood_different_origin_never_merges(self):
        r=m.evaluate(snap(),snap(row(107421.7,'2025-05-27')),registry=registry())
        p=r['after']['positive_manual_lines'][0];n=r['after']['negative_robot_origins'][0]
        self.assertTrue(p['price_neighborhood_found']);self.assertFalse(p['required_origin_found'])
        self.assertEqual(p['status'],'near_price_wrong_or_unknown_origin')
        self.assertTrue(n['exact_rejected_origin_selected'])
        self.assertEqual(r['critical_review_findings'][0]['id'],'negativeMay')

    def test_superseded_Aug29_negative_never_reappears(self):
        r=m.evaluate(snap(),snap(row()),registry=registry())
        self.assertTrue(r['after']['positive_manual_lines'][0]['required_origin_found'])
        self.assertFalse(r['after']['negative_robot_origins'][0]['exact_rejected_origin_selected'])
        self.assertEqual(r['critical_review_count'],0)
        self.assertEqual(len(r['after']['negative_robot_origins']),1)

    def test_wrong_date_even_at_positive_exact_wick_not_origin_match(self):
        r=m.evaluate(snap(),snap(row(date='2025-05-27')),registry=registry())
        self.assertFalse(r['after']['positive_manual_lines'][0]['required_origin_found'])
        # J240 rejects107421.7 specifically, not any price with May27 date.
        self.assertFalse(r['after']['negative_robot_origins'][0]['exact_rejected_origin_selected'])

    def test_origin_replacement_reports_remove_add_even_tiny_price_shift(self):
        r=m.evaluate(snap(row(107421.7,'2025-05-27')),snap(row()),registry=registry())
        self.assertEqual(len(r['all_candidate_changes']),2)
        self.assertEqual(len(r['origin_coverage_gains']),1)
        self.assertEqual(r['critical_review_count'],0)

    def test_previously_chosen_author_origin_loss_is_visible(self):
        r=m.evaluate(snap(row()),snap(row(107421.7,'2025-05-27')),registry=registry())
        self.assertEqual({x['kind'] for x in r['critical_review_findings']},
            {'previously_observed_required_author_origin_lost','newly_selected_explicitly_rejected_origin'})

    def test_distant_kept_from_full_audit_not_misreported_missing(self):
        r=m.evaluate(snap(),snap(row(),nearby=[]),registry=registry())
        self.assertTrue(r['after']['positive_manual_lines'][0]['required_origin_found'])
        self.assertEqual(r['after']['nearby_output'],[])

    def test_nearby_only_snapshot_cannot_prove_absence_of_distant_negative(self):
        r=m.evaluate({'levels':[]},{'levels':[]},registry=registry())
        self.assertIsNone(r['after']['negative_robot_origins'][0]['exact_rejected_origin_selected'])
        self.assertEqual(r['after']['positive_manual_lines'][0]['status'],'unknown_outside_nearby_output')

    def test_marker_link_rejection_does_not_reject_level_or_its_BSU(self):
        record=registry()['records'][3];date=m.utc_date(record['rejected_bar_open_time_ms'])
        r=m.evaluate(snap(),snap(row(confirmation_links=[dict(time=date,kind='L',confirms_level=True)])),registry=registry())
        self.assertTrue(r['after']['positive_manual_lines'][0]['required_origin_found'])
        self.assertTrue(r['after']['negative_confirmation_links'][0]['exact_forbidden_link_reused'])
        self.assertEqual(r['critical_review_findings'][0]['kind'],'newly_observed_forbidden_confirmation_link')

    def test_LP_entry_context_does_not_count_as_forbidden_structural_credit(self):
        date=m.utc_date(registry()['records'][3]['rejected_bar_open_time_ms'])
        for event in [dict(time=date,kind='L',role='false_breakout',confirms_level=False,entry_context_only=True),
                      dict(time=date,kind='L',confirms_level=False)]:
            r=m.evaluate(snap(),snap(row(confirmation_links=[event])),registry=registry())
            self.assertIsNone(r['after']['negative_confirmation_links'][0]['exact_forbidden_link_reused'])
            self.assertEqual(r['critical_review_count'],0)

    def test_link_wrong_wick_side_and_nearby_price_are_not_exact_violation(self):
        date=m.utc_date(registry()['records'][3]['rejected_bar_open_time_ms'])
        a=row(confirmation_links=[dict(time=date,kind='H',confirms_level=True)])
        b=row(107430.,confirmation_links=[dict(time=date,kind='L',confirms_level=True)])
        r=m.evaluate(snap(a),snap(b),registry=registry())
        self.assertIsNone(r['after']['negative_confirmation_links'][0]['exact_forbidden_link_reused'])
        self.assertTrue(r['after']['negative_confirmation_links'][0]['nearby_level_link_diagnostics'])

    def test_unbound_index_is_unknown_not_fabricated_timestamp(self):
        r=m.evaluate(snap(),snap(row(stopping_contacts=[dict(index=0,kind='L')])),registry=registry())
        c=r['after']['negative_confirmation_links'][0]['evidence_coverage'][0]
        self.assertFalse(c['global_index_binding']);self.assertTrue(c['contacts'][0]['unresolved_timestamp'])

    def test_preselection_local_indices_require_explicit_verified_offset(self):
        reg=registry();origin=1756425600000;later=origin+m.DAY
        reg['records'][3]['rejected_bar_open_time_ms']=later
        reg['snapshot_history_binding']={'global_bar_open_times_ms':[origin-m.DAY,origin,later]}
        source=snap(row());source.update(closed_D1_count=3,last_closed_D1_open=later,
            all_levels=[row(bsu_index=0,structure={'events':[dict(index=1,kind='L',confirms_level=True)]})],
            all_levels_index_offset=1)
        r=m.evaluate(snap(),source,registry=reg)
        self.assertTrue(r['after']['negative_confirmation_links'][0]['exact_forbidden_link_reused'])
        wrong=deepcopy(source);wrong['all_levels_index_offset']=0
        with self.assertRaisesRegex(ValueError,'offset_origin'):m.evaluate(snap(),wrong,registry=reg)

    def test_nearby_rebased_details_override_same_preselection_object(self):
        reg=registry();origin=1756425600000;later=origin+m.DAY
        reg['records'][3]['rejected_bar_open_time_ms']=later
        reg['snapshot_history_binding']={'global_bar_open_times_ms':[origin-m.DAY,origin,later]}
        local=row(bsu_index=0,structure={'events':[dict(index=1,kind='L',confirms_level=True)]})
        global_row=row(bsu_index=1,structure={'events':[dict(index=2,kind='L',confirms_level=True)]})
        source=snap(row(),nearby=[global_row]);source.update(closed_D1_count=3,last_closed_D1_open=later,
            all_levels=[local],all_levels_index_offset=1)
        r=m.evaluate(snap(),source,registry=reg)
        c=r['after']['negative_confirmation_links'][0]
        self.assertTrue(c['exact_forbidden_link_reused'])
        self.assertEqual(c['definite_reuse_evidence'][0]['contacts'][0]['date'],'2025-08-30')

    def test_unmentioned_candidate_is_not_negative(self):
        r=m.evaluate(snap(),snap(row(75000.,'2026-01-01')),registry=registry())
        self.assertEqual(r['critical_review_count'],0)
        self.assertTrue(r['after']['unmentioned_candidates_not_labeled_negative'])
        self.assertIsNone(r['automatic_quality_score'])

    def test_no_input_mutation_and_repeat_deterministic(self):
        reg=registry();before=snap();after=snap(row());frozen=deepcopy((reg,before,after))
        a=m.evaluate(before,after,registry=reg);b=m.evaluate(before,after,registry=reg)
        self.assertEqual(a,b);self.assertEqual((reg,before,after),frozen)

    def test_added_contact_coverage_alone_not_counted_as_algorithm_change(self):
        before=snap(row());after=deepcopy(before)
        after['all_levels']=[row(structure={'events':[]})]
        r=m.evaluate(before,after,registry=registry())
        self.assertEqual(r['all_candidate_changes'],[])

    def test_cutoff_market_duplicate_and_bad_identity_fail(self):
        for bad in [dict(snap(row()),as_of_ms=1),dict(snap(row()),scope={'symbol':'ETHUSDT'}),
                    snap(row(),row()),snap(row(price=float('nan'))),snap(dict(price=100,bsu_time='2025-01-01T00:00:00',decision='kept'))]:
            reg=registry();reg['instrument']={'symbol':'BTCUSDT'}
            with self.assertRaises(ValueError):m.evaluate(snap(),bad,registry=reg)

    def test_supersession_must_be_explicit_consistent_graph(self):
        reg=registry();reg['records'][2]['status']='active'
        with self.assertRaises(ValueError):m.evaluate(snap(),snap(),registry=reg)

    def test_price_tolerance_inclusive_decimal_diagnostic_only(self):
        self.assertTrue(m.near(100.2,100.,.002))
        self.assertFalse(m.near(100.2000001,100.,.002))
        self.assertNotEqual(m.identity(row(100.2)),m.identity(row(100.)))

    def test_real_registry_author_counts_and_critical_distinction(self):
        reg=m.load_registry()
        self.assertEqual(reg['counts'],{'positive_manual_line':19,'negative_robot_origin':20,'negative_confirmation_link':20})
        byid={r['id']:r for r in reg['records']}
        self.assertEqual(byid['LEVEL-J0097']['status'],'superseded')
        self.assertEqual(byid['M14']['source_event_id'],'LEVEL-J0246')
        self.assertEqual(byid['M14']['required_origin_dates'],['2025-08-29'])
        self.assertEqual(byid['LEVEL-J0240']['origin_date'],'2025-05-27')


if __name__=='__main__':unittest.main(verbosity=2)
