"""Held groups cannot acquire strength across a broken holding episode."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

STAGE=Path(__file__).resolve().parent
ROOT=next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(STAGE)]
from dense_candidate.engine.level_evidence_strength import dense_stopping_group, body_strength_evidence


def fixtures(count=5, *, mirror=False, indices=(0,4)):
    bars=[SimpleNamespace(open=101.,high=103.,low=100.,close=102.) for _ in range(count)]
    kind='L'
    if mirror:
        bars=[SimpleNamespace(open=200-b.open,high=200-b.low,low=200-b.high,close=200-b.close) for b in bars]
        kind='H'
    contacts=[dict(index=i,kind=kind,price=100.,atr=10.,confirms_level=True,known_index=i) for i in indices]
    contexts={(e['index'],kind):dict(basis='rejection_tail',known_index=e['index']) for e in contacts}
    return bars,contacts,contexts


class HeldGroupTests(unittest.TestCase):
    def test_held_group_is_mirrored_and_keeps_existing_density_formula(self):
        for mirror in (False,True):
            bars,contacts,contexts=fixtures(mirror=mirror)
            g=dense_stopping_group(contacts,contexts,100.,bars=bars)
            self.assertEqual(g['indices'],[0,4])
            self.assertEqual(g['density'],2.)
            self.assertEqual(g['known_index'],4)
            self.assertEqual(g['kind'],'H' if mirror else 'L')

    def test_either_outside_open_or_close_breaks_holding(self):
        for mirror in (False,True):
            for field in ('open','close'):
                with self.subTest(mirror=mirror,field=field):
                    bars,contacts,contexts=fixtures(mirror=mirror)
                    setattr(bars[2],field,100.01 if mirror else 99.99)
                    self.assertIsNone(dense_stopping_group(contacts,contexts,100.,bars=bars))

    def test_exact_boundary_body_does_not_break(self):
        for mirror in (False,True):
            bars,contacts,contexts=fixtures(mirror=mirror)
            bars[2].open=bars[2].close=100.
            self.assertIsNotNone(dense_stopping_group(contacts,contexts,100.,bars=bars))

    def test_LP_is_not_a_contact_even_if_another_event_claims_same_bar(self):
        for mirror in (False,True):
            bars,contacts,contexts=fixtures(mirror=mirror)
            lp=dict(index=4,indices=[4],kind='H' if mirror else 'L',entry_context_only=True)
            self.assertIsNone(dense_stopping_group(contacts,contexts,100.,bars=bars,events=[lp]))

    def test_single_and_two_bar_LP_cannot_bridge_a_held_group(self):
        for indices in ([2],[2,3]):
            bars,contacts,contexts=fixtures()
            lp=dict(index=indices[0],indices=indices,entry_context_only=True)
            self.assertIsNone(dense_stopping_group(contacts,contexts,100.,bars=bars,events=[lp]))

    def test_new_held_group_after_break_remains_available(self):
        bars,contacts,contexts=fixtures(indices=(0,3,4))
        bars[2].close=99.
        g=dense_stopping_group(contacts,contexts,100.,bars=bars)
        self.assertEqual(g['indices'],[3,4])
        self.assertEqual(g['density'],2.)

    def test_no_arbitrary_maximum_day_gap(self):
        bars,contacts,contexts=fixtures(count=101,indices=(0,100))
        self.assertEqual(dense_stopping_group(contacts,contexts,100.,bars=bars)['indices'],[0,100])

    def test_historical_mirror_sides_are_not_one_held_group(self):
        bars,contacts,contexts=fixtures()
        contacts[1]['kind']='H'
        contexts[4,'H']=contexts.pop((4,'L'))
        self.assertIsNone(dense_stopping_group(contacts,contexts,100.,bars=bars))

    def test_closed_prefix_cannot_use_future_contact(self):
        bars,contacts,contexts=fixtures()
        self.assertIsNone(dense_stopping_group(contacts,contexts,100.,bars=bars[:4]))
        self.assertEqual(dense_stopping_group(contacts,contexts,100.,bars=bars)['known_index'],4)

    def test_LP_bar_has_no_body_bonus(self):
        bars,contacts,contexts=fixtures()
        lp=dict(index=4,indices=[4],entry_context_only=True)
        records=body_strength_evidence(bars,contacts,[*contacts,lp],contexts,
            [(0,'ordinary_reaction',0),(4,'dense_group',4)])
        self.assertEqual([r['index'] for r in records],[0])

if __name__=='__main__':unittest.main(verbosity=2)
