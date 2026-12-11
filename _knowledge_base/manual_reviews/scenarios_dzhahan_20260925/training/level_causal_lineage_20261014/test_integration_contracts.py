"""Boundary contracts between the new lineage and existing level consumers."""
from pathlib import Path
import importlib
import sys
import unittest

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(OUT),str(ROOT)]


class IntegrationContracts(unittest.TestCase):
    def test_two_bar_entry_keeps_nonpiercing_return_without_excluding_its_wick(self):
        for name in ['confirmed_PN_candidate','lineage_candidate']:
            with self.subTest(package=name):
                module=importlib.import_module(name+'.engine.level_discovery')
                bars=[module.Bar(i*86400000,99,103,98,101,0) for i in range(3)]
                event=dict(role='false_breakout_two_bar',kind='H',indices=[1],
                    participating_indices=[1,2],known_index=2,known_time='1970-01-03T00:00:00Z',
                    context_source='research_causally_retained_PN_subset',
                    protected_origin_price=100,protected_origin_time='1970-01-01T00:00:00Z',
                    origin_status='locally_verified_PN_subset_not_global_level_proof')
                result=module.entry_event_records(bars,102,[event])[0]
                self.assertEqual(result['bar_count'],2)
                self.assertEqual([r['index'] for r in result['bars']],[1,2])
                self.assertEqual(event['indices'],[1])
                self.assertEqual(result['level_price'],100)
                self.assertEqual(result['candidate_level_price'],102)
                self.assertEqual(result['context_source'],event['context_source'])
                self.assertEqual(result['protected_origin_time'],event['protected_origin_time'])

    def test_lineage_provenance_indices_rebase_once_and_timestamps_stay_unchanged(self):
        module=importlib.import_module('lineage_candidate.engine.level_history')
        original=dict(PN_route_known_index=139,index=109,participating_indices=[141,142],
                      event_indices=[141,142],known_at_ms=1754956800000,
                      lineage_node_id='PN:109:H:opaque-local-identifier')
        result=module.rebase_bar_indices(original,152)
        self.assertEqual(result['PN_route_known_index'],291)
        self.assertEqual(result['index'],261)
        self.assertEqual(result['participating_indices'],[293,294])
        self.assertEqual(result['event_indices'],[293,294])
        self.assertEqual(result['known_at_ms'],original['known_at_ms'])
        self.assertEqual(result['lineage_node_id'],original['lineage_node_id'])
        self.assertEqual(original['index'],109)

    def test_legacy_entry_without_participants_keeps_previous_behavior(self):
        module=importlib.import_module('lineage_candidate.engine.level_discovery')
        bars=[module.Bar(0,99,103,98,99,0)]
        event=dict(role='false_breakout',kind='H',indices=[0],known_index=0,
                   known_time='1970-01-01T00:00:00Z')
        result=module.entry_event_records(bars,100,[event])[0]
        self.assertEqual(result['bar_count'],1)
        self.assertNotIn('context_source',result)
        self.assertEqual(result['level_price'],100)


if __name__=='__main__': unittest.main(verbosity=2)
