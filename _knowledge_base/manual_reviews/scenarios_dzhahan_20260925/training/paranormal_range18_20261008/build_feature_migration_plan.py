"""Read-only feature call-path audit before any PN rule migration or refit."""
import ast
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.unified_setup_pipeline import build_inputs, schema_feature_names, AUTHOR_ATR_SCHEMA
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases

sources = {}


def record(path):
    sources[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(record(path).read_text(encoding='utf-8'))


def source_functions(name, names):
    path = record(ROOT / 'knowledge_bot' / name)
    source = path.read_text(encoding='utf-8')
    nodes = {n.name: n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=sources[path.relative_to(ROOT).as_posix()],
        functions=[dict(name=n, lines=[nodes[n].lineno, nodes[n].end_lineno]) for n in names])


references = [
    source_functions('unified_setup_pipeline.py', ['schema_feature_names', '_build_snapshot', 'build_inputs', 'action_probabilities']),
    source_functions('scenario_author_model_features.py', ['_context_frame', 'context_features', '_entry_base', 'entry_features']),
    source_functions('whole_approach_pipeline.py', ['trajectory']),
    source_functions('scenario_breakout_state.py', ['replay_breakout_state']),
    source_functions('scenario_full_bar_confirmation.py', ['evaluate_full_bar_confirmation']),
    source_functions('level_structure.py', ['level_events', 'chopping_runs', 'confirming_contact', 'reaction_after', 'paranormal_bar', 'reinforced_round_origin']),
    source_functions('active_scenario_model.py', ['_load_active_bundle', 'predict_active_scenario']),
    source_functions('train_unified_setup_candidate.py', ['fit', 'train']),
]
manifest = read(T / 'ACTIVE_SCENARIO_MODEL.json')
model = read(ROOT / manifest['model_path'])
assert sources[manifest['model_path']] == manifest['model_sha256']
names = schema_feature_names(AUTHOR_ATR_SCHEMA)
assert len(names) == 185 and model['feature_names'] == list(names)
assert not any('paranormal' in n.lower() for n in names)
cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
record(T / 'market_v2/cases.jsonl')
probes = []
for sid in (38, 145, 215, 262, 273):
    case = cases[sid]
    daily = load_case_history(COLLECTION, case, 'daily')
    hourly = load_case_history(COLLECTION, case, 'hourly')
    for tf in ('daily', 'hourly'):
        path = COLLECTION / case[f'source_{tf}_cache']
        assert hashlib.sha256(record(path).read_bytes()).hexdigest() == case[f'source_{tf}_cache_sha256']
    called = set()

    def profile(frame, event, arg):
        if event == 'call':
            filename = Path(frame.f_code.co_filename)
            if filename.is_relative_to(ROOT / 'knowledge_bot'):
                called.add((filename.name, frame.f_code.co_name))

    sys.setprofile(profile)
    try:
        features, snapshot = build_inputs(daily, hourly, case['level'],
            case['signal_d1_open_time_ms'] + 86_400_000, case['signal_d1_open_time_ms'],
            feature_schema=AUTHOR_ATR_SCHEMA)
    finally:
        sys.setprofile(None)
    PN_calls = sorted((file, function) for file, function in called
                      if 'paranormal' in function.lower() or function == 'analyze_close_at_extreme')
    assert not PN_calls
    assert tuple(features) == names
    probes.append(dict(scenario_id=sid, closed_signal_D1_feature_count=len(features),
                       PN_classification_calls=PN_calls,
                       feature_values_SHA256=hashlib.sha256(json.dumps(features, sort_keys=True).encode()).hexdigest(),
                       root_code_function_calls=[dict(path='knowledge_bot/' + file, function=fn)
                                                 for file, fn in sorted(called)]))
for filename in ['scenario_close_at_extreme.py', 'scenario_no_reaction_review.py', 'detector_prototype.py',
                 'scenario_author_daily_atr.py', 'scenario_entry_execution.py']:
    record(ROOT / 'knowledge_bot' / filename)
for rel in ['compression215_resume_20261008/train_author_ATR_model.py',
            'compression215_resume_20261008/prepare_author_model_states.py',
            'd1_tie260_quarantine_20261008/prepare_and_refit.py',
            'paranormal_range18_20261008/author_instruction.json']:
    record(T / rel)
record(Path(__file__))
assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == value for p, value in sources.items())
report = dict(
    schema='preimplementation_global_PN_feature_and_loader_migration_plan_v1',
    status='read_only_plan_no_runtime_edit_no_training',
    author_source='paranormal_range18_20261008/author_instruction.json',
    current_model=dict(path=manifest['model_path'], sha256=manifest['model_sha256'],
                       feature_schema=AUTHOR_ATR_SCHEMA, feature_count=len(names),
                       fitted_states=model['fitting_states'], fitted_scenarios=len(model['fitted_scenario_ids'])),
    main_finding='No PN classification flag or1.6 threshold occurs in the current185 numerical model descriptors or their reachable rule-feature builders. Changing only the PN classification rule does not itself redefine these185 descriptors.',
    numerical_descriptors_not_PN_flags={
        'signal_body_atr': 'Real-body magnitude remains real-body magnitude; do not rename/recompute it as high-low merely because PN classification changes.',
        'signal_range_atr': 'Already high-low divided by author prior closed H1 ATR.',
        'impulse_body_atr': 'Signed real-body feature is not a PN class.',
        'whole_approach_skip_if_uninterrupted': 'A movement-distance rule; not a PN bar classifier. Its historical threshold must not be changed by matching the wordPN in comments.',
    },
    source_functions=references,
    bounded_call_path_probes=probes,
    shared_level_structure_detail='The model calls level_events/chopping_runs and contact/reaction helpers. Their paths do not call paranormal_bar or reinforced_round_origin. Autonomous level selection does call PN-sensitive origin logic; changing a supplied level can change features indirectly and must be evaluated as a distinct level-selection change.',
    recommended_minimal_boundary=[
        'Introduce one explicit range-based PN classifier with high/low/prior-author-ATR arguments; migrate every current PN caller and diagnostic. Keep frozen historical artifacts separate, not executable current defaults.',
        'Preserve the185 existing feature names and formulas when only PN classifiers change; prove freshly regenerated feature/snapshot parity before claiming a model-feature migration.',
        'Version the PN rule/policy provenance and validation report. Do not falsely claim that unchanged numerical model inputs now contain a newly learned PN flag.',
        'If a dedicated PN model feature is deliberately introduced, create a new schema constant and separate descriptor builder. The new name must explicitly identify range18 semantics; never reuse the old185-name contract for altered meaning.',
        'For such an actual feature change, preserve oldAUTHOR_ATR_SCHEMA as an explicitly historical schema; route new build_inputs/schema_feature_names through the new schema, and keep past confirmation snapshots on the same new schema.',
        'At publication only, require the new manifest/model schema and hash in active_scenario_model. The public API still accepts no caller model/schema override, and no fallback to old weights is allowed.',
    ],
    refit_plan_if_requested_or_feature_semantics_change={
        'source_labels': 'Latest effective label view from TRAINING_STATE; preserve all2433keys and groups/splits, case260 all15states unlabelled. Do not restore oldprequarantine labels by copying the historical preparation helper blindly.',
        'same_label_control': 'CurrentQauthorATR185 model/labels as control, not the oldTR14 model. No retuning using heldout test.',
        'data_preparation': 'Recompute closed-history features into a NEW W artifact; source-hash every market cache, level input, producer and rule module. Preserve all original metadata except the explicitly versioned numerical feature/snapshot fields.',
        'trainer': 'train_unified_setup_candidate.train supports named schemas. Copy/adapt verification logic into W; historical compression215 train_author_ATR_model.validate_rows/load_inputs hardcode185 and oldoutputpaths and must not be edited or reused unchanged for a changed dimension.',
        'fitting': 'Train uses known-label train+validation427states/328scenarios in currentQ; verify these counts from the effective input rather than force-fitting. Normalization and regularization selection must exclude heldouttest/unlabelled.',
        'independence': 'Retain full train repetitions after poisoning alltest features/labels and allunlabelled payloads; parameters, normalization and validation search must be exactly unchanged.',
        'possible_identical_result': 'With identical185 inputs, labels, partitions, order and deterministic trainer, a newrefit can be numerically identical. This is valid provenance refresh, not evidence that the model learned a newly added PN descriptor.',
        'publication': 'Only after concrete public runtime/metadata/closed-hour andminute checks, publish new checkpoint and optionalmodel pointer. No automaticpromotion merely because the fit completed.',
    },
    test_targets=[
        'New PN range classifier: exactly1.8; justbelow/above; long/short colorindependence; largewick smallbody; gap excluded from size; malformed/nonfinite/unknownATR.',
        'Existing tests/test_author_model_features.py andtest_author_model_schema.py: unchanged185 parity unlessexplicitnewdescriptor; positive-market ATR beforeSHORTcanonicalization; futureOHLCpoison; pastconfirmation snapshots.',
        'tests/test_active_scenario_model.py: newrequired schema/hash ifchanged; nooldschema fallback; no caller weights; manifestscontained withinrepo.',
        'tests/test_intraday_accumulation_features.py, test_author_direction_tie.py, test_author_no_reaction_atr.py:145/273/264/38 manual context stays distinct fromnumericPN; strict10%wicknotwaived.',
        'Fullpublic404-case regression and affectedM1 sequences; enumerate actualchanges instead of changing labels to match predictions.',
        'Autonomouslevels compare separately: changedPNorigins can alterlevels and thereby features, even though the fixed-level185descriptor formula has noPNflag.',
    ],
    blockers_for_source_plan=[],
    runtime_changed=False, model_refit_started=False,
    source_sha256=sources, automatic_order_execution_allowed=False)
target = OUT / 'feature_schema_migration_plan.json'
with target.open('x', encoding='utf-8', newline='\n') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(dict(no_PN_calls_in_five_real_feature_probes=True,
                     feature_count=185, sha256=hashlib.sha256(target.read_bytes()).hexdigest())))
