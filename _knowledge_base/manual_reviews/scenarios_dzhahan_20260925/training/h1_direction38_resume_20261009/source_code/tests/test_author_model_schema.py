"""Versioned author ATR models cannot silently reuse historical TR inputs."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot import scenario_entry_execution as execution
from knowledge_bot import train_unified_setup_candidate as trainer
from knowledge_bot import unified_setup_pipeline as pipeline
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE
from tests import test_unified_setup_pipeline as fixture
from tests import test_scenario_breakout_state as bar_fixture
from tests import test_scenario_full_bar_confirmation as confirmation_fixture


ROOT = Path(__file__).resolve().parents[1]
CHECKPOINT = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/compression215_resume_20261008/source_checkpoint'
SCHEMAS = (pipeline.SCHEMA, pipeline.AUTHOR_ATR_SCHEMA)


def checkpoint_module(name):
    spec = importlib.util.spec_from_file_location(f'knowledge_bot._before_author_atr_{name}', CHECKPOINT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def observations(side='long'):
    bars = confirmation_fixture.approach_and_confirmation()
    bar_fixture.append(bars, 102.5, 102.6, 102.2, 102.4)
    daily, hourly, level = fixture.histories(bars, side)
    return daily, hourly, level, hourly[-1]['close_time_ms'], fixture.SIGNAL


def model_for(schema, side='long'):
    model = fixture.frozen(side)
    model['feature_schema'] = schema
    model['feature_names'] = list(pipeline.schema_feature_names(schema))
    count = len(model['feature_names'])
    model.update(mean=[0.] * count, scale=[1.] * count,
                 weights=[[0.] * len(pipeline.CLASSES) for _ in range(count)])
    # D1 close/level distance is nonzero in the fixture and gets a real
    # coefficient so prediction equality does not rely on constant biases.
    model['weights'][2] = [0.1, -0.2, 0.3]
    return model


def inert_snapshot(cutoff):
    return dict(sides={side: dict(
        approach=dict(first_contact=None, blocked=False, repeat_touch_armed=False,
                      qualifying_pullback=None, trigger_armed=False),
        confirmation=dict(confirmation_event=None, active_confirmation=None))
        for side in pipeline.SIDES}, level=100., last_closed_price=100.,
        cutoff_ms=cutoff, confirmation_feature_snapshots={})


def training_states(schema):
    names = pipeline.schema_feature_names(schema)
    rows = []
    for split_index, split in enumerate(trainer.SPLITS):
        for class_index, label in enumerate(pipeline.CLASSES):
            values = dict.fromkeys(names, 0.)
            values[names[class_index]] = 2. + 0.1 * split_index
            values[names[3]] = 0.2 * (class_index - 1)
            cutoff = (30 + class_index) * DAY
            rows.append(dict(scenario_id=10 * (split_index + 1) + class_index,
                             group=f'instrument_{split}', split=split, label=label,
                             cutoff_ms=cutoff, features=values, snapshot=inert_snapshot(cutoff)))
    # Unlabelled data is retained for provenance but must never reach fit or
    # validation selection; invalid feature payloads make accidental use fail.
    rows.append(dict(scenario_id=99, group='instrument_train', split='train',
                     label='unlabelled', cutoff_ms=40 * DAY,
                     features={'not_a_model_feature': float('nan')}, snapshot=None))
    return rows


class AuthorModelSchemaTests(unittest.TestCase):
    def test_only_matching_feature_model_pairs_are_accepted(self):
        args = observations()
        features = {schema: pipeline.build_inputs(*args, feature_schema=schema)[0] for schema in SCHEMAS}
        self.assertNotEqual(set(features[SCHEMAS[0]]), set(features[SCHEMAS[1]]))
        for feature_schema in SCHEMAS:
            for model_schema in SCHEMAS:
                with self.subTest(features=feature_schema, model=model_schema):
                    model = model_for(model_schema)
                    if feature_schema == model_schema:
                        probabilities = pipeline.action_probabilities(features[feature_schema], model)
                        self.assertAlmostEqual(sum(probabilities.values()), 1.)
                        self.assertEqual(set(probabilities), set(pipeline.CLASSES))
                    else:
                        with self.assertRaisesRegex(ValueError, 'invalid_joint_feature_schema'):
                            pipeline.action_probabilities(features[feature_schema], model)
        forged = model_for(SCHEMAS[0])
        forged['feature_schema'] = SCHEMAS[1]
        with self.assertRaisesRegex(ValueError, 'invalid_joint_model_schema'):
            pipeline.action_probabilities(features[SCHEMAS[1]], forged)
        for missing in (None, 'unrecognized_schema'):
            forged['feature_schema'] = missing
            with self.assertRaisesRegex(ValueError, 'invalid_joint_model_schema'):
                pipeline.action_probabilities(features[SCHEMAS[1]], forged)

    def test_legacy_build_prediction_and_observed_execution_equal_checkpoint(self):
        old_pipeline = checkpoint_module('unified_setup_pipeline')
        old_execution = checkpoint_module('scenario_entry_execution')
        for side in pipeline.SIDES:
            args = observations(side)
            model = model_for(pipeline.SCHEMA, side)
            with self.subTest(side=side):
                self.assertEqual(pipeline.build_inputs(*args), old_pipeline.build_inputs(*args))
                self.assertEqual(pipeline.predict_unified(*args, model), old_pipeline.predict_unified(*args, model))
                # Bind the checkpoint's wrapper to its historical model path.
                with patch.object(old_execution, 'build_inputs', old_pipeline.build_inputs), \
                     patch.object(old_execution, 'predict_from_inputs', old_pipeline.predict_from_inputs):
                    expected = old_execution.predict_observed_entry(*args, model)
                self.assertEqual(execution.predict_observed_entry(*args, model), expected)

    def test_confirmation_history_is_rebuilt_using_the_selected_schema(self):
        for schema in SCHEMAS:
            for side in pipeline.SIDES:
                with self.subTest(schema=schema, side=side):
                    args = observations(side)
                    current, snapshot = pipeline.build_inputs(*args, feature_schema=schema)
                    past = snapshot['confirmation_feature_snapshots'][side]
                    known = snapshot['sides'][side]['confirmation']['active_confirmation']['known_at_ms']
                    self.assertLess(known, args[3])
                    expected, _ = pipeline.build_inputs(*args[:3], known, args[4], feature_schema=schema)
                    self.assertEqual(past, expected)
                    self.assertEqual(set(past), set(pipeline.schema_feature_names(schema)))
                    self.assertNotEqual(past['hours_since_daily_close'], current['hours_since_daily_close'])
                    pipeline.predict_from_inputs(current, snapshot, model_for(schema, side))
                    other = SCHEMAS[1 - SCHEMAS.index(schema)]
                    wrong, _ = pipeline.build_inputs(*args[:3], known, args[4], feature_schema=other)
                    snapshot['confirmation_feature_snapshots'][side] = wrong
                    with self.assertRaisesRegex(ValueError, 'invalid_joint_feature_schema'):
                        pipeline.predict_from_inputs(current, snapshot, model_for(schema, side))

    def test_future_bars_cannot_change_current_or_confirmation_features(self):
        for schema in SCHEMAS:
            with self.subTest(schema=schema):
                daily, hourly, level, cutoff, signal = observations()
                expected = pipeline.build_inputs(daily, hourly, level, cutoff, signal, feature_schema=schema)
                # These future bars have extreme valid OHLC and must be clipped
                # before any ATR, LP geometry or confirmation reconstruction.
                daily.append(dict(open_time_ms=20 * DAY, close_time_ms=21 * DAY,
                                  open=1., high=1e8, low=.01, close=1e7))
                hourly.append(dict(open_time_ms=cutoff, close_time_ms=cutoff + HOUR,
                                   open=1., high=1e8, low=.01, close=1e7))
                self.assertEqual(pipeline.build_inputs(daily, hourly, level, cutoff, signal,
                                                       feature_schema=schema), expected)

    def test_public_observed_entry_dispatches_model_schema(self):
        args = observations()
        for schema in SCHEMAS:
            with self.subTest(schema=schema):
                model = model_for(schema)
                expected_features, expected_snapshot = pipeline.build_inputs(*args, feature_schema=schema)
                sentinel = {'test_execution_result': True}
                with patch.object(execution, 'build_inputs', wraps=pipeline.build_inputs) as build, \
                     patch.object(execution, 'execution_from_inputs', return_value=sentinel) as execute:
                    result = execution.predict_observed_entry(*args, model,
                                                              daily_scale_method=AUTHOR_DAILY_SCALE)
                self.assertIs(result, sentinel)
                self.assertEqual(build.call_args.kwargs['feature_schema'], schema)
                self.assertEqual(execute.call_args.args[6], expected_features)
                self.assertEqual(execute.call_args.args[7], expected_snapshot)
                self.assertEqual(execute.call_args.kwargs['daily_scale_method'], AUTHOR_DAILY_SCALE)
                expected = execution.execution_from_inputs(*args, model, expected_features, expected_snapshot,
                                                           daily_scale_method=AUTHOR_DAILY_SCALE)
                self.assertEqual(execution.predict_observed_entry(*args, model,
                                 daily_scale_method=AUTHOR_DAILY_SCALE), expected)

    def test_fit_rejects_mixed_schema_and_held_out_rows(self):
        for schema in SCHEMAS:
            with self.subTest(schema=schema):
                rows = [row for row in training_states(schema) if row['split'] == 'train' and row['label'] != 'unlabelled']
                other = SCHEMAS[1 - SCHEMAS.index(schema)]
                with self.assertRaisesRegex(ValueError, 'joint_fit_feature_schema_mismatch'):
                    trainer.fit(rows, .1, feature_schema=other)
                rows[-1]['split'] = 'test'
                with self.assertRaisesRegex(ValueError, 'joint_fit_requires_labelled_non_test_states'):
                    trainer.fit(rows, .1, feature_schema=schema)

    def test_train_selection_and_refit_never_read_test_or_unlabelled_features(self):
        for schema in SCHEMAS:
            with self.subTest(schema=schema):
                rows = training_states(schema)
                with patch.object(trainer, 'fit', wraps=trainer.fit) as fit:
                    expected_model, expected_report = trainer.train(rows, feature_schema=schema)
                self.assertEqual(fit.call_count, len(trainer.REGULARIZATIONS) + 1)
                for call in fit.call_args_list:
                    self.assertEqual(call.kwargs['feature_schema'], schema)
                    self.assertTrue(all(row['split'] != 'test' and row['label'] != 'unlabelled'
                                        for row in call.args[0]))
                poisoned = deepcopy(rows)
                for row in poisoned:
                    if row['split'] == 'test':
                        row['features'] = {'poison': float('nan')}
                        row['snapshot'] = None
                        row['label'] = pipeline.CLASSES[(pipeline.CLASSES.index(row['label']) + 1) % 3]
                actual_model, actual_report = trainer.train(poisoned, feature_schema=schema)
                self.assertEqual(actual_model, expected_model)
                self.assertEqual(actual_report, expected_report)
                self.assertFalse(actual_report['selection_uses_test'])
                self.assertFalse(actual_report['unlabelled_used_for_fit'])
                self.assertNotIn(99, actual_model['fitted_scenario_ids'])
                self.assertEqual(actual_model['feature_schema'], schema)
                self.assertEqual(actual_model['feature_names'], list(pipeline.schema_feature_names(schema)))
                # A held-out instrument cannot be smuggled into training by
                # assigning a different scenario ID.
                rows[-2]['group'] = 'instrument_train'
                with self.assertRaisesRegex(ValueError, 'joint_instrument_group_leakage'):
                    trainer.train(rows, feature_schema=schema)

    def test_legacy_fit_and_model_selection_equal_checkpoint(self):
        old_trainer = checkpoint_module('train_unified_setup_candidate')
        rows = training_states(pipeline.SCHEMA)
        fitting = [row for row in rows if row['split'] == 'train' and row['label'] != 'unlabelled']
        self.assertEqual(trainer.fit(fitting, .1), old_trainer.fit(fitting, .1))
        self.assertEqual(trainer.train(rows), old_trainer.train(rows))


if __name__ == '__main__':
    unittest.main()
