"""Fit joint actions using only known entry/wait labels and evaluate all episodes."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from .align_scenario_market import COLLECTION, digest
from .evaluate_market_scenario_pipeline import load_case_history, _verified_waits
from .prepare_market_training import DAY, HOUR
from .prepare_scenario_training import load_reviews
from .scenario_level_band import level_band_from_alignment
from .train_market_scenario_models import load_prepared_cases
from .unified_setup_pipeline import (
    FEATURE_NAMES, SCHEMA, CLASSES, build_inputs, action_probabilities, predict_from_inputs,
    schema_feature_names)

OUTPUT = 'training/unified_setup_candidate'
SPLITS = ('train', 'validation', 'test')
REGULARIZATIONS = (.01, .1, 1., 10.)


def fit(states, regularization, *, feature_schema=SCHEMA):
    names = schema_feature_names(feature_schema)
    if not states or regularization <= 0:
        raise ValueError('invalid_joint_fitting_configuration')
    if any(s['label'] not in CLASSES or s['split'] == 'test' for s in states):
        raise ValueError('joint_fit_requires_labelled_non_test_states')
    if any(set(s['features']) != set(names) for s in states):
        raise ValueError('joint_fit_feature_schema_mismatch')
    x = np.asarray([[s['features'][n] for n in names] for s in states], dtype=float)
    y = np.asarray([CLASSES.index(s['label']) for s in states], dtype=int)
    if not np.isfinite(x).all() or set(y) != set(range(len(CLASSES))):
        raise ValueError('joint_fit_requires_finite_features_and_all_classes')
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-8] = 1.
    a = np.column_stack(((x-mean)/scale, np.ones(len(x))))
    waits = Counter(s['scenario_id'] for s in states if s['label'] == 'wait')
    sw = np.asarray([1./waits[s['scenario_id']] if s['label'] == 'wait' else 1. for s in states])
    for k in range(len(CLASSES)):
        sw[y == k] *= 1./(len(CLASSES)*sw[y == k].sum())
    target = np.eye(len(CLASSES))[y]
    penalty = np.full((a.shape[1], len(CLASSES)), regularization)
    penalty[-1] = 0.

    def objective(flat):
        w = flat.reshape(a.shape[1], len(CLASSES))
        z = a @ w
        z -= z.max(axis=1, keepdims=True)
        normalizer = np.log(np.exp(z).sum(axis=1))
        logp = z-normalizer[:, None]
        loss = float(-np.sum(sw*logp[np.arange(len(y)), y])+.5*np.sum(penalty*w*w))
        grad = a.T @ (sw[:, None]*(np.exp(logp)-target))+penalty*w
        return loss, grad.ravel()

    result = minimize(objective, np.zeros(a.shape[1]*len(CLASSES)), jac=True,
                      method='L-BFGS-B', options=dict(maxiter=600, ftol=1e-12, gtol=1e-8))
    if not result.success or not np.isfinite(result.x).all():
        raise ValueError(f'joint_fit_failed: {result.message}')
    w = result.x.reshape(a.shape[1], len(CLASSES))
    return dict(feature_schema=feature_schema, feature_names=list(names), classes=list(CLASSES),
                mean=mean.tolist(), scale=scale.tolist(), weights=w[:-1].tolist(), bias=w[-1].tolist(),
                regularization=regularization, research_only=True, automatic_order_execution_allowed=False,
                fitting_states=len(states), fitting_class_counts=dict(Counter(s['label'] for s in states)),
                objective=float(result.fun), iterations=int(result.nit),
                probability_meaning='author action agreement, not profit or win probability')


def evaluate(states, model):
    counts = Counter()
    class_totals, class_correct = Counter(), Counter()
    raw_loss = 0.
    details = []
    for s in states:
        p = action_probabilities(s['features'], model)
        decision = predict_from_inputs(s['features'], s['snapshot'], model)
        predicted = decision['predicted_direction'] if decision['predicts_entry'] else 'wait'
        label = s['label']
        if label != 'unlabelled':
            class_totals[label] += 1
            class_correct[label] += predicted == label
            raw_loss -= np.log(max(1e-15, p[label]))
            if label == 'wait':
                counts['verified_waits'] += 1
                counts['premature'] += decision['predicts_entry']
            else:
                counts['entries'] += 1
                counts['entry_positive'] += decision['predicts_entry']
                counts['direction_correct'] += decision['predicted_direction'] == label
                counts['joint_correct'] += predicted == label
        details.append(dict(scenario_id=s['scenario_id'], split=s['split'], cutoff_ms=s['cutoff_ms'],
                            utc=datetime.fromtimestamp(s['cutoff_ms']/1000, timezone.utc).isoformat(),
                            label=label, predicted_action=predicted, **decision))
    summary = {key: counts[key] for key in ('entries', 'entry_positive', 'direction_correct',
                                          'joint_correct', 'verified_waits', 'premature')}
    summary.update(class_totals=dict(class_totals), class_correct=dict(class_correct),
                   macro_action_recall=float(np.mean([class_correct[k]/v for k, v in class_totals.items()]))
                   if class_totals else None,
                   raw_log_loss=float(raw_loss/sum(class_totals.values())) if class_totals else None)
    return summary, details


def train(states, *, feature_schema=SCHEMA):
    seen, groups, identities = set(), {}, {}
    for s in states:
        key = (s['scenario_id'], s['cutoff_ms'])
        if key in seen or s['split'] not in SPLITS or s['label'] not in (*CLASSES, 'unlabelled'):
            raise ValueError('invalid_joint_state_partition')
        seen.add(key)
        identity = (s['group'], s['split'])
        if identities.setdefault(s['scenario_id'], identity) != identity:
            raise ValueError('joint_scenario_identity_crosses_partitions')
        if groups.setdefault(s['group'], s['split']) != s['split']:
            raise ValueError('joint_instrument_group_leakage')
    parts = {split: [s for s in states if s['split'] == split and s['label'] != 'unlabelled'] for split in SPLITS}
    if any(not part for part in parts.values()):
        raise ValueError('joint_requires_three_nonempty_partitions')
    search = []
    for r in REGULARIZATIONS:
        model = fit(parts['train'], r, feature_schema=feature_schema)
        metrics, _ = evaluate(parts['validation'], model)
        search.append(dict(regularization=r, validation=metrics))
    selected = max(search, key=lambda r: (r['validation']['macro_action_recall'],
                                        -r['validation']['raw_log_loss'], r['regularization']))
    model = fit(parts['train']+parts['validation'], selected['regularization'], feature_schema=feature_schema)
    model['fitted_scenario_ids'] = sorted({s['scenario_id'] for s in parts['train']+parts['validation']})
    model['split_ids'] = {split: sorted({s['scenario_id'] for s in states if s['split'] == split}) for split in SPLITS}
    return model, dict(validation_search=search, selected_regularization=selected['regularization'],
                       selection_uses_test=False, unlabelled_used_for_fit=False,
                       partial_strategy_family_labels_used=False)


def run(collection=COLLECTION, *, reuse_features=False):
    collection = Path(collection)
    t, out = collection/'training', collection/OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    state = json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name, sha in state['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'checkpoint_source_hash_mismatch: {name}')
    base, preparation, provenance = load_prepared_cases(collection)
    prior = t/'whole_approach_candidate'
    old_verification = json.loads((prior/'verification.json').read_text(encoding='utf-8'))
    for name, sha in old_verification['artifacts_sha256'].items():
        if digest(prior/name) != sha:
            raise ValueError(f'previous_candidate_artifact_changed: {name}')
    reviews, _ = load_reviews(collection)
    source = dict(base_preparation=provenance,
                  old_candidate_model_sha256=digest(prior/'model.json'),
                  old_candidate_predictions_sha256=digest(prior/'predictions.jsonl'),
                  baseline_direction_sha256=digest(t/'market_context_direction/model.json'),
                  baseline_entry_sha256=digest(t/'market_v2/scenario_model.json'),
                  author_sources_sha256={name: digest(t/name) for name in (
                      'author_whole_approach_20260929.json', 'author_pullback_and_retouch_20260929.json',
                      'author_full_bar_confirmation_159_20260929.json', 'author_second_bar_entry_159_20260929.json')},
                  alignment_sha256={tf: digest(t/f'market_{tf}_alignment.jsonl') for tf in ('daily', 'hourly')},
                  code_sha256={name: digest(Path(__file__).with_name(name)) for name in (
                      'unified_setup_pipeline.py', 'train_unified_setup_candidate.py',
                      'scenario_breakout_state.py', 'scenario_full_bar_confirmation.py',
                      'scenario_level_band.py', 'whole_approach_pipeline.py',
                      'scenario_hourly_atr.py', 'train_market_context_direction.py',
                      'level_structure.py', 'detector_prototype.py', 'scenario_chart_geometry.py',
                      'scenario_market_match.py', 'scenario_prerequisites.py', 'scenario_model.py',
                      'scenario_image_features.py', 'prepare_market_training.py')})
    feature_path = out/'feature_states.jsonl'
    if reuse_features:
        binding = json.loads((out/'feature_provenance.json').read_text(encoding='utf-8'))
        if binding['source'] != source or digest(feature_path) != binding['sha256']:
            raise ValueError('joint_feature_source_changed')
        states = [json.loads(line) for line in feature_path.read_text(encoding='utf-8').splitlines()]
    else:
        alignments = {tf: {r['scenario_id']: r for r in
                          (json.loads(line) for line in (t/f'market_{tf}_alignment.jsonl').read_text(encoding='utf-8').splitlines())}
                      for tf in ('daily', 'hourly')}
        histories, states = {}, []
        for index, case in enumerate(base):
            _verified_waits(case, reviews)
            data = {}
            for tf in ('daily', 'hourly'):
                key = (case[f'source_{tf}_cache'], case[f'source_{tf}_cache_sha256'])
                if key not in histories:
                    histories[key] = load_case_history(collection, case, tf)
                data[tf] = histories[key]
            band = level_band_from_alignment(collection, case, alignments[
                'daily' if case['level_method'].startswith('daily_') else 'hourly'].get(case['scenario_id']))
            if band['status'] != 'supplied_line_pixel_support':
                raise ValueError('joint_requires_valid_supplied_level_support')
            labelled = dict(zip(case['state_close_times_ms'], ['wait']*(len(case['states'])-1)+[case['direction']]))
            for cutoff in range(case['signal_d1_open_time_ms']+DAY, case['decision_time_ms']+HOUR, HOUR):
                features, snapshot = build_inputs(data['daily'], data['hourly'], case['level'], cutoff,
                    case['signal_d1_open_time_ms'], level_bounds=(band['lower'], band['upper']))
                states.append(dict(scenario_id=case['scenario_id'], group=case['group'], split=case['split'],
                                   cutoff_ms=cutoff, label=labelled.get(cutoff, 'unlabelled'),
                                   features=features, snapshot=snapshot))
            if (index+1) % 50 == 0:
                print(f'Prepared {index+1}/{len(base)} episodes', flush=True)
        feature_path.write_bytes((''.join(json.dumps(s, allow_nan=False)+'\n' for s in states)).encode('utf-8'))
        (out/'feature_provenance.json').write_bytes((json.dumps(dict(source=source, sha256=digest(feature_path)),
                                                              indent=2)+'\n').encode('utf-8'))
    model, report = train(states)
    model['provenance'] = source
    details, summaries = [], {}
    for split in SPLITS:
        summaries[split], rows = evaluate([s for s in states if s['split'] == split], model)
        details.extend(rows)
    baseline_rows = [json.loads(line) for line in (prior/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    old = {(s['scenario_id'], s['cutoff_ms']): s for s in baseline_rows}
    failures, regressions, recovered = [], [], []
    for row in details:
        if row['label'] == 'unlabelled':
            continue
        correct = row['predicted_action'] == row['label']
        previous = old[(row['scenario_id'], row['cutoff_ms'])]
        old_action = previous['predicted_direction'] if previous['candidate']['predicts_entry'] else 'wait'
        brief = {k: row[k] for k in ('scenario_id', 'split', 'utc', 'label', 'predicted_action', 'selected_setup', 'reason')}
        if not correct:
            failures.append(brief)
        if old_action == row['label'] and not correct:
            regressions.append(brief)
        if old_action != row['label'] and correct:
            recovered.append(brief)
    report.update(status='research_candidate_not_promoted', summary=summaries, failures=failures,
                  regressions_against_previous_candidate=regressions, recovered_against_previous_candidate=recovered,
                  previous_summary=json.loads((prior/'report.json').read_text(encoding='utf-8'))['summary'],
                  target_scenarios=len(base), excluded=preparation['user_skipped'], replay_states=len(states),
                  labelled_states=sum(s['label'] != 'unlabelled' for s in states),
                  unlabelled_states_scored_as_negatives=False, author_labels_changed=False,
                  closed_confirmation_readiness_is_not_fill=True,
                  automatic_strategy_selection_scope='joint action and explicit full-confirmation/pullback/post-chop branches',
                  full_strategy_family_selection_complete=False,
                  remaining_unsupported_execution_families=['one_H1_ATR_threshold', 'far_side_false_breakout_retest'],
                  entry_family_hierarchy_is_research_convention=True, fresh_independent_test=False,
                  test_scenarios_previously_observed=True, automatic_order_execution_allowed=False,
                  provenance=source)
    def write(name, value):
        (out/name).write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))
    # Reject a run that overlapped source edits; never publish mixed revisions.
    for name, sha in source['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'joint_code_changed_during_run: {name}')
    for name, sha in state['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'joint_checkpoint_source_changed_during_run: {name}')
    for name, sha in source['author_sources_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'joint_author_source_changed_during_run: {name}')
    for tf, sha in source['alignment_sha256'].items():
        if digest(t/f'market_{tf}_alignment.jsonl') != sha:
            raise ValueError(f'joint_alignment_changed_during_run: {tf}')
    write('model.json', model)
    (out/'predictions.jsonl').write_bytes((''.join(json.dumps(r, allow_nan=False)+'\n' for r in details)).encode('utf-8'))
    report['artifacts_sha256'] = {name: digest(out/name) for name in ('model.json', 'predictions.jsonl', 'feature_states.jsonl', 'feature_provenance.json')}
    write('report.json', report)
    print(json.dumps(summaries, indent=2), flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collection', type=Path, default=COLLECTION)
    parser.add_argument('--reuse-features', action='store_true')
    args = parser.parse_args()
    run(args.collection, reuse_features=args.reuse_features)
