"""Guard the boundary-label join against leakage and silent feature changes."""
from copy import deepcopy
import json
import unittest

from knowledge_bot.corrected_action_training import (
    _loads, join_current_labels, rewrite_label_bytes)
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.unified_setup_pipeline import FEATURE_NAMES


class CorrectedActionTrainingTests(unittest.TestCase):
    def setUp(self):
        self.cases = [dict(scenario_id=1, group='A', split='train', signal_d1_open_time_ms=DAY),
                      dict(scenario_id=2, group='B', split='test', signal_d1_open_time_ms=DAY)]
        self.states = []
        self.boundaries = []
        for case in self.cases:
            for offset, label in enumerate(('unlabelled', 'long')):
                cutoff = 2 * DAY + offset * HOUR
                self.states.append(dict(scenario_id=case['scenario_id'], group=case['group'],
                    split=case['split'], cutoff_ms=cutoff, label=label,
                    features={name: .1 for name in FEATURE_NAMES},
                    snapshot=dict(cutoff_ms=cutoff, closed_times=dict(
                        daily_close_time_ms=2 * DAY, hourly_close_time_ms=cutoff))))
                self.boundaries.append(dict(scenario_id=case['scenario_id'], split=case['split'],
                    cutoff_ms=cutoff, age_hours=float(offset), original_label=label,
                    label_24h=label, label_30h='wait' if offset else 'unlabelled',
                    action_24h='short', action_30h='short', setup_expiry={}))

    def join(self, **kwargs):
        return join_current_labels(self.states, self.boundaries, self.cases, **kwargs)

    def test_joins_only_current_labels_preserves_unknown_and_test_split(self):
        before = deepcopy(self.states)
        states, changes = self.join(expected_scenarios=2)
        self.assertEqual(['unlabelled', 'wait', 'unlabelled', 'wait'], [s['label'] for s in states])
        self.assertEqual(len(changes), 2)
        self.assertEqual(states[2]['split'], 'test')
        self.assertEqual(before, self.states)
        states[0]['features'][FEATURE_NAMES[0]] = 9
        self.assertEqual(self.states[0]['features'][FEATURE_NAMES[0]], .1)

    def test_byte_rewrite_preserves_every_other_token_and_crlf(self):
        source = ''.join(json.dumps(s, separators=(', ', ':  ')) + '\r\n' for s in self.states).encode()
        states, _ = self.join()
        output = rewrite_label_bytes(source, states)
        self.assertEqual(output, source.replace(b'"label":  "long"', b'"label":  "wait"'))

    def test_non_label_mutation_cannot_be_serialized(self):
        source = b''.join((json.dumps(s) + '\n').encode() for s in self.states)
        for mutate in ('feature', 'snapshot', 'cutoff', 'split'):
            states, _ = self.join()
            if mutate == 'feature':
                states[0]['features'][FEATURE_NAMES[0]] = 42
            elif mutate == 'snapshot':
                states[0]['snapshot']['extra'] = 'changed'
            elif mutate == 'cutoff':
                states[0]['cutoff_ms'] += 1
            else:
                states[0]['split'] = 'test'
            with self.subTest(mutate=mutate), self.assertRaisesRegex(ValueError, 'non_label_content_changed'):
                rewrite_label_bytes(source, states)

    def test_duplicate_unknown_and_missing_keys_rejected(self):
        initial_states, initial_boundaries = deepcopy(self.states), deepcopy(self.boundaries)
        for kind in ('duplicate_feature', 'duplicate_boundary', 'missing_boundary', 'unknown_boundary',
                     'unknown_feature', 'missing_scenario'):
            self.states, self.boundaries = deepcopy(initial_states), deepcopy(initial_boundaries)
            if kind == 'duplicate_feature':
                self.states.append(deepcopy(self.states[0]))
            elif kind == 'duplicate_boundary':
                self.boundaries.append(deepcopy(self.boundaries[0]))
            elif kind == 'missing_boundary':
                self.boundaries.pop()
            elif kind == 'unknown_boundary':
                self.boundaries[-1]['cutoff_ms'] += HOUR
            elif kind == 'unknown_feature':
                self.states[-1]['scenario_id'] = 3
            else:
                self.states, self.boundaries = self.states[:2], self.boundaries[:2]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.join()

    def test_group_and_split_conflicts_rejected(self):
        initial_states, initial_boundaries, initial_cases = deepcopy(self.states), deepcopy(self.boundaries), deepcopy(self.cases)
        for kind in ('group', 'state_split', 'boundary_split', 'cross_case_group'):
            self.states, self.boundaries, self.cases = deepcopy(initial_states), deepcopy(initial_boundaries), deepcopy(initial_cases)
            if kind == 'group':
                self.states[0]['group'] = 'B'
            elif kind == 'state_split':
                self.states[0]['split'] = 'test'
            elif kind == 'boundary_split':
                self.boundaries[0]['split'] = 'test'
            else:
                self.cases[1]['group'] = 'A'
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, 'conflict|crosses_partitions'):
                self.join()

    def test_future_or_misaligned_feature_time_rejected(self):
        initial = deepcopy(self.states)
        for kind in ('future_closed', 'snapshot', 'boundary_age'):
            self.states = deepcopy(initial)
            if kind == 'future_closed':
                self.states[0]['snapshot']['closed_times']['hourly_close_time_ms'] += HOUR
            elif kind == 'snapshot':
                self.states[0]['snapshot']['cutoff_ms'] += HOUR
            else:
                self.boundaries[0]['age_hours'] += 1
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, 'time|age_mismatch'):
                self.join()

    def test_schema_and_unknown_label_rejected(self):
        initial_states, initial_boundaries = deepcopy(self.states), deepcopy(self.boundaries)
        for kind in ('extra_state', 'missing_feature', 'future_feature', 'unknown_label', 'missing_boundary_field'):
            self.states, self.boundaries = deepcopy(initial_states), deepcopy(initial_boundaries)
            if kind == 'extra_state':
                self.states[0]['extra'] = True
            elif kind == 'missing_feature':
                self.states[0]['features'].pop(FEATURE_NAMES[0])
            elif kind == 'future_feature':
                self.states[0]['features']['future_quote'] = 1
            elif kind == 'unknown_label':
                self.boundaries[0]['label_30h'] = 'entry'
            else:
                self.boundaries[0].pop('split')
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.join()

    def test_duplicate_json_fields_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate_json_key'):
            _loads('{"scenario_id":1,"scenario_id":2}')

    def test_coverage_requirement_rejected(self):
        with self.assertRaisesRegex(ValueError, 'coverage_mismatch'):
            self.join(expected_scenarios=404)


if __name__ == '__main__':
    unittest.main()
