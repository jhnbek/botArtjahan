"""Bounded regression on saved ordinary-origin evidence; no level discovery rerun."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

OUT = Path(__file__).resolve().parents[1]
T = OUT.parent
ROOT = T.parents[3]
PREVIOUS = T / 'PN_history_resume_20261016'
Q = T / 'level_chop_context_20261014'
sys.path[:0] = [str(ROOT), str(Q)]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path / '__init__.py',
        submodule_search_locations=[str(path)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return (importlib.import_module(name + '.engine.level_discovery'),
            importlib.import_module(name + '.engine.level_selection'),
            importlib.import_module(name + '.engine.level_history'))


OLD = load('_own_origin_strength_old', PREVIOUS / 'mirror_candidate')
NEW = load('_own_origin_strength_new', OUT / 'candidate')
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
BARS = json.loads(RAW.read_text(encoding='utf-8'))['bars'][152:]
PRE = json.loads((PREVIOUS / 'mirror_result/preselection.json').read_text(encoding='utf-8'))
AUDIT = json.loads((PREVIOUS / 'mirror_result/snapshot.json').read_text(encoding='utf-8'))['selection_audit']
FOCUS = (107432.6, 108955.5, 111950.0)
SOURCE = {x['price']: x for x in PRE if x['price'] in FOCUS}
SOURCE_AUDIT = {x['price']: x for x in AUDIT if x['price'] in FOCUS}
OBSERVATIONS = {}


def select(package, *, prices=FOCUS, own_evidence=True, future=False, rejected=False,
           forbidden_origin=False):
    d, selection, history = package
    bars = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.) for r in BARS]
    witnesses = [history.rebase_bar_indices(deepcopy(r['own_current_leg_evidence']), -152)
                 for r in SOURCE_AUDIT.values() if r.get('own_current_leg_evidence')]
    if future:
        for witness in witnesses:
            witness['confirmation_index'] = len(bars)
    params = d.DiscoveryParams(own_current_leg_evidence=tuple(witnesses) if own_evidence else (),
        excluded_level_prices=(107432.6,) if rejected else ())
    levels = [d.Level(**deepcopy(SOURCE[p])) for p in prices]
    if forbidden_origin:
        level = next(x for x in levels if x.price == 107432.6)
        for event in level.structure['events']:
            if event['index'] == level.bsu_index:
                event['confirms_level'] = False
                event['entry_context_only'] = True
    audit = []
    selection.select_working_levels(bars, levels, params, audit=audit)
    return {r['price']: r for r in audit}


class OwnOriginStrengthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = select(OLD, prices=FOCUS[:2])
        cls.new = select(NEW, prices=FOCUS[:2])

    def test_real_comparison_and_admission_unchanged(self):
        before, after = self.old[107432.6], self.new[107432.6]
        self.assertEqual(before['decision'], 'rejected')
        self.assertEqual(self.old[108955.5]['decision'], 'kept')
        self.assertEqual(after['decision'], 'kept')
        self.assertEqual(self.new[108955.5]['decision'], 'rejected')
        self.assertEqual(after['origin_evidence_before_current_leg'], before['origin_evidence'])
        self.assertAlmostEqual(after['ordinary_strength_before_current_leg'],
                               before['ordinary_strength_before_current_leg'], places=12)
        self.assertGreater(after['strength_score'], self.new[108955.5]['strength_score'])
        self.assertEqual(after['reaction_episodes'], before['reaction_episodes'])
        self.assertEqual(after['origin_evidence']['own_reactions'], [])
        OBSERVATIONS['real_comparison'] = {str(p): {'old_score': self.old[p]['strength_score'],
            'new_score': self.new[p]['strength_score'], 'old_decision': self.old[p]['decision'],
            'new_decision': self.new[p]['decision']} for p in FOCUS[:2]}

    def test_own_body_is_known_only_when_validated_role_is_known(self):
        row = self.new[107432.6]
        origin = row['bsu_index']
        body = next(e for e in row['origin_evidence']['body_strength_evidence'] if e['index'] == origin)
        witness = row['own_current_leg_evidence']
        self.assertEqual(body['sources'], ['price_origin'])
        self.assertEqual(body['known_index'], witness['confirmation_index'])
        self.assertGreater(body['known_index'], origin)
        self.assertTrue(row['origin_evidence']['original_foundation_valid'])
        self.assertFalse(row['origin_evidence_before_current_leg']['original_foundation_valid'])
        self.assertAlmostEqual(body['weight'], row['own_role_origin_strength_delta'], places=12)
        OBSERVATIONS['own_body'] = body

    def test_future_or_missing_role_cannot_supply_strength(self):
        no_role = select(NEW, own_evidence=False)
        future = select(NEW, future=True)
        old_future = select(OLD, future=True)
        for price in FOCUS:
            self.assertEqual(future[price], no_role[price])
            self.assertEqual(future[price], old_future[price])
        self.assertNotIn('own_current_leg_evidence', future[107432.6])

    def test_rejected_origin_not_rescued_by_own_role(self):
        old, new = select(OLD, rejected=True), select(NEW, rejected=True)
        self.assertEqual(old[107432.6], new[107432.6])
        self.assertIn('explicit_user_rejection', new[107432.6]['reasons'])
        self.assertNotIn('own_current_leg_evidence', new[107432.6])

    def test_forbidden_LP_origin_cannot_receive_body_credit(self):
        row = select(NEW, forbidden_origin=True)[107432.6]
        self.assertIn('weak_price_origin', row['reasons'])
        self.assertNotIn('own_current_leg_evidence', row)
        self.assertFalse(any(e['index'] == row['bsu_index']
            for e in row['origin_evidence']['body_strength_evidence']))

    def test_existing_own_foundation_is_not_counted_twice(self):
        old, new = select(OLD, prices=(111950.,))[111950.], select(NEW, prices=(111950.,))[111950.]
        self.assertTrue(old['origin_evidence']['original_foundation_valid'])
        self.assertEqual(old['strength_score'], new['strength_score'])
        self.assertEqual(old['origin_evidence']['body_strength_score'],
                         new['origin_evidence']['body_strength_score'])
        self.assertEqual(old['origin_evidence']['own_reactions'],
                         new['origin_evidence']['own_reactions'])
        before_body = old['origin_evidence']['body_strength_evidence']
        after_body = new['origin_evidence']['body_strength_evidence']
        self.assertEqual(len(before_body), len(after_body))
        for before, after in zip(before_body, after_body):
            self.assertEqual({k: v for k, v in before.items() if k != 'known_index'},
                             {k: v for k, v in after.items() if k != 'known_index'})
            expected = (min(before['known_index'], new['own_current_leg_evidence']['confirmation_index'])
                        if before['index'] == new['bsu_index'] else before['known_index'])
            self.assertEqual(after['known_index'], expected)
        self.assertEqual(new['own_role_origin_strength_delta'], 0.)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(OwnOriginStrengthTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {'tests_run': result.testsRun, 'successful': result.wasSuccessful(),
        'failures': len(result.failures), 'errors': len(result.errors),
        'scope': 'Saved historical fixture and existing selector; not a full discovery or profitability test.',
        'observations': OBSERVATIONS,
        'source_sha256': {str(p.relative_to(ROOT)).replace('\\', '/'):
            hashlib.sha256(p.read_bytes()).hexdigest() for p in [RAW,
            PREVIOUS / 'mirror_result/preselection.json', PREVIOUS / 'mirror_result/snapshot.json',
            OUT / 'candidate/engine/level_selection.py']}}
    (Path(__file__).parent / 'test_result.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)
