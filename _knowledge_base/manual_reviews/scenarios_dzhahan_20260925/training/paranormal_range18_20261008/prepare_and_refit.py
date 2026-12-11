"""Explicit two-phase PN-policy refit; never mutate active model/labels.

Run --prepare only after the new runtime is frozen. Every current185 input is
compared with its independently loaded pre-PN source snapshot, including past
confirmation inputs. Run --fit only after that comparison passed. The global
PN policy is bound in model provenance; unchanged descriptors are not renamed.
"""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import gzip
import hashlib
import importlib
import importlib.util
import json
import math
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
BASE_MODEL_SHA = 'f25776cc4013b8bda642b6c601bf712f889c175c7a4725654c1fea1ee4662bd5'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def key(row):
    return row['scenario_id'], row['cutoff_ms']


def save(name, value):
    with (OUT / name).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def remember(sources, path, expected=None):
    value = sha(path)
    assert expected is None or value == expected, ('source_SHA_mismatch', str(path))
    sources[path.relative_to(ROOT).as_posix()] = value
    return path


def verify(sources):
    for path, expected in sources.items():
        assert sha(ROOT / path) == expected, ('source_changed_during_work', path)


def code_hashes():
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in (ROOT / 'knowledge_bot').glob('*.py')}


def metadata(rows):
    return [{k: v for k, v in row.items() if k not in ('features', 'snapshot', 'feature_schema')}
            for row in sorted(rows, key=key)]


def keymap_sha(rows):
    return hashlib.sha256(json.dumps([(r['scenario_id'], r['cutoff_ms'], r['group'], r['split'], r['label'])
        for r in sorted(rows, key=key)], separators=(',', ':')).encode()).hexdigest()


