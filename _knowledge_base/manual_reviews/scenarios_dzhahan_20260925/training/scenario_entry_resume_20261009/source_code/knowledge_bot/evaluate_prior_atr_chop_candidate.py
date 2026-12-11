"""Evaluate the bounded prior-ATR/chop wrapper against preserved executions."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION, digest
from .evaluate_market_scenario_pipeline import load_case_history
from .evaluate_observed_entry_candidate import evaluation_label, verify_minutes
from .prepare_market_training import HOUR
from .scenario_entry_execution import consume_once, execution_from_inputs
from .scenario_prior_atr_chop import apply_prior_atr_chop
from .train_market_scenario_models import load_prepared_cases
from .unified_setup_pipeline import build_inputs


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def minute_replay(path, case, history, states, model):
    """Chronological O/C observations; extrema are separate retrospective witnesses."""
    minute = verify_minutes(path, case, history['hourly'])
    sid = case['scenario_id']
    bounds = states[(sid, case['decision_time_ms'])]['snapshot']['sides']['long']['confirmation']['level_bounds']
    extra = {}

    def decisions(at, price, previous):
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
        base = execution_from_inputs(history['daily'], history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], model, state['features'], state['snapshot'],
            level_bounds=bounds, price_event=event)
        candidate = apply_prior_atr_chop(base, history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        return dict(baseline=base, candidate=candidate)

    memories = dict(baseline=None, candidate=None)
    events = dict(baseline=[], candidate=[])
    emitted = dict(baseline=[], candidate=[])
    extremes = dict(baseline=[], candidate=[])
    suppressed = []
    previous_time = previous_price = None
    for b in minute['bars']:
        for at, price in ((b['open_time_ms'], b['open']), (b['close_time_ms'], b['close'])):
            # The final minute's close is observed exactly at the endpoint;
            # it can make a complete H1 known without requesting future data.
            if at > minute['end_ms_exclusive'] or (at == previous_time and price == previous_price):
                continue
            pair = decisions(at, price, previous_price)
            for name, decision in pair.items():
                final, memories[name] = consume_once(decision, memories[name])
                if decision['execution_signal']:
                    observation = dict(observed_at_ms=at,
                        utc=datetime.fromtimestamp(at/1000, timezone.utc).isoformat(),
                        price=price, action=decision['action'], setup=decision['selected_setup'],
                        trigger=(decision.get('execution_condition') or {}).get('trigger'),
                        duplicate_suppressed=final['duplicate_signal_suppressed'])
                    events[name].append(observation)
                    if final['execution_signal']:
                        emitted[name].append(observation)
            if pair['baseline']['execution_signal'] and not pair['candidate']['execution_signal']:
                suppressed.append(dict(observed_at_ms=at, price=price, reason=pair['candidate']['reason']))
            previous_time, previous_price = at, price
        for field in ('high', 'low'):
            for name, decision in decisions(b['close_time_ms']-1, b[field], b['open']).items():
                if decision['execution_signal']:
                    extremes[name].append(dict(open_time_ms=b['open_time_ms'], close_time_ms=b['close_time_ms'],
                        field=field, price=b[field], action=decision['action'],
                        trigger=(decision.get('execution_condition') or {}).get('trigger'),
                        exact_event_time_unknown=True, retrospective_only=True))
    return dict(scenario_id=sid, minute_count=len(minute['bars']), source_path=str(path),
        history_sha256=digest(path), source_cache_sha256=minute['source_cache_sha256'],
        aggregated_H1_matches=True, observed_open_close_events=events, emitted_once=emitted,
        suppressed_observed_events=suppressed, extreme_witnesses=extremes,
        extremes_used_for_chronological_lifecycle=False, terminal_observed_close_included=True,
        exact_fill_assumed=False)


def run(collection=COLLECTION):
    c = Path(collection); t = c/'training'; prior = t/'observed_entry_candidate'
    out = t/'prior_atr_chop_candidate'; out.mkdir(parents=True, exist_ok=True)
    checkpoint = json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name, sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'checkpoint_changed: {name}')
    verification = json.loads((prior/'verification.json').read_text(encoding='utf-8'))
    for name, sha in verification['artifacts_sha256'].items():
        if digest(prior/name) != sha:
            raise ValueError(f'prior_artifact_changed: {name}')
    for name, sha in verification['code_sha256'].items():
        if digest(Path(name)) != sha:
            raise ValueError(f'prior_code_changed: {name}')
    baseline_report = json.loads((prior/'report.json').read_text(encoding='utf-8'))
    for name, sha in baseline_report['source']['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'prior_execution_code_changed: {name}')
    cases, _, provenance = load_prepared_cases(c)
    cases = {x['scenario_id']: x for x in cases}
    baseline = [json.loads(line) for line in (prior/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    features_path = t/'unified_setup_candidate/feature_states.jsonl'
    model_path = t/'unified_setup_candidate/model.json'
    if digest(features_path) != baseline_report['source']['features_sha256']:
        raise ValueError('frozen_feature_states_changed')
    if digest(model_path) != baseline_report['source']['model_sha256']:
        raise ValueError('frozen_model_changed')
    model = json.loads(model_path.read_text(encoding='utf-8'))
    states = {(x['scenario_id'], x['cutoff_ms']): x for x in
              (json.loads(line) for line in features_path.read_text(encoding='utf-8').splitlines())}
    timing_path = t/'author_entry_family_followup_20261001.json'
    timing = json.loads(timing_path.read_text(encoding='utf-8'))
    exact = {(x['scenario_id'], x['cutoff_ms']): x for x in timing['exact_state_overrides']}
    author_path = t/'author_prior_atr_chop_20261001.json'
    # Parse the author record as well as hashing it; IDs are evaluation-only.
    json.loads(author_path.read_text(encoding='utf-8'))
    source = dict(preparation=provenance, baseline_report_sha256=digest(prior/'report.json'),
        baseline_predictions_sha256=digest(prior/'predictions.jsonl'), model_sha256=digest(model_path),
        feature_states_sha256=digest(features_path), author_timing_sha256=digest(timing_path),
        author_prior_atr_chop_sha256=digest(author_path),
        code_sha256={name: digest(Path(__file__).with_name(name)) for name in (
            'evaluate_prior_atr_chop_candidate.py', 'scenario_prior_atr_chop.py',
            'scenario_entry_execution.py', 'scenario_breakout_state.py', 'scenario_hourly_atr.py',
            'prepare_market_training.py', 'evaluate_observed_entry_candidate.py', 'unified_setup_pipeline.py')})
    counts = {s: Counter() for s in ('train', 'validation', 'test')}
    history = {}; predictions = []; changes = []; label_changes = []
    memories = dict(baseline={}, candidate={})
    emissions = defaultdict(lambda: defaultdict(list))
    affected = defaultdict(list)
    for index, original in enumerate(sorted(baseline, key=lambda x: (x['scenario_id'], x['cutoff_ms']))):
        sid = original['scenario_id']; case = cases[sid]; cutoff = original['cutoff_ms']
        if sid not in history:
            history[sid] = {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
        h = history[sid]['hourly']; state = states[(sid, cutoff)]
        bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        label, reason = evaluation_label(sid, cutoff, original['label'], {}, timing['accepted_first_entry_windows'])
        if (sid, cutoff) in exact:
            label = exact[(sid, cutoff)]['label']; reason = 'explicit_author_state_correction'
        base = {**original, 'label': label, 'pre_timing_review_label': original['label'],
                'timing_review_label_reason': reason}
        if label != original['label']:
            label_changes.append(dict(scenario_id=sid, cutoff_ms=cutoff,
                previous_label=original['label'], reviewed_label=label, reason=reason))
        price = next(b for b in h if b['close_time_ms'] == cutoff)['close']
        result = apply_prior_atr_chop(base, h, case['level'], cutoff, case['signal_d1_open_time_ms'],
                                     level_bounds=bounds, price_event=dict(price=price, observed_at_ms=cutoff))
        result['baseline_retrospective_H1_condition_possible'] = base.get('retrospective_H1_condition_possible')
        if result['prior_atr_chop'] and result['prior_atr_chop']['block_ATR_entry']:
            result['retrospective_H1_condition_possible'] = result['execution_signal']
        predictions.append(result)
        summary = counts[base['split']]; summary['states'] += 1
        rule = result['prior_atr_chop']
        if rule and rule['block_ATR_entry']:
            summary['ATR_blocked_states'] += 1
            affected[sid].append(dict(cutoff_ms=cutoff, label=label, previous_action=base['action'],
                candidate_action=result['action'], context=rule))
        if label != 'unlabelled':
            summary['verified_waits' if label == 'wait' else 'entry_windows'] += 1
            for name, decision in (('baseline', base), ('candidate', result)):
                if label == 'wait':
                    summary[name+'_boundary_early_signals'] += decision['execution_signal']
                else:
                    summary[name+'_boundary_correct_entry_signals'] += decision['action'] == label
        if result['action'] != base['action']:
            changes.append(dict(scenario_id=sid, split=base['split'], cutoff_ms=cutoff, label=label,
                previous_action=base['action'], candidate_action=result['action'], reason=result['reason']))
            summary['changed_actions'] += 1
        for name, decision in (('baseline', base), ('candidate', result)):
            final, memories[name][sid] = consume_once(decision, memories[name].get(sid))
            if final['execution_signal']:
                emissions[sid][name].append(dict(cutoff_ms=cutoff, action=final['action'],
                                                setup=final['selected_setup'], label=label))
        if (index+1) % 500 == 0:
            print(f'Replayed {index+1}/{len(baseline)} states', flush=True)
    audits = []
    paths = [(195, t/'entry_family_candidate/minutes/195.json'),
             (173, prior/'minutes/173.json'), (323, prior/'minutes/323.json'),
             (159, t/'unified_setup_candidate/intrabar_159/minute_history.json'),
             (156, t/'daily_false_breakout_candidate/minutes/156.json'),
             (177, t/'daily_false_breakout_candidate/minutes/177.json'),
             (292, t/'daily_false_breakout_candidate/minutes/292.json')]
    for sid, path in paths:
        if not path.exists():
            continue
        audits.append(minute_replay(path, cases[sid], history[sid], states, model))
        print('Minute case', sid, 'first', {k: v[:1] for k, v in audits[-1]['emitted_once'].items()}, flush=True)
    preserved = []
    for sid in (95, 129, 143, 145, 159, 171, 173, 177, 181, 195, 241, 273, 292, 310, 311, 323):
        own = [p for p in predictions if p['scenario_id'] == sid]
        before = [p for p in baseline if p['scenario_id'] == sid]
        preserved.append(dict(scenario_id=sid, boundary_actions_unchanged=
            [(p['cutoff_ms'], p['action']) for p in own] == [(p['cutoff_ms'], p['action']) for p in before],
            blocked_ATR_cutoffs=[p['cutoff_ms'] for p in own if p['prior_atr_chop'] and p['prior_atr_chop']['block_ATR_entry']],
            boundary_sequences=emissions[sid],
            minute_first_emissions=next((a['emitted_once'] for a in audits if a['scenario_id'] == sid), None)))
    for name, sha in source['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'candidate_code_changed_during_run: {name}')
    if digest(author_path) != source['author_prior_atr_chop_sha256'] or digest(timing_path) != source['author_timing_sha256']:
        raise ValueError('author_source_changed_during_run')
    report = dict(status='research_candidate_not_promoted', created_utc=datetime.now(timezone.utc).isoformat(),
        scenario_count=len(cases), replayed_states=len(predictions), summary=counts,
        changes=changes, label_changes=label_changes, ATR_blocked_scenario_ids=sorted(affected),
        boundary_signal_sequences=emissions, boundary_sequences_omit_intrabar_events=True,
        test_previously_observed=True, weights_retrained=False, original_labels_changed=False,
        baseline_code_and_models_unchanged=True, rejected_hourly_LP_candidate_enabled=False,
        episode_boundary_is_research_convention=True, automatic_order_execution_allowed=False,
        profit_stop_take_costs_evaluated=False, source=source)
    write(out/'report.json', report)
    write(out/'affected_episodes.json', affected)
    write(out/'minute_replay.json', audits)
    write(out/'preserved_case_checks.json', preserved)
    (out/'predictions.jsonl').write_text(''.join(json.dumps(p, allow_nan=False)+'\n' for p in predictions), encoding='utf-8')
    print(json.dumps(dict(summary=counts, changes=changes, ATR_blocked_scenario_ids=sorted(affected)), indent=2), flush=True)
    return report


if __name__ == '__main__':
    run()
