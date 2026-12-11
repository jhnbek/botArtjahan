"""Fit and audit a separate candidate without overwriting the shipped baseline."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

from .align_scenario_market import COLLECTION, digest
from .evaluate_market_scenario_pipeline import load_case_history, _verified_waits
from .prepare_market_training import DAY, HOUR, closed_prefix
from .prepare_scenario_training import load_reviews
from .scenario_model import features_for_entry, score_features
from .train_market_context_direction import context_features, probabilities, validate_frozen_pair
from .train_market_scenario_models import load_prepared_cases
from .whole_approach_pipeline import FEATURE_NAMES, SCHEMA, entry_features, predict_entry, score
from .scenario_full_bar_confirmation import SETUP as CONFIRMATION_SETUP
from .scenario_level_band import level_band_from_alignment

OUTPUT = 'training/whole_approach_candidate'
SPLITS = ('train', 'validation', 'test')


def fit(rows, regularization):
    """Class-balanced logistic fit; only the explicitly supplied partition."""
    values, labels, weights = [], [], []
    for row in rows:
        for i, state in enumerate(row['states']):
            values.append([state[n] for n in FEATURE_NAMES])
            positive = i == len(row['states'])-1
            labels.append(float(positive))
            weights.append(1. if positive else 1./(len(row['states'])-1))
    x, y, sw = np.asarray(values), np.asarray(labels), np.asarray(weights)
    if set(labels) != {0., 1.} or not np.isfinite(x).all():
        raise ValueError('candidate_requires_finite_features_and_both_labels')
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-8] = 1.
    design = np.column_stack(((x-mean)/scale, np.ones(len(x))))
    for label in (0., 1.):
        sw[y == label] *= .5/sw[y == label].sum()
    penalty = np.asarray([regularization]*len(FEATURE_NAMES)+[0.])
    w = np.zeros(len(FEATURE_NAMES)+1)

    def loss(v):
        logits = design @ v
        return float(np.sum(sw*(np.logaddexp(0, logits)-y*logits)) + .5*np.sum(penalty*v*v))

    losses = [loss(w)]
    for _ in range(80):
        p = 1/(1+np.exp(-np.clip(design @ w, -60, 60)))
        gradient = design.T @ (sw*(p-y)) + penalty*w
        hessian = design.T @ ((sw*p*(1-p))[:, None]*design) + np.diag(penalty+1e-9)
        step = np.linalg.solve(hessian, gradient)
        rate = 1.
        while rate > 1e-8 and loss(w-rate*step) > losses[-1]:
            rate *= .5
        w -= rate*step
        losses.append(loss(w))
        if max(abs(rate*step)) < 1e-7:
            break
    return dict(feature_schema=SCHEMA, feature_names=list(FEATURE_NAMES),
                mean=mean.tolist(), scale=scale.tolist(), weights=w[:-1].tolist(),
                bias=float(w[-1]), regularization=regularization,
                research_only=True, automatic_order_execution_allowed=False,
                objective_history=losses)


def entry_metrics(rows, model):
    counts = Counter()
    for row in rows:
        for i, state in enumerate(row['states']):
            label = 'entry' if i == len(row['states'])-1 else 'wait'
            counts[label] += 1
            counts[label+'_positive'] += int(score(state, model) >= 0)
    recall = counts['entry_positive']/counts['entry']
    specificity = 1-counts['wait_positive']/counts['wait'] if counts['wait'] else None
    return dict(counts, entry_recall=recall, wait_specificity=specificity,
                balanced_accuracy=(recall+specificity)/2 if specificity is not None else recall)


def train(rows):
    groups = {}
    seen = set()
    for row in rows:
        if row['scenario_id'] in seen or row['split'] not in SPLITS:
            raise ValueError('invalid_candidate_partition')
        seen.add(row['scenario_id'])
        if groups.setdefault(row['group'], row['split']) != row['split']:
            raise ValueError('candidate_instrument_group_leakage')
    parts = {s: [r for r in rows if r['split'] == s] for s in SPLITS}
    search = []
    for r in (.01, .1, 1.):
        m = fit(parts['train'], r)
        search.append(dict(regularization=r, validation=entry_metrics(parts['validation'], m)))
    best = max(search, key=lambda r: (r['validation']['balanced_accuracy'], r['regularization']))
    model = fit(parts['train']+parts['validation'], best['regularization'])
    model['fitted_scenario_ids'] = sorted(r['scenario_id'] for r in rows if r['split'] != 'test')
    model['split_ids'] = {s: sorted(r['scenario_id'] for r in parts[s]) for s in SPLITS}
    return model, dict(validation_search=search, selected_regularization=best['regularization'],
                       selection_uses_test=False,
                       entry_metrics_author_side_before_rules={s: entry_metrics(parts[s], model) for s in SPLITS})


def summarize(details, name):
    entries = [d for d in details if d['label'] == 'entry']
    waits = [d for d in details if d['label'] == 'verified_wait']
    return dict(entries=len(entries), direction_correct=sum(d['direction_correct'] for d in entries),
                entry_positive=sum(d[name]['predicts_entry'] for d in entries),
                joint_correct=sum(d['direction_correct'] and d[name]['predicts_entry'] for d in entries),
                verified_waits=len(waits), premature=sum(d[name]['predicts_entry'] for d in waits))


def run(collection=COLLECTION, *, continuous=False):
    collection = Path(collection)
    t = collection/'training'
    state = json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    mismatches = [p for p, sha in state['artifacts_sha256'].items() if digest(t/p) != sha]
    if mismatches:
        raise ValueError(f'baseline_transfer_hash_mismatch: {mismatches}')
    baseline = t/'revisions/before_whole_approach_923d9663'
    if not (baseline/'baseline_manifest.json').is_file():
        raise ValueError('preserve_baseline_before_candidate_training')
    for p, sha in json.loads((baseline/'baseline_manifest.json').read_text()).items():
        if digest(baseline/p) != sha:
            raise ValueError(f'baseline_archive_changed: {p}')
    base, preparation, provenance = load_prepared_cases(collection)
    reviews, _ = load_reviews(collection)
    direction = json.loads((t/'market_context_direction/model.json').read_text(encoding='utf-8'))
    entry = json.loads((t/'market_v2/scenario_model.json').read_text(encoding='utf-8'))
    entry_report = json.loads((t/'market_v2/training_report.json').read_text(encoding='utf-8'))
    validate_frozen_pair(base, direction, entry, entry_report, provenance)
    cache = {}

    def history(c, tf):
        key = c[f'source_{tf}_cache']
        if key not in cache:
            cache[key] = load_case_history(collection, c, tf)
        return cache[key]

    rows = []
    for c in base:
        _verified_waits(c, reviews)
        h = history(c, 'hourly')
        states = [entry_features(h, c['level'], cut, c['signal_d1_open_time_ms']+DAY,
                                 c['direction'])[0] for cut in c['state_close_times_ms']]
        rows.append(dict(scenario_id=c['scenario_id'], group=c['group'], split=c['split'],
                         states=states, state_close_times_ms=c['state_close_times_ms']))
    model, report = train(rows)
    model['breakout_policy'] = dict(
        version='symmetric_half_atr_pullback_and_post_chop_touch_v1',
        pullback_measure='body', pullback_threshold_atr=.5,
        extended_threshold_atr=1., atr_freeze='last_closed_H1_before_counterbar_open',
        first_breakout_rule='prior_at_least_1_ATR_contract_preserved_2_ATR_is_author_example')
    model['entry_setup'] = 'learned_readiness_with_breakout_filter'
    confirmation_model = {**model, 'entry_setup': CONFIRMATION_SETUP, 'execution_policy': 'immediate_close'}
    alignments = {tf: {r['scenario_id']: r for r in
                      (json.loads(line) for line in (t/f'market_{tf}_alignment.jsonl').read_text(encoding='utf-8').splitlines()
                       if line.strip())} for tf in ('daily', 'hourly')}
    level_bands = {c['scenario_id']: level_band_from_alignment(
                       collection, c, alignments['daily' if c['level_method'].startswith('daily_') else 'hourly'].get(c['scenario_id']))
                   for c in base}
    details = []
    for c in base:
        d, h = history(c, 'daily'), history(c, 'hourly')
        labeled = dict(zip(c['state_close_times_ms'], ['verified_wait']*(len(c['states'])-1)+['entry']))
        cutoffs = range(c['signal_d1_open_time_ms']+DAY, c['decision_time_ms']+HOUR, HOUR) if continuous else labeled
        for cut in cutoffs:
            features, _ = context_features(d, h, c['level'], cut, c['signal_d1_open_time_ms'])
            probability = float(probabilities([dict(features=features)], direction)[0][0])
            side = 'long' if probability >= .5 else 'short'
            raw = score_features(features_for_entry(closed_prefix(h, cut, HOUR), c['level'], side), entry)
            candidate = predict_entry(h, c['level'], cut, c['signal_d1_open_time_ms']+DAY, side, model)
            band = level_bands[c['scenario_id']]
            if band['status'] == 'supplied_line_pixel_support':
                confirmation = predict_entry(
                    h, c['level'], cut, c['signal_d1_open_time_ms']+DAY, side, confirmation_model,
                    level_bounds=(band['lower'], band['upper']))
            else:
                confirmation = dict(predicts_entry=False, execution_signal=False,
                                    status='level_band_unavailable', reason=band.get('reason'))
            details.append(dict(scenario_id=c['scenario_id'], split=c['split'],
                                cutoff_ms=cut, utc=datetime.fromtimestamp(cut/1000, timezone.utc).isoformat(),
                                label=labeled.get(cut, 'unlabelled'), author_direction=c['direction'],
                                predicted_direction=side, direction_correct=side == c['direction'],
                                author_long_probability=probability,
                                baseline=dict(raw_entry_score=raw, predicts_entry=raw >= 0), candidate=candidate,
                                confirmation_branch=confirmation, level_band=band))
    summary = {s: {name: summarize([d for d in details if d['split'] == s], name)
                   for name in ('baseline', 'candidate', 'confirmation_branch')} for s in SPLITS}
    failures = [dict(scenario_id=d['scenario_id'], split=d['split'], utc=d['utc'],
                     author_direction=d['author_direction'], predicted_direction=d['predicted_direction'],
                     failure='premature' if d['label'] == 'verified_wait' else
                     'direction_and_entry' if not d['direction_correct'] and not d['candidate']['predicts_entry'] else
                     'direction' if not d['direction_correct'] else 'entry_miss',
                     score=d['candidate']['raw_entry_score'],
                     approach_gate_blocked=d['candidate']['automatic_approach_gate']['blocked'],
                     approach_status=d['candidate']['automatic_approach_gate']['status']) for d in details
                if (d['label'] == 'entry' and not (d['direction_correct'] and d['candidate']['predicts_entry']))
                or (d['label'] == 'verified_wait' and d['candidate']['predicts_entry'])]
    regressions = [dict(scenario_id=d['scenario_id'], split=d['split'], utc=d['utc'], label=d['label'])
                   for d in details if d['label'] in ('entry', 'verified_wait')
                   and d['baseline']['predicts_entry'] == (d['label'] == 'entry')
                   and d['candidate']['predicts_entry'] != (d['label'] == 'entry')]
    code_files = ('whole_approach_pipeline.py', 'train_whole_approach_candidate.py',
                  'scenario_breakout_approach.py', 'scenario_breakout_state.py', 'scenario_hourly_atr.py',
                  'scenario_full_bar_confirmation.py', 'scenario_level_band.py',
                  'train_market_context_direction.py', 'scenario_model.py')
    model['provenance'] = dict(base=provenance, direction_model_sha256=digest(t/'market_context_direction/model.json'),
                               baseline_entry_sha256=digest(t/'market_v2/scenario_model.json'),
                               author_rule_sha256=digest(t/'author_whole_approach_20260929.json'),
                               author_pullback_sha256=digest(t/'author_pullback_and_retouch_20260929.json'),
                               author_confirmation_sha256=digest(t/'author_full_bar_confirmation_159_20260929.json'),
                               level_alignment_sha256={tf: digest(t/f'market_{tf}_alignment.jsonl') for tf in ('daily', 'hourly')},
                               code_sha256={n: digest(Path(__file__).with_name(n)) for n in code_files})
    report.update(summary=summary, failures=failures, regressions=regressions,
                  target_scenarios=len(base), excluded=preparation['user_skipped'],
                  continuous_replay=continuous, replay_states=len(details),
                  unlabelled_states=sum(d['label'] == 'unlabelled' for d in details),
                  unlabelled_states_scored_as_negatives=False, direction_weights_changed=False,
                  labels_changed=False, fresh_independent_test=False,
                  automatic_order_execution_allowed=False,
                  status='research_candidate_not_promoted',
                  confirmation_branch_scope=dict(
                      fixed_setup_for_every_case=True, setup_selected_by_scenario_or_teacher=False,
                      direction_from_frozen_model=True, automatic_setup_selection_solved=False,
                      level_band_coverage=dict(Counter(b['status'] for b in level_bands.values())),
                      level_bands_are_static_retrospective_chart_calibration=True,
                      optional_proximity_policy='0.2-0.3% from supplied level, after confirmation; no assumed fills',
                      proximity_policy_scored_as_labelled_entry=False,
                      exact_fill_assumed=False),
                  unresolved=['exact accumulation boundary is an explicit operational price-anchor convention',
                              'mapped level uncertainty may change borderline retouch classification',
                              'H1 proxies do not establish intrabar execution'],
                  provenance=model['provenance'])
    folder = collection/OUTPUT
    folder.mkdir(parents=True, exist_ok=True)

    def write(name, value):
        (folder/name).write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))

    write('model.json', model)
    confirmation_model['provenance'] = model['provenance']
    write('confirmation_model.json', confirmation_model)
    write('confirmation_proximity_model.json', {**confirmation_model, 'execution_policy': 'wait_for_level_proximity'})
    (folder/'cases.jsonl').write_bytes((''.join(json.dumps(r, allow_nan=False)+'\n' for r in rows)).encode('utf-8'))
    (folder/'predictions.jsonl').write_bytes((''.join(json.dumps(r, allow_nan=False)+'\n' for r in details)).encode('utf-8'))
    report['artifacts_sha256'] = {n: digest(folder/n) for n in (
        'model.json', 'confirmation_model.json', 'confirmation_proximity_model.json', 'cases.jsonl', 'predictions.jsonl')}
    write('report.json', report)
    print(json.dumps(summary, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collection', type=Path, default=COLLECTION)
    parser.add_argument('--continuous', action='store_true')
    args = parser.parse_args()
    run(args.collection, continuous=args.continuous)
