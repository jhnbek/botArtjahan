"""Build an audited label-only view of frozen joint-action training inputs.

The current boundary labels are supervision, not execution output.  In
particular, unknown hours stay unknown and the separate #283 minute execution
example is not joined onto a preceding H1 feature vector.  This module never
fits a model or changes the frozen corpus.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re

from .align_scenario_market import COLLECTION, digest
from .prepare_market_training import DAY, HOUR
from .unified_setup_pipeline import CLASSES, FEATURE_NAMES, SCHEMA


OUTPUT = 'training/corrected_action_candidate_20261002'
FEATURE_FILE = 'unified_setup_candidate/feature_states.jsonl'
BOUNDARY_FILE = 'scenario_expiry_30h_20261002/boundary_states.json'
LABELS = (*CLASSES, 'unlabelled')
SPLITS = ('train', 'validation', 'test')
STATE_KEYS = {'scenario_id', 'group', 'split', 'cutoff_ms', 'label', 'features', 'snapshot'}
BOUNDARY_KEYS = {'scenario_id', 'split', 'cutoff_ms', 'age_hours', 'original_label',
                 'label_24h', 'label_30h', 'action_24h', 'action_30h', 'setup_expiry'}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'corrected_duplicate_json_key: {key}')
        result[key] = value
    return result


def _loads(value):
    return json.loads(value, object_pairs_hook=_unique_object)


def _key(row):
    if (type(row.get('scenario_id')) is not int or row['scenario_id'] <= 0 or
            type(row.get('cutoff_ms')) is not int or row['cutoff_ms'] <= 0):
        raise ValueError('corrected_invalid_state_identity')
    return row['scenario_id'], row['cutoff_ms']


def join_current_labels(states, boundaries, cases, *, expected_scenarios=None):
    """Return copied states with only their label changed, plus an explicit diff.

    A complete one-to-one join is required.  Cases provide independent frozen
    group/split membership; neither predictions nor wall-clock expiry guesses
    are used as replacement supervision here.
    """
    case_index, group_splits = {}, {}
    for case in cases:
        sid, group, split = case['scenario_id'], case['group'], case['split']
        if (type(sid) is not int or sid <= 0 or sid in case_index or
                not isinstance(group, str) or not group or split not in SPLITS):
            raise ValueError('corrected_invalid_case_identity')
        if group_splits.setdefault(group, split) != split:
            raise ValueError('corrected_instrument_group_crosses_partitions')
        case_index[sid] = case
    if not case_index or (expected_scenarios is not None and len(case_index) != expected_scenarios):
        raise ValueError('corrected_case_coverage_mismatch')

    boundary_index = {}
    for boundary in boundaries:
        if set(boundary) != BOUNDARY_KEYS:
            raise ValueError('corrected_unknown_or_missing_boundary_fields')
        key = _key(boundary)
        if key in boundary_index:
            raise ValueError('corrected_duplicate_boundary')
        if any(boundary[name] not in LABELS for name in ('original_label', 'label_24h', 'label_30h')):
            raise ValueError('corrected_invalid_boundary_label')
        if boundary['split'] not in SPLITS:
            raise ValueError('corrected_invalid_boundary_split')
        boundary_index[key] = boundary

    corrected, changes, seen = [], [], set()
    for state in states:
        if set(state) != STATE_KEYS:
            raise ValueError('corrected_unknown_or_missing_state_fields')
        key = _key(state)
        if key in seen:
            raise ValueError('corrected_duplicate_feature_state')
        seen.add(key)
        case = case_index.get(key[0])
        boundary = boundary_index.get(key)
        if case is None or boundary is None:
            raise ValueError('corrected_unknown_state_key')
        if (state['group'], state['split']) != (case['group'], case['split']):
            raise ValueError('corrected_feature_identity_conflict')
        if boundary['split'] != state['split']:
            raise ValueError('corrected_boundary_split_conflict')
        if state['label'] not in LABELS:
            raise ValueError('corrected_invalid_original_label')
        features, snapshot = state['features'], state['snapshot']
        if set(features) != set(FEATURE_NAMES) or any(
                type(v) not in (int, float) or not math.isfinite(v) for v in features.values()):
            raise ValueError('corrected_invalid_frozen_features')
        if snapshot.get('cutoff_ms') != key[1]:
            raise ValueError('corrected_snapshot_time_mismatch')
        closed = snapshot.get('closed_times', {})
        if set(closed) != {'daily_close_time_ms', 'hourly_close_time_ms'} or any(
                type(v) is not int or v > key[1] for v in closed.values()):
            raise ValueError('corrected_future_or_unknown_closed_time')
        age = (key[1] - case['signal_d1_open_time_ms'] - DAY) / HOUR
        if not math.isfinite(boundary['age_hours']) or age < 0 or boundary['age_hours'] != age:
            raise ValueError('corrected_boundary_age_mismatch')
        label = boundary['label_30h']
        current = deepcopy(state)
        current['label'] = label
        corrected.append(current)
        if label != state['label']:
            changes.append(dict(scenario_id=key[0], group=state['group'], split=state['split'],
                                cutoff_ms=key[1], age_hours=age,
                                original_feature_label=state['label'],
                                pre_expiry_consolidated_label=boundary['original_label'],
                                previous_24h_label=boundary['label_24h'], current_label=label,
                                source=BOUNDARY_FILE, source_field='label_30h'))
    if seen != set(boundary_index) or {key[0] for key in seen} != set(case_index):
        raise ValueError('corrected_incomplete_state_join')
    return corrected, changes


def rewrite_label_bytes(source_bytes, corrected):
    """Keep every byte of each frozen JSONL row except its label token."""
    lines = source_bytes.splitlines(keepends=True)
    if len(lines) != len(corrected):
        raise ValueError('corrected_jsonl_length_mismatch')
    output = []
    pattern = re.compile(rb'("label"\s*:\s*)"(?:wait|long|short|unlabelled)"')
    for line, state in zip(lines, corrected):
        original = _loads(line)
        if {k: v for k, v in original.items() if k != 'label'} != {
                k: v for k, v in state.items() if k != 'label'}:
            raise ValueError('corrected_non_label_content_changed')
        if state['label'] not in LABELS:
            raise ValueError('corrected_invalid_output_label')
        if original['label'] == state['label']:
            rewritten = line
        else:
            rewritten, count = pattern.subn(
                lambda match: match.group(1) + json.dumps(state['label']).encode('ascii'), line)
            if count != 1:
                raise ValueError('corrected_ambiguous_label_token')
        if _loads(rewritten) != state:
            raise ValueError('corrected_output_semantics_mismatch')
        output.append(rewritten)
    return b''.join(output)


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def run(collection=COLLECTION, *, output=None):
    collection = Path(collection)
    training = collection / 'training'
    output = Path(output) if output is not None else collection / OUTPUT
    checkpoint_bytes = (training / 'TRAINING_STATE.json').read_bytes()
    checkpoint = _loads(checkpoint_bytes)
    required = ('unified_setup_candidate/feature_provenance.json', BOUNDARY_FILE,
                'market_v2/cases.jsonl', 'NEXT_MODEL_TASKS.json')
    if any(name not in checkpoint['artifacts_sha256'] for name in required):
        raise ValueError('corrected_required_source_not_checkpoint_bound')
    for name, sha in checkpoint['artifacts_sha256'].items():
        if digest(training / name) != sha:
            raise ValueError(f'corrected_checkpoint_hash_mismatch: {name}')
    feature_bytes = (training / FEATURE_FILE).read_bytes()
    feature_binding = _loads((training / required[0]).read_bytes())
    if hashlib.sha256(feature_bytes).hexdigest() != feature_binding['sha256']:
        raise ValueError('corrected_frozen_feature_hash_mismatch')
    states = [_loads(line) for line in feature_bytes.splitlines()]
    boundaries = _loads((training / BOUNDARY_FILE).read_bytes())
    cases = [_loads(line) for line in (training / 'market_v2/cases.jsonl').read_bytes().splitlines()]
    current, changes = join_current_labels(states, boundaries, cases, expected_scenarios=404)
    if len(current) != 2433:
        raise ValueError('corrected_frozen_state_count_mismatch')
    training_bytes = rewrite_label_bytes(feature_bytes, current)
    source_names = (*required, FEATURE_FILE,
                    'author_confirmation_zone_283_20261002.json', 'author_setup_expiry_30h_20261002.json',
                    'author_283_zone_20261002/evaluation/supervision_283.json')
    source = {name: digest(training / name) for name in source_names}
    code_sha = digest(Path(__file__))
    diff = dict(status='current_author_label_view_only', feature_schema=SCHEMA,
                created_utc=datetime.now(timezone.utc).isoformat(),
                states=len(current), scenarios=len(cases), changes=changes,
                changed_states=len(changes), changed_scenario_ids=sorted({r['scenario_id'] for r in changes}),
                original_label_counts=dict(Counter(s['label'] for s in states)),
                current_label_counts=dict(Counter(s['label'] for s in current)),
                split_label_counts={split: dict(Counter(s['label'] for s in current if s['split'] == split))
                                    for split in SPLITS},
                unknown_states_scored_as_negatives=False, features_recomputed=False,
                feature_and_snapshot_bytes_preserved=True, frozen_source_files_changed=False,
                group_and_split_changed=False, intrabar_283_label_merged_into_H1_features=False,
                test_labels_retained_for_evaluation_only=True, model_fit_performed=False,
                automatic_order_execution_allowed=False, source_sha256=source,
                checkpoint_sha256=hashlib.sha256(checkpoint_bytes).hexdigest(),
                checkpoint_artifacts_verified_at_build=len(checkpoint['artifacts_sha256']),
                code_sha256={'knowledge_bot/corrected_action_training.py': code_sha},
                limitations=['Existing split is preserved; test scenarios were previously observed.',
                             'Only boundary labels are joined; execution policy needs separate minute supervision.',
                             'Unlabelled hours remain unknown and must be excluded from weight fitting.'])
    outputs = {'training_states.jsonl': training_bytes, 'provenance_changes.json': _json_bytes(diff),
               'source_checkpoint.json': checkpoint_bytes,
               'source_next_model_tasks.json': (training / 'NEXT_MODEL_TASKS.json').read_bytes()}
    if any((output / name).exists() for name in (*outputs, 'labels_verification.json')):
        raise ValueError('corrected_output_exists_use_new_output_directory')
    # Detect edits made during validation before publishing any output.
    if (training / 'TRAINING_STATE.json').read_bytes() != checkpoint_bytes or digest(Path(__file__)) != code_sha:
        raise ValueError('corrected_sources_changed_during_build')
    for name, sha in {**checkpoint['artifacts_sha256'], **source}.items():
        if digest(training / name) != sha:
            raise ValueError(f'corrected_source_changed_during_build: {name}')
    output.mkdir(parents=True, exist_ok=True)
    for name, data in outputs.items():
        (output / name).write_bytes(data)
    verification = dict(status='label_join_verified', source_sha256=source,
                        code_sha256=diff['code_sha256'],
                        artifacts_sha256={name: digest(output / name) for name in outputs},
                        checks=dict(all_404_scenarios_and_2433_keys_preserved=True,
                                    only_label_tokens_changed=True, groups_and_splits_preserved=True,
                                    closed_feature_times_not_after_cutoff=True,
                                    no_prediction_actions_used_as_labels=True,
                                    intrabar_283_not_joined_to_H1_features=True,
                                    unknown_states_retained=True, no_model_fit_performed=True),
                        automatic_order_execution_allowed=False)
    (output / 'labels_verification.json').write_bytes(_json_bytes(verification))
    return current, diff


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collection', type=Path, default=COLLECTION)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    _, report = run(args.collection, output=args.output)
    print(json.dumps({k: report[k] for k in ('states', 'scenarios', 'changed_states',
                                            'changed_scenario_ids', 'current_label_counts')}, indent=2))
