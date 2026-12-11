"""Saved display data validation; no discovery, network or trading pipeline."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'knowledge_bot'))
from catalog_data import DAY, TRAINING_REL, load_catalog_review

STAGE=ROOT/TRAINING_REL/'catalog_consumer_20261030'
MANIFEST=STAGE/'display_manifest.json'
SCOPE=dict(exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d',candle_timezone='UTC')


def iso(index):
    return datetime.fromtimestamp(index*DAY/1000,timezone.utc).isoformat()


def fixture_documents():
    bars=[dict(open_time_ms=i*DAY,open=o,high=h,low=low,close=c)
          for i,(o,h,low,c) in enumerate([(115,120,110,116),(100,110,95,100),
                                         (100,108,96,105),(105,110,101,109)])]
    asof=4*DAY+6*60*60*1000
    native=dict(price=120,bsu_index=0,bsu_time=iso(0),kind='H',basis_tags=['limit_level'],
        working_status='selected_by_existing_native_selector',returned_in_snapshot_levels=True,
        evaluated_at_index=3,evaluated_after_close_ms=4*DAY,
        entry_status='not_evaluated_by_catalog',entry_eligibility_evaluated=False,
        automatic_orders_allowed=False)
    cert=dict(schema='independent_ordinary_limit_group_under_delayed_foreign_chop_v1',price=110,
        technical_price_endpoint=dict(index=1,kind='H',price=110,time=iso(1),author_BSU_assignment=False),
        formation_group=dict(indices=[1,3],known_index=3,kind='H'),
        ordinary_contacts=[dict(index=i,time=iso(i),kind='H',price=110,role='touch',known_index=i) for i in (1,3)],
        stopping_contexts=[dict(index=i,kind='H',basis='rejection_tail',known_index=i) for i in (1,3)],
        foreign_context_evidence=[dict(index=1,indices=[1],time=iso(1),kind='H',role='chop',
            known_index=2,known_time=iso(2),context_source='prior_origin',origin_index=0,
            origin_time=iso(0),origin_known_index=0,origin_price=120)],
        group_known_index=3,foreign_known_index=2,known_index=3,known_at_ms=4*DAY,
        current_evaluated_at_index=3,current_evaluated_after_close_ms=4*DAY,
        prefix_checks=dict(closed_count=4,authoritative_owner_closed_counts=[3],
            scoped_native_group_reproduced=True,all_current_owners_checked=True),
        existence_proof_only=True,working_selection_authorized=False,strength_change_authorized=False)
    proof=dict(record_id='synthetic-delay-group',price=110,formation_status='independently_proved_group',
        certificate=cert,observed_current_chop=True,native_selected_same_price=False,
        entry_status='not_authorized_catalog_only',entry_eligibility_evaluated=False,
        working_selection_authorized=False,strength_change_authorized=False,automatic_orders_allowed=False)
    catalog=dict(schema='formation_catalog_v1',data_only=True,reference_only=True,partial_coverage=True,
        status='partial_catalog_available',requested_as_of_ms=asof,observed_closed_cutoff_ms=4*DAY,
        index_coordinates='original_supplied_bar_sequence',local_window_offset=0,
        native_selection_evaluated=True,native_working_records=[native],proved_formation_records=[proof],
        pending_candidates=[],automatic_orders_allowed=False,working_selection_authorized=False)
    snapshot=dict(schema='isolated_D1_level_snapshot_PNrange18_v1',as_of_ms=asof,
        closed_D1_count=4,last_closed_D1_open=3*DAY,close_time_convention='fixed_UTC_D1_open_plus_DAY',
        raw_candidates_requested=False,automatic_orders_allowed=False,formation_catalog=catalog,
        selection_audit=[dict(price=120,bsu_index=0,bsu_time=iso(0),decision='kept')])
    return snapshot,dict(scope=deepcopy(SCOPE),bars=bars)


class RealSavedCatalogTests(unittest.TestCase):
    def test_actual_twenty_display_rows_and_701_closed_bars(self):
        view=load_catalog_review(root=ROOT,manifest_path=MANIFEST)
        self.assertEqual(len(view['bars']),701)
        self.assertEqual(len(view['rows']),20)
        self.assertEqual(sum(r['group']=='working' for r in view['rows']),19)
        self.assertEqual(view['pending_candidate_count'],3)
        self.assertTrue(view['historical_review'])
        self.assertFalse(view['entry_allowed'])
        self.assertFalse(view['automatic_orders_allowed'])
        self.assertEqual(view['scope'],SCOPE)
        proof=next(r for r in view['rows'] if r['group']=='formation')
        self.assertEqual(proof['price'],79423.5)
        self.assertEqual([r['index'] for r in proof['contacts']],[467,468,547,558])
        self.assertEqual(proof['known_at_ms'],1777852800000)
        self.assertEqual(proof['readiness']['status'],'wait_own_chop')
        missing_kind=next(r for r in view['rows'] if r['price']==125849.7)
        self.assertEqual(missing_kind['contacts'][0]['kind'],'H')
        self.assertTrue(all(r['readiness']['entry_allowed'] is False for r in view['rows']))

    def test_legacy_readiness_behavior_matches_frozen_source(self):
        from catalog_readiness import classify_catalog_entry_readiness
        spec=importlib.util.spec_from_file_location('_frozen_catalog_readiness',STAGE/'entry_review/readiness.py')
        frozen=importlib.util.module_from_spec(spec);spec.loader.exec_module(frozen)
        snapshot=json.loads((ROOT/TRAINING_REL/'formation_catalog_20261029/result/snapshot.json').read_text('utf-8'))
        for field in ('native_working_records','proved_formation_records','pending_candidates'):
            for record in snapshot['formation_catalog'][field]:
                for at in (snapshot['as_of_ms']-1,snapshot['as_of_ms'],snapshot['as_of_ms']+1):
                    with self.subTest(field=field,price=record.get('price'),at=at):
                        self.assertEqual(classify_catalog_entry_readiness(snapshot,record,as_of_ms=at),
                            frozen.classify_catalog_entry_readiness(snapshot,record,as_of_ms=at))


class TemporaryCatalogFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory(prefix='catalog-data-tests-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.folder=self.root/TRAINING_REL/'fixture'
        self.folder.mkdir(parents=True)
        self.snapshot,self.market=fixture_documents()
        self.manifest_path=self.folder/'manifest.json'
        self.commit()

    def commit(self):
        bindings={}
        for name,value in [('snapshot',self.snapshot),('market',self.market)]:
            path=self.folder/(name+'.json')
            path.write_text(json.dumps(value),encoding='utf-8')
            bindings[name]=dict(path=path.relative_to(self.root).as_posix(),
                                sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        self.manifest=dict(schema='saved_formation_catalog_display_v1',**bindings,
            scope=deepcopy(SCOPE),as_of_ms=self.snapshot['as_of_ms'])
        self.save_manifest()

    def save_manifest(self):
        self.manifest_path.write_text(json.dumps(self.manifest),encoding='utf-8')

    def load(self):
        return load_catalog_review(root=self.root,manifest_path=self.manifest_path)

    def assert_rejected(self):
        with self.assertRaises(ValueError):
            self.load()

    def test_valid_fixture_preserves_wait_and_missing_strategy(self):
        view=self.load()
        self.assertEqual(len(view['bars']),4)
        self.assertEqual([r['readiness']['status'] for r in view['rows']],
                         ['wait_own_chop','pending_strategy_validation'])

    def test_hash_mismatch_each_bound_input(self):
        for name in ('snapshot','market'):
            with self.subTest(input=name):
                self.commit();self.manifest[name]['sha256']='0'*64;self.save_manifest()
                self.assert_rejected()

    def test_binding_path_cannot_escape_training_directory(self):
        for value in ('../outside.json','outside.json',str(self.root/'outside.json')):
            with self.subTest(path=value):
                self.commit();self.manifest['snapshot']['path']=value;self.save_manifest()
                self.assert_rejected()

    def test_explicit_manifest_cannot_escape_training_directory(self):
        outside=self.root/'outside.json';outside.write_bytes(self.manifest_path.read_bytes())
        with self.assertRaises(ValueError):
            load_catalog_review(root=self.root,manifest_path=outside)

    def test_manifest_scope_requires_all_exact_market_fields(self):
        for scope in ({'interval':'1d'},dict(SCOPE,symbol='ETHUSDT'),dict(SCOPE,interval='1h')):
            with self.subTest(scope=scope):
                self.commit();self.manifest['scope']=scope;self.save_manifest()
                self.assert_rejected()

    def test_changed_closed_OHLC_is_rejected_even_with_rebound_hash(self):
        for updates in ({'high':90},{'low':130},{'open':0},{'close':float('nan')},{'high':True}):
            with self.subTest(updates=updates):
                self.snapshot,self.market=fixture_documents();self.market['bars'][0].update(updates)
                self.commit();self.assert_rejected()

    def test_D1_timestamp_sequence_must_be_contiguous_and_aligned(self):
        for stamp in (DAY+1,3*DAY,0,True):
            with self.subTest(timestamp=stamp):
                self.snapshot,self.market=fixture_documents()
                self.market['bars'][1]['open_time_ms']=stamp
                self.commit();self.assert_rejected()

    def test_unclosed_OHLC_cannot_enter_display_history(self):
        self.market['bars'].append(dict(open_time_ms=4*DAY,open=None,high=None,low=None,close=None))
        self.commit()
        self.assertEqual(len(self.load()['bars']),4)

    def test_manifest_asof_must_equal_snapshot(self):
        self.manifest['as_of_ms']+=1;self.save_manifest();self.assert_rejected()

    def test_snapshot_closed_count_and_last_bar_must_match_market(self):
        for field,value in [('closed_D1_count',5),('last_closed_D1_open',2*DAY)]:
            with self.subTest(field=field):
                self.snapshot,self.market=fixture_documents();self.snapshot[field]=value
                self.commit();self.assert_rejected()

    def test_future_or_missing_proof_known_clock_is_not_displayed_as_proved(self):
        for updates in ({'known_at_ms':5*DAY},{'known_index':4},{'known_at_ms':None}):
            with self.subTest(updates=updates):
                self.snapshot,self.market=fixture_documents()
                self.snapshot['formation_catalog']['proved_formation_records'][0]['certificate'].update(updates)
                self.commit();self.assert_rejected()

    def test_stale_closed_history_is_not_current_even_if_manifest_matches(self):
        self.snapshot['as_of_ms']+=DAY
        self.snapshot['formation_catalog']['requested_as_of_ms']=self.snapshot['as_of_ms']
        self.commit();self.assert_rejected()

    def test_proof_contact_must_match_actual_wick_not_just_nearby_price(self):
        contacts=self.snapshot['formation_catalog']['proved_formation_records'][0]['certificate']['ordinary_contacts']
        contacts[0]['price']+=0.01
        self.commit();self.assert_rejected()

    def test_native_selected_reference_requires_existing_kept_audit(self):
        self.snapshot['selection_audit'][0]['decision']='rejected'
        self.commit();self.assert_rejected()

    def test_missing_native_kind_can_use_unique_exact_wick_identity_only(self):
        self.snapshot['formation_catalog']['native_working_records'][0]['kind']=None
        self.commit()
        native=next(r for r in self.load()['rows'] if r['group']=='working')
        self.assertEqual(native['contacts'][0]['kind'],'H')
        self.market['bars'][0].update(open=120,high=120,low=120,close=120)
        self.commit();self.assert_rejected()

    def test_order_permission_claim_is_not_a_display_catalog(self):
        self.snapshot['formation_catalog']['automatic_orders_allowed']=True
        self.commit();self.assert_rejected()


if __name__=='__main__':
    unittest.main()
