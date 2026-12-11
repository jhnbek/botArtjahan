"""Replay frozen joint decisions with the author's closed-D1 policy; no fitting.

Readiness, observed boundary quotes, and retrospective H1 reachability are
separate outputs. A reachable range is never used by the runtime decision.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION, digest
from .daily_false_breakout_pipeline import assess_daily_false_breakout, combine_daily_rule, predict_d1_guided
from .evaluate_market_scenario_pipeline import load_case_history
from .prepare_market_training import DAY, HOUR
from .train_market_scenario_models import load_prepared_cases


POLICY = dict(schema='closed_D1_false_breakout_v1', near_close_fraction=.003,
              pn_timeframe='D1', experimental_pn_widen=False,
              automatic_order_execution_allowed=False)


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))


def minute_audit(out, cases, histories, states, model):
    results = []
    for sid in (156,177,292):
        path = out/'minutes'/f'{sid}.json'
        if not path.exists():
            results.append(dict(scenario_id=sid,status='minute_data_not_downloaded'))
            continue
        source = json.loads(path.read_text(encoding='utf-8'))
        case, data = cases[sid], histories[sid]
        bars = source['bars']
        if (not source['coverage_complete'] or source['symbol'] != case['market_symbol']
                or source['category'] != case['market_category'] or source['interval'] != '1m'
                or source['start_ms'] != case['signal_d1_open_time_ms']+DAY):
            raise ValueError('minute_identity_or_coverage_mismatch')
        for index,b in enumerate(bars):
            if b['open_time_ms'] != source['start_ms']+index*60_000 or b['close_time_ms'] != b['open_time_ms']+60_000:
                raise ValueError('minute_timing_mismatch')
        for cutoff in range(source['start_ms'],source['end_ms_exclusive'],HOUR):
            part=[b for b in bars if cutoff <= b['open_time_ms'] < cutoff+HOUR]
            h=next(b for b in data['hourly'] if b['open_time_ms']==cutoff)
            actual=[part[0]['open'],max(b['high'] for b in part),min(b['low'] for b in part),part[-1]['close']]
            if len(part)!=60 or actual != [h[k] for k in ('open','high','low','close')]:
                raise ValueError(f'minute_to_hourly_mismatch: {sid}')
        snapshot=states[(sid,case['decision_time_ms'])]['snapshot']
        bounds=snapshot['sides']['long']['confirmation']['level_bounds']
        first=None
        first_range=None
        first_extreme=None
        events={}
        for b in bars:
            events[b['open_time_ms']]=b['open']
            events.setdefault(b['close_time_ms'],b['close'])
            cutoff=b['open_time_ms']//HOUR*HOUR
            rule=assess_daily_false_breakout(data['daily'],data['hourly'],case['level'],cutoff,
                case['signal_d1_open_time_ms'],near_close_fraction=.003,pn_timeframe='D1',level_bounds=bounds)
            if rule['applies']:
                if rule['status']=='near_D1_full_H1_or_one_ATR':
                    reached=b['high']>=rule['one_atr_price'] if rule['direction']=='long' else b['low']<=rule['one_atr_price']
                else:
                    z=rule['entry_zone']
                    reached=b['low']<=z['upper'] and b['high']>=z['lower']
                if reached and first_range is None:
                    first_range=dict(open_time_ms=b['open_time_ms'],close_time_ms=b['close_time_ms'],
                                     low=b['low'],high=b['high'],exact_touch_time_unknown=True)
                # A recorded extreme is a real traded price, but its second
                # within the minute is unknown. Prove the trigger for both ends
                # of that minute using the same closed-H1 state; do not invent
                # an actual quote timestamp or treat a range crossing as fill.
                if first_extreme is None:
                    for field in ('low','high'):
                        proofs=[]
                        for at in (b['open_time_ms'],b['close_time_ms']-1):
                            proof=assess_daily_false_breakout(data['daily'],data['hourly'],case['level'],cutoff,
                                case['signal_d1_open_time_ms'],near_close_fraction=.003,pn_timeframe='D1',
                                level_bounds=bounds,price_event=dict(price=b[field],observed_at_ms=at))
                            proofs.append(proof['execution_signal'])
                        if all(proofs):
                            first_extreme=dict(price=b[field],field=field,
                                open_time_ms=b['open_time_ms'],close_time_ms=b['close_time_ms'],
                                trigger=proof['trigger'],one_atr_price=proof['one_atr_price'],
                                trigger_valid_throughout_minute=True,exact_quote_time_unknown=True,
                                retrospective_verification_only=True)
                            break
        for observed_at,price in sorted(events.items()):
            cutoff=observed_at//HOUR*HOUR
            event=dict(price=price,observed_at_ms=observed_at)
            rule=assess_daily_false_breakout(data['daily'],data['hourly'],case['level'],cutoff,
                case['signal_d1_open_time_ms'],near_close_fraction=.003,pn_timeframe='D1',
                level_bounds=bounds,price_event=event)
            if rule['execution_signal']:
                result=predict_d1_guided(data['daily'],data['hourly'],case['level'],cutoff,
                    case['signal_d1_open_time_ms'],model,POLICY,level_bounds=bounds,price_event=event)
                if not result['execution_signal'] or result['predicted_direction']!=case['direction']:
                    raise ValueError(f'minute_runtime_disagreement: {sid}')
                first=dict(**event,utc=datetime.fromtimestamp(observed_at/1000,timezone.utc).isoformat(),
                           trigger=rule['trigger'],direction=result['predicted_direction'],
                           closed_H1_cutoff_ms=cutoff,entry_zone=rule['entry_zone'],
                           one_atr_price=rule['one_atr_price'])
                break
        results.append(dict(scenario_id=sid,status='minute_history_verified',minute_count=len(bars),
            minute_history_sha256=digest(path),source_cache_sha256=source['source_cache_sha256'],
            aggregated_H1_matches=True,first_minute_range_reach=first_range,
            first_recorded_extreme_satisfying_trigger=first_extreme,
            first_observed_open_close_trigger=first,exact_fill_assumed=False))
    return results


def run(collection=COLLECTION):
    collection = Path(collection)
    t = collection/'training'
    old, out = t/'unified_setup_candidate', t/'daily_false_breakout_candidate'
    out.mkdir(parents=True, exist_ok=True)
    checkpoint = json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name, sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name) != sha:
            raise ValueError(f'checkpoint_changed: {name}')
    old_report = json.loads((old/'report.json').read_text(encoding='utf-8'))
    for name, sha in old_report['artifacts_sha256'].items():
        if digest(old/name) != sha:
            raise ValueError(f'frozen_candidate_changed: {name}')
    for name, sha in old_report['provenance']['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'frozen_runtime_changed: {name}')
    cases, preparation, provenance = load_prepared_cases(collection)
    cases = {c['scenario_id']:c for c in cases}
    rows = [json.loads(line) for line in (old/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    states = {(s['scenario_id'], s['cutoff_ms']):s for s in
              (json.loads(line) for line in (old/'feature_states.jsonl').read_text(encoding='utf-8').splitlines())}
    author = json.loads((t/'author_daily_false_breakout_20260929.json').read_text(encoding='utf-8'))
    if author['clarifications']['171_entry_window_override'] != 'wait':
        raise ValueError('expected_explicit_author_171_correction')
    source = dict(base_preparation=provenance, frozen_model_sha256=digest(old/'model.json'),
        frozen_predictions_sha256=digest(old/'predictions.jsonl'),
        frozen_feature_states_sha256=digest(old/'feature_states.jsonl'),
        author_sha256=digest(t/'author_daily_false_breakout_20260929.json'),
        code_sha256={name:digest(Path(__file__).with_name(name)) for name in (
            'daily_false_breakout_pipeline.py', 'evaluate_daily_false_breakout_candidate.py',
            'scenario_prerequisites.py', 'scenario_hourly_atr.py', 'prepare_market_training.py',
            'detector_prototype.py', 'evaluate_market_scenario_pipeline.py', 'train_market_scenario_models.py')})
    history, details, changes = {}, [], []
    summaries = {variant:{split:Counter() for split in ('train','validation','test')}
                 for variant in ('base_03','experimental_05')}
    for index, row in enumerate(rows):
        sid, cutoff = row['scenario_id'], row['cutoff_ms']
        case = cases[sid]
        if sid not in history:
            history[sid] = {tf:load_case_history(collection, case, tf) for tf in ('daily','hourly')}
        data = history[sid]
        snapshot = states[(sid,cutoff)]['snapshot']
        bounds = snapshot['sides']['long']['confirmation']['level_bounds']
        prior = next(b for b in data['hourly'] if b['close_time_ms'] == cutoff)
        current = next((b for b in data['hourly'] if b['open_time_ms'] == cutoff), None)
        # This one correction affects evaluation labels only, never inference.
        label = 'wait' if sid == 171 and row['label'] in ('long','short') else row['label']
        item = dict(scenario_id=sid, split=row['split'], cutoff_ms=cutoff, utc=row['utc'],
                    original_label=row['label'], evaluation_label=label, variants={})
        for variant, widen in (('base_03',False),('experimental_05',True)):
            rule = assess_daily_false_breakout(data['daily'],data['hourly'],case['level'],cutoff,
                case['signal_d1_open_time_ms'], near_close_fraction=.003, pn_timeframe='D1',
                experimental_pn_widen=widen, level_bounds=bounds,
                price_event=dict(price=prior['close'],observed_at_ms=cutoff))
            decision = combine_daily_rule(row,rule)
            ready = decision['predicted_direction'] if decision['predicts_entry'] else 'wait'
            observed = decision['predicted_direction'] if decision['execution_signal'] else 'wait'
            reachable = None
            if rule['applies'] and current:
                if rule['status'] == 'near_D1_full_H1_or_one_ATR':
                    reachable = (rule['execution_signal'] or
                        (current['high'] >= rule['one_atr_price'] if rule['direction']=='long'
                         else current['low'] <= rule['one_atr_price']))
                else:
                    zone = rule['entry_zone']
                    reachable = current['low'] <= zone['upper'] and current['high'] >= zone['lower']
            item['variants'][variant] = dict(readiness_action=ready, observed_boundary_action=observed,
                selected_setup=decision['selected_setup'], rule=rule,
                retrospective_H1_condition_reachable=reachable,
                retrospective_range_is_not_fill=True)
            counts = summaries[variant][row['split']]
            counts['states'] += 1
            counts['daily_policy_applies'] += rule['applies']
            counts['widened_states'] += bool(rule.get('widened'))
            if label != 'unlabelled':
                counts['labelled'] += 1
                counts['readiness_correct'] += ready == label
                counts['boundary_quote_correct'] += observed == label
                counts['verified_waits' if label=='wait' else 'entry_windows'] += 1
                if label == 'wait':
                    counts['premature_readiness'] += ready != 'wait'
                    counts['premature_boundary_signals'] += observed != 'wait'
                    counts['daily_reachable_wait_windows'] += reachable is True
                else:
                    counts['direction_correct'] += decision['predicted_direction'] == label
                    counts['joint_readiness_correct'] += ready == label
                    counts['boundary_entry_signals'] += observed == label
                    counts['daily_reachable_entry_windows'] += reachable is True
        a,b = (item['variants'][v] for v in ('base_03','experimental_05'))
        if a['observed_boundary_action'] != b['observed_boundary_action'] or a['retrospective_H1_condition_reachable'] != b['retrospective_H1_condition_reachable']:
            changes.append({k:item[k] for k in ('scenario_id','split','utc','evaluation_label')} | dict(
                base_boundary=a['observed_boundary_action'], wider_boundary=b['observed_boundary_action'],
                base_reachable=a['retrospective_H1_condition_reachable'],
                wider_reachable=b['retrospective_H1_condition_reachable']))
        details.append(item)
        if (index+1) % 500 == 0:
            print(f'Replayed {index+1}/{len(rows)} states',flush=True)
    minutes=minute_audit(out,cases,history,states,json.loads((old/'model.json').read_text(encoding='utf-8')))
    report = dict(status='research_candidate_not_promoted', created_utc=datetime.now(timezone.utc).isoformat(),
        policy=POLICY, summary=summaries, scenario_count=len(cases), replay_states=len(details),
        label_override=dict(scenario_id=171, original='long', corrected='wait',
            scope='original marked entry window only', source='explicit author correction',
            original_artifacts_modified=False),
        widening_changes=changes, widening_enabled=False,
        widening_decision='No promotion: trade quality not established; review directional/entry regressions first.',
        readiness_is_not_execution=True, boundary_quote_misses_do_not_prove_intrabar_misses=True,
        test_previously_observed=True, weights_retrained=False,
        profit_stop_take_costs_evaluated=False, automatic_order_execution_allowed=False,
        minute_audit=minutes, provenance=source)
    for name,sha in source['code_sha256'].items():
        if digest(Path(__file__).with_name(name)) != sha:
            raise ValueError(f'code_changed_during_run: {name}')
    if digest(t/'author_daily_false_breakout_20260929.json') != source['author_sha256']:
        raise ValueError('author_changed_during_run')
    write(out/'policy.json',POLICY)
    (out/'predictions.jsonl').write_bytes((''.join(json.dumps(r,allow_nan=False)+'\n' for r in details)).encode('utf-8'))
    write(out/'report.json',report)
    focus = [r for r in details if r['scenario_id'] in (156,171,177,292,310,173,323,159)
             and r['original_label'] != 'unlabelled']
    write(out/'focus_cases.json',focus)
    write(out/'minute_audit.json',minutes)
    print(json.dumps(summaries,indent=2),flush=True)
    print(f'Widening changed {len(changes)} states',flush=True)
    return report


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collection',type=Path,default=COLLECTION)
    args=parser.parse_args()
    run(args.collection)