def frozen_builder(sources):
    verification = read(remember(sources, OUT / 'checkpoint_verification.json'))
    assert verification['all_checks_passed']
    for path, expected in verification['frozen_source_sha256'].items():
        remember(sources, OUT / 'source_code' / path, expected)
    package = '_pn18_frozen_feature_package'
    folder = OUT / 'source_code/knowledge_bot'
    spec = importlib.util.spec_from_file_location(package, folder / '__init__.py',
                                                submodule_search_locations=[str(folder)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[package] = module
    spec.loader.exec_module(module)
    pipeline = importlib.import_module(package + '.unified_setup_pipeline')
    return pipeline, package, folder


def prepare():
    targets = ('author_PN_policy_feature_states.jsonl.gz', 'feature_parity_verification.json')
    assert not any((OUT / name).exists() for name in targets), 'Do not overwrite prepared artifacts'
    from knowledge_bot.align_scenario_market import COLLECTION
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.unified_setup_pipeline import build_inputs, AUTHOR_ATR_SCHEMA, schema_feature_names
    sources = {}
    checkpoint = read(remember(sources, OUT / 'source_checkpoint/TRAINING_STATE.json'))
    remember(sources, OUT / 'author_instruction.json')
    remember(sources, Path(__file__))
    code = code_hashes()
    old, package, frozen_folder = frozen_builder(sources)
    assert old.AUTHOR_ATR_SCHEMA == AUTHOR_ATR_SCHEMA
    names = schema_feature_names(AUTHOR_ATR_SCHEMA)
    assert tuple(old.schema_feature_names(AUTHOR_ATR_SCHEMA)) == names and len(names) == 185
    source_path = T / checkpoint['latest_training_label_view']['path']
    remember(sources, source_path, checkpoint['artifacts_sha256'][checkpoint['latest_training_label_view']['path']])
    labels = sorted((json.loads(line) for line in source_path.read_bytes().splitlines()), key=key)
    assert len(labels) == 2433 and len({r['scenario_id'] for r in labels}) == 404
    assert sum(r['scenario_id'] == 260 for r in labels) == 15
    assert all(r['label'] == 'unlabelled' for r in labels if r['scenario_id'] == 260)
    remember(sources, T / checkpoint['current_model'], BASE_MODEL_SHA)
    old_feature_path = T / 'compression215_resume_20261008/author_ATR_feature_states.jsonl.gz'
    old_verification = read(remember(sources, T / 'compression215_resume_20261008/model_features_verification.json'))
    remember(sources, old_feature_path, old_verification['feature_states_sha256'])
    with gzip.open(old_feature_path, 'rt', encoding='utf-8') as stream:
        historical = {key(row): row for row in (json.loads(line) for line in stream)}
    assert set(historical) == {key(row) for row in labels}
    # Prepared labels/features are historical. Verify their original producer
    # against frozen source, not the intentionally migrated current PN code.
    old_loader = importlib.import_module(package + '.train_market_scenario_models')
    cases = {c['scenario_id']: c for c in old_loader.load_prepared_cases(COLLECTION)[0]}
    remember(sources, T / 'market_v2/cases.jsonl')
    histories, output, changes = {}, [], []
    prior_feature_equal = prior_snapshot_equal = future_checks = 0
    for index, row in enumerate(labels):
        sid = row['scenario_id']
        case = cases[sid]
        first = sid not in histories
        if first:
            histories[sid] = {tf: load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')}
            for tf in ('daily', 'hourly'):
                remember(sources, COLLECTION / case[f'source_{tf}_cache'], case[f'source_{tf}_cache_sha256'])
        history = histories[sid]
        cutoff = row['cutoff_ms']
        bounds = row['snapshot']['sides']['long']['confirmation']['level_bounds']
        args = (history['daily'], history['hourly'], case['level'], cutoff, case['signal_d1_open_time_ms'])
        kwargs = dict(level_bounds=bounds, feature_schema=AUTHOR_ATR_SCHEMA)
        frozen = old.build_inputs(*args, **kwargs)
        current = build_inputs(*args, **kwargs)
        features, snapshot = current
        assert tuple(features) == names and all(type(v) in (int, float) and math.isfinite(v) for v in features.values())
        assert (row['group'], row['split']) == (case['group'], case['split'])
        if current != frozen:
            changes.append(dict(scenario_id=sid, cutoff_ms=cutoff,
                feature_changes=[name for name in names if current[0][name] != frozen[0][name]],
                snapshot_changed=current[1] != frozen[1]))
        original = historical[key(row)]
        prior_feature_equal += original['features'] == frozen[0]
        prior_snapshot_equal += original['snapshot'] == frozen[1]
        output.append({**row, 'features': features, 'snapshot': snapshot, 'feature_schema': AUTHOR_ATR_SCHEMA})
        if first:
            future_args = (history['daily'] + [dict(close_time_ms=(cutoff // 86_400_000 + 2) * 86_400_000)],
                           history['hourly'] + [dict(close_time_ms=cutoff + 3_600_000)], *args[2:])
            assert build_inputs(*future_args, **kwargs) == current
            future_checks += 1
        if (index + 1) % 300 == 0:
            verify(code)
            print(f'PN feature parity {index+1}/{len(labels)}, changes={len(changes)}', flush=True)
    for name, module in sys.modules.copy().items():
        if name == package or name.startswith(package + '.'):
            assert Path(module.__file__).resolve().is_relative_to(frozen_folder.resolve()), name
    assert metadata(output) == metadata(labels)
    verify({**sources, **code})
    # A mismatch blocks fitting; record evidence rather than relabeling or changing schema silently.
    all_checks = not changes and prior_feature_equal == len(labels) and prior_snapshot_equal == len(labels)
    feature_path = OUT / targets[0]
    with feature_path.open('xb') as raw:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as zipped:
            for row in output:
                zipped.write((json.dumps(row, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n').encode())
    report = dict(schema='full_corpus_PN_policy_feature_parity_v1', all_checks_passed=all_checks,
        feature_schema=AUTHOR_ATR_SCHEMA, feature_count=185, states=len(labels), cases=len(histories),
        source_label_view=source_path.relative_to(ROOT).as_posix(), effective_label_keymap_sha256=keymap_sha(labels),
        source_frozen_package=package, current_vs_frozen_changes=changes,
        frozen_vs_original_Q_feature_values_equal=prior_feature_equal,
        frozen_vs_original_Q_snapshots_equal=prior_snapshot_equal, future_poison_checks=future_checks,
        labels_groups_splits_and_other_metadata_preserved=True, excluded_ids=[260],
        feature_states_path=feature_path.relative_to(ROOT).as_posix(), feature_states_sha256=sha(feature_path),
        source_sha256=sources, code_sha256=code,
        PN_rule_policy_changed=True, dedicated_PN_feature_added=False,
        feature_schema_retained_only_if_all_values_and_snapshots_equal=all_checks,
        original_models_labels_reports_unchanged=True, automatic_order_execution_allowed=False)
    save(targets[1], report)
    print(json.dumps(dict(all_checks_passed=all_checks, states=len(labels), changed=len(changes),
                         original_feature_values_equal=prior_feature_equal,
                         original_snapshots_equal=prior_snapshot_equal)), flush=True)
    assert all_checks, 'Feature or snapshot differences require explicit review before refit'


def poison(rows, names, scope, classes):
    result, changed = [], 0
    for index, row in enumerate(rows):
        selected = row['split'] == 'test' if scope == 'test' else row['label'] == 'unlabelled'
        if not selected:
            result.append(row)
            continue
        label = row['label']
        if scope == 'test' and label != 'unlabelled':
            label = classes[(classes.index(label) + 1) % len(classes)]
        result.append({**row, 'features': {name: float((-1 if j % 2 else 1) * (10000 + index + j))
                                         for j, name in enumerate(names)},
                       'snapshot': {'poisoned_unused_payload': scope}, 'label': label})
        changed += 1
    assert changed
    return result, changed


def fit():
    import numpy as np
    from knowledge_bot.train_unified_setup_candidate import train
    from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA, CLASSES, schema_feature_names
    targets = ('model.json', 'fitting.json', 'fitting_verification.json')
    assert not any((OUT / name).exists() for name in targets), 'Do not overwrite fitted artifacts'
    verification = read(OUT / 'feature_parity_verification.json')
    assert verification['all_checks_passed'] and verification['feature_schema'] == AUTHOR_ATR_SCHEMA
    sources = {**verification['source_sha256'], **verification['code_sha256']}
    remember(sources, OUT / 'feature_parity_verification.json')
    feature_path = ROOT / verification['feature_states_path']
    remember(sources, feature_path, verification['feature_states_sha256'])
    verify(sources)
    with gzip.open(feature_path, 'rt', encoding='utf-8') as stream:
        rows = sorted((json.loads(line) for line in stream), key=key)
    assert keymap_sha(rows) == verification['effective_label_keymap_sha256']
    names = schema_feature_names(AUTHOR_ATR_SCHEMA)
    fit_rows = [row for split in ('train', 'validation') for row in rows
                if row['split'] == split and row['label'] != 'unlabelled']
    fit_ids = sorted({r['scenario_id'] for r in fit_rows})
    assert len(fit_rows) == 427 and len(fit_ids) == 328 and 260 not in fit_ids
    print('Refitting unchanged185 author-ATR inputs with new PN-policy provenance', flush=True)
    model, report = train(rows, feature_schema=AUTHOR_ATR_SCHEMA)
    assert model['fitted_scenario_ids'] == fit_ids
    x = np.asarray([[row['features'][n] for n in names] for row in fit_rows], dtype=float)
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-8] = 1.
    assert model['mean'] == mean.tolist() and model['scale'] == scale.tolist()
    parameters = ('mean', 'scale', 'weights', 'bias', 'regularization', 'fitted_scenario_ids',
                  'fitting_states', 'fitting_class_counts')
    poison_checks = []
    for scope in ('test', 'unlabelled'):
        modified, count = poison(rows, names, scope, CLASSES)
        replay, selected = train(modified, feature_schema=AUTHOR_ATR_SCHEMA)
        assert all(replay[k] == model[k] for k in parameters), scope
        assert selected == report, scope
        poison_checks.append(dict(scope=scope, changed_rows=count, parameters_equal=True,
                                  normalization_equal=True, validation_search_equal=True))
        print('PN refit poison check passed: ' + scope, flush=True)
    checkpoint = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    oldpath = remember(sources, T / checkpoint['current_model'], BASE_MODEL_SHA)
    original = read(oldpath)
    equality = {k: model[k] == original[k] for k in parameters}
    policy_path = OUT / 'author_instruction.json'
    policy = dict(rule='PN_full_high_low_range_at_least_1_8_author_prior_ATR_v1',
                  source_ref=policy_path.relative_to(ROOT).as_posix(), source_sha256=sha(policy_path),
                  classification_scope='all_current_project_PN_calculations',
                  raw_body_features_are_not_PN_classification_flags=True,
                  numerical_feature_schema_unchanged=True, accumulation_exception_preserved=True)
    model.update(provenance=dict(source_sha256=sources,
        effective_label_keymap_sha256=verification['effective_label_keymap_sha256'],
        paranormal_policy=policy, feature_parity_verification=sha(OUT / 'feature_parity_verification.json'),
        source_control_model=oldpath.relative_to(ROOT).as_posix(), source_control_model_sha256=BASE_MODEL_SHA,
        excluded_scenario_ids=[260], original_models_or_labels_overwritten=False),
        refit_kind='same_185_author_ATR_inputs_after_global_PN_range18_rule_migration',
        candidate_promoted=False, no_automatic_model_replacement=True)
    report.update(paranormal_policy=policy, source_control_parameter_equality=equality,
                  fitting_independence_checks=poison_checks,
                  current_historical_test_is_not_fresh_independent_test=True,
                  profitability_evaluated=False, metrics_are_author_label_agreement=True)
    verify(sources)
    save('model.json', model)
    save('fitting.json', report)
    save('fitting_verification.json', dict(all_checks_passed=True, feature_schema=AUTHOR_ATR_SCHEMA,
        feature_count=185, states=len(rows), fitted_states=len(fit_rows), fitted_cases=len(fit_ids),
        excluded_ids=[260], normalization_independently_reconstructed=True,
        test_or_unknown_used_for_fit_or_normalization=False, test_used_for_selection=False,
        poison_checks=poison_checks, source_control_parameter_equality=equality,
        all_fitted_arrays_identical_to_previous_model=all(equality.values()),
        model_policy_provenance_changed=True, feature_schema_or_values_renamed=False,
        source_sha256=sources, artifacts_sha256={name: sha(OUT / name) for name in ('model.json', 'fitting.json')},
        active_manifest_or_state_updated=False, automatic_order_execution_allowed=False))
    print(json.dumps(dict(all_checks_passed=True, source_control_parameter_equality=equality,
                         model_sha256=sha(OUT / 'model.json'))), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare', action='store_true')
    group.add_argument('--fit', action='store_true')
    args = parser.parse_args()
    prepare() if args.prepare else fit()
