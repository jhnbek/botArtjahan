"""Refit the frozen action features with the latest 17 author corrections.

This runner creates a separate research model. It never rewrites source labels,
features, baseline models, execution policies, or the live training checkpoint.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import numpy as np

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_confirmation_zone_policy import write
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.train_corrected_action_candidate import execute
from knowledge_bot.train_unified_setup_candidate import train, evaluate
from knowledge_bot.unified_setup_pipeline import action_probabilities, FEATURE_NAMES, CLASSES
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.scenario_daily_prerequisite_ledger import (
    build_daily_prerequisite_ledger, predict_daily_majority_candidate)
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes


OUT = COLLECTION / 'training/main_action_refit_20261007'
SPLITS = ('train', 'validation', 'test')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def describe(decision):
    return {k: decision.get(k) for k in (
        'action', 'predicted_direction', 'chosen_direction', 'selected_setup',
        'reason', 'execution_signal', 'setup_cycle', 'setup_expiry')}


def numeric_model(model):
    return {k: model[k] for k in ('feature_names', 'classes', 'mean', 'scale',
        'weights', 'bias', 'regularization', 'fitted_scenario_ids')}


def main():
    t = COLLECTION / 'training'
    OUT.mkdir(parents=True, exist_ok=True)
    checkpoint_dir = OUT / 'source_checkpoint'
    checkpoint_dir.mkdir(exist_ok=True)
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        target = checkpoint_dir / name
        if not target.exists():
            target.write_bytes((t / name).read_bytes())
    checkpoint = read(checkpoint_dir / 'TRAINING_STATE.json')
    for name, sha in checkpoint['artifacts_sha256'].items():
        path = checkpoint_dir / name if name == 'NEXT_MODEL_TASKS.json' else t / name
        if digest(path) != sha:
            raise ValueError('source_checkpoint_mismatch:' + name)
    states_path = t / 'confirmation_distance_20261002/training_states.jsonl'
    labels_path = t / 'confirmation_distance_20261002/labels_verification.json'
    labels = read(labels_path)
    if digest(states_path) != labels['training_states_sha256']:
        raise ValueError('latest_corrected_label_view_changed')
    for name, sha in labels['source_sha256'].items():
        if digest(t / name) != sha:
            raise ValueError('label_source_changed:' + name)
    states = [json.loads(line) for line in states_path.read_bytes().splitlines()]
    original = [json.loads(line) for line in
        (t / 'unified_setup_candidate/feature_states.jsonl').read_bytes().splitlines()]
    if len(states) != 2433 or len(original) != len(states):
        raise ValueError('state_count_changed')
    actual_changes = []
    for old, new in zip(original, states):
        if {k: v for k, v in old.items() if k != 'label'} != {
                k: v for k, v in new.items() if k != 'label'}:
            raise ValueError('non_label_training_input_changed')
        if old['label'] != new['label']:
            actual_changes.append(dict(scenario_id=new['scenario_id'], split=new['split'],
                cutoff_ms=new['cutoff_ms'], original_label=old['label'], current_label=new['label']))
    if actual_changes != labels['changes'] or len(actual_changes) != 17:
        raise ValueError('latest17_label_changes_mismatch')
    cases, _, preparation = load_prepared_cases(COLLECTION)
    cases = {c['scenario_id']: c for c in cases}
    if len(cases) != 404 or {s['scenario_id'] for s in states} != set(cases):
        raise ValueError('case_coverage_changed')
    for s in states:
        case = cases[s['scenario_id']]
        if (s['group'], s['split']) != (case['group'], case['split']):
            raise ValueError('frozen_group_or_split_changed')
    source_names = [
        'confirmation_distance_20261002/training_states.jsonl',
        'confirmation_distance_20261002/labels_verification.json',
        'confirmation_distance_20261002/report.json',
        'confirmation_distance_20261002/supervision_195.json',
        'unified_setup_candidate/model.json',
        'unified_setup_candidate/feature_states.jsonl',
        'market_v2/cases.jsonl',
        'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_264_20261006/review_inputs.json',
        'no_reaction_264_20261006/boundary_predictions.json',
        'confirmation_distance_20261002/minute_replay.json',
        'no_reaction_264_20261006/minutes/264.json',
        'no_reaction_264_20261006/minute_replay.json',
    ]
    source = {name: digest(t / name) for name in source_names}
    code = {str(p): digest(p) for p in Path('knowledge_bot').glob('*.py')}
    code[str(Path(__file__).resolve())] = digest(Path(__file__))
    old_model = read(t / 'unified_setup_candidate/model.json')
    print('Fitting latest17 corrected labels with unchanged train/validation selection.', flush=True)
    model, fitting = train(states)
    fit_states = [s for s in states if s['split'] != 'test' and s['label'] != 'unlabelled']
    test_ids = {s['scenario_id'] for s in states if s['split'] == 'test'}
    if test_ids.intersection(model['fitted_scenario_ids']):
        raise ValueError('test_fit_overlap')
    fit_x = np.asarray([[s['features'][n] for n in FEATURE_NAMES] for s in fit_states])
    expected_scale = fit_x.std(axis=0)
    expected_scale[expected_scale < 1e-8] = 1.
    # Preserve the trainer's actual train-then-validation summation order.
    ordered_fit = [s for part in ('train', 'validation') for s in fit_states if s['split'] == part]
    ordered_x = np.asarray([[s['features'][n] for n in FEATURE_NAMES] for s in ordered_fit])
    ordered_scale = ordered_x.std(axis=0)
    ordered_scale[ordered_scale < 1e-8] = 1.
    if not (np.array_equal(model['mean'], ordered_x.mean(axis=0)) and
            np.array_equal(model['scale'], ordered_scale)):
        raise ValueError('fitting_normalization_mismatch')
    poisoned = deepcopy(states)
    for s in poisoned:
        if s['split'] == 'test':
            s['features'] = {k: v + 1e12 for k, v in s['features'].items()}
            if s['label'] != 'unlabelled':
                s['label'] = {'wait': 'long', 'long': 'short', 'short': 'wait'}[s['label']]
    poison_model, poison_selection = train(poisoned)
    if numeric_model(poison_model) != numeric_model(model) or poison_selection != fitting:
        raise ValueError('test_data_influenced_fitting_or_selection')
    model['provenance'] = dict(source_sha256=source, code_sha256=code,
        label_view='confirmation_distance_20261002/training_states.jsonl',
        latest_corrected_states=17, feature_inputs_recomputed=False)
    model['training_scope'] = 'latest17_corrected_joint_actions_not_execution_policy_selection'
    write(OUT / 'model.json', model)
    write(OUT / 'fitting.json', fitting)

    raw_metrics, readiness = {}, {}
    for split in SPLITS:
        part = [s for s in states if s['split'] == split]
        readiness[split] = {}
        raw_metrics[split] = {}
        for name, active in (('frozen', old_model), ('refitted', model)):
            metrics, _ = evaluate(part, active)
            readiness[split][name] = metrics
            counts = Counter()
            for s in part:
                if s['label'] == 'unlabelled':
                    continue
                probabilities = action_probabilities(s['features'], active)
                action = max(CLASSES, key=lambda k: probabilities[k])
                label = s['label']
                counts['labelled'] += 1
                counts['correct'] += action == label
                counts['wait_labels' if label == 'wait' else 'positive_labels'] += 1
                counts['signals_on_verified_wait'] += label == 'wait' and action != 'wait'
                counts['wrong_direction_on_positive'] += label in ('long', 'short') and action not in ('wait', label)
                counts['correct_positive'] += label in ('long', 'short') and action == label
            raw_metrics[split][name] = counts

    accumulation = read(t / 'direction_accumulation_reviews_20261002/review_inputs.json')
    direction = read(t / 'direction_false_breakout_262_20261005/direction_review_inputs.json')
    no_reaction = read(t / 'no_reaction_264_20261006/review_inputs.json')
    policies = {int(k): v for k, v in read(t / 'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    old_rows = {(r['scenario_id'], r['cutoff_ms']): r for r in read(t / 'no_reaction_264_20261006/boundary_predictions.json')}
    histories, ledgers, majorities = {}, {}, {}
    summaries = {split: Counter() for split in SPLITS}
    rows, changes, blocked, recovered, wrong, wait_errors, parity = [], [], [], [], [], [], []
    state_map = {(s['scenario_id'], s['cutoff_ms']): s for s in states}

    def review_kwargs(sid):
        return dict(intraday_accumulation_review=accumulation.get(str(sid)),
            direction_prerequisite_review=direction.get(str(sid)),
            no_reaction_review=no_reaction.get(str(sid)),
            market_symbol=cases[sid]['market_symbol'], market_category=cases[sid]['market_category'])

    def executor(s, active):
        sid, at = s['scenario_id'], s['cutoff_ms']
        case, hist = cases[sid], histories[sid]
        bounds = s['snapshot']['sides']['long']['confirmation']['level_bounds']
        event = dict(price=s['snapshot']['last_closed_price'], observed_at_ms=at)
        result = execute(case, hist, s, active, policies.get(sid, 'at_confirmation'))
        result = apply_pre_daily_reclaim(result, hist['hourly'], case['level'], at,
            case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        result = apply_daily_tie_confirmation(result, ledgers[sid], majorities[sid], hist['hourly'],
            case['level'], at, case['signal_d1_open_time_ms'], level_bounds=bounds)
        return apply_reviewed_no_reaction_breakout(result, ledgers[sid], majorities[sid], hist['hourly'],
            case['level'], at, case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)

    focus = {95, 129, 143, 145, 159, 173, 195, 260, 262, 264, 283, 323}
    for index, s in enumerate(sorted(states, key=lambda r: (r['scenario_id'], r['cutoff_ms']))):
        sid, at = s['scenario_id'], s['cutoff_ms']
        case = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')}
            ledgers[sid] = build_daily_prerequisite_ledger(histories[sid]['daily'], case['level'],
                case['signal_d1_open_time_ms'] + DAY, case['signal_d1_open_time_ms'], **review_kwargs(sid))
            majorities[sid] = count_prerequisites(ledgers[sid]['facts'], ledgers[sid]['context_known_at_ms'])
        previous, current = executor(s, old_model), executor(s, model)
        historical = old_rows[(sid, at)]
        if previous['action'] != historical['candidate_action']:
            raise ValueError(f'frozen_current_executor_differs_from_saved:{sid}:{at}')
        row = dict(scenario_id=sid, split=s['split'], cutoff_ms=at, utc=utc(at), label=s['label'],
            frozen=describe(previous), refitted=describe(current),
            prerequisite_counts=majorities[sid]['counts'])
        rows.append(row)
        action_changed = previous['action'] != current['action']
        if action_changed:
            changes.append(row)
        if sid in focus or action_changed:
            bounds = s['snapshot']['sides']['long']['confirmation']['level_bounds']
            for name, active, expected in (('frozen', old_model, previous), ('refitted', model, current)):
                public = predict_daily_majority_candidate(histories[sid]['daily'], histories[sid]['hourly'],
                    case['level'], at, case['signal_d1_open_time_ms'], active,
                    entry_policy=policies.get(sid, 'at_confirmation'), level_bounds=bounds,
                    price_event=dict(price=s['snapshot']['last_closed_price'], observed_at_ms=at),
                    **review_kwargs(sid))
                if describe(public) != describe(expected):
                    raise ValueError(f'public_executor_parity_failed:{sid}:{at}:{name}')
                parity.append(dict(scenario_id=sid, cutoff_ms=at, model=name, identical=True))
        counts = summaries[s['split']]
        counts['states'] += 1
        label = s['label']
        if label == 'unlabelled':
            counts['unknown_states'] += 1
            for name, decision in (('frozen', previous), ('refitted', current)):
                counts[name + '_signals_on_unlabelled_not_scored'] += decision['execution_signal']
            continue
        if label == 'wait':
            counts['verified_waits'] += 1
            for name, decision in (('frozen', previous), ('refitted', current)):
                counts[name + '_verified_wait_violations'] += decision['execution_signal']
            if current['execution_signal']:
                wait_errors.append(row)
        else:
            counts['positive_boundary_labels'] += 1
            for name, decision in (('frozen', previous), ('refitted', current)):
                counts[name + '_correct_boundary_actions'] += decision['action'] == label
                counts[name + '_wrong_direction_actions'] += decision['action'] not in ('wait', label)
                counts[name + '_missed_boundary_actions'] += decision['action'] == 'wait'
            if previous['action'] == label and current['action'] != label:
                blocked.append(row)
            if previous['action'] != label and current['action'] == label:
                recovered.append(row)
            if current['action'] not in ('wait', label):
                wrong.append(row)
        if (index + 1) % 400 == 0:
            print(f'Compared {index + 1}/{len(states)} current execution boundaries.', flush=True)

    # Re-evaluate the three explicit deferred intrabar executions with the same
    # current public executor. Minute observations never enter the H1 fit.
    previous_minutes = {r['scenario_id']: r for r in read(t / 'confirmation_distance_20261002/minute_replay.json')}
    minute_rows = []
    for sid in (195, 264, 283):
        case, hist = cases[sid], histories[sid]
        path = t / 'no_reaction_264_20261006/minutes/264.json' if sid == 264 else Path(previous_minutes[sid]['history_path'])
        data = verify_minutes(path, case, hist['hourly'])
        bounds = next(s for s in states if s['scenario_id'] == sid)['snapshot']['sides']['long']['confirmation']['level_bounds']
        result = dict(scenario_id=sid, history_path=str(path), history_sha256=digest(path),
            observations=len(data['bars']) * 2, frozen=[], refitted=[])
        for name, active in (('frozen', old_model), ('refitted', model)):
            memory = None
            previous_price = next(b['close'] for b in hist['hourly'] if b['close_time_ms'] == data['start_ms'])
            for bar in data['bars']:
                for field, at in (('open', bar['open_time_ms']), ('close', bar['close_time_ms'])):
                    price = bar[field]
                    public = predict_daily_majority_candidate(hist['daily'], hist['hourly'], case['level'],
                        at // HOUR * HOUR, case['signal_d1_open_time_ms'], active,
                        entry_policy=policies.get(sid, 'at_confirmation'), level_bounds=bounds,
                        price_event=dict(price=price, previous_price=previous_price, observed_at_ms=at),
                        **review_kwargs(sid))
                    public, memory = consume_once(public, memory)
                    if public['execution_signal']:
                        result[name].append(dict(observed_at_ms=at, utc=utc(at), price=price,
                            action=public['action'], reason=public['reason'], setup_cycle=public['setup_cycle']))
                    previous_price = price
        result['model_changed_events'] = result['frozen'] != result['refitted']
        minute_rows.append(result)
        print(f'Minute replay {sid}: changed={result["model_changed_events"]}', flush=True)

    for name, sha in source.items():
        if digest(t / name) != sha:
            raise ValueError('source_changed_during_refit:' + name)
    for name, sha in code.items():
        if digest(Path(name)) != sha:
            raise ValueError('code_changed_during_refit:' + name)
    regression_checks = dict(no_lost_correct_boundary_actions=not blocked,
        no_wrong_direction_positive_boundary_actions=not wrong,
        no_signals_on_verified_waits=not wait_errors,
        no_changed_reviewed_minute_events=all(not r['model_changed_events'] for r in minute_rows))
    checks = dict(only17_label_tokens_changed=True, all404_cases_and2433_states=True,
        group_splits_preserved=True, unknown_states_excluded_from_fit=True,
        test_scenario_overlap_empty=True, normalization_excludes_test=True,
        test_feature_and_label_poison_does_not_change_model_or_selection=True,
        frozen_current_executor_matches_saved_all2433_states=True,
        public_executor_parity_checks=len(parity), frozen_features_not_recomputed=True,
        intrabar195_not_joined_to_H1_training_features=True,
        source_and_code_hashes_unchanged=True)
    report = dict(status='latest17_corrected_action_refit_evaluated_not_promoted',
        created_utc=datetime.now(timezone.utc).isoformat(), source_sha256=source, code_sha256=code,
        scenario_count=404, state_count=2433,
        split_scenario_counts={p: len({s['scenario_id'] for s in states if s['split'] == p}) for p in SPLITS},
        split_label_counts=labels['split_label_counts'], corrected_states=17,
        raw_softmax_metrics=raw_metrics, readiness_metrics=readiness,
        current_executor_boundary_metrics=summaries, fitting=fitting,
        blocked_correct_boundary_actions=blocked, recovered_correct_boundary_actions=recovered,
        wrong_direction_positive_boundary_actions=wrong, verified_wait_violations=wait_errors,
        action_changes=changes, reviewed_minute_replays=minute_rows,
        checks=checks, regression_checks=regression_checks,
        regression_acceptance_passed=all(regression_checks.values()),
        model_sha256=digest(OUT / 'model.json'), frozen_model_sha256=digest(t / 'unified_setup_candidate/model.json'),
        test_used_for_fitting=False, test_previously_observed=True,
        validation_metrics_after_refit_are_fitted=True,
        validation_selection_metrics=fitting['validation_search'],
        boundary_counts_are_not_full_trade_recall=True, automatic_policy_selector_trained=False,
        author_reviews_shared_by_both_models=True, automatic_adhesion_detector_used=False,
        candidate_promoted=False, baseline_model_replaced=False, runtime_changed=False,
        profitability_replayed=False, automatic_order_execution_allowed=False,
        full_strategy_goal_complete=False, preparation=preparation)
    write(OUT / 'report.json', report)
    write(OUT / 'boundary_predictions.json', rows)
    write(OUT / 'public_executor_parity.json', parity)
    write(OUT / 'minute_replay.json', minute_rows)
    write(OUT / 'verification.json', dict(checks=checks, regression_checks=regression_checks,
        source_sha256=source, code_sha256=code,
        artifacts_sha256={name: digest(OUT / name) for name in (
            'model.json', 'fitting.json', 'report.json', 'boundary_predictions.json',
            'public_executor_parity.json', 'minute_replay.json')}))
    print(json.dumps(dict(model_sha256=report['model_sha256'], fitting=fitting,
        boundary=summaries, regressions=regression_checks,
        blocked_ids=sorted({r['scenario_id'] for r in blocked}),
        recovered_ids=sorted({r['scenario_id'] for r in recovered}),
        wrong_ids=sorted({r['scenario_id'] for r in wrong}),
        parity_checks=len(parity)), indent=2), flush=True)


if __name__ == '__main__':
    main()
