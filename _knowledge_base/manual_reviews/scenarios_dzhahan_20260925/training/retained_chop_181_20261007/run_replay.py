"""Compare a retained D1 breakout through chop against the frozen executor.

No model fitting, new labels, source feature edits or checkpoint writes occur.
The only changed runtime path is the new symmetric research wrapper.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_confirmation_zone_policy import write
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.train_corrected_action_candidate import execute
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.scenario_daily_prerequisite_ledger import (
    build_daily_prerequisite_ledger, predict_daily_majority_candidate)
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout
from knowledge_bot.scenario_retained_chop_breakout import (
    apply_retained_chop_breakout, predict_with_retained_chop_breakout)
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes


OUT = COLLECTION / 'training/retained_chop_181_20261007'
SPLITS = ('train', 'validation', 'test')
FROZEN_MODEL_SHA = '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def describe(decision):
    return {k: decision.get(k) for k in (
        'action', 'predicted_direction', 'chosen_direction', 'selected_setup',
        'reason', 'execution_signal', 'setup_cycle', 'setup_expiry')}


def main():
    t = COLLECTION / 'training'
    checkpoint_dir = OUT / 'source_checkpoint'
    checkpoint = read(checkpoint_dir / 'TRAINING_STATE.json')
    for name, sha in checkpoint['artifacts_sha256'].items():
        path = checkpoint_dir / name if name == 'NEXT_MODEL_TASKS.json' else t / name
        if digest(path) != sha:
            raise ValueError('source_checkpoint_mismatch:' + name)
    for name, sha in checkpoint['latest_continuation_code_sha256'].items():
        if digest(Path(name)) != sha:
            raise ValueError('source_checkpoint_code_mismatch:' + name)
    states_path = t / 'confirmation_distance_20261002/training_states.jsonl'
    labels_path = t / 'confirmation_distance_20261002/labels_verification.json'
    labels = read(labels_path)
    if digest(states_path) != labels['training_states_sha256']:
        raise ValueError('latest_corrected_label_view_changed')
    states = [json.loads(line) for line in states_path.read_bytes().splitlines()]
    cases, _, preparation = load_prepared_cases(COLLECTION)
    cases = {c['scenario_id']: c for c in cases}
    if len(states) != 2433 or len(cases) != 404 or {s['scenario_id'] for s in states} != set(cases):
        raise ValueError('frozen_case_or_state_coverage_changed')
    for s in states:
        case = cases[s['scenario_id']]
        if (s['group'], s['split']) != (case['group'], case['split']):
            raise ValueError('frozen_group_or_split_changed')
    source_names = [
        'confirmation_distance_20261002/training_states.jsonl',
        'confirmation_distance_20261002/labels_verification.json',
        'confirmation_distance_20261002/report.json',
        'unified_setup_candidate/model.json', 'market_v2/cases.jsonl',
        'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_264_20261006/review_inputs.json',
        'main_action_refit_20261007/boundary_predictions.json',
        'main_action_refit_20261007/minute_replay.json',
        'confirmation_distance_20261002/minute_replay.json',
        'no_reaction_264_20261006/minutes/264.json',
        'retained_chop_181_20261007/author_instruction.json',
    ]
    source = {name: digest(t / name) for name in source_names}
    code = {str(p): digest(p) for p in Path('knowledge_bot').glob('*.py')}
    code[str(Path(__file__).resolve())] = digest(Path(__file__))
    model_path = t / 'unified_setup_candidate/model.json'
    if digest(model_path) != FROZEN_MODEL_SHA:
        raise ValueError('wrong_frozen_model')
    model = read(model_path)
    accumulation = read(t / 'direction_accumulation_reviews_20261002/review_inputs.json')
    direction = read(t / 'direction_false_breakout_262_20261005/direction_review_inputs.json')
    no_reaction = read(t / 'no_reaction_264_20261006/review_inputs.json')
    policies = {int(k): v for k, v in read(t / 'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    old_rows = {(r['scenario_id'], r['cutoff_ms']): r for r in read(t / 'main_action_refit_20261007/boundary_predictions.json')}
    histories, ledgers, majorities = {}, {}, {}
    summaries = {split: Counter() for split in SPLITS}
    rows, changes, blocked, recovered, wrong, wait_errors, parity = [], [], [], [], [], [], []
    focus = {71, 95, 103, 129, 143, 145, 159, 173, 181, 195, 260, 262, 264, 283, 307, 311, 312, 323}

    def review_kwargs(sid):
        return dict(intraday_accumulation_review=accumulation.get(str(sid)),
            direction_prerequisite_review=direction.get(str(sid)),
            no_reaction_review=no_reaction.get(str(sid)),
            market_symbol=cases[sid]['market_symbol'], market_category=cases[sid]['market_category'])

    def old_executor(s):
        sid, at = s['scenario_id'], s['cutoff_ms']
        case, hist = cases[sid], histories[sid]
        bounds = s['snapshot']['sides']['long']['confirmation']['level_bounds']
        event = dict(price=s['snapshot']['last_closed_price'], observed_at_ms=at)
        result = execute(case, hist, s, model, policies.get(sid, 'at_confirmation'))
        result = apply_pre_daily_reclaim(result, hist['hourly'], case['level'], at,
            case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        result = apply_daily_tie_confirmation(result, ledgers[sid], majorities[sid], hist['hourly'],
            case['level'], at, case['signal_d1_open_time_ms'], level_bounds=bounds)
        return apply_reviewed_no_reaction_breakout(result, ledgers[sid], majorities[sid], hist['hourly'],
            case['level'], at, case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)

    for index, s in enumerate(sorted(states, key=lambda r: (r['scenario_id'], r['cutoff_ms']))):
        sid, at = s['scenario_id'], s['cutoff_ms']
        case = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')}
            ledgers[sid] = build_daily_prerequisite_ledger(histories[sid]['daily'], case['level'],
                case['signal_d1_open_time_ms'] + DAY, case['signal_d1_open_time_ms'], **review_kwargs(sid))
            majorities[sid] = count_prerequisites(ledgers[sid]['facts'], ledgers[sid]['context_known_at_ms'])
        hist = histories[sid]
        bounds = s['snapshot']['sides']['long']['confirmation']['level_bounds']
        event = dict(price=s['snapshot']['last_closed_price'], observed_at_ms=at)
        previous = old_executor(s)
        historical = old_rows[(sid, at)]['frozen']
        if describe(previous) != historical:
            raise ValueError(f'frozen_executor_differs_from_saved:{sid}:{at}')
        current = apply_retained_chop_breakout(previous, hist['daily'], hist['hourly'], case['level'], at,
            case['signal_d1_open_time_ms'], entry_policy=policies.get(sid, 'at_confirmation'),
            level_bounds=bounds, price_event=event)
        row = dict(scenario_id=sid, split=s['split'], cutoff_ms=at, utc=utc(at), label=s['label'],
            previous=describe(previous), candidate=describe(current),
            prerequisite_counts=majorities[sid]['counts'],
            candidate_retained_chop=current.get('retained_chop_breakout'),
            action_changed=previous['action'] != current['action'])
        rows.append(row)
        if row['action_changed']:
            changes.append(row)
        if sid in focus or row['action_changed']:
            for name, predictor, expected in (
                    ('previous', predict_daily_majority_candidate, previous),
                    ('candidate', predict_with_retained_chop_breakout, current)):
                public = predictor(hist['daily'], hist['hourly'], case['level'], at,
                    case['signal_d1_open_time_ms'], model,
                    entry_policy=policies.get(sid, 'at_confirmation'), level_bounds=bounds,
                    price_event=event, **review_kwargs(sid))
                if describe(public) != describe(expected):
                    raise ValueError(f'public_executor_parity_failed:{sid}:{at}:{name}')
                parity.append(dict(scenario_id=sid, cutoff_ms=at, executor=name, identical=True))
        counts = summaries[s['split']]
        counts['states'] += 1
        label = s['label']
        if label == 'unlabelled':
            counts['unknown_states'] += 1
            for name, decision in (('previous', previous), ('candidate', current)):
                counts[name + '_signals_on_unlabelled_not_scored'] += bool(decision['execution_signal'])
        elif label == 'wait':
            counts['verified_waits'] += 1
            for name, decision in (('previous', previous), ('candidate', current)):
                counts[name + '_verified_wait_violations'] += bool(decision['execution_signal'])
            if current['execution_signal']:
                wait_errors.append(row)
        else:
            counts['positive_boundary_labels'] += 1
            for name, decision in (('previous', previous), ('candidate', current)):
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
            print(f'Compared {index + 1}/{len(states)} boundaries.', flush=True)

    write(OUT / 'boundary_predictions.json', rows)
    write(OUT / 'public_executor_parity.json', parity)
    print(json.dumps(dict(boundary_summary=summaries,
        recovered_ids=sorted({r['scenario_id'] for r in recovered}),
        blocked_ids=sorted({r['scenario_id'] for r in blocked}),
        wrong_ids=sorted({r['scenario_id'] for r in wrong}),
        labelled_changes=sum(r['label'] != 'unlabelled' for r in changes),
        unlabelled_changes=sum(r['label'] == 'unlabelled' for r in changes)), indent=2), flush=True)

    # Minute quotes are additional evaluations, not newly invented H1 labels.
    minute_sources = {r['scenario_id']: r for r in read(t / 'confirmation_distance_20261002/minute_replay.json')}
    saved_minutes = {r['scenario_id']: r for r in read(t / 'main_action_refit_20261007/minute_replay.json')}
    minute_rows = []
    minute_parity = []
    for sid in (195, 264, 283):
        case, hist = cases[sid], histories[sid]
        path = t / 'no_reaction_264_20261006/minutes/264.json' if sid == 264 else Path(minute_sources[sid]['history_path'])
        data = verify_minutes(path, case, hist['hourly'])
        bounds = next(s for s in states if s['scenario_id'] == sid)['snapshot']['sides']['long']['confirmation']['level_bounds']
        result = dict(scenario_id=sid, history_path=str(path), history_sha256=digest(path),
            observations=len(data['bars']) * 2, previous=[], candidate=[])
        memories = dict(previous=None, candidate=None)
        previous_price = next(b['close'] for b in hist['hourly'] if b['close_time_ms'] == data['start_ms'])
        for index, bar in enumerate(data['bars']):
            for field, at in (('open', bar['open_time_ms']), ('close', bar['close_time_ms'])):
                price = bar[field]
                event = dict(price=price, previous_price=previous_price, observed_at_ms=at)
                cutoff = at // HOUR * HOUR
                previous = predict_daily_majority_candidate(hist['daily'], hist['hourly'], case['level'], cutoff,
                    case['signal_d1_open_time_ms'], model, entry_policy=policies.get(sid, 'at_confirmation'),
                    level_bounds=bounds, price_event=event, **review_kwargs(sid))
                candidate = apply_retained_chop_breakout(previous, hist['daily'], hist['hourly'], case['level'],
                    cutoff, case['signal_d1_open_time_ms'], entry_policy=policies.get(sid, 'at_confirmation'),
                    level_bounds=bounds, price_event=event)
                if index in (0, len(data['bars']) - 1) or previous['action'] != candidate['action']:
                    public = predict_with_retained_chop_breakout(hist['daily'], hist['hourly'], case['level'],
                        cutoff, case['signal_d1_open_time_ms'], model,
                        entry_policy=policies.get(sid, 'at_confirmation'), level_bounds=bounds,
                        price_event=event, **review_kwargs(sid))
                    if describe(public) != describe(candidate):
                        raise ValueError(f'minute_public_executor_parity_failed:{sid}:{at}:{field}')
                    minute_parity.append(dict(scenario_id=sid, observed_at_ms=at, quote_field=field, identical=True))
                for name, decision in (('previous', previous), ('candidate', candidate)):
                    decision, memories[name] = consume_once(decision, memories[name])
                    if decision['execution_signal']:
                        result[name].append(dict(observed_at_ms=at, utc=utc(at), price=price,
                            action=decision['action'], reason=decision['reason'], setup_cycle=decision['setup_cycle']))
                previous_price = price
        if result['previous'] != saved_minutes[sid]['frozen']:
            raise ValueError(f'frozen_minute_events_changed:{sid}')
        result['candidate_changed_events'] = result['previous'] != result['candidate']
        minute_rows.append(result)
        print(f'Minute replay {sid}: changed={result["candidate_changed_events"]}', flush=True)

    for name, sha in source.items():
        if digest(t / name) != sha:
            raise ValueError('source_changed_during_replay:' + name)
    for name, sha in code.items():
        if digest(Path(name)) != sha:
            raise ValueError('code_changed_during_replay:' + name)
    same_anchors = all(r['candidate']['setup_expiry']['setup_known_at_ms'] ==
        r['previous']['setup_expiry']['setup_known_at_ms'] == cases[r['scenario_id']]['signal_d1_open_time_ms'] + DAY
        and r['candidate']['setup_expiry']['deadline_ms'] == r['previous']['setup_expiry']['deadline_ms']
        and r['candidate']['setup_expiry']['lifetime_ms'] == 30 * HOUR for r in rows)
    checks = dict(all404_cases_and2433_states=True, frozen_labels_features_and_splits_preserved=True,
        frozen_model_sha256_unchanged=digest(model_path) == FROZEN_MODEL_SHA,
        frozen_executor_matches_saved_all2433_states=True,
        public_executor_parity_checks=len(parity), minute_public_parity_checks=len(minute_parity),
        original_D1_expiry_anchor_and30h_deadline_preserved=same_anchors,
        source_and_code_hashes_unchanged=True, unknown_states_not_scored_as_negatives=True)
    regression_checks = dict(no_lost_correct_boundary_actions=not blocked,
        no_wrong_direction_positive_boundary_actions=not wrong,
        no_signals_on_verified_waits=not wait_errors,
        no_changed_reviewed_minute_events=all(not r['candidate_changed_events'] for r in minute_rows),
        original_D1_expiry_anchor_and_deadline_preserved=same_anchors)
    report = dict(status='retained_D1_chop_breakout_full_corpus_research_replay_not_promoted',
        created_utc=datetime.now(timezone.utc).isoformat(), source_sha256=source, code_sha256=code,
        scenario_count=404, state_count=2433, frozen_model_sha256=FROZEN_MODEL_SHA,
        split_scenario_counts={p: len({s['scenario_id'] for s in states if s['split'] == p}) for p in SPLITS},
        split_label_counts=labels['split_label_counts'], summary=summaries,
        removed_correct_boundary_actions=blocked, recovered_correct_boundary_actions=recovered,
        wrong_direction_positive_boundary_actions=wrong, verified_wait_violations=wait_errors,
        labelled_action_changes=[r for r in changes if r['label'] != 'unlabelled'],
        unlabelled_action_changes=[r for r in changes if r['label'] == 'unlabelled'],
        changed_scenario_ids=sorted({r['scenario_id'] for r in changes}),
        reviewed_minute_replays=minute_rows, checks=checks, regression_checks=regression_checks,
        regression_acceptance_passed=all(regression_checks.values()),
        new_model_fitted=False, test_used_for_fitting=False, test_previously_observed=True,
        source_bound_181_author_rule_not_independent_validation=True,
        boundary_counts_are_not_full_trade_recall=True, automatic_policy_selector_trained=False,
        author_reviews_shared_by_both_executors=True, automatic_adhesion_detector_used=False,
        candidate_promoted=False, baseline_model_replaced=False,
        existing_runtime_modules_changed=False, new_research_wrapper_added=True,
        profitability_replayed=False, automatic_order_execution_allowed=False,
        full_strategy_goal_complete=False, preparation=preparation)
    write(OUT / 'report.json', report)
    write(OUT / 'minute_replay.json', dict(cases=minute_rows, parity=minute_parity))
    write(OUT / 'verification.json', dict(checks=checks, regression_checks=regression_checks,
        source_sha256=source, code_sha256=code,
        artifacts_sha256={name: digest(OUT / name) for name in (
            'report.json', 'boundary_predictions.json', 'public_executor_parity.json', 'minute_replay.json')}))
    print(json.dumps(dict(summary=summaries, regression_checks=regression_checks,
        blocked_ids=sorted({r['scenario_id'] for r in blocked}),
        recovered_ids=sorted({r['scenario_id'] for r in recovered}),
        wrong_ids=sorted({r['scenario_id'] for r in wrong}),
        parity_checks=len(parity)), indent=2), flush=True)


if __name__ == '__main__':
    main()
