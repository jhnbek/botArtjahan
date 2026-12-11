"""Evaluate the observed-entry interface without refitting or mutating baselines."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime,timezone
import json
from pathlib import Path

from .align_scenario_market import COLLECTION,digest
from .evaluate_market_scenario_pipeline import load_case_history
from .prepare_market_training import HOUR
from .scenario_bybit_history import _hash
from .scenario_entry_execution import execution_from_inputs,consume_once
from .train_market_scenario_models import load_prepared_cases
from .unified_setup_pipeline import build_inputs


def write(path,value):
    path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def evaluation_label(sid,cutoff,original,overrides,accepted_windows):
    """Apply author review to scoring only, never to model inputs or execution.

    Later labels remain in the output as original_label. They are outside a
    first-entry score after an accepted window, without assuming a position
    remains open or that a later independent setup is forbidden.
    """
    matching=[w for w in accepted_windows if w['scenario_id']==sid]
    if len(matching)>1:
        raise ValueError('multiple_first_entry_windows')
    if matching:
        w=matching[0]
        if (type(w['start_ms']) is not int or type(w['end_ms_exclusive']) is not int
                or w['start_ms']%HOUR or w['end_ms_exclusive']!=w['start_ms']+HOUR
                or w['direction'] not in ('long','short')):
            raise ValueError('invalid_first_entry_window')
        if cutoff>=w['end_ms_exclusive']:
            return 'unlabelled','after_author_accepted_first_entry_window'
        if cutoff>=w['start_ms']:
            return w['direction'],'author_accepted_first_entry_window'
    label=overrides.get(sid,original) if original in ('long','short') else original
    return label,'author_entry_window_override' if label!=original else None


def verify_minutes(path,case,hourly):
    data=json.loads(path.read_text(encoding='utf-8'))
    raw_path=Path(data['cache_path'])
    raw=json.loads(raw_path.read_text(encoding='utf-8'))
    sha=raw.pop('cache_sha256')
    if _hash(raw)!=sha or sha!=data['source_cache_sha256']:
        raise ValueError('minute_source_cache_hash_mismatch')
    if [{k:v for k,v in b.items() if k!='closed'} for b in data['bars']]!=raw['bars']:
        raise ValueError('minute_output_differs_from_cache')
    if (not data['coverage_complete'] or data['symbol']!=case['market_symbol']
            or data['category']!=case['market_category'] or data['interval']!='1m'):
        raise ValueError('minute_identity_mismatch')
    for i,b in enumerate(data['bars']):
        if b['open_time_ms']!=data['start_ms']+i*60_000 or b['close_time_ms']!=b['open_time_ms']+60_000:
            raise ValueError('minute_gap_or_duration')
    for at in range(data['start_ms'],data['end_ms_exclusive'],HOUR):
        part=[b for b in data['bars'] if at<=b['open_time_ms']<at+HOUR]
        h=next(b for b in hourly if b['open_time_ms']==at)
        ohlc=[part[0]['open'],max(b['high'] for b in part),min(b['low'] for b in part),part[-1]['close']]
        if len(part)!=60 or ohlc!=[h[k] for k in ('open','high','low','close')]:
            raise ValueError('minute_H1_mismatch')
    return data


def minute_replay(path,case,data,states,model):
    minutes=verify_minutes(path,case,data['hourly'])
    sid=case['scenario_id'];events=[];extremes=[];memory=None;signals=[];duplicates=0
    extra_states={}
    def decide(at,price,previous):
        cutoff=at//HOUR*HOUR
        key=(sid,cutoff)
        if key not in states and key not in extra_states:
            bounds=states[(sid,case['decision_time_ms'])]['snapshot']['sides']['long']['confirmation']['level_bounds']
            features,snapshot=build_inputs(data['daily'],data['hourly'],case['level'],cutoff,
                case['signal_d1_open_time_ms'],level_bounds=bounds)
            extra_states[key]=dict(features=features,snapshot=snapshot)
        s=states.get(key,extra_states.get(key))
        bounds=s['snapshot']['sides']['long']['confirmation']['level_bounds']
        event=dict(price=price,observed_at_ms=at)
        if previous is not None:event['previous_price']=previous
        return execution_from_inputs(data['daily'],data['hourly'],case['level'],cutoff,
            case['signal_d1_open_time_ms'],model,s['features'],s['snapshot'],
            level_bounds=bounds,price_event=event)
    previous=None
    previous_time=None
    for b in minutes['bars']:
        for at,price in ((b['open_time_ms'],b['open']),(b['close_time_ms'],b['close'])):
            if at>=minutes['end_ms_exclusive']:continue
            # Preserve both close and following open if prices differ; same
            # timestamp is chronological in this deterministic candle replay.
            if at==previous_time and price==previous:continue
            decision=decide(at,price,previous)
            final,memory=consume_once(decision,memory)
            if decision['execution_signal']:
                events.append(dict(observed_at_ms=at,utc=datetime.fromtimestamp(at/1000,timezone.utc).isoformat(),
                    price=price,direction=decision['predicted_direction'],setup=decision['selected_setup'],
                    duplicate_suppressed=final['duplicate_signal_suppressed']))
            if final['execution_signal']:signals.append(events[-1])
            duplicates+=final['duplicate_signal_suppressed']
            previous,previous_time=price,at
        # Retrospective extrema witnesses are kept OUT of the chronological
        # memory: their exact time and the order of high/low are unavailable.
        for field in ('high','low'):
            proof=decide(b['close_time_ms']-1,b[field],b['open'])
            if proof['execution_signal']:
                extremes.append(dict(open_time_ms=b['open_time_ms'],close_time_ms=b['close_time_ms'],
                    price=b[field],field=field,direction=proof['predicted_direction'],setup=proof['selected_setup'],
                    exact_event_time_unknown=True,retrospective_only=True))
    return dict(scenario_id=sid,minute_count=len(minutes['bars']),history_sha256=digest(path),
        source_cache_sha256=minutes['source_cache_sha256'],aggregated_H1_matches=True,
        observed_open_close_events=events,emitted_once=signals,duplicate_signals_suppressed=duplicates,
        extreme_witnesses=extremes,extremes_used_for_chronological_lifecycle=False,
        exact_fill_assumed=False)


def run(collection=COLLECTION):
    c=Path(collection);t=c/'training';out=t/'observed_entry_candidate';out.mkdir(parents=True,exist_ok=True)
    checkpoint=json.loads((t/'TRAINING_STATE.json').read_text(encoding='utf-8'))
    for name,sha in checkpoint['artifacts_sha256'].items():
        if digest(t/name)!=sha:raise ValueError(f'checkpoint_changed: {name}')
    old=t/'unified_setup_candidate';prior=t/'daily_false_breakout_candidate'
    old_report=json.loads((old/'report.json').read_text(encoding='utf-8'))
    for name,sha in old_report['artifacts_sha256'].items():
        if digest(old/name)!=sha:raise ValueError(f'frozen_model_or_features_changed: {name}')
    for name,sha in old_report['provenance']['code_sha256'].items():
        if digest(Path(__file__).with_name(name))!=sha:raise ValueError(f'frozen_code_changed: {name}')
    for name,sha in json.loads((prior/'verification.json').read_text())['code_sha256'].items():
        if digest(Path(name))!=sha:raise ValueError(f'previous_D1_code_changed: {name}')
    cases,preparation,provenance=load_prepared_cases(c);cases={x['scenario_id']:x for x in cases}
    author_followup=json.loads((t/'author_entry_followup_20261001.json').read_text(encoding='utf-8'))
    acceptance_path=t/'author_entry_acceptance_323_20261001.json'
    acceptance=json.loads(acceptance_path.read_text(encoding='utf-8'))
    accepted_windows=acceptance['accepted_first_entry_windows']
    overrides={171:'wait',**{int(k):v for k,v in author_followup['entry_window_overrides'].items()}}
    model=json.loads((old/'model.json').read_text())
    states={(x['scenario_id'],x['cutoff_ms']):x for x in (json.loads(l) for l in (old/'feature_states.jsonl').read_text(encoding='utf-8').splitlines())}
    source=dict(preparation=provenance,model_sha256=digest(old/'model.json'),
        features_sha256=digest(old/'feature_states.jsonl'),D1_author_sha256=digest(t/'author_daily_false_breakout_20260929.json'),
        author_followup_sha256=digest(t/'author_entry_followup_20261001.json'),
        author_entry_acceptance_sha256=digest(acceptance_path),
        entry_contract_sha256=digest(out/'rule_sources.json'),
        code_sha256={name:digest(Path(__file__).with_name(name)) for name in (
            'scenario_entry_execution.py','evaluate_observed_entry_candidate.py','daily_false_breakout_pipeline.py',
            'scenario_breakout_state.py','scenario_full_bar_confirmation.py','unified_setup_pipeline.py',
            'scenario_hourly_atr.py','scenario_bybit_history.py','prepare_market_training.py')})
    history={};details=[];counts={s:Counter() for s in ('train','validation','test')};continuation_conflicts=[]
    for index,((sid,cutoff),st) in enumerate(states.items()):
        case=cases[sid]
        if sid not in history:history[sid]={tf:load_case_history(c,case,tf) for tf in ('daily','hourly')}
        data=history[sid];bounds=st['snapshot']['sides']['long']['confirmation']['level_bounds']
        previous=next(b for b in data['hourly'] if b['close_time_ms']==cutoff)
        result=execution_from_inputs(data['daily'],data['hourly'],case['level'],cutoff,case['signal_d1_open_time_ms'],
            model,st['features'],st['snapshot'],level_bounds=bounds,
            price_event=dict(price=previous['close'],observed_at_ms=cutoff))
        label,label_reason=evaluation_label(sid,cutoff,st['label'],overrides,accepted_windows)
        current=next((b for b in data['hourly'] if b['open_time_ms']==cutoff),None)
        rule=result['execution_condition'];possible=None
        if rule and current and result['selected_setup'] in ('daily_false_breakout','daily_breakout_continuation'):
            if rule.get('status') in ('near_D1_full_H1_or_one_ATR','wait_full_H1_or_one_H1_ATR'):
                possible=result['execution_signal'] or (current['high']>=rule['one_atr_price'] if result['predicted_direction']=='long' else current['low']<=rule['one_atr_price'])
            elif 'entry_zone' in rule:
                possible=current['low']<=rule['entry_zone']['upper'] and current['high']>=rule['entry_zone']['lower']
        result.update(scenario_id=sid,split=st['split'],cutoff_ms=cutoff,label=label,original_label=st['label'],
                      evaluation_label_reason=label_reason,
                      retrospective_H1_condition_possible=possible)
        details.append(result);summary=counts[st['split']];summary['states']+=1
        summary['after_accepted_first_entry_excluded_states']+=label_reason=='after_author_accepted_first_entry_window'
        summary['continuation_states']+=result['selected_setup']=='daily_breakout_continuation'
        if label!='unlabelled':
            summary['labelled_states']+=1
            summary['verified_waits' if label=='wait' else 'entry_windows']+=1
            if label=='wait':
                summary['boundary_early_signals']+=result['execution_signal']
                summary['D1_range_possible_waits']+=possible is True
            else:
                summary['direction_correct']+=result['predicted_direction']==label
                summary['entry_windows_with_supported_condition']+=result['execution_supported']
                summary['boundary_correct_entry_signals']+=result['action']==label
                summary['D1_range_possible_entry_windows']+=possible is True
            if result['selected_setup']=='daily_breakout_continuation':
                if (label=='wait' and possible) or (label!='wait' and possible is False):
                    continuation_conflicts.append(dict(scenario_id=sid,split=st['split'],cutoff_ms=cutoff,
                        label=label,direction=result['predicted_direction'],range_possible=possible))
        if (index+1)%500==0:print(f'Replayed {index+1}/{len(states)} states',flush=True)
    audits=[]
    for sid,path in [(173,out/'minutes/173.json'),(323,out/'minutes/323.json'),
                     (156,prior/'minutes/156.json'),(177,prior/'minutes/177.json'),(292,prior/'minutes/292.json')]:
        if path.exists():
            audits.append(minute_replay(path,cases[sid],history[sid],states,model))
    for name,sha in source['code_sha256'].items():
        if digest(Path(__file__).with_name(name))!=sha:raise ValueError(f'code_changed_during_run: {name}')
    if digest(out/'rule_sources.json')!=source['entry_contract_sha256']:raise ValueError('rule_source_changed')
    if digest(t/'author_entry_followup_20261001.json')!=source['author_followup_sha256']:raise ValueError('author_followup_changed')
    if digest(acceptance_path)!=source['author_entry_acceptance_sha256']:raise ValueError('author_entry_acceptance_changed')
    acceptance_checks=[]
    for w in accepted_windows:
        replay=next((a for a in audits if a['scenario_id']==w['scenario_id']),None)
        first=replay['emitted_once'][0] if replay and replay['emitted_once'] else None
        acceptance_checks.append(dict(scenario_id=w['scenario_id'],accepted_window=w,
            first_emitted_signal=first,
            first_emission_matches_author_window=bool(first and first['direction']==w['direction']
                and w['start_ms']<=first['observed_at_ms']<w['end_ms_exclusive']),
            later_duplicate_is_not_a_missed_second_entry=True,
            universal_penetration_threshold_inferred=False))
    report=dict(status='research_candidate_not_promoted',created_utc=datetime.now(timezone.utc).isoformat(),
        scenario_count=len(cases),replayed_states=len(details),summary=counts,
        readiness_is_not_execution=True,unsupported_execution_is_not_a_proven_fix=True,
        boundary_samples_are_not_complete_intrabar_replay=True,
        continuation_conflicts=continuation_conflicts,test_previously_observed=True,weights_retrained=False,
        evaluation_entry_window_overrides=overrides,original_labels_unchanged=True,
        accepted_first_entry_windows=accepted_windows,accepted_first_entry_checks=acceptance_checks,
        later_states_excluded_only_from_first_entry_score=True,
        automatic_order_execution_allowed=False,profit_stop_take_costs_evaluated=False,source=source)
    (out/'predictions.jsonl').write_bytes((''.join(json.dumps(r,allow_nan=False)+'\n' for r in details)).encode('utf-8'))
    write(out/'report.json',report);write(out/'minute_replay.json',audits)
    print(json.dumps(counts,indent=2),flush=True)
    for a in audits:print('Minute case',a['scenario_id'],'signals',a['emitted_once'][:2],'extreme first',a['extreme_witnesses'][:1],flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--collection',type=Path,default=COLLECTION)
    run(p.parse_args().collection)
