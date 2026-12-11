"""Reproduce the bounded minute audit of remaining prior-ATR cases 103/129/283.

This reads validated prepared histories, fixed features, frozen model weights
and separately downloaded public minute candles. It never edits their sources.
Case IDs select evaluation examples only; runtime rules do not receive them.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION, digest
from .evaluate_market_scenario_pipeline import load_case_history
from .evaluate_prior_atr_chop_candidate import minute_replay
from .prepare_market_training import DAY, HOUR
from .scenario_entry_execution import execution_from_inputs
from .scenario_prior_atr_chop import apply_prior_atr_chop, assess_prior_atr_chop
from .train_market_scenario_models import load_prepared_cases
from .unified_setup_pipeline import build_inputs


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def utc(at):
    return datetime.fromtimestamp(at/1000, timezone.utc).isoformat()


def run(collection=COLLECTION):
    c = Path(collection); t = c/'training'; out = t/'prior_atr_followup_20261002'
    out.mkdir(parents=True, exist_ok=True)
    checkpoint_path = t/'TRAINING_STATE.json'
    checkpoint = json.loads(checkpoint_path.read_text(encoding='utf-8'))
    for name, sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'checkpoint_changed: {name}')
    prior = t/'prior_atr_chop_candidate'
    verification = json.loads((prior/'verification.json').read_text(encoding='utf-8'))
    for name, sha in verification['artifacts_sha256'].items():
        if digest(prior/name) != sha:
            raise ValueError(f'prior_artifact_changed: {name}')
    for name, sha in verification['code_sha256'].items():
        if digest(Path(name)) != sha:
            raise ValueError(f'prior_code_changed: {name}')
    report = json.loads((prior/'report.json').read_text(encoding='utf-8'))
    for name, sha in report['source']['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'prior_dependency_changed: {name}')
    cases, _, provenance = load_prepared_cases(c)
    cases = {x['scenario_id']: x for x in cases if x['scenario_id'] in (103, 129, 283)}
    features_path = t/'unified_setup_candidate/feature_states.jsonl'
    model_path = t/'unified_setup_candidate/model.json'
    if digest(features_path) != report['source']['feature_states_sha256']:
        raise ValueError('frozen_features_changed')
    if digest(model_path) != report['source']['model_sha256']:
        raise ValueError('frozen_model_changed')
    model = json.loads(model_path.read_text(encoding='utf-8'))
    states = {(x['scenario_id'], x['cutoff_ms']): x for x in
              (json.loads(line) for line in features_path.read_text(encoding='utf-8').splitlines())}
    captions_path = c/'visual_analysis/scenario_analysis.jsonl'
    captions = {x['scenario_id']: x for x in
                (json.loads(line) for line in captions_path.read_text(encoding='utf-8').splitlines())
                if x['scenario_id'] in cases}
    sources = dict(checkpoint_sha256=digest(checkpoint_path), checkpoint_artifact_count=len(checkpoint['artifacts_sha256']),
        next_tasks_sha256=digest(t/'NEXT_MODEL_TASKS.json'), preparation=provenance,
        prior_report_sha256=digest(prior/'report.json'), prior_verification_sha256=digest(prior/'verification.json'),
        model_sha256=digest(model_path), feature_states_sha256=digest(features_path), captions_sha256=digest(captions_path),
        author_prior_ATR_source_sha256=digest(t/'author_prior_atr_chop_20261001.json'),
        code_sha256={name: digest(Path(__file__).with_name(name)) for name in (
            'audit_prior_atr_followup.py', 'evaluate_prior_atr_chop_candidate.py',
            'scenario_prior_atr_chop.py', 'scenario_entry_execution.py', 'scenario_hourly_atr.py',
            'scenario_breakout_state.py', 'unified_setup_pipeline.py', 'evaluate_observed_entry_candidate.py')})
    audits = []; summaries = []; boundaries = []
    for sid, case in sorted(cases.items()):
        history = {tf: load_case_history(c, case, tf) for tf in ('daily', 'hourly')}
        path = out/f'minutes/{sid}.json'
        minute = json.loads(path.read_text(encoding='utf-8'))
        dc = case['signal_d1_open_time_ms']+DAY
        if minute['start_ms'] != dc or minute['end_ms_exclusive'] != case['decision_time_ms']+HOUR:
            raise ValueError('minute_audit_range_changed')
        bounds = states[(sid, case['decision_time_ms'])]['snapshot']['sides']['long']['confirmation']['level_bounds']
        context = assess_prior_atr_chop(history['hourly'], case['level'], dc,
            case['signal_d1_open_time_ms'], case['direction'], level_bounds=bounds)
        replay = minute_replay(path, case, history, states, model)
        audits.append(replay)
        first = {name: values[0] if values else None for name, values in replay['emitted_once'].items()}
        first_extreme = {name: values[0] if values else None for name, values in replay['extreme_witnesses'].items()}
        own_boundaries = []
        for at in range(dc, case['decision_time_ms']+2*HOUR, HOUR):
            state = states.get((sid, at))
            if state is None:
                features, snapshot = build_inputs(history['daily'], history['hourly'], case['level'], at,
                    case['signal_d1_open_time_ms'], level_bounds=bounds)
                state = dict(features=features, snapshot=snapshot, label='unlabelled')
            price = next(b for b in history['hourly'] if b['close_time_ms'] == at)['close']
            event = dict(price=price, observed_at_ms=at)
            baseline = execution_from_inputs(history['daily'], history['hourly'], case['level'], at,
                case['signal_d1_open_time_ms'], model, state['features'], state['snapshot'],
                level_bounds=bounds, price_event=event)
            candidate = apply_prior_atr_chop(baseline, history['hourly'], case['level'], at,
                case['signal_d1_open_time_ms'], level_bounds=bounds, price_event=event)
            row = dict(scenario_id=sid, cutoff_ms=at, utc=utc(at), original_label=state['label'],
                observed_price=price, baseline=baseline, candidate=candidate)
            own_boundaries.append(row); boundaries.append(row)
        summaries.append(dict(scenario_id=sid, split=case['split'], symbol=case['market_symbol'],
            direction=case['direction'], level=case['level'], level_bounds=bounds,
            daily_permission_ms=dc, daily_permission_utc=utc(dc),
            original_entry_resolution=case['entry_resolution'], original_author_entry_ms=case['decision_time_ms'],
            original_author_entry_utc=utc(case['decision_time_ms']),
            original_state_labels=[dict(cutoff_ms=at, label=st['label'])
                for (number, at), st in states.items() if number == sid],
            original_caption=captions[sid], prior_ATR_context_at_D1=context,
            minute_count=replay['minute_count'], first_emitted=first, first_extreme_witness=first_extreme,
            suppressed_open_close_count=len(replay['suppressed_observed_events']),
            suppressed_open_close_events=replay['suppressed_observed_events'],
            first_signal_matches_original_exact_close={name: bool(signal and signal['observed_at_ms'] == case['decision_time_ms'])
                for name, signal in first.items()},
            original_exact_close_action={name: next(r for r in own_boundaries if r['cutoff_ms'] == case['decision_time_ms'])[name]['action']
                for name in ('baseline', 'candidate')},
            source_hourly_cache=case['source_hourly_cache'], source_hourly_cache_sha256=case['source_hourly_cache_sha256']))
        print(json.dumps({k: summaries[-1][k] for k in ('scenario_id', 'minute_count', 'first_emitted',
            'suppressed_open_close_count', 'first_signal_matches_original_exact_close', 'original_exact_close_action')}, indent=2), flush=True)
    for name, sha in sources['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'code_changed_during_audit: {name}')
    result = dict(status='bounded_three_case_minute_audit', created_utc=datetime.now(timezone.utc).isoformat(),
        scenario_count=len(cases), minute_count=sum(x['minute_count'] for x in audits),
        all_minute_H1_aggregations_match=all(x['aggregated_H1_matches'] for x in audits),
        exact_author_close_preserved_ids=[x['scenario_id'] for x in summaries
            if all(x['first_signal_matches_original_exact_close'].values())],
        existing_exact_time_mismatch_ids=[x['scenario_id'] for x in summaries
            if not x['first_signal_matches_original_exact_close']['baseline']],
        additional_delay_ids=[x['scenario_id'] for x in summaries
            if x['first_emitted']['baseline'] and x['first_emitted']['candidate']
            and x['first_emitted']['candidate']['observed_at_ms'] > x['first_emitted']['baseline']['observed_at_ms']],
        cases=summaries, source=sources, runtime_changed=False, model_weights_changed=False,
        original_author_labels_changed=False, author_case_ids_used_as_runtime_features=False,
        exact_order_fills_assumed=False, automatic_order_execution_allowed=False,
        candidate_promoted=False, numerical_rule_requires_strategy_family_review=True)
    write(out/'report.json', result)
    write(out/'minute_replay.json', audits)
    write(out/'boundary_checks.json', boundaries)
    return result


if __name__ == '__main__':
    run()
