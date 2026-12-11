"""Evaluate the combined entry revision without changing earlier stages.

The preserved prior-ATR candidate is the comparison, not a validated complete
strategy. Labels and scenario identifiers are used only in this evaluator.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION, digest
from .evaluate_market_scenario_pipeline import load_case_history
from .evaluate_observed_entry_candidate import verify_minutes
from .prepare_market_training import HOUR
from .scenario_entry_execution import consume_once, execution_from_inputs
from .scenario_entry_revision import apply_entry_revision
from .scenario_prior_atr_chop import apply_prior_atr_chop
from .train_market_scenario_models import load_prepared_cases
from .unified_setup_pipeline import build_inputs


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def minute_replay(path, case, history, states, model):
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
        base = apply_prior_atr_chop(observed, history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        candidate = apply_entry_revision(base, history['hourly'], case['level'], cutoff,
            case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
        return dict(prior_ATR=base, candidate=candidate)

    memories = dict(prior_ATR=None, candidate=None)
    events = dict(prior_ATR=[], candidate=[])
    emitted = dict(prior_ATR=[], candidate=[])
    extremes = dict(prior_ATR=[], candidate=[])
    changed = []
    previous_time = previous_price = None
    for b in data['bars']:
        for at, price in ((b['open_time_ms'], b['open']), (b['close_time_ms'], b['close'])):
            if at > data['end_ms_exclusive'] or (at == previous_time and price == previous_price):
                continue
            pair = decide(at, price, previous_price)
            for name, decision in pair.items():
                final, memories[name] = consume_once(decision, memories[name])
                if decision['execution_signal']:
                    observation = dict(observed_at_ms=at,
                        utc=datetime.fromtimestamp(at/1000, timezone.utc).isoformat(), price=price,
                        action=decision['action'], setup=decision['selected_setup'],
                        trigger=(decision.get('execution_condition') or {}).get('trigger'),
                        duplicate_suppressed=final['duplicate_signal_suppressed'])
                    events[name].append(observation)
                    if final['execution_signal']:
                        emitted[name].append(observation)
            if pair['prior_ATR']['action'] != pair['candidate']['action']:
                changed.append(dict(observed_at_ms=at, price=price,
                    previous_action=pair['prior_ATR']['action'], candidate_action=pair['candidate']['action'],
                    reason=pair['candidate']['reason']))
            previous_time, previous_price = at, price
        # Minute extrema are evidence that a price was visited, never a claim
        # about its precise time or ordering and never deduplication inputs.
        for field in ('high', 'low'):
            for name, decision in decide(b['close_time_ms']-1, b[field], b['open']).items():
                if decision['execution_signal']:
                    extremes[name].append(dict(open_time_ms=b['open_time_ms'], close_time_ms=b['close_time_ms'],
                        field=field, price=b[field], action=decision['action'],
                        trigger=(decision.get('execution_condition') or {}).get('trigger'),
                        retrospective_only=True, exact_event_time_unknown=True))
    return dict(scenario_id=sid, minute_count=len(data['bars']), source_path=str(path),
        history_sha256=digest(path), source_cache_sha256=data['source_cache_sha256'],
        start_ms=data['start_ms'], end_ms_exclusive=data['end_ms_exclusive'],
        aggregated_H1_matches=True, observed_open_close_events=events, emitted_once=emitted,
        changed_observed_events=changed, retrospective_extreme_witnesses=extremes,
        extremes_used_for_chronological_lifecycle=False, terminal_observed_close_included=True,
        exact_fill_assumed=False)


def run(collection=COLLECTION):
    c = Path(collection)
    t = c/'training'
    prior = t/'prior_atr_chop_candidate'
    out = t/'entry_revision_20261002'
    previous_stage = t/'extended_confirmation_retest_candidate'
    out.mkdir(parents=True, exist_ok=True)
    checkpoint = json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name, sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'checkpoint_changed: {name}')
    baseline_report = json.loads((prior/'report.json').read_text(encoding='utf-8'))
    for name, sha in baseline_report['source']['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'prior_candidate_code_changed: {name}')
    model_path = t/'unified_setup_candidate/model.json'
    features_path = t/'unified_setup_candidate/feature_states.jsonl'
    if digest(model_path) != baseline_report['source']['model_sha256']:
        raise ValueError('frozen_model_changed')
    if digest(features_path) != baseline_report['source']['feature_states_sha256']:
        raise ValueError('frozen_feature_states_changed')
    previous_verification = json.loads((previous_stage/'verification.json').read_text(encoding='utf-8'))
    for name, sha in previous_verification['artifacts_sha256'].items():
        if digest(previous_stage/name) != sha:
            raise ValueError(f'previous_145_artifact_changed: {name}')
    for name, sha in previous_verification['source']['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'previous_145_code_changed: {name}')
    previous_rows = [json.loads(line) for line in (previous_stage/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    previous_by_key = {(x['scenario_id'], x['cutoff_ms']): x for x in previous_rows}
    previous_minutes = {x['scenario_id']: x for x in json.loads((previous_stage/'minute_replay.json').read_text(encoding='utf-8'))}
    cases, _, provenance = load_prepared_cases(c)
    cases = {x['scenario_id']: x for x in cases}
    baseline = [json.loads(line) for line in (prior/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    states = {(x['scenario_id'], x['cutoff_ms']): x for x in (
        json.loads(line) for line in features_path.read_text(encoding='utf-8').splitlines())}
    model = json.loads(model_path.read_text(encoding='utf-8'))
    author_path = t/'author_entry_family_followup_20261001.json'
    author = json.loads(author_path.read_text(encoding='utf-8'))
    if not author['required_families']['145']['immediate_D1_prohibited']:
        raise ValueError('author_timing_source_not_as_expected')
    source = dict(preparation=provenance, previous_145_report_sha256=digest(previous_stage/'report.json'),
        previous_145_predictions_sha256=digest(previous_stage/'predictions.jsonl'),
        previous_145_minute_replay_sha256=digest(previous_stage/'minute_replay.json'),
        previous_145_verification_sha256=digest(previous_stage/'verification.json'), baseline_report_sha256=digest(prior/'report.json'),
        baseline_predictions_sha256=digest(prior/'predictions.jsonl'), model_sha256=digest(model_path),
        feature_states_sha256=digest(features_path), author_timing_sha256=digest(author_path),
        family_caption_transcription_sha256=digest(t/'entry_family_candidate/fitting_caption_labels.json'),
        code_sha256={name: digest(Path(__file__).with_name(name)) for name in (
            'evaluate_entry_revision.py', 'scenario_entry_revision.py', 'scenario_pre_daily_chop_confirmation.py',
            'scenario_extended_confirmation_retest.py',
            'scenario_hourly_false_breakout.py', 'scenario_prior_atr_chop.py',
            'scenario_entry_execution.py', 'scenario_breakout_state.py', 'scenario_hourly_atr.py',
            'scenario_prerequisites.py', 'level_structure.py', 'daily_false_breakout_pipeline.py',
            'prepare_market_training.py', 'evaluate_observed_entry_candidate.py', 'unified_setup_pipeline.py')})
    counts = {s: Counter() for s in ('train', 'validation', 'test')}
    history = {}
    predictions, changes, previous_stage_changes = [], [], []
    memories = dict(prior_ATR={}, candidate={})
    emissions = defaultdict(lambda: defaultdict(list))
    affected = defaultdict(list)
    for index, base in enumerate(sorted(baseline, key=lambda x: (x['scenario_id'], x['cutoff_ms']))):
        sid, cutoff = base['scenario_id'], base['cutoff_ms']
        case = cases[sid]
        if sid not in history:
            history[sid] = {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
        h = history[sid]['hourly']
        state = states[(sid, cutoff)]
        bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        price = next(b for b in h if b['close_time_ms'] == cutoff)['close']
        candidate = apply_entry_revision(base, h, case['level'], cutoff,
            case['signal_d1_open_time_ms'], level_bounds=bounds,
            price_event=dict(price=price, observed_at_ms=cutoff))
        rule = candidate['extended_confirmation_retest']
        chop_rule = candidate.get('pre_daily_chop_confirmation')
        selected = bool((rule and rule['applies']) or (chop_rule and chop_rule['execution_signal']))
        if selected:
            candidate['prior_retrospective_H1_condition_possible'] = base.get('retrospective_H1_condition_possible')
            candidate['retrospective_H1_condition_possible'] = bool(candidate['execution_signal'])
            affected[sid].append(dict(cutoff_ms=cutoff, previous_action=base['action'],
                candidate_action=candidate['action'], context=dict(extended_confirmation_retest=rule, pre_daily_chop_confirmation=chop_rule)))
        predictions.append(candidate)
        summary = counts[base['split']]
        summary['states'] += 1
        summary['candidate_selected_states'] += selected
        previous_decision = previous_by_key[(sid, cutoff)]
        if previous_decision['label'] != base['label']:
            raise ValueError('evaluation_label_changed_between_stages')
        if candidate['action'] != previous_decision['action']:
            previous_stage_changes.append(dict(scenario_id=sid, cutoff_ms=cutoff,
                previous_action=previous_decision['action'], candidate_action=candidate['action'],
                reason=candidate['reason']))
        label = base['label']
        if label != 'unlabelled':
            summary['verified_waits' if label == 'wait' else 'entry_windows'] += 1
            for name, decision in (('prior_ATR', base), ('candidate', candidate)):
                if label == 'wait':
                    summary[name+'_boundary_early_signals'] += decision['execution_signal']
                else:
                    summary[name+'_boundary_correct_entry_signals'] += decision['action'] == label
        if candidate['action'] != base['action']:
            changes.append(dict(scenario_id=sid, split=base['split'], cutoff_ms=cutoff, label=label,
                utc=datetime.fromtimestamp(cutoff/1000, timezone.utc).isoformat(),
                previous_action=base['action'], candidate_action=candidate['action'], reason=candidate['reason']))
            summary['changed_actions'] += 1
        for name, decision in (('prior_ATR', base), ('candidate', candidate)):
            final, memories[name][sid] = consume_once(decision, memories[name].get(sid))
            if final['execution_signal']:
                emissions[sid][name].append(dict(cutoff_ms=cutoff, action=final['action'],
                    setup=final['selected_setup'], label=label))
        if (index+1) % 500 == 0:
            print(f'Replayed {index+1}/{len(baseline)} states', flush=True)
    paths = [(145, previous_stage/'minutes/145.json'), (129, t/'prior_atr_followup_20261002/minutes/129.json'),
             (103, t/'prior_atr_followup_20261002/minutes/103.json'),
             (283, t/'prior_atr_followup_20261002/minutes/283.json'),
             (195, t/'entry_family_candidate/minutes/195.json'),
             (173, t/'observed_entry_candidate/minutes/173.json'),
             (323, t/'observed_entry_candidate/minutes/323.json'),
             (159, t/'unified_setup_candidate/intrabar_159/minute_history.json'),
             (156, t/'daily_false_breakout_candidate/minutes/156.json'),
             (177, t/'daily_false_breakout_candidate/minutes/177.json'),
             (292, t/'daily_false_breakout_candidate/minutes/292.json')]
    audits = []
    for sid, path in paths:
        if not path.exists():
            raise ValueError(f'missing_required_minute_audit_source: {path}')
        audit = minute_replay(path, cases[sid], history[sid], states, model)
        old_minute = previous_minutes[sid]
        if audit['history_sha256'] != old_minute['history_sha256']:
            raise ValueError('minute_history_changed_between_stages')
        audit['previous_145_stage_first_emissions'] = old_minute['emitted_once']['candidate'][:1]
        audit['first_emission_changed_from_previous_145_stage'] = (
            [(e['observed_at_ms'], e['price'], e['action']) for e in audit['emitted_once']['candidate']] !=
            [(e['observed_at_ms'], e['price'], e['action']) for e in old_minute['emitted_once']['candidate']])
        audits.append(audit)
        print('Minute case', sid, 'first', {k: v[:1] for k, v in audit['emitted_once'].items()}, flush=True)
    preserved = []
    for sid in (41, 95, 103, 128, 129, 134, 137, 143, 145, 159, 171, 173, 177, 181,
                195, 211, 241, 273, 276, 283, 292, 310, 311, 312, 323, 359):
        own = [p for p in predictions if p['scenario_id'] == sid]
        before = [p for p in baseline if p['scenario_id'] == sid]
        audit = next((x for x in audits if x['scenario_id'] == sid), None)
        preserved.append(dict(scenario_id=sid, boundary_actions_unchanged=
            [(p['cutoff_ms'], p['action']) for p in own] == [(p['cutoff_ms'], p['action']) for p in before],
            candidate_applies_at=[p['cutoff_ms'] for p in own if (p['extended_confirmation_retest'] or {}).get('applies') or
                (p.get('pre_daily_chop_confirmation') or {}).get('execution_signal')],
            boundary_first_emissions={k: v[:1] for k, v in emissions[sid].items()},
            minute_first_emissions=None if audit is None else {k: v[:1] for k, v in audit['emitted_once'].items()},
            minute_signal_actions_unchanged=None if audit is None else not audit['changed_observed_events']))
    for name, sha in source['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'candidate_code_changed_during_run: {name}')
    if digest(author_path) != source['author_timing_sha256'] or digest(model_path) != source['model_sha256']:
        raise ValueError('frozen_author_or_model_source_changed_during_run')
    case145 = next(a for a in audits if a['scenario_id'] == 145)
    permission145 = cases[145]['signal_d1_open_time_ms']+86400000
    checks145 = dict(no_candidate_observed_signal_before_LP_close=not any(
        x['observed_at_ms'] < permission145+HOUR for x in case145['observed_open_close_events']['candidate']),
        first_candidate_signal_at_LP_close=bool(case145['emitted_once']['candidate']) and
            case145['emitted_once']['candidate'][0]['observed_at_ms'] == permission145+HOUR,
        no_retrospective_extreme_authorizes_early_entry=not any(
            x['close_time_ms'] <= permission145+HOUR for x in case145['retrospective_extreme_witnesses']['candidate']))
    case103 = next(a for a in audits if a['scenario_id'] == 103)
    expected103 = cases[103]['decision_time_ms']
    checks103 = dict(first_candidate_signal_at_author_H1_close=bool(case103['emitted_once']['candidate']) and
        case103['emitted_once']['candidate'][0]['observed_at_ms'] == expected103,
        no_candidate_observed_signal_before_author_H1_close=not any(
            e['observed_at_ms'] < expected103 for e in case103['observed_open_close_events']['candidate']))
    report = dict(status='research_candidate_not_promoted', created_utc=datetime.now(timezone.utc).isoformat(),
        baseline='preserved_prior_ATR_candidate_with_existing_author_timing_overlays',
        baseline_is_not_a_validated_complete_strategy=True,
        scenario_count=len(cases), replayed_states=len(predictions), summary=counts, changes=changes,
        affected_scenario_ids=sorted(affected), case_145_checks=checks145, case_103_checks=checks103,
        changes_from_previous_145_stage=previous_stage_changes,
        boundary_signal_sequences=emissions, boundary_sequences_omit_intrabar_events=True,
        minute_scenario_count=len(audits), minute_count=sum(a['minute_count'] for a in audits),
        prior_unresolved_cases_preserved=[283],
        prior_unresolved_cases_note='Unchanged does not mean correct: the separate prior-ATR followup reports an unresolved author disagreement for 283. The previous late confirmation in 103 is separately checked here.',
        test_previously_observed=True, weights_retrained=False, original_labels_changed=False,
        baseline_code_and_models_unchanged=True, global_hourly_LP_enabled=False,
        full_author_strategy_claimed=False, automatic_order_execution_allowed=False,
        family_selection_and_distance_extension_are_research_conventions=True,
        profit_stop_take_costs_evaluated=False, source=source)
    write(out/'report.json', report)
    write(out/'affected_episodes.json', affected)
    write(out/'minute_replay.json', audits)
    write(out/'preserved_case_checks.json', preserved)
    (out/'predictions.jsonl').write_text(''.join(json.dumps(p, allow_nan=False)+'\n' for p in predictions), encoding='utf-8')
    write(out/'verification.json', dict(status='evaluated_research_candidate', source=source,
        case_145_checks=checks145, case_103_checks=checks103, artifacts_sha256={name: digest(out/name) for name in
            ('report.json', 'affected_episodes.json', 'minute_replay.json', 'preserved_case_checks.json', 'predictions.jsonl')}))
    print(json.dumps(dict(summary=counts, changes=changes, affected_scenario_ids=sorted(affected),
        case_145_checks=checks145, case_103_checks=checks103), indent=2), flush=True)
    return report


if __name__ == '__main__':
    run()
