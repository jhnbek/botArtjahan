"""Bounded checks of experiment B; no target-price hints in detection."""
from pathlib import Path
from unittest.mock import patch
import importlib
import importlib.util
import json
import sys
import unittest

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p / 'knowledge_bot').is_dir())
SOURCE = STAGE.parent / 'btc_levels_resume_20261009/candidate'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))


def load_package(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path / '__init__.py',
            submodule_search_locations=[str(path)])
        package = importlib.util.module_from_spec(spec)
        sys.modules[name] = package
        spec.loader.exec_module(package)
    return (importlib.import_module(name + '.engine.level_discovery'),
            importlib.import_module(name + '.engine.level_structure'))


old_d, old_s = load_package('_merge_test_frozen', SOURCE)
new_d, new_s = load_package('_merge_test_candidate', STAGE / 'merge_candidate')


class DeferredMergeTests(unittest.TestCase):
    def test_nearby_strong_profiles_both_reach_channel_analysis(self):
        # Two independently strong nearby prices and one weak price. A merge
        # at this stage must not erase either of the two strong candidates.
        bar = new_d.Bar(86400000, 100., 101., 100., 100.5, 0.)
        observed = []
        def profile(bars, price, index, kind, params, atrs):
            return dict(price=price, bsu_time='fixture', bsu_index=index,
                strong=True, exact_price_contact_count=1,
                events=[dict(confirms_level=True, price=price, index=index, kind=kind)])
        def channels(bars, profiles, params, atrs):
            observed.extend(x['price'] for x in profiles)
        with patch.object(new_s, 'atr_series', return_value=[10.]), \
             patch.object(new_s, 'level_profile', side_effect=profile), \
             patch.object(new_s, 'profile_priority', side_effect=lambda x: x['price']), \
             patch.object(new_s, 'same_price_zone', return_value=True), \
             patch.object(new_s, 'attach_channels', side_effect=channels):
            profiles = new_s.discover_strong_levels([bar])
        self.assertEqual([x['price'] for x in profiles], [100., 101.])
        self.assertEqual(observed, [100., 101.])
        self.assertTrue(all(len(x['price_selection']['alternatives']) == 2 for x in profiles))

    def test_weak_profile_is_still_excluded_before_working_quality(self):
        bar = new_d.Bar(86400000, 100., 101., 100., 100.5, 0.)
        def profile(bars, price, index, kind, params, atrs):
            return dict(price=price, strong=False,
                events=[dict(confirms_level=True, price=price, index=index, kind=kind)])
        with patch.object(new_s, 'atr_series', return_value=[10.]), \
             patch.object(new_s, 'level_profile', side_effect=profile), \
             patch.object(new_s, 'attach_channels') as channels:
            profiles = new_s.discover_strong_levels([bar])
        self.assertEqual(profiles, [])
        self.assertEqual(channels.call_args.args[1], [])

    def test_original_inflection_context_and_working_rules_are_byte_identical(self):
        for path in ('engine/level_discovery.py', 'engine/level_selection.py',
                     'engine/level_origin_context.py', 'engine/level_evidence_strength.py',
                     'author_scale.py', 'pn.py', 'snapshot.py'):
            self.assertEqual((SOURCE/path).read_bytes(), (STAGE/'merge_candidate'/path).read_bytes(), path)

    def test_full_closed_history_inflection_anchors_unchanged(self):
        data = json.loads((STAGE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json').read_text('utf-8'))
        baseline = json.loads((SOURCE/'PN_snapshot.json').read_text('utf-8'))
        rows = [r for r in data['bars'] if r['open_time_ms']+86400000 <= baseline['as_of_ms']]
        def bars(module):
            return [module.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.) for r in rows]
        before = old_d.inflection_anchors(bars(old_d), old_d.DiscoveryParams())
        after = new_d.inflection_anchors(bars(new_d), new_d.DiscoveryParams())
        self.assertTrue(before)
        self.assertEqual(after, before)

    def test_retained_candidates_still_pass_independent_working_quality(self):
        snapshot = json.loads((STAGE/'merge_experiment/snapshot.json').read_text('utf-8'))
        preselection = json.loads((STAGE/'merge_experiment/preselection.json').read_text('utf-8'))
        keys = {(x['price'], x['bsu_time']) for x in preselection}
        audit = snapshot['selection_audit']
        self.assertEqual({(x['price'], x['bsu_time']) for x in audit}, keys)
        self.assertTrue(any(x['decision']=='kept' for x in audit))
        self.assertTrue(any(x['decision']=='rejected' and x['reasons'] != ['too_close_to_stronger_level'] for x in audit))
        self.assertTrue(any(x['reasons']==['too_close_to_stronger_level'] for x in audit))
        self.assertTrue(all(x['price'] in {y['price'] for y in audit if y['decision']=='kept'}
            for x in snapshot['levels']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
