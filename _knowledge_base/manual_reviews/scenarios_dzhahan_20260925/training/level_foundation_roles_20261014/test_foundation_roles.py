from copy import deepcopy
from pathlib import Path
import json
import sys
import unittest

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N=OUT.parent/'level_revision_20261013'
sys.path[:0]=[str(OUT),str(N),str(ROOT)]
from foundation_roles import describe_origin, DAY
from qualified_candidate.engine.level_discovery import Bar


def read(p):return json.loads(p.read_text('utf8'))


def fixture(kind='H', lp=False):
    bars=[Bar(DAY*(20000+j),100,101,99,100,0) for j in range(30)]
    bars[-1]=Bar(bars[-1].open_time,100,105,98,101,0)
    price=105 if kind=='H' else 98
    stamp='2024-11-02T00:00:00+00:00'
    own=dict(index=29,kind=kind,price=price,confirms_level=not lp,role='false_breakout' if lp else 'touch',
             known_index=29,entry_context_only=lp)
    profile=dict(kind=kind,bsu_index=29,events=[own],mirror_pair=None)
    level=dict(bsu_index=29,price=price,bsu_time=stamp,inflection_check={})
    detail=dict(bsu_index=29,price=price,bsu_time=stamp,stopping_contacts=[],
                origin_evidence=dict(own_reactions=[],dense_group=None),decision='rejected',
                reasons=['no_fast_strong_reaction'],strength_score=0)
    return bars,level,profile,detail


class FoundationRolesTests(unittest.TestCase):
    def test_both_PN_ends_have_class_without_directional_body_condition(self):
        for kind in ['H','L']:
            row=describe_origin(*fixture(kind))
            self.assertTrue(row['own_bar']['PN']['confirmed'])
            self.assertTrue(row['own_bar']['PN']['structural_role_allowed_by_current_event_geometry'])
            self.assertEqual(row['own_bar']['ordinary_reaction_count'],0)
            self.assertEqual(row['working_selection']['decision'],'rejected')

    def test_PN_class_does_not_turn_false_breakout_wick_into_foundation(self):
        row=describe_origin(*fixture(lp=True))
        self.assertTrue(row['own_bar']['PN']['confirmed'])
        self.assertFalse(row['own_bar']['PN']['structural_role_allowed_by_current_event_geometry'])
        self.assertFalse(row['own_bar']['ordinary_wick'])

    def test_teacher_flags_and_working_score_cannot_change_typed_facts(self):
        args=list(fixture());before=describe_origin(*args)
        args=deepcopy(args);args[1]['author_accepted']=True
        args[3].update(decision='kept',strength_score=1e9,reasons=[])
        after=describe_origin(*args)
        before.pop('working_selection');after.pop('working_selection')
        self.assertEqual(before,after)

    def test_wrong_identity_and_offset_fail_closed(self):
        args=list(fixture());args[3]=dict(args[3],price=106)
        with self.assertRaisesRegex(ValueError,'identity'):describe_origin(*args)
        with self.assertRaisesRegex(ValueError,'index_frame'):describe_origin(*fixture(),audit_index_offset=10)

    def test_confirmation_in_future_is_not_accepted(self):
        args=list(fixture());args[2]=deepcopy(args[2])
        args[2]['events'].append(dict(index=28,kind='H',price=101,confirms_level=True,known_index=30))
        with self.assertRaisesRegex(ValueError,'outside_closed_prefix'):describe_origin(*args)

    def test_mirror_membership_does_not_reassign_origin(self):
        args=list(fixture());args[2]=deepcopy(args[2])
        args[2]['events'] += [dict(index=20,kind='H',price=101,confirms_level=True,known_index=20),
                             dict(index=25,kind='L',price=99,confirms_level=True,known_index=25)]
        args[2]['mirror_pair']=[20,25]
        row=describe_origin(*args)
        self.assertFalse(row['foundation_type_observations']['mirror']['origin_is_participant'])
        self.assertEqual(row['origin']['index'],29)

    def test_ledger_all_observations_closed_no_manual_labels(self):
        ledger=read(OUT/'foundation_ledger.json')
        self.assertEqual(len(ledger['records']),853)
        self.assertTrue(ledger['exact_detector_replay'])
        self.assertFalse(ledger['author_labels_used'])
        for row in ledger['records']:
            cutoff=row['as_of_closed_ms']
            self.assertLessEqual(row['own_bar']['PN']['known_at_ms'],cutoff)
            for contact in row['historical_confirmations']:
                self.assertLessEqual(contact['known_at_ms'],cutoff)
                if 'stopping_context' in contact:self.assertLessEqual(contact['stopping_context']['known_at_ms'],cutoff)
                if 'ordinary_reaction_known_at_ms' in contact:self.assertLessEqual(contact['ordinary_reaction_known_at_ms'],cutoff)

    def test_PN_ablation_preserves_original_evidence_and_all_reaction_values(self):
        before={r['price']:r for r in read(N/'qualified_experiment/snapshot.json')['selection_audit']}
        after=read(OUT/'pn_experiment/snapshot.json')['selection_audit']
        self.assertEqual(len(after),len(before))
        for r in after:
            old=before[r['price']];a=old['origin_evidence'];b=r['origin_evidence']
            self.assertEqual(a['valid'],b['original_foundation_valid'])
            self.assertEqual(b['valid'],a['valid'] or b['own_PN_endpoint'])
            self.assertEqual(old['reaction_episodes'],r['reaction_episodes'])
            for key in ['own_reactions','strength_bonus','body_strength_evidence','dense_group']:
                self.assertEqual(a[key],b[key],(r['price'],key))
            if b['own_PN_endpoint']:
                self.assertEqual(b['PN_endpoint_known_index'],r['bsu_index'])


if __name__=='__main__':unittest.main(verbosity=2)
