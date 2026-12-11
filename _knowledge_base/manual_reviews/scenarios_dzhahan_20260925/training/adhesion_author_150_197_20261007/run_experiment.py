"""Reconcile author windows and evaluate two conditional boundary mechanisms.

Feature design uses these train examples. Group-held-out checks below are
development diagnostics, not an independent estimate of trading performance.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_adhesion_boundary import (
    describe_boundary_extension, fit_boundary_limit, score_boundary_extension)
from knowledge_bot.scenario_adhesion_boundary_context import (
    describe_context_boundary, fit_context_boundary, score_context_boundary)

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent
OLD = T / 'adhesion_boundary_20261007'
HOUR = 3_600_000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2,
                                allow_nan=False) + '\n').encode('utf-8'))


def stamp(value):
    return int(datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp() * 1000)


def summary(predictions):
    result = dict(samples=len(predictions), correct_decided=0,
                  incorrect_decided=0, unknown=0)
    for prediction in predictions:
        result['unknown' if prediction['boundary_decision'] == 'unknown' else
               'correct_decided' if prediction['boundary_decision'] == prediction['label']
               else 'incorrect_decided'] += 1
    return result


def status_of(scores):
    decisions = [score['boundary_decision'] for score in scores]
    return ('contains_stop_boundary' if 'stop' in decisions else
            'unresolved_boundary' if 'unknown' in decisions else
            'within_observed_continuation_support')


def run():
    before = read(OUT / 'previous_checkpoint/TRAINING_STATE.json')
    for name, checksum in before['artifacts_sha256'].items():
        path = (OUT / 'previous_checkpoint/NEXT_MODEL_TASKS.json'
                if name == 'NEXT_MODEL_TASKS.json' else T / name)
        assert sha(path) == checksum, name
    for name, checksum in before['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == checksum, name
    sources = {}

    def track(path):
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        return read(path)

    author = track(OUT / 'author_labels.json')
    reviewed = track(OLD / 'review_windows.json')
    base_samples = track(OLD / 'boundary_training_samples.json')
    old_model = track(OLD / 'model.json')
    cases, preparation, provenance = load_prepared_cases(COLLECTION)
    cases = {case['scenario_id']: case for case in cases}
    for path in (T / 'market_v2/cases.jsonl', T / 'market_v2/preparation_report.json'):
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
    for label in author['windows']:
        case = cases[label['scenario_id']]
        assert case['split'] == label['split'] == 'train'
        review = next(w for w in reviewed['windows'] if w['scenario_id'] == label['scenario_id'])
        assert review['level'] == case['level']
        start, end = stamp(label['start_utc']), stamp(label['end_exclusive_utc'])
        assert start == review['start_ms'] and end - start == label['bar_count'] * HOUR
        history = load_case_history(COLLECTION, case, 'hourly')
        path = COLLECTION / case['source_hourly_cache']
        assert sha(path) == case['source_hourly_cache_sha256'] == review['source_hourly_cache_sha256']
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        transitions = [(count, 'continue', None) for count in range(1, label['bar_count'])]
        excluded = label['excluded_extension']
        if excluded:
            assert stamp(excluded['open_utc']) == end
            assert stamp(excluded['close_utc']) == end + HOUR
            transitions.append((label['bar_count'], 'stop', 'level_departure'))
        for count, boundary_label, reason in transitions:
            prefix_end = start + count * HOUR
            desc = describe_boundary_extension(history, case['level'], start, prefix_end)
            base_samples.append(dict(id=f"{label['group_id']}_append_{count + 1}",
                group_id=label['group_id'], scenario_id=label['scenario_id'], split='train',
                label=boundary_label, stop_reason=reason, features=desc['features'], description=desc,
                source=OUT.name + '/author_labels.json',
                label_scope='membership_of_next_bar_in_author_group_not_entry_permission'))
    assert Counter(s['label'] for s in base_samples) == {'continue': 17, 'stop': 2}
    old_predictions = [dict(sample_id=s['id'], label=s['label'],
        **score_boundary_extension(s['description'], old_model)) for s in base_samples]
    write(OUT / 'old_model_new_labels.json', dict(predictions=old_predictions,
        summary=summary(old_predictions), previous_model_compatible_with_new_labels=False))
    old_fits = {key: fit_boundary_limit(base_samples, feature=key)
                for key in base_samples[0]['features']}
    assert all(fit['status'] == 'training_boundaries_not_separable' for fit in old_fits.values())
    write(OUT / 'old_feature_separability.json', old_fits)

    samples = []
    for sample in base_samples:
        desc = sample['description']
        bars = desc['prior24_bars'] + desc['prefix_bars'] + [desc['next_bar']]
        context = describe_context_boundary(bars, desc['level'], desc['start_ms'], desc['prefix_end_ms'])
        reason = ('range_expansion' if sample['id'] == 'ETH_20260725_excluded_third_bar'
                  else sample.get('stop_reason'))
        samples.append(dict(id=sample['id'], group_id=sample['group_id'], split='train',
            label=sample['label'], stop_reason=reason, features=context['features'],
            description=context, source=sample['source'],
            label_scope='conditional_extension_membership_not_generic_adhesion_or_entry'))
    write(OUT / 'boundary_training_samples.json', samples)
    model = fit_context_boundary(samples)
    model.update(provenance=dict(source_sha256=sources.copy(),
        feature_design_used_these_train_labels=True,
        prior_context_H1=3, context_length_is_research_convention=True,
        other_contexts_explored_descriptively=[5, 8],
        thresholds_are_learned_not_author_rules=True), runtime_promoted=False)
    write(OUT / 'model.json', model)
    predictions = [dict(sample_id=s['id'], group_id=s['group_id'], label=s['label'],
        **score_context_boundary(s['description'], model)) for s in samples]
    assert summary(predictions) == dict(samples=19, correct_decided=19, incorrect_decided=0, unknown=0)
    write(OUT / 'training_predictions.json', predictions)
    folds = []
    for group in sorted({s['group_id'] for s in samples}):
        train = [s for s in samples if s['group_id'] != group]
        held = [s for s in samples if s['group_id'] == group]
        fitted = fit_context_boundary(train)
        scores = [dict(sample_id=s['id'], label=s['label'],
            **score_context_boundary(s['description'], fitted)) for s in held]
        folds.append(dict(held_out_source_group=group,
            train_group_ids=sorted({s['group_id'] for s in train}),
            train_sample_count=len(train), model=fitted, predictions=scores))
    fold_summary = summary([prediction for fold in folds for prediction in fold['predictions']])
    write(OUT / 'development_group_folds.json', dict(folds=folds, summary=fold_summary,
        independent_validation=False, feature_design_used_all_these_train_groups=True,
        each_stop_mechanism_has_one_author_example=True))
    checks = []
    for sample in samples:
        desc = sample['description']['base_description']
        bars = desc['prior24_bars'] + desc['prefix_bars'] + [desc['next_bar']]
        future = dict(open_time_ms=desc['known_at_ms'], close_time_ms=desc['known_at_ms'] + HOUR,
            open=float('nan'), high=float('nan'), low=float('nan'), close=float('nan'))
        actual = describe_context_boundary(bars + [future], desc['level'], desc['start_ms'], desc['prefix_end_ms'])
        assert actual == sample['description']
        transformed_scores = []
        for factor, mirror in ((.001, False), (.01, False), (1000, False), (1, True)):
            changed = deepcopy(bars)
            for bar in changed:
                o, h, l, c = (bar[key] for key in ('open', 'high', 'low', 'close'))
                if mirror:
                    bar.update(open=2 * desc['level'] - o, high=2 * desc['level'] - l,
                               low=2 * desc['level'] - h, close=2 * desc['level'] - c)
                else:
                    bar.update(open=o * factor, high=h * factor, low=l * factor, close=c * factor)
            transformed = describe_context_boundary(changed, desc['level'] * factor,
                desc['start_ms'], desc['prefix_end_ms'])
            decision = score_context_boundary(transformed, model)['boundary_decision']
            assert decision == sample['label'], (sample['id'], factor, mirror, decision)
            transformed_scores.append(dict(scale=factor, mirror=mirror, decision=decision))
        checks.append(dict(sample_id=sample['id'], future_poison_invariance=True,
            decision_transformations=transformed_scores))
    write(OUT / 'invariance_checks.json', checks)

    labels = track(T / 'adhesion_full_range_scan_20261007/training_label_view.json')
    for existing in labels['positive_windows']:
        existing['evidence'] = '../adhesion_full_range_scan_20261007/' + existing['evidence']
    for label in author['windows']:
        labels['positive_windows'].append(dict(id=label['group_id'], scenario_id=label['scenario_id'],
            start_ms=stamp(label['start_utc']), known_at_ms=stamp(label['end_exclusive_utc']),
            H1_count=label['bar_count'], label=True, evidence='author_labels.json',
            origin='explicit_latest_author_reply'))
    labels['boundary_constraints'].append(dict(example_id='scenario150',
        retained_UTC='2025-03-25T08:00:00Z/2025-03-25T11:00:00Z',
        excluded_bar_UTC='2025-03-25T11:00:00Z/2025-03-25T12:00:00Z',
        source='author_labels.json', generic_negative_label=False))
    labels['used_to_fit_new_model'] = True
    labels['model_scope'] = 'conditional_boundary_only'
    assert len(labels['positive_windows']) == 8
    assert sum(w['H1_count'] for w in labels['positive_windows']) == 25
    write(OUT / 'training_label_view.json', labels)

    old_windows = OLD / 'window_boundary_diagnostics.jsonl.gz'
    sources[old_windows.relative_to(ROOT).as_posix()] = sha(old_windows)
    counts, changes = Counter(), Counter()
    current, history, case_ids = None, None, set()
    row_count = 0
    with gzip.open(old_windows, 'rt', encoding='utf-8') as previous, \
            (OUT / 'window_boundary_diagnostics.jsonl.gz').open('wb') as raw, \
            gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as output:
        for line in previous:
            old = json.loads(line)
            case = cases[old['scenario_id']]
            assert case['split'] == old['split'] == 'train' and old['label'] is None
            origin = case['signal_d1_open_time_ms'] + 24 * HOUR
            assert origin <= old['start_ms'] < old['known_at_ms'] < origin + 30 * HOUR
            if current != old['scenario_id']:
                history = load_case_history(COLLECTION, case, 'hourly')
                current = old['scenario_id']
                sources[(COLLECTION / case['source_hourly_cache']).relative_to(ROOT).as_posix()] = case['source_hourly_cache_sha256']
            evidence = [b for b in history if old['start_ms'] - 24 * HOUR <= b['open_time_ms'] < old['known_at_ms']]
            scores = []
            for count in range(1, old['bar_count']):
                desc = describe_context_boundary(evidence, old['level'], old['start_ms'], old['start_ms'] + count * HOUR)
                score = score_context_boundary(desc, model)
                scores.append({key: score[key] for key in ('boundary_decision', 'reason_type', 'reason', 'known_at_ms', 'head_scores')})
            status = status_of(scores)
            counts[status] += 1
            changes[old['boundary_status'] + ' -> ' + status] += 1
            row = dict(scenario_id=old['scenario_id'], split='train', symbol=old['symbol'], level=old['level'],
                start_ms=old['start_ms'], known_at_ms=old['known_at_ms'], bar_count=old['bar_count'],
                old_boundary_status=old['boundary_status'], boundary_status=status, extensions=scores,
                label=None, adhesion_confirmed=None, entry=None)
            output.write((json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8'))
            row_count += 1
            case_ids.add(old['scenario_id'])
            if row_count % 5000 == 0:
                print(json.dumps(dict(windows=row_count)), flush=True)
    assert row_count == 28294 and len(case_ids) == 267
    for name, checksum in sources.items():
        assert sha(ROOT / name) == checksum, name
    code = {path.relative_to(ROOT).as_posix(): sha(path) for path in (
        Path(__file__).resolve(), ROOT / 'knowledge_bot/scenario_adhesion_boundary_context.py')}
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(), training_groups=8,
        positive_group_bars=25, training_samples=19, continuation_labels=17, stop_labels=2,
        stop_labels_per_reason={'range_expansion': 1, 'level_departure': 1},
        old_model_summary=summary(old_predictions), training_summary=summary(predictions),
        all_six_old_scalar_features_unseparable=True, development_group_fold_summary=fold_summary,
        independent_validation=False, feature_design_used_these_train_examples=True,
        prior3_is_research_convention_not_author_rule=True,
        train_windows=row_count, train_cases=len(case_ids), window_boundary_counts=counts,
        changed_window_statuses=sum(n for key, n in changes.items() if len(set(key.split(' -> '))) > 1),
        window_status_transition_counts=changes,
        automatic_adhesion_classifier_validated=False, validation_or_test_windows_used=0,
        trading_runtime_changed=False, entry_or_direction_model_changed=False,
        entry_permission_from_150_exclusion_inferred=False, profit_replayed=False,
        unknown_window_labels_preserved=True, automatic_order_execution_allowed=False,
        overall_goal_complete=False, source_sha256=sources, code_sha256=code,
        corpus_provenance=provenance)
    write(OUT / 'report.json', report)
    print(json.dumps({key: report[key] for key in ('old_model_summary', 'training_summary',
        'development_group_fold_summary', 'window_boundary_counts', 'changed_window_statuses')}, indent=2), flush=True)


if __name__ == '__main__':
    run()
