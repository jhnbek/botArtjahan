"""Author-policy-conditioned replay, without learning a policy selector.

The author record chooses a policy for evaluation only. The runtime receives
that explicit policy and market observations, never a scenario identifier.
The new intrahour entry is checked as a quote, not relabelled as an H1 close.

``run(collection=COLLECTION)`` (or ``python -m knowledge_bot.evaluate_confirmation_zone_policy``)
performs a full boundary and minute replay using the current runtime lifetime.
Its current author source is ``training/author_setup_expiry_30h_20261002.json``;
new results go to ``training/scenario_expiry_30h_20261002/evaluation/``.
The earlier author_283_zone_20261002 data remain read-only inputs.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION, digest
from .evaluate_market_scenario_pipeline import load_case_history
from .evaluate_observed_entry_candidate import verify_minutes
from .prepare_market_training import DAY, HOUR
from .scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from .scenario_entry_execution import consume_once, execution_from_inputs
from .scenario_entry_revision import apply_entry_revision
from .scenario_prior_atr_chop import apply_prior_atr_chop
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry
from .train_market_scenario_models import load_prepared_cases
from .unified_setup_pipeline import build_inputs


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def minute_replay(path, case, history, states, model, policy):
    data = verify_minutes(path, case, history['hourly'])
    sid = case['scenario_id']
    bounds = states[(sid, case['decision_time_ms'])]['snapshot']['sides']['long']['confirmation']['level_bounds']
    extra = {}

    def decide(at, price, previous):
        cutoff = at//HOUR*HOUR
        key = (sid, cutoff)
        if key not in states and key not in extra:
            features, snapshot = build_inputs(history['daily'], history['hourly'], case['level'], cutoff,
                case['signal_d1_open_time_ms'], level_bounds=bounds)
            extra[key] = dict(features=features, snapshot=snapshot)
        state = states.get(key, extra.get(key))
        event = dict(price=price, observed_at_ms=at)
        if previous is not None:
            event['previous_price'] = previous
        observed = execution_from_inputs(history['daily'], history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], model, state['features'], state['snapshot'],
            level_bounds=bounds, price_event=event)
        prior = apply_prior_atr_chop(observed, history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        base = apply_entry_revision(prior, history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        result = apply_confirmation_zone_policy(base, history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], entry_policy=policy, level_bounds=bounds, price_event=event)
        comparison = apply_setup_expiry(base, setup_known_at_ms=case['signal_d1_open_time_ms']+DAY,
                                        observed_at_ms=at)
        return dict(frozen_baseline=base, baseline=comparison, author_policy=result)

    names = ('frozen_baseline', 'baseline', 'author_policy')
    memories = {name: None for name in names}
    events = {name: [] for name in names}
    emissions = {name: [] for name in names}
    extremes = {name: [] for name in names}
    changes = []
    expiry_changes = []
    previous_time = previous_price = None
    for b in data['bars']:
        for at, price in ((b['open_time_ms'], b['open']), (b['close_time_ms'], b['close'])):
            if at > data['end_ms_exclusive'] or (at == previous_time and price == previous_price):
                continue
            pair = decide(at, price, previous_price)
            for name, result in pair.items():
                final, memories[name] = consume_once(result, memories[name])
                if result['execution_signal']:
                    row = dict(observed_at_ms=at,
                        utc=datetime.fromtimestamp(at/1000, timezone.utc).isoformat(), price=price,
                        action=result['action'], setup=result['selected_setup'],
                        trigger=(result.get('execution_condition') or {}).get('trigger'),
                        duplicate_suppressed=final['duplicate_signal_suppressed'])
                    events[name].append(row)
                    if final['execution_signal']:
                        emissions[name].append(row)
            if pair['baseline']['action'] != pair['author_policy']['action']:
                changes.append(dict(observed_at_ms=at, price=price, baseline_action=pair['baseline']['action'],
                    author_policy_action=pair['author_policy']['action'], reason=pair['author_policy']['reason']))
            if pair['frozen_baseline']['action'] != pair['baseline']['action']:
                expiry_changes.append(dict(observed_at_ms=at, price=price,
                    frozen_baseline_action=pair['frozen_baseline']['action'],
                    baseline_with_expiry_action=pair['baseline']['action'],
                    setup_expiry=pair['baseline']['setup_expiry']))
            previous_time, previous_price = at, price
        for field in ('high', 'low'):
            for name, result in decide(b['close_time_ms']-1, b[field], b['open']).items():
                if result['execution_signal']:
                    extremes[name].append(dict(open_time_ms=b['open_time_ms'], close_time_ms=b['close_time_ms'],
                        field=field, price=b[field], action=result['action'],
                        trigger=(result.get('execution_condition') or {}).get('trigger'),
                        retrospective_only=True, exact_event_time_unknown=True))
    return dict(scenario_id=sid, explicit_policy=policy, policy_not_learned=True,
        minute_count=len(data['bars']), history_path=str(path), history_sha256=digest(path),
        source_cache_sha256=data['source_cache_sha256'], aggregated_H1_matches=True,
        start_ms=data['start_ms'], end_ms_exclusive=data['end_ms_exclusive'],
        observed_open_close_events=events, emitted_once=emissions, changed_observed_events=changes,
        expiry_changed_observed_events=expiry_changes, baseline_includes_shared_scenario_expiry=True,
        lifetime_ms=SCENARIO_LIFETIME_MS,
        retrospective_extreme_witnesses=extremes, extremes_used_for_chronological_lifecycle=False,
        terminal_observed_close_included=True, exact_order_fill_assumed=False), decide


def run(collection=COLLECTION):
    """Write a fresh full replay to the current 30-hour stage's evaluation directory.

    This is the full evaluator, including minutes. A focused expiry-only audit
    does not call this function or replace the preserved earlier replay.
    """
    c = Path(collection)
    t = c/'training'
    baseline_dir = t/'entry_revision_20261002'
    data_dir = t/'author_283_zone_20261002'
    out = t/'scenario_expiry_30h_20261002'/'evaluation'
    out.mkdir(parents=True, exist_ok=True)
    checkpoint = json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name, sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'checkpoint_changed: {name}')
    verification = json.loads((baseline_dir/'verification.json').read_text(encoding='utf-8'))
    for name, sha in verification['artifacts_sha256'].items():
        if digest(baseline_dir/name) != sha:
            raise ValueError(f'baseline_artifact_changed: {name}')
    baseline_report = json.loads((baseline_dir/'report.json').read_text(encoding='utf-8'))
    for name, sha in baseline_report['source']['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'baseline_code_changed: {name}')
    data_verification = json.loads((data_dir/'verification.json').read_text(encoding='utf-8'))
    for name, sha in data_verification['artifacts_sha256'].items():
        if digest(data_dir/name) != sha:
            raise ValueError(f'zone_data_changed: {name}')
    cases, _, provenance = load_prepared_cases(c)
    cases = {x['scenario_id']: x for x in cases}
    model_path = t/'unified_setup_candidate/model.json'
    features_path = t/'unified_setup_candidate/feature_states.jsonl'
    if digest(model_path) != baseline_report['source']['model_sha256']:
        raise ValueError('frozen_model_changed')
    if digest(features_path) != baseline_report['source']['feature_states_sha256']:
        raise ValueError('frozen_feature_states_changed')
    model = json.loads(model_path.read_text(encoding='utf-8'))
    states = {(x['scenario_id'], x['cutoff_ms']): x for x in (
        json.loads(line) for line in features_path.read_text(encoding='utf-8').splitlines())}
    baseline = [json.loads(line) for line in (baseline_dir/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    author_path = t/'author_confirmation_zone_283_20261002.json'
    author = json.loads(author_path.read_text(encoding='utf-8'))
    expiry_author_path = t/'author_setup_expiry_30h_20261002.json'
    expiry_author = json.loads(expiry_author_path.read_text(encoding='utf-8'))
    if expiry_author['rule']['maximum_wait_ms'] != SCENARIO_LIFETIME_MS:
        raise ValueError('unexpected_author_expiry_duration')
    reviewed_sid = author['scenario_id']
    policies = {reviewed_sid: author['correction']['entry_policy']}
    exact_waits = {(reviewed_sid, x['at_ms']): x for x in author['correction']['wait_states']}
    if cases[reviewed_sid]['split'] != 'test' or not author['correction']['old_immediate_D1_entry_withdrawn']:
        raise ValueError('author_review_source_not_as_expected')
    source = dict(preparation=provenance, baseline_report_sha256=digest(baseline_dir/'report.json'),
        baseline_predictions_sha256=digest(baseline_dir/'predictions.jsonl'),
        baseline_verification_sha256=digest(baseline_dir/'verification.json'),
        author_confirmation_zone_sha256=digest(author_path), author_confirmation_zone_path=str(author_path),
        author_setup_expiry_sha256=digest(expiry_author_path), author_setup_expiry_path=str(expiry_author_path),
        scenario_lifetime_ms=SCENARIO_LIFETIME_MS,
        market_zone_audit_sha256=digest(data_dir/'audit.json'),
        minute_source_verification_sha256=digest(data_dir/'verification.json'),
        model_sha256=digest(model_path), feature_states_sha256=digest(features_path),
        code_sha256={name: digest(Path(__file__).with_name(name)) for name in (
            'evaluate_confirmation_zone_policy.py', 'scenario_confirmation_zone_policy.py',
            'scenario_setup_expiry.py',
            'scenario_entry_revision.py', 'scenario_pre_daily_chop_confirmation.py',
            'scenario_extended_confirmation_retest.py', 'scenario_hourly_false_breakout.py',
            'scenario_prior_atr_chop.py', 'scenario_entry_execution.py', 'scenario_breakout_state.py',
            'scenario_hourly_atr.py', 'scenario_prerequisites.py', 'level_structure.py',
            'daily_false_breakout_pipeline.py', 'prepare_market_training.py',
            'evaluate_observed_entry_candidate.py', 'unified_setup_pipeline.py')})
    counts = {s: Counter() for s in ('train', 'validation', 'test')}
    histories, predictions, action_changes, label_changes, universal_changes = {}, [], [], [], []
    policy_changes, expiry_states, expiry_changes = [], [], []
    memories = dict(frozen_baseline={}, baseline={}, author_policy={})
    emissions = defaultdict(lambda: defaultdict(list))
    for row in sorted(baseline, key=lambda x: (x['scenario_id'], x['cutoff_ms'])):
        sid, cutoff = row['scenario_id'], row['cutoff_ms']
        case = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
        hourly = histories[sid]['hourly']
        bounds = states[(sid, cutoff)]['snapshot']['sides']['long']['confirmation']['level_bounds']
        price = next(b for b in hourly if b['close_time_ms'] == cutoff)['close']
        event = dict(price=price, observed_at_ms=cutoff)
        policy = policies.get(sid, 'at_confirmation')
        result = apply_confirmation_zone_policy(row, hourly, case['level'], cutoff,
            case['signal_d1_open_time_ms'], entry_policy=policy, level_bounds=bounds, price_event=event)
        comparison = apply_setup_expiry(row, setup_known_at_ms=case['signal_d1_open_time_ms']+DAY,
                                        observed_at_ms=cutoff)
        expired = comparison['setup_expiry']['expired']
        label = row['label']
        label_reason = None
        if (sid, cutoff) in exact_waits:
            label = 'wait'
            label_reason = exact_waits[(sid, cutoff)]['reason']
        if expired and label in ('long', 'short'):
            label = 'wait'
            label_reason = 'author_scenario_expiry_withdraws_prior_positive_boundary_label'
        result.update(label=label, pre_author_zone_label=row['label'], explicit_entry_policy=policy,
            pre_author_revision_label=row['label'], label_revision_reason=label_reason,
            evaluation_policy_source='explicit_author_supervision' if sid in policies else 'unchanged_default',
            automatic_policy_selection_trained=False)
        if label != row['label']:
            label_changes.append(dict(scenario_id=sid, cutoff_ms=cutoff, original_evaluation_label=row['label'],
                reviewed_label=label, reason=label_reason,
                source_path=str(expiry_author_path if expired else author_path),
                original_source_label_preserved=True))
        if expired:
            expiry_states.append(dict(scenario_id=sid, split=row['split'], cutoff_ms=cutoff,
                original_label=row['label'], reviewed_label=label,
                frozen_baseline_action=row['action'], baseline_with_expiry_action=comparison['action'],
                author_policy_action=result['action'], setup_expiry=result['setup_expiry'],
                age_hours=(cutoff-case['signal_d1_open_time_ms']-DAY)/HOUR))
        if row['action'] != comparison['action']:
            expiry_changes.append(dict(scenario_id=sid, split=row['split'], cutoff_ms=cutoff,
                previous_action=row['action'], action_with_expiry=comparison['action'],
                setup_expiry=comparison['setup_expiry']))
        if policy == 'after_full_H1_zone':
            result['prior_retrospective_H1_condition_possible'] = row.get('retrospective_H1_condition_possible')
            result['retrospective_H1_condition_possible'] = None
            result['intrahour_condition_evaluated_separately_with_minutes'] = True
        predictions.append(result)
        summary = counts[row['split']]
        summary['states'] += 1
        summary['expired_states'] += expired
        summary['expired_positive_labels_withdrawn'] += expired and row['label'] in ('long', 'short')
        summary['explicit_zone_policy_states'] += policy == 'after_full_H1_zone'
        if label != 'unlabelled':
            summary['verified_waits' if label == 'wait' else 'boundary_entry_labels'] += 1
            for name, decision in (('frozen_baseline', row), ('baseline', comparison), ('author_policy', result)):
                if label == 'wait':
                    summary[name+'_boundary_early_signals'] += decision['execution_signal']
                else:
                    summary[name+'_boundary_correct_entry_signals'] += decision['action'] == label
        if result['action'] != row['action']:
            action_changes.append(dict(scenario_id=sid, split=row['split'], cutoff_ms=cutoff, label=label,
                previous_action=row['action'], author_policy_action=result['action'], policy=policy,
                reason=result['reason']))
        if result['action'] != comparison['action']:
            policy_changes.append(dict(scenario_id=sid, split=row['split'], cutoff_ms=cutoff,
                baseline_with_expiry_action=comparison['action'], author_policy_action=result['action'],
                policy=policy, reason=result['reason']))
        for name, decision in (('frozen_baseline', row), ('baseline', comparison), ('author_policy', result)):
            final, memories[name][sid] = consume_once(decision, memories[name].get(sid))
            if final['execution_signal']:
                emissions[sid][name].append(dict(cutoff_ms=cutoff, action=final['action'], setup=final['selected_setup']))
        # This diagnostic is deliberately separate from the selected policy
        # replay: the author has not authorized imposing the zone universally.
        universal = apply_confirmation_zone_policy(row, hourly, case['level'], cutoff,
            case['signal_d1_open_time_ms'], entry_policy='after_full_H1_zone',
            level_bounds=bounds, price_event=event)
        if universal['action'] != comparison['action']:
            universal_changes.append(dict(scenario_id=sid, split=row['split'], cutoff_ms=cutoff,
                previous_action=comparison['action'], hypothetical_action=universal['action'], label=label,
                reason=universal['reason'], selected_policy_for_this_case=policy))
    paths = [(145, t/'extended_confirmation_retest_candidate/minutes/145.json'),
             (129, t/'prior_atr_followup_20261002/minutes/129.json'),
             (103, t/'prior_atr_followup_20261002/minutes/103.json'),
             (reviewed_sid, data_dir/'minutes/283.json'),
             (195, t/'entry_family_candidate/minutes/195.json'),
             (173, t/'observed_entry_candidate/minutes/173.json'),
             (323, t/'observed_entry_candidate/minutes/323.json'),
             (159, t/'unified_setup_candidate/intrabar_159/minute_history.json'),
             (156, t/'daily_false_breakout_candidate/minutes/156.json'),
             (177, t/'daily_false_breakout_candidate/minutes/177.json'),
             (292, t/'daily_false_breakout_candidate/minutes/292.json')]
    audits, exact_states = [], []
    for sid, path in paths:
        audit, decide = minute_replay(path, cases[sid], histories[sid], states, model,
                                     policies.get(sid, 'at_confirmation'))
        audits.append(audit)
        print('Minute case', sid, 'first', {k: v[:1] for k, v in audit['emitted_once'].items()}, flush=True)
        if sid == reviewed_sid:
            for expected in author['correction']['wait_states']:
                at = expected['at_ms']
                price = expected.get('price')
                if price is None:
                    price = next(b for b in histories[sid]['hourly'] if b['close_time_ms'] == at)['close']
                actual = decide(at, price, None)['author_policy']
                exact_states.append(dict(observed_at_ms=at, price=price, expected_action='wait',
                    actual_action=actual['action'], passes=actual['action'] == 'wait',
                    closed_H1_cutoff_ms=at//HOUR*HOUR,
                    source='explicit_author_wait_state'))
            expected = author['minute_derived_execution']
            at, price = expected['first_observed_open_close_ms'], expected['first_observed_price']
            actual = decide(at, price, None)['author_policy']
            exact_states.append(dict(observed_at_ms=at, price=price, expected_action='long',
                actual_action=actual['action'], passes=actual['action'] == 'long',
                source='source_bound_minute_open_close_after_author_confirmation',
                closed_H1_cutoff_ms=at//HOUR*HOUR,
                label_added_to_hourly_boundary_score=False))
    reviewed = next(a for a in audits if a['scenario_id'] == reviewed_sid)
    first = reviewed['emitted_once']['author_policy'][:1]
    expected_first = author['minute_derived_execution']['first_observed_open_close_ms']
    checks = dict(all_author_exact_states_pass=all(x['passes'] for x in exact_states),
        first_observed_entry_matches_minute_source=bool(first) and first[0]['observed_at_ms'] == expected_first,
        exactly_one_author_case_emission_in_three_hour_replay=len(reviewed['emitted_once']['author_policy']) == 1,
        no_opposite_direction_emission_in_author_case=all(x['action'] == 'long'
            for x in reviewed['emitted_once']['author_policy']),
        no_observed_entry_before_source_bound_first_zone_quote=not any(
            x['observed_at_ms'] < expected_first for x in reviewed['observed_open_close_events']['author_policy']),
        no_revival_after_second_H1_closed_below_level=not any(
            x['observed_at_ms'] >= author['correction']['confirmation_known_at_ms']+HOUR
            for x in reviewed['observed_open_close_events']['author_policy']),
        no_second_H1_close_required=bool(first) and first[0]['observed_at_ms'] <
            author['correction']['confirmation_known_at_ms']+HOUR,
        all_other_boundary_policy_actions_unchanged_after_shared_expiry=all(
            x['scenario_id'] == reviewed_sid for x in policy_changes),
        all_expired_states_wait=all(x['baseline_with_expiry_action'] == 'wait'
            and x['author_policy_action'] == 'wait' for x in expiry_states),
        original_positive_expired_labels_withdrawn=all(x['reviewed_label'] == 'wait'
            for x in expiry_states if x['original_label'] in ('long', 'short')),
        author_entry_uses_only_H1_closed_at_confirmation=all(
            x['closed_H1_cutoff_ms'] <= author['correction']['confirmation_known_at_ms'] for x in exact_states),
        all_other_minute_actions_unchanged=all(not x['changed_observed_events'] for x in audits if x['scenario_id'] != reviewed_sid))
    supervision = dict(schema_version=1, scenario_id=reviewed_sid, split=cases[reviewed_sid]['split'],
        fit_eligible=False, labels_are_post_review_author_supervision=True,
        policy=policies[reviewed_sid], automatic_policy_selector_trained=False,
        source_author_path=str(author_path), source_author_sha256=source['author_confirmation_zone_sha256'],
        expiry_source_path=str(expiry_author_path), expiry_source_sha256=source['author_setup_expiry_sha256'],
        minute_audit_sha256=source['market_zone_audit_sha256'],
        states=[dict(observed_at_ms=x['observed_at_ms'], price=x['price'], label=x['expected_action'],
            split=cases[reviewed_sid]['split'], fit_eligible=False,
            entry_policy=policies[reviewed_sid], closed_H1_cutoff_ms=x['closed_H1_cutoff_ms'],
            source=x['source'], label_added_to_hourly_boundary_score=any(
                row['scenario_id'] == reviewed_sid and row['cutoff_ms'] == x['observed_at_ms']
                for row in baseline)) for x in exact_states],
        original_frozen_labels_overwritten=False, successful_replay_is_not_automatic_policy_selection=True)
    preserved = []
    for sid in (71, 95, 103, 129, 145, 148, 158, 159, 171, 173, 177, 195, 240, 241,
                256, 273, 283, 292, 310, 311, 312, 323, 367, 371):
        own = [x for x in predictions if x['scenario_id'] == sid]
        old = [x for x in baseline if x['scenario_id'] == sid]
        minute = next((x for x in audits if x['scenario_id'] == sid), None)
        preserved.append(dict(scenario_id=sid, policy=policies.get(sid, 'at_confirmation'),
            boundary_actions_unchanged=[(x['cutoff_ms'], x['action']) for x in own] ==
                [(x['cutoff_ms'], x['action']) for x in old],
            policy_actions_unchanged_after_shared_expiry=not any(x['scenario_id'] == sid for x in policy_changes),
            minute_actions_unchanged=None if minute is None else not minute['changed_observed_events'],
            minute_first_emissions=None if minute is None else {k: v[:1] for k, v in minute['emitted_once'].items()}))
    for name, sha in source['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'code_changed_during_replay: {name}')
    if digest(author_path) != source['author_confirmation_zone_sha256']:
        raise ValueError('author_source_changed_during_replay')
    if digest(expiry_author_path) != source['author_setup_expiry_sha256']:
        raise ValueError('author_expiry_source_changed_during_replay')
    expired_label_changes = [x for x in label_changes if x['reason'] ==
        'author_scenario_expiry_withdraws_prior_positive_boundary_label']
    report = dict(status='author_policy_conditioned_replay_no_selector_training',
        created_utc=datetime.now(timezone.utc).isoformat(), scenario_count=len(cases), replayed_states=len(predictions),
        explicit_author_policy_cases=policies, unchanged_default_policy='at_confirmation',
        summary=counts, action_changes=action_changes, evaluation_label_changes=label_changes,
        policy_only_action_changes_after_shared_expiry=policy_changes,
        expiry_action_changes=expiry_changes, expiry_state_count=len(expiry_states),
        expired_positive_labels_are_withdrawn_not_corrected_successes=True,
        comparison_baseline_includes_shared_scenario_expiry=True,
        lifetime_ms=SCENARIO_LIFETIME_MS,
        frozen_baseline_kept_as_historical_comparison=True,
        author_exact_state_checks=exact_states, checks=checks,
        minute_scenario_count=len(audits), minute_count=sum(x['minute_count'] for x in audits),
        author_case_first_observed_entry=first, boundary_signal_sequences=emissions,
        corrected_entry_is_intrahour_not_an_H1_close_label=True,
        boundary_score_is_not_trade_recall_or_profitability=True,
        original_raw_labels_unchanged=True, models_and_weights_unchanged=True,
        automatic_policy_selector_trained=False, author_test_case_used_to_fit_weights=False,
        policy_is_external_author_supervision_not_a_learned_prediction=True,
        universal_zone_policy_authorized=False, complete_author_strategy_claimed=False,
        independent_blind_evaluation=False, automatic_order_execution_allowed=False,
        profit_stop_take_costs_evaluated=False, source=source)
    write(out/'report.json', report)
    write(out/'minute_replay.json', audits)
    write(out/'preserved_case_checks.json', preserved)
    write(out/'supervision_283.json', supervision)
    write(out/'expiry_scope_audit.json', dict(status='source_bound_age_and_action_audit',
        rule_source_path=str(expiry_author_path), rule_source_sha256=source['author_setup_expiry_sha256'],
        formation_anchor='signal_D1_open_time_ms + DAY',
        expires_at='formation_anchor + SCENARIO_LIFETIME_MS', lifetime_ms=SCENARIO_LIFETIME_MS,
        deadline_inclusive=True, count=len(expiry_states),
        state_count_by_split=dict(Counter(x['split'] for x in expiry_states)), states=expiry_states,
        withdrawn_positive_labels=expired_label_changes, action_changes=expiry_changes,
        remaining_unlabelled_states_not_relabelled=True, original_labels_unchanged=True))
    write(out/'universal_zone_diagnostic.json', dict(status='hypothetical_only_not_selected_or_promoted',
        universal_policy_authorized=False, changes=universal_changes,
        changed_scenario_ids=sorted({x['scenario_id'] for x in universal_changes}),
        special_case_129_and_195=[x for x in universal_changes if x['scenario_id'] in (129, 195)],
        note='These changes show the consequence of forcing one policy universally, not errors of the selected author-conditioned replay.'))
    (out/'predictions.jsonl').write_text(''.join(json.dumps(x, allow_nan=False)+'\n' for x in predictions), encoding='utf-8')
    withdrawn_ids = ', '.join(f"№{sid}" for sid in sorted({x['scenario_id'] for x in expired_label_changes})) or 'нет'
    cancelled_signals = '; '.join(f"№{x['scenario_id']}: {x['previous_action'].upper()} → "
        f"{x['action_with_expiry'].upper()}" for x in expiry_changes) or 'нет'
    readme = (
        '# Проверка входа №283 и срока действия сценариев\n\n'
        'В №283 после полного H1 в 01:00 ожидается наблюдаемая цена на 0,2–0,3% выше уровня. '
        'Первое наблюдение Open/Close: **01:03 UTC, 25,930**. Диапазон минуты 01:01–01:02 '
        'раньше подтверждает посещение зоны, но не точный момент исполнения. Закрытие второй H1 не требуется.\n\n'
        f'Проверено сценариев: {len(cases)}; часовых состояний: {len(predictions)}; '
        f'минут: {sum(x["minute_count"] for x in audits)} в {len(audits)} сценариях. '
        'Политика зоны для №283 задана автором при проверке; остальные сценарии сохраняют прежний способ входа. '
        'Ко всем сценариям применяется новый срок: вход возможен строго раньше '
        f'{SCENARIO_LIFETIME_MS / HOUR:g} часов после подтверждения. '
        'В текущем корпусе отсчёт начинается с закрытия сигнальной D1; H1 и ожидание зоны часы не обновляют. '
        '**Автоматический выбор этой политики моделью не обучен.** №283 остаётся в test и не используется для подгонки весов.\n\n'
        'Старые исходные метки сохранены. В оценочном наложении 00:00 и 01:00 считаются WAIT; '
        'LONG в 01:03 проверяется отдельно и не превращается в положительную метку закрытия H1. '
        'supervision_283.json сохраняет три точных состояния, политику и запрет обучения по test. '
        f'В expiry_scope_audit.json истёкших состояний: {len(expiry_states)}; '
        f'отозванных положительных меток: {len(expired_label_changes)} ({withdrawn_ids}). '
        f'Прежние сигналы, отменённые сроком: {cancelled_signals}. '
        'Отзыв меток меняет знаменатели оценки и не считается улучшением качества входов. '
        'report.json содержит результаты проверок; minute_replay.json — наблюдения и подавление повторов. '
        'universal_zone_diagnostic.json показывает отдельный гипотетический режим для всех сценариев; '
        'его применение автором не разрешено. Прибыльность и исполнение ордеров здесь не оцениваются.\n'
    )
    (out/'README.md').write_text(readme, encoding='utf-8')
    write(out/'verification.json', dict(status='evaluated_author_policy_conditioned_replay', checks=checks,
        source=source, artifacts_sha256={name: digest(out/name) for name in (
            'report.json', 'minute_replay.json', 'preserved_case_checks.json',
            'supervision_283.json', 'expiry_scope_audit.json',
            'universal_zone_diagnostic.json', 'predictions.jsonl', 'README.md')}))
    print(json.dumps(dict(summary=counts, action_changes=action_changes, label_changes=label_changes,
        checks=checks, first_observed_entry=first, hypothetical_universal_changed_states=len(universal_changes)), indent=2), flush=True)
    return report


if __name__ == '__main__':
    run()
