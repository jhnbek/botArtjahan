"""Partition and label boundaries for the joint action candidate."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import numpy as np

from knowledge_bot import train_unified_setup_candidate as training
from knowledge_bot.prepare_market_training import HOUR
from knowledge_bot.unified_setup_pipeline import CLASSES, FEATURE_NAMES


def state(scenario_id, split, label, shift=0.):
    """Small numeric fitting rows; routing is neutral in both directions."""
    values = {'wait': (0., 2.), 'short': (-2., -1.), 'long': (2., -1.)}
    x, y = values[label]
    features = dict.fromkeys(FEATURE_NAMES, 0.)
    features[FEATURE_NAMES[0]] = x+shift
    features[FEATURE_NAMES[1]] = y-shift
    cutoff = 20*HOUR
    approach = dict(first_contact=None, blocked=False, repeat_touch_armed=False,
                    qualifying_pullback=None, trigger_armed=False,
                    initial_distance_atr=None)
    confirmation = dict(confirmation_event=None, active_confirmation=None)
    snapshot = dict(cutoff_ms=cutoff, level=100., last_closed_price=100.,
                    sides={side: dict(approach=deepcopy(approach),
                                      confirmation=deepcopy(confirmation))
                           for side in ('short', 'long')})
    return dict(scenario_id=scenario_id, group=f'asset_{scenario_id}', split=split,
                cutoff_ms=cutoff, label=label, features=features, snapshot=snapshot)


def rows():
    return [state(10*part+i, split, label, .1*part)
            for part, split in enumerate(('train', 'validation', 'test'), 1)
            for i, label in enumerate(CLASSES)]


def numeric_matrix(states):
    return np.asarray([[s['features'][name] for name in FEATURE_NAMES] for s in states])


class UnifiedSetupTrainingTests(unittest.TestCase):
    def test_fit_rejects_test_or_unlabelled_rows_instead_of_relabelling_them(self):
        fitting = [s for s in rows() if s['split'] == 'train']
        for invalid in ('test', 'unlabelled'):
            bad = deepcopy(fitting)
            bad[0]['split' if invalid == 'test' else 'label'] = invalid
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, 'labelled_non_test'):
                    training.fit(bad, .1)

    def test_fit_normalization_uses_only_the_supplied_fitting_rows(self):
        fitting = [s for s in rows() if s['split'] == 'train']
        model = training.fit(fitting, .1)
        matrix = numeric_matrix(fitting)
        expected_scale = matrix.std(axis=0)
        expected_scale[expected_scale < 1e-8] = 1.
        np.testing.assert_allclose(model['mean'], matrix.mean(axis=0))
        np.testing.assert_allclose(model['scale'], expected_scale)
        self.assertEqual(model['fitting_states'], len(fitting))
        self.assertEqual(model['fitting_class_counts'], dict.fromkeys(CLASSES, 1))

    def test_test_features_and_labels_cannot_change_fit_or_validation_selection(self):
        original = rows()
        changed = deepcopy(original)
        for s in changed:
            if s['split'] == 'test':
                s['features'] = dict.fromkeys(FEATURE_NAMES, 1e12)
                s['label'] = CLASSES[(CLASSES.index(s['label'])+1) % len(CLASSES)]
        with patch.object(training, 'REGULARIZATIONS', (.1,)):
            model, report = training.train(original)
            other_model, other_report = training.train(changed)
        self.assertEqual(model, other_model)
        self.assertEqual(report, other_report)
        fitted = [s for s in original if s['split'] != 'test']
        np.testing.assert_allclose(model['mean'], numeric_matrix(fitted).mean(axis=0))
        self.assertEqual(model['fitted_scenario_ids'], sorted(s['scenario_id'] for s in fitted))
        self.assertFalse(report['selection_uses_test'])

    def test_unlabelled_history_cannot_affect_weights_normalization_or_class_counts(self):
        original = rows()
        extended = deepcopy(original)
        for known in original:
            unknown = deepcopy(known)
            unknown['cutoff_ms'] -= HOUR
            unknown['snapshot']['cutoff_ms'] -= HOUR
            unknown['label'] = 'unlabelled'
            # If these rows are accidentally fitted they must fail the finite
            # feature check, as well as visibly changing class statistics.
            unknown['features'] = dict.fromkeys(FEATURE_NAMES, float('nan'))
            extended.append(unknown)
        with patch.object(training, 'REGULARIZATIONS', (.1,)):
            expected_model, expected_report = training.train(original)
            model, report = training.train(extended)
        self.assertEqual(model, expected_model)
        self.assertEqual(report, expected_report)
        self.assertEqual(model['fitting_states'], 6)
        self.assertEqual(model['fitting_class_counts'], dict.fromkeys(CLASSES, 2))
        self.assertFalse(report['unlabelled_used_for_fit'])

    def test_unlabelled_replay_rows_are_reported_but_not_scored_as_waits(self):
        data = rows()
        fitting = [s for s in data if s['split'] != 'test']
        model = training.fit(fitting, .1)
        labelled = [s for s in data if s['split'] == 'test']
        unknown = deepcopy(labelled[0])
        unknown['label'] = 'unlabelled'
        unknown['cutoff_ms'] += HOUR
        unknown['snapshot']['cutoff_ms'] += HOUR
        expected, _ = training.evaluate(labelled, model)
        summary, details = training.evaluate(labelled+[unknown], model)
        self.assertEqual(summary, expected)
        self.assertEqual(summary['verified_waits'], 1)
        self.assertEqual(len(details), len(labelled)+1)
        self.assertEqual(details[-1]['label'], 'unlabelled')

    def test_duplicate_observations_and_instrument_split_leakage_are_rejected(self):
        original = rows()
        duplicate = original+[deepcopy(original[0])]
        leaked = deepcopy(original)
        leaked[-1]['group'] = leaked[0]['group']
        for bad, reason in ((duplicate, 'invalid_joint_state_partition'),
                            (leaked, 'joint_instrument_group_leakage')):
            with self.subTest(reason=reason):
                # Failure should occur before a potentially expensive fit.
                with patch.object(training, 'fit') as fitting:
                    with self.assertRaisesRegex(ValueError, reason):
                        training.train(bad)
                    fitting.assert_not_called()

    def test_hyperparameter_comparison_evaluates_only_validation_rows(self):
        data = rows()
        evaluated = []

        def validation_metrics(states, model):
            evaluated.append(deepcopy(states))
            # Larger regularization has worse recall even with a smaller loss:
            # the selected value must follow the declared validation priority.
            metrics = dict(macro_action_recall=.9 if model['regularization'] == .1 else .8,
                           raw_log_loss=.7 if model['regularization'] == .1 else .1)
            return metrics, []

        with patch.object(training, 'REGULARIZATIONS', (.1, 1.)):
            with patch.object(training, 'evaluate', side_effect=validation_metrics):
                with patch.object(training, 'fit', wraps=training.fit) as fitting:
                    model, report = training.train(data)
        expected_validation = [s for s in data if s['split'] == 'validation']
        self.assertEqual(evaluated, [expected_validation, expected_validation])
        self.assertEqual(report['selected_regularization'], .1)
        self.assertEqual(model['regularization'], .1)
        self.assertEqual(len(fitting.call_args_list), 3)
        for call in fitting.call_args_list[:-1]:
            self.assertEqual({s['split'] for s in call.args[0]}, {'train'})
        self.assertEqual({s['split'] for s in fitting.call_args_list[-1].args[0]},
                         {'train', 'validation'})
        self.assertFalse(report['selection_uses_test'])


if __name__ == '__main__':
    unittest.main()
