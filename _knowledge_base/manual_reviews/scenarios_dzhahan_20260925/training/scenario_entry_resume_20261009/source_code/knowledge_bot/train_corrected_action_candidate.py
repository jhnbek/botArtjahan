"""Refit the existing joint model on corrected labels, never on test examples.

Execution policy remains explicit author supervision. This experiment does not
train a policy selector or replace the previously validated runtime model.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION, digest
from .evaluate_confirmation_zone_policy import minute_replay, write
from .evaluate_market_scenario_pipeline import load_case_history
from .prepare_market_training import DAY, HOUR
from .scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from .scenario_entry_execution import execution_from_inputs
from .scenario_entry_revision import apply_entry_revision
from .scenario_prior_atr_chop import apply_prior_atr_chop
from .train_market_scenario_models import load_prepared_cases
from .train_unified_setup_candidate import train, evaluate


OUTPUT = 'corrected_action_candidate_20261002'


def execute(case, history, state, model, policy):
    at = state['cutoff_ms']
    bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
    event = dict(price=state['snapshot']['last_closed_price'], observed_at_ms=at)
    d, h = history['daily'], history['hourly']
    args = (d, h, case['level'], at, case['signal_d1_open_time_ms'], model)
    decision = execution_from_inputs(*args, state['features'], state['snapshot'],
                                    level_bounds=bounds, price_event=event)
    common = (h, case['level'], at, case['signal_d1_open_time_ms'])
    decision = apply_prior_atr_chop(decision, *common, level_bounds=bounds, price_event=event)
    decision = apply_entry_revision(decision, *common, level_bounds=bounds, price_event=event)
    return apply_confirmation_zone_policy(decision, *common, entry_policy=policy,
                                         level_bounds=bounds, price_event=event)


def run(collection=COLLECTION):
    c = Path(collection); t = c/'training'; out = t/OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    state_path = out/'training_states.jsonl'
    states = [json.loads(line) for line in state_path.read_text(encoding='utf-8').splitlines()]
    checkpoint = json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name, sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'checkpoint_changed: {name}')
    labels_verification = json.loads((out/'labels_verification.json').read_text(encoding='utf-8'))
    for name, sha in labels_verification['artifacts_sha256'].items():
        if digest(out/name) != sha:
            raise ValueError(f'corrected_label_artifact_changed: {name}')
    for name, sha in labels_verification['source_sha256'].items():
        path = out/'source_next_model_tasks.json' if name == 'NEXT_MODEL_TASKS.json' else t/name
        if digest(path) != sha:
            raise ValueError(f'corrected_label_source_changed: {name}')
    if not all(labels_verification['checks'].values()):
        raise ValueError('corrected_label_checks_failed')
    cases, _, preparation = load_prepared_cases(c)
    cases = {case['scenario_id']: case for case in cases}
    old_model_path = t/'unified_setup_candidate/model.json'
    old_model = json.loads(old_model_path.read_text(encoding='utf-8'))
    source = dict(preparation=preparation, training_states_sha256=digest(state_path),
        labels_verification_sha256=digest(out/'labels_verification.json'),
        previous_model_sha256=digest(old_model_path),
        current_expiry_report_sha256=digest(t/'scenario_expiry_30h_20261002/report.json'),
        corrected_labels_sha256=digest(t/'scenario_expiry_30h_20261002/boundary_states.json'),
        code_sha256={name: digest(Path(__file__).with_name(name)) for name in (
            'train_corrected_action_candidate.py', 'corrected_action_training.py',
            'train_unified_setup_candidate.py', 'unified_setup_pipeline.py',
            'scenario_confirmation_zone_policy.py', 'scenario_setup_expiry.py',
            'scenario_entry_execution.py', 'scenario_entry_revision.py',
            'scenario_pre_daily_chop_confirmation.py', 'scenario_extended_confirmation_retest.py',
            'scenario_prior_atr_chop.py', 'scenario_breakout_state.py',
            'evaluate_confirmation_zone_policy.py')})
    # The existing trainer searches on train/validation and only then refits
    # their union. Test examples cannot affect normalization, search or weights.
    model, fitting = train(states)
    test_ids = {s['scenario_id'] for s in states if s['split'] == 'test'}
    if test_ids.intersection(model['fitted_scenario_ids']):
        raise ValueError('test_scenario_leaked_into_fitting')
    model['provenance'] = source
    model['training_scope'] = 'corrected_joint_actions_not_execution_policy_selection'
    write(out/'model.json', model)
    readiness = {}
    for split in ('train', 'validation', 'test'):
        part = [s for s in states if s['split'] == split]
        old_metrics, _ = evaluate(part, old_model)
        new_metrics, _ = evaluate(part, model)
        readiness[split] = dict(previous=old_metrics, candidate=new_metrics)
    histories, rows, changes = {}, [], []
    counts = {split: Counter() for split in ('train', 'validation', 'test')}
    policies_source = t/'author_confirmation_zone_283_20261002.json'
    author = json.loads(policies_source.read_text(encoding='utf-8'))
    policies = {author['scenario_id']: author['correction']['entry_policy']}
    source['author_policy_source_sha256'] = digest(policies_source)
    state_map = {(s['scenario_id'], s['cutoff_ms']): s for s in states}
    for index, s in enumerate(sorted(states, key=lambda x: (x['scenario_id'], x['cutoff_ms']))):
        sid = s['scenario_id']; case = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
        policy = policies.get(sid, 'at_confirmation')
        old = execute(case, histories[sid], s, old_model, policy)
        new = execute(case, histories[sid], s, model, policy)
        label = s['label']; counter = counts[s['split']]
        counter['states'] += 1
        if label != 'unlabelled':
            counter['verified_waits' if label == 'wait' else 'entry_labels'] += 1
            for name, decision in (('previous', old), ('candidate', new)):
                if label == 'wait':
                    counter[name+'_early_boundary_signals'] += decision['execution_signal']
                else:
                    counter[name+'_correct_boundary_signals'] += decision['action'] == label
                    counter[name+'_direction_correct'] += decision['predicted_direction'] == label
        row = dict(scenario_id=sid, split=s['split'], cutoff_ms=s['cutoff_ms'], label=label,
            previous_action=old['action'], candidate_action=new['action'],
            previous_direction=old['predicted_direction'], candidate_direction=new['predicted_direction'],
            previous_setup=old['selected_setup'], candidate_setup=new['selected_setup'],
            previous_reason=old['reason'], candidate_reason=new['reason'])
        rows.append(row)
        if old['action'] != new['action']:
            changes.append(row)
        if (index+1) % 500 == 0:
            print(f'Compared {index+1}/{len(states)} boundary states', flush=True)
    prior_minutes_path = t/'author_283_zone_20261002/evaluation/minute_replay.json'
    prior_minutes = json.loads(prior_minutes_path.read_text(encoding='utf-8'))
    source['previous_minutes_sha256'] = digest(prior_minutes_path)
    audits, minute_changes = [], []
    for previous in prior_minutes:
        sid = previous['scenario_id']; case = cases[sid]
        # These source-bound observations all precede 24h; the old 24h and
        # current 30h expiry policies have exactly the same decisions here.
        if previous['end_ms_exclusive'] >= case['signal_d1_open_time_ms']+2*DAY:
            raise ValueError('prior_minute_baseline_requires_fresh_expiry_replay')
        path = Path(previous['history_path'])
        if digest(path) != previous['history_sha256']:
            raise ValueError('previous_minute_history_changed')
        audit, _ = minute_replay(path, case, histories[sid], state_map, model,
                                policies.get(sid, 'at_confirmation'))
        before = previous['emitted_once']['author_policy']
        after = audit['emitted_once']['author_policy']
        def identities(events):
            return [(e['observed_at_ms'], e['price'], e['action']) for e in events]
        changed = identities(before) != identities(after)
        audit['previous_model_first_emissions'] = before
        audit['model_change_altered_emissions'] = changed
        audits.append(audit)
        if changed:
            minute_changes.append(dict(scenario_id=sid, previous=before, candidate=after))
        print(f'Minute case {sid}, changed={changed}', flush=True)
    for name, sha in source['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'code_changed_during_model_evaluation: {name}')
    if digest(state_path) != source['training_states_sha256'] or digest(old_model_path) != source['previous_model_sha256']:
        raise ValueError('model_or_training_source_changed')
    # Source contains the late-added evaluation dependencies as well.
    write(out/'model.json', model)
    report = dict(status='corrected_label_refit_evaluated_not_promoted',
        created_utc=datetime.now(timezone.utc).isoformat(), source=source, fitting=fitting,
        scenario_count=len(cases), state_count=len(states),
        readiness=readiness, execution_boundary_summary=counts,
        action_changes=changes, minute_changes=minute_changes,
        minute_count=sum(a['minute_count'] for a in audits), minute_scenario_count=len(audits),
        test_used_for_fitting=False, test_previously_observed=True,
        automatic_execution_policy_selector_trained=False,
        validation_summary_is_after_refit_on_train_and_validation=True,
        model_selection_metrics_are_in_fitting_validation_search=True,
        boundary_scores_are_not_full_entry_recall=True,
        weights_retrained=True, baseline_model_replaced=False,
        candidate_promoted=False, profitability_evaluated=False,
        automatic_order_execution_allowed=False)
    write(out/'report.json', report)
    write(out/'boundary_predictions.json', rows)
    write(out/'minute_replay.json', audits)
    write(out/'verification.json', dict(status='source_bound_refit_and_execution_evaluation_complete',
        source=source, test_fit_overlap=[], model_selection_uses_test=False,
        artifacts_sha256={name: digest(out/name) for name in (
            'model.json', 'report.json', 'boundary_predictions.json', 'minute_replay.json', 'training_states.jsonl')}))
    print(json.dumps(dict(readiness=readiness, boundary=counts, minute_changes=minute_changes), indent=2), flush=True)
    return report


if __name__ == '__main__':
    run()
