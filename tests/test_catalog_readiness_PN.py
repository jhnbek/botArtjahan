"""Saved PN-held proofs: display validation only, no market/discovery replay."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'knowledge_bot'))
from catalog_readiness import DAY, PN_HELD_SCHEMA, classify_catalog_entry_readiness
from catalog_data import TRAINING_REL, load_catalog_review

T=ROOT/TRAINING_REL
STAGE=T/'held_PN_catalog_20261030'

def read(path):return json.loads(path.read_text('utf-8-sig'))

class PNReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current=read(STAGE/'result/snapshot.json')
        cls.december=read(STAGE/'prefix_replay/dec18/snapshot.json')

    def sample(self, snapshot=None):
        snapshot=deepcopy(self.december if snapshot is None else snapshot)
        records=snapshot['formation_catalog']['proved_formation_records']
        record=next(r for r in records if r['certificate']['schema']==PN_HELD_SCHEMA and
                    (r['price']==85211.1 if snapshot['closed_D1_count']==422 else True))
        return snapshot,record,record['certificate']

    def check(self,snapshot,record,status='pending_working_quality',asof=None):
        result=classify_catalog_entry_readiness(snapshot,record,
            as_of_ms=snapshot['as_of_ms'] if asof is None else asof)
        self.assertEqual(result['status'],status,result)
        for key in ('entry_allowed','automatic_orders_allowed','strategy_validation_accepted','strategy_validator_connected'):
            self.assertIs(result[key],False)
        self.assertIn('closed_H1_or_strategy_required_execution_bars',result['missing_inputs'])
        return result

    def poison(self,change,status='unknown_invalid_evidence',snapshot=None):
        s,r,c=self.sample(snapshot);change(s,r,c);self.check(s,r,status)

    def test_current_and_historical_proofs_stay_pending_quality(self):
        for snapshot in (self.current,self.december):
            for record in snapshot['formation_catalog']['proved_formation_records']:
                if record['certificate']['schema']==PN_HELD_SCHEMA:
                    with self.subTest(price=record['price'],closed=snapshot['closed_D1_count']):
                        result=self.check(snapshot,record)
                        self.assertEqual(result['evidence_clock']['evidence_known_at_ms'],record['certificate']['known_at_ms'])

    def test_seed_basis_none_is_valid_with_separate_proved_held_pair(self):
        s,r,c=self.sample()
        self.assertIsNone(c['stopping_contexts'][0]['basis'])
        self.assertTrue(c['stopping_contexts'][0]['continuation_context'])
        self.assertEqual(c['independent_held_limit_basis']['limit_pair']['indices'],[420,421])
        self.check(s,r)

    def test_own_chop_changes_wait_status_without_entry(self):
        self.poison(lambda s,r,c:(r.update(observed_current_chop=True),c.update(observed_current_chop=True)),
                    'wait_own_chop')

    def test_chop_record_certificate_mismatch_rejected(self):
        self.poison(lambda s,r,c:r.update(observed_current_chop=True))

    def test_held_pair_needs_native_stopping_evidence(self):
        for updates in ({'basis':None},{'basis':'rejection_tail'},{'formation_chop':[420,421]},{'formation_chop':None},
                        {'continuation_context':{'reason':'continuation'}},{'hold_indices':[398,420]}):
            with self.subTest(updates=updates):
                self.poison(lambda s,r,c:c['stopping_contexts'][1].update(updates))

    def test_group_or_basis_cannot_drop_members(self):
        for change in (lambda c:c['ordinary_contacts'].pop(),lambda c:c['stopping_contexts'].pop(),
                       lambda c:c['formation_group']['indices'].pop(),
                       lambda c:c['independent_held_limit_basis']['indices'].pop()):
            with self.subTest(change=change):self.poison(lambda s,r,c:change(c))

    def test_pair_metadata_must_match_group_and_native_route(self):
        for change in (lambda c:c['formation_group'].update(limit_pairs=None),
                       lambda c:c['formation_group'].update(limit_pairs=[]),
                       lambda c:c['independent_held_limit_basis']['limit_pair'].update(indices=[398,420]),
                       lambda c:c['independent_held_limit_basis'].update(basis='invented',fabricated_fast_reaction=True)):
            with self.subTest(change=change):self.poison(lambda s,r,c:change(c))

    def test_future_clocks_are_blocked(self):
        for change in (lambda s,c:c.update(known_index=s['closed_D1_count']),
                       lambda s,c:c.update(known_at_ms=s['as_of_ms']+DAY),
                       lambda s,c:c['stopping_contexts'][1].update(known_index=s['closed_D1_count']),
                       lambda s,c:c['foreign_context_evidence'][0].update(origin_known_index=s['closed_D1_count'])):
            with self.subTest(change=change):self.poison(lambda s,r,c:change(s,c),'blocked_future_evidence')

    def test_formation_not_backdated_before_last_contact(self):
        self.poison(lambda s,r,c:c.update(known_index=420,known_at_ms=c['known_at_ms']-DAY))

    def test_snapshot_time_cannot_be_reused_as_current(self):
        s,r,c=self.sample();self.check(s,r,'unknown_stale_snapshot',s['as_of_ms']+1)
        self.check(s,r,'blocked_future_evidence',s['as_of_ms']-1)

    def test_record_must_be_uniquely_bound(self):
        s,r,c=self.sample();unbound=deepcopy(r);unbound['record_id']='not-in-snapshot'
        self.check(s,unbound,'unknown_invalid_evidence')
        s['formation_catalog']['proved_formation_records'].append(deepcopy(r))
        self.check(s,r,'unknown_invalid_evidence')

    def test_ordinary_members_cannot_be_LP_or_entry_context(self):
        for updates in ({'role':'false_breakout'},{'role':'chop'},{'entry_context_only':True}):
            with self.subTest(updates=updates):self.poison(lambda s,r,c:c['ordinary_contacts'][0].update(updates))

    def test_owner_schema_role_and_clock_must_match(self):
        for updates in ({'role':'false_breakout'},{'context_source':'prior_origin'},
                        {'origin_known_index':398},{'known_index':399},
                        {'origin_known_at_ms':1},{'event_indices':[398,399]},
                        {'positive_strength_contribution':True},{'confirms_level':True},{'entry_context_only':True}):
            with self.subTest(updates=updates):self.poison(lambda s,r,c:c['foreign_context_evidence'][0].update(updates))

    def test_missing_owner_or_suppressed_contact_rejected(self):
        self.poison(lambda s,r,c:c.update(foreign_context_evidence=[]))
        self.poison(lambda s,r,c:c['foreign_context_evidence'][0].update(suppressed_contacts=[]))

    def test_malformed_times_are_invalid_not_exceptions(self):
        for value in (None,False,'not a date','2025-11-24T00:00:00'):
            with self.subTest(time=value):self.poison(lambda s,r,c:c['foreign_context_evidence'][0].update(time=value))

    def test_nonzero_offset_counts_do_not_double_rebase(self):
        s,r,c=self.sample(self.current)
        self.assertEqual(s['formation_catalog']['local_window_offset'],152)
        self.check(s,r)
        for key in ('closed_count','owner_closed_counts','authoritative_full_owner_closed_counts'):
            def change(s,r,c):
                x=c['prefix_checks'][key]
                c['prefix_checks'][key]=[v+152 for v in x] if isinstance(x,list) else x+152
            with self.subTest(field=key):self.poison(change,snapshot=self.current)

    def test_producer_attestation_and_coordinate_namespace_required(self):
        for key in ('exact_native_owner_replay','all_current_owners_checked','scoped_native_group_reproduced'):
            with self.subTest(key=key):self.poison(lambda s,r,c:c['prefix_checks'].update({key:False}))
        self.poison(lambda s,r,c:c.update(index_coordinates='local_discovery_window'))
        self.poison(lambda s,r,c:c['prefix_checks'].update(count_coordinates='global_counts'))

    def test_prewindow_parent_is_explicitly_outside_current_producer_scope(self):
        # Real closed Dec18 evidence, altered window/count metadata only.
        # This is an adverse coordinate fixture, not a new native certificate:
        # the current producer would not project parent126 into window127.
        s,r,c=self.sample();offset=127
        self.assertTrue(all(i>=offset for i in c['formation_group']['indices']))
        self.assertEqual(c['foreign_context_evidence'][0]['origin_index'],126)
        s['formation_catalog']['local_window_offset']=offset
        c['prefix_checks']['closed_count']-=offset
        c['prefix_checks']['owner_closed_counts']=[v-offset for v in c['prefix_checks']['owner_closed_counts']]
        result=self.check(s,r,'unknown_invalid_evidence')
        self.assertIn('origin_index_outside_supported_catalog_window',result['reason_codes'])

    def test_reaction_value_and_clock_not_fabricated(self):
        for updates in ({'ordinary_reaction_atr':float('nan')},{'ordinary_reaction_atr':0},
                        {'LP_positive_gain_excluded':-1},{'known_index':422}):
            with self.subTest(updates=updates):
                self.poison(lambda s,r,c:c['independent_held_limit_basis']['ordinary_departure'].update(updates),
                    'blocked_future_evidence' if updates.get('known_index')==422 else 'unknown_invalid_evidence')

    def test_permissions_or_assigned_author_BSU_are_not_accepted(self):
        for key in ('automatic_orders_allowed','working_selection_authorized','strength_change_authorized','entry_eligibility_evaluated'):
            with self.subTest(permission=key):self.poison(lambda s,r,c:r.update({key:True}))
        self.poison(lambda s,r,c:c['technical_price_endpoint'].update(author_BSU_assignment=True))

    def test_fake_strategy_or_H1_flags_cannot_authorize(self):
        s,r,c=self.sample();r.update(strategy_validation={'entry_allowed':True},H1_valid=True,daily_scenario_valid=True)
        self.check(s,r)

    def test_inputs_are_not_mutated(self):
        s,r,c=self.sample();before=deepcopy(s);self.check(s,r);self.assertEqual(s,before)


class PNDisplayLoaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
        cls.current=read(STAGE/'result/snapshot.json')
        cls.december=read(STAGE/'prefix_replay/dec18/snapshot.json')

    def view(self,snapshot,market=None):
        with TemporaryDirectory(prefix='catalog-PN-display-') as tmp:
            root=Path(tmp);folder=root/TRAINING_REL/'fixture';folder.mkdir(parents=True)
            bindings={}
            for name,value in [('snapshot',snapshot),('market',self.market if market is None else market)]:
                path=folder/(name+'.json');path.write_text(json.dumps(value),encoding='utf-8')
                bindings[name]={'path':path.relative_to(root).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
            manifest=folder/'manifest.json'
            manifest.write_text(json.dumps(dict(schema='saved_formation_catalog_display_v1',**bindings,
                scope=self.market['scope'],as_of_ms=snapshot['as_of_ms'])),encoding='utf-8')
            return load_catalog_review(root=root,manifest_path=manifest)

    def test_current_archive_displays_both_proofs_and_no_pending(self):
        view=self.view(self.current)
        self.assertEqual(len(view['rows']),21)
        self.assertEqual(sum(r['group']=='working' for r in view['rows']),19)
        self.assertEqual(sorted(r['price'] for r in view['rows'] if r['group']=='formation'),[79423.5,109453.4])
        self.assertEqual(view['pending_candidate_count'],133)
        self.assertTrue(all(r['readiness']['entry_allowed'] is False for r in view['rows']))

    def test_Dec18_archive_displays_group_without_strong_single_origin(self):
        view=self.view(self.december)
        row=next(r for r in view['rows'] if r['group']=='formation' and r['price']==85211.1)
        self.assertEqual([c['index'] for c in row['contacts']],[398,420,421])
        self.assertEqual(row['known_at_ms'],1766016000000)
        self.assertEqual(row['readiness']['status'],'pending_working_quality')

    def test_owner_OHLC_tampering_fails_even_with_new_snapshot_hash(self):
        for which in ('parent','suppressed','ordinary'):
            s=deepcopy(self.december);c=next(r['certificate'] for r in s['formation_catalog']['proved_formation_records'] if r['price']==85211.1)
            if which=='parent':c['foreign_context_evidence'][0]['origin_price']+=.01
            elif which=='suppressed':c['foreign_context_evidence'][0]['suppressed_contacts'][0]['price']+=.01
            else:c['ordinary_contacts'][0]['price']+=.01
            with self.subTest(which=which),self.assertRaises(ValueError):self.view(s)

    def test_malformed_owner_time_rejected_as_invalid_archive(self):
        s=deepcopy(self.december);c=s['formation_catalog']['proved_formation_records'][0]['certificate']
        c['foreign_context_evidence'][0]['origin_time']=None
        with self.assertRaises(ValueError):self.view(s)

    def test_pending_proposal_not_rendered_as_a_formation(self):
        s=deepcopy(self.december);s['formation_catalog']['pending_candidates'].append({'price':123.0})
        view=self.view(s)
        self.assertFalse(any(r['price']==123.0 for r in view['rows']))
        self.assertEqual(view['pending_candidate_count'],136)


if __name__=='__main__':unittest.main()
