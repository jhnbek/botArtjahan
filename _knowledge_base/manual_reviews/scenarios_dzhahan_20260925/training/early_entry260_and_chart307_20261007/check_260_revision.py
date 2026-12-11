"""Independent replay of the full-H1/zone tie adapter without relabelling data."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import json
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_entry_execution import execution_from_inputs, consume_once
from knowledge_bot.scenario_prior_atr_chop import apply_prior_atr_chop
from knowledge_bot.scenario_entry_revision import apply_entry_revision
from knowledge_bot.scenario_confirmation_zone_policy import apply_confirmation_zone_policy
from knowledge_bot.scenario_pre_daily_reclaim import apply_pre_daily_reclaim
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_no_reaction_breakout import apply_reviewed_no_reaction_breakout
from knowledge_bot.scenario_retained_chop_breakout import apply_retained_chop_breakout
from knowledge_bot.scenario_reviewed_reverse_lp_atr import apply_reviewed_reverse_lp_atr, predict_with_reviewed_reverse_lp_atr
from knowledge_bot.scenario_full_h1_zone_tie import apply_full_h1_zone_tie, predict_with_full_h1_zone_tie
from knowledge_bot.unified_setup_pipeline import build_inputs

OUT = Path(__file__).resolve().parent
T = OUT.parent
OLD = T / 'direction_entry_260_307_20261007'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def utc(at):
    return datetime.fromtimestamp(at/1000, timezone.utc).isoformat()


def describe(decision):
    return {key: decision.get(key) for key in ('action', 'predicted_direction', 'chosen_direction',
        'selected_setup', 'reason', 'execution_signal', 'setup_cycle', 'setup_expiry')}


def main():
    checkpoint = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    for name, expected in checkpoint['artifacts_sha256'].items():
        path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert digest(path) == expected, name
    for name, expected in checkpoint['latest_continuation_code_sha256'].items():
        assert digest(ROOT / name) == expected, name
    code_at_start = {p.relative_to(ROOT).as_posix(): digest(p) for p in (ROOT / 'knowledge_bot').glob('*.py')}
    model_path = T / 'unified_setup_candidate/model.json'
    assert digest(model_path) == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    model = read(model_path)
    states_path = T / 'confirmation_distance_20261002/training_states.jsonl'
    states = [json.loads(line) for line in states_path.read_bytes().splitlines()]
    cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
    assert len(states) == 2433 and len(cases) == 404
    saved = {(r['scenario_id'],r['cutoff_ms']): r['candidate'] for r in read(OLD / 'boundary_predictions.json')}
    reviews = {k: read(T / name) for k,name in {
        'intraday_accumulation_review': 'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review': 'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review': 'no_reaction_264_20261006/review_inputs.json'}.items()}
    reverse = read(OLD / 'review_inputs.json')
    for review in reverse.values():
        assert digest(ROOT / review['source_ref']) == review['source_sha256']
        for path, expected in read(ROOT / review['source_ref'])['source_sha256'].items():
            assert digest(ROOT / path) == expected
    policies = {int(k):v for k,v in read(T / 'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    hist, ledgers, counts, bounds = {}, {}, {}, {}

    def context(sid):
        return {**{k:v.get(str(sid)) for k,v in reviews.items()},
            'market_symbol': cases[sid]['market_symbol'], 'market_category': cases[sid]['market_category']}

    def base_fast(sid, cutoff, event, features, snapshot):
        c,h = cases[sid],hist[sid]
        level,opening = c['level'],c['signal_d1_open_time_ms']
        common = (h['hourly'],level,cutoff,opening)
        kwargs = dict(level_bounds=bounds[sid],price_event=event)
        base = execution_from_inputs(h['daily'],h['hourly'],level,cutoff,opening,model,features,snapshot,**kwargs)
        base = apply_prior_atr_chop(base,*common,**kwargs)
        base = apply_entry_revision(base,*common,**kwargs)
        base = apply_confirmation_zone_policy(base,*common,entry_policy=policies.get(sid,'at_confirmation'),**kwargs)
        base = apply_pre_daily_reclaim(base,*common,**kwargs)
        ledger = {**ledgers[sid],'cutoff_ms':cutoff}
        base = apply_daily_tie_confirmation(base,ledger,counts[sid],*common,level_bounds=bounds[sid])
        base = apply_reviewed_no_reaction_breakout(base,ledger,counts[sid],*common,**kwargs)
        base = {**base,'daily_prerequisite_ledger':ledger,'majority_registry_complete':False,'candidate_promoted':False}
        base = apply_retained_chop_breakout(base,h['daily'],*common,entry_policy=policies.get(sid,'at_confirmation'),**kwargs)
        return apply_reviewed_reverse_lp_atr(base,h['daily'],*common,entry_policy=policies.get(sid,'at_confirmation'),
            reverse_lp_atr_review=reverse.get(str(sid)),market_symbol=c['market_symbol'],market_category=c['market_category'],**kwargs)

    def apply(base,sid,cutoff,event):
        c,h=cases[sid],hist[sid]
        return apply_full_h1_zone_tie(base,h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],
            level_bounds=bounds[sid],price_event=event)

    def public(predictor,sid,cutoff,event):
        c,h=cases[sid],hist[sid]
        return predictor(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],model,
            entry_policy=policies.get(sid,'at_confirmation'),level_bounds=bounds[sid],price_event=event,
            reverse_lp_atr_review=reverse.get(str(sid)),**context(sid))

    rows,changes,bad,unlabelled,parity=[],[],[],[],[]
    summary={split:Counter() for split in ('train','validation','test')}
    for index,s in enumerate(sorted(states,key=lambda r:(r['scenario_id'],r['cutoff_ms']))):
        sid,at=s['scenario_id'],s['cutoff_ms']
        c=cases[sid]
        if sid not in hist:
            hist[sid]={tf:load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')}
            ledgers[sid]=build_daily_prerequisite_ledger(hist[sid]['daily'],c['level'],c['signal_d1_open_time_ms']+DAY,
                c['signal_d1_open_time_ms'],**context(sid))
            counts[sid]=count_prerequisites(ledgers[sid]['facts'],ledgers[sid]['context_known_at_ms'])
            bounds[sid]=s['snapshot']['sides']['long']['confirmation']['level_bounds']
        event=dict(price=s['snapshot']['last_closed_price'],observed_at_ms=at)
        previous=base_fast(sid,at,event,s['features'],s['snapshot'])
        assert describe(previous)==saved[sid,at],(sid,at,'previous frozen mismatch')
        candidate=apply(previous,sid,at,event)
        assert candidate['setup_expiry']==previous['setup_expiry']
        row=dict(scenario_id=sid,split=s['split'],cutoff_ms=at,utc=utc(at),label=s['label'],
            previous=describe(previous),candidate=describe(candidate),rule=candidate.get('daily_tie_H1_zone_confirmation'))
        rows.append(row)
        changed=describe(previous)!=describe(candidate)
        if changed:
            changes.append(row)
            if s['label']=='unlabelled':
                unlabelled.append(row)
        if changed or sid in (95,129,143,145,159,173,181,185,195,260,264,283,307,311,312,323):
            actual=public(predict_with_full_h1_zone_tie,sid,at,event)
            assert actual==candidate,(sid,at,'public mismatch')
            parity.append(dict(scenario_id=sid,cutoff_ms=at,exact_parity=True))
        counter=summary[s['split']]
        counter['states']+=1
        label=s['label']
        if label in ('long','short'):
            counter['positive_labels']+=1
            counter['previous_correct']+=previous['action']==label
            counter['candidate_correct']+=candidate['action']==label
            if previous['action']==label and candidate['action']!=label or candidate['action'] not in ('wait',label):
                bad.append(row)
        elif label=='wait':
            counter['verified_waits']+=1
            if candidate['execution_signal']:
                bad.append(row)
        else:
            counter['unlabelled_not_scored']+=1
        if (index+1)%400==0:
            print(f'Compared {index+1}/{len(states)} frozen boundaries',flush=True)
    write('boundary_predictions.json',rows)
    write('boundary_report.json',dict(state_count=len(states),scenario_count=len(cases),summary=summary,
        changes=changes,unlabelled_changes_not_scored=unlabelled,lost_or_wrong_or_premature=bad,
        regression_acceptance_passed=not bad,new_labels_created=False,weights_retrained=False,
        frozen_260_later_boundary_label_not_reinterpreted=True,first_accepted_260_window_audited_separately=True))
    write('public_executor_parity.json',parity)
    assert not bad,'frozen boundary regression'

    # Actual M1 observations, carrying the old sampled chronology and no fill assumption.
    sid=260
    c,h=cases[sid],hist[sid]
    source=verify_minutes(OLD/'minutes/260.json',c,h['hourly'])
    old_rows=read(OLD/'case260_actual_minutes.json')['observations_replay']
    expected=[]
    for b in source['bars']:
        expected.extend([(b['open_time_ms'],1,'historical_M1_open',b['open']),
                         (b['close_time_ms'],0,'historical_M1_close',b['close'])])
    expected.sort()
    assert len(expected)==len(old_rows)==1200
    cache,events,minute_rows={},[],[]
    memory=None
    for old,(at,_,kind,price) in zip(old_rows,expected):
        assert (old['observed_at_ms'],old['quote_kind'],old['price'])==(at,kind,price)
        cutoff=at//HOUR*HOUR
        event=dict(price=price,previous_price=old['previous_price'],observed_at_ms=at)
        if cutoff not in cache:
            cache[cutoff]=build_inputs(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],level_bounds=bounds[sid])
        previous=base_fast(sid,cutoff,event,*cache[cutoff])
        old_value=old['models']['current_frozen']
        for key in ('action','execution_signal','selected_setup','reason'):
            assert previous[key]==old_value[key],(at,key,'260 minute previous mismatch')
        candidate=apply(previous,sid,cutoff,event)
        final,memory=consume_once(candidate,memory)
        record=dict(at_ms=at,utc=utc(at),quote_kind=kind,price=price,previous_action=previous['action'],
            candidate_action=candidate['action'],setup=candidate['selected_setup'],
            full_H1_known_at_ms=(candidate.get('daily_tie_H1_zone_confirmation') or {}).get('known_at_ms'),
            per_side_consumed_action=final['action'],duplicate_signal_suppressed=final['duplicate_signal_suppressed'])
        minute_rows.append(record)
        if at==cutoff or final['execution_signal']:
            assert public(predict_with_full_h1_zone_tie,sid,cutoff,event)==candidate
            parity.append(dict(scenario_id=sid,observed_at_ms=at,quote_kind=kind,exact_parity=True))
        if final['execution_signal']:
            events.append(record)
        if kind=='historical_M1_close' and at%HOUR==0:
            print('260 minute replay '+utc(at),flush=True)
    assert events and events[0]['at_ms']==1745128860000 and events[0]['candidate_action']=='long'
    write('case260_minute_revision.json',dict(source_sha256=digest(OLD/'minutes/260.json'),observations=len(minute_rows),
        first_event_in_observed_window=events[0],per_side_consume_once_events=events,
        one_first_signal_per_original_D1_level_events=events[:1],observations_replay=minute_rows,
        policy_distinction='consume_once deduplicates each side separately; continuous first-signal convention admits only the first event for the original D1/level.',
        coverage_start_utc=utc(source['start_ms']),coverage_end_utc=utc(source['end_ms_exclusive']),
        earlier_00_to_05_minutes_not_in_this_replay=True,exact_tick_or_order_fill_verified=False,
        intraminute_extremes_not_used=True,new_labels_created=False))

    targeted=[]
    prior_events=next(r for r in read(OLD/'minute_replay.json')['cases'] if r['scenario_id']==307)['events']['candidate']
    for old in prior_events:
        at=old['observed_at_ms']; cutoff=at//HOUR*HOUR
        event=dict(price=old['price'],observed_at_ms=at)
        previous=public(predict_with_reviewed_reverse_lp_atr,307,cutoff,event)
        candidate=public(predict_with_full_h1_zone_tie,307,cutoff,event)
        assert previous==candidate and candidate['action']==old['action']
        targeted.append(dict(scenario_id=307,utc=utc(at),event=event,action=candidate['action'],exact_previous_output_preserved=True,
            author_approval_of_short_not_implied=True))
    # A prior explicit no-reaction/ATR route and its source-bound review survive.
    old185=next(r for r in read(OLD/'minute_replay.json')['cases'] if r['scenario_id']==185)['events']['candidate'][0]
    at=old185['observed_at_ms']; cutoff=at//HOUR*HOUR
    event=dict(price=old185['price'],observed_at_ms=at)
    assert public(predict_with_reviewed_reverse_lp_atr,185,cutoff,event)==public(predict_with_full_h1_zone_tie,185,cutoff,event)
    targeted.append(dict(scenario_id=185,utc=utc(at),action='long',exact_previous_output_preserved=True))
    write('targeted_previous_routes.json',targeted)
    write('public_executor_parity.json',parity)
    code={}
    for module in list(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path and Path(path).resolve().is_relative_to(ROOT/'knowledge_bot') and Path(path).suffix=='.py':
            path=Path(path).resolve()
            code[path.relative_to(ROOT).as_posix()]=digest(path)
    code[Path(__file__).relative_to(ROOT).as_posix()]=digest(Path(__file__))
    assert all(digest(ROOT/name)==sha for name,sha in code_at_start.items()),'code changed during replay'
    sources={p.relative_to(ROOT).as_posix():digest(p) for p in (states_path,model_path,OLD/'review_inputs.json',
        OLD/'boundary_predictions.json',OLD/'case260_actual_minutes.json',OLD/'minutes/260.json',OLD/'minute_replay.json')}
    write('revision_verification.json',dict(source_sha256=sources,code_sha256=code,
        artifacts_sha256={name:digest(OUT/name) for name in ('boundary_predictions.json','boundary_report.json',
            'public_executor_parity.json','case260_minute_revision.json','targeted_previous_routes.json')},
        all_assertions_passed=True,previous_checkpoint_artifacts_verified=len(checkpoint['artifacts_sha256']),
        previous_checkpoint_code_verified=len(checkpoint['latest_continuation_code_sha256']),public_parity_checks=len(parity),
        automatic_orders_allowed=False))
    print(json.dumps(dict(summary=summary,changes=len(changes),unlabelled_changes=len(unlabelled),
        first260=events[0],per_side_events260=events,public_parity_checks=len(parity))),flush=True)


if __name__=='__main__':
    main()
