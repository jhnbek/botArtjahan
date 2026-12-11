"""Replay the automatic195-pattern policy against frozen reviewed decisions."""
from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('replay_helpers',T/'early_entry260_and_chart307_20261007/check_260_revision.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
from knowledge_bot.scenario_reviewed_h1_lp_veto import apply_reviewed_h1_lp_veto, predict_with_reviewed_h1_lp_veto
from knowledge_bot.scenario_automatic_confirmation_zone import (
    select_automatic_confirmation_policy, predict_with_automatic_confirmation_zone,
    apply_automatic_confirmation_selection)


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    archive=OUT/'source_checkpoint'
    archive.mkdir(exist_ok=True)
    for src in (T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'TRAINING_HANDOFF.md',ROOT/'AGENTS.md'):
        if not (archive/src.name).exists():shutil.copyfile(src,archive/src.name)
    previous=p.read(archive/'TRAINING_STATE.json')
    for name,digest in previous['artifacts_sha256'].items():
        assert p.digest(archive/name if name=='NEXT_MODEL_TASKS.json' else T/name)==digest,name
    for name,digest in previous['latest_continuation_code_sha256'].items():
        assert p.digest(ROOT/name)==digest,name
    sources={}
    def record(path):
        path=Path(path).resolve();sources[path.relative_to(ROOT).as_posix()]=p.digest(path);return path
    def read(path):return p.read(record(path))
    model=read(T/'unified_setup_candidate/model.json')
    assert p.digest(T/'unified_setup_candidate/model.json')=='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    states=[json.loads(line) for line in record(OUT/'training_states.jsonl').read_bytes().splitlines()]
    original_states=[json.loads(line) for line in record(T/'confirmation_distance_20261002/training_states.jsonl').read_bytes().splitlines()]
    original_labels={(s['scenario_id'],s['cutoff_ms']):s['label'] for s in original_states}
    label_revision=read(OUT/'label_revision.json')
    assert p.digest(OUT/'training_states.jsonl')==label_revision['effective_state_sha256']
    case_list,_,provenance=p.load_prepared_cases(p.COLLECTION)
    cases={c['scenario_id']:c for c in case_list}
    for group in ('source_sha256','review_sources_sha256'):
        for name,digest in provenance[group].items():assert p.digest(record(p.COLLECTION/name))==digest,name
    saved={(r['scenario_id'],r['cutoff_ms']):r['decisions'] for r in read(T/'automatic_context_gap_20261007/boundary_predictions.json')}
    reviews={key:read(T/name) for key,name in {
        'intraday_accumulation_review':'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review':'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review':'no_reaction_264_20261006/review_inputs.json',
        'reverse_lp_atr_review':'direction_entry_260_307_20261007/review_inputs.json',
        'h1_false_breakout_review':'false_breakout_retest307_20261007/review_inputs.json'}.items()}
    dep=read(T/'automatic_context_gap_20261007/verification.json')
    for name,digest in dep['source_sha256'].items():assert p.digest(record(ROOT/name))==digest,name
    policies={int(k):v for k,v in read(T/'confirmation_distance_20261002/report.json')['explicit_policies'].items()}
    histories,bounds,ledgers,counts={},{},{},{}
    parity=[]
    cycle_corrections=[]
    def check_clock(old,new,sid,phase):
        assert {k:v for k,v in old['setup_expiry'].items() if k!='setup_cycle'}=={k:v for k,v in new['setup_expiry'].items() if k!='setup_cycle'},(sid,phase,'clock reset')
        assert new['setup_expiry']['setup_cycle']==new['setup_cycle']
        if old['setup_cycle']!=new['setup_cycle']:
            selection=new['automatic_confirmation_zone_selection'];c=cases[sid]
            expected=f"{c['signal_d1_open_time_ms']}:{float(c['level']).hex()}:{selection['direction']}"
            assert selection.get('inherited_same_D1_zone_obligation') is True and old['action']==new['action']=='wait'
            assert new['setup_cycle']==expected,(sid,'noncanonical pending cycle')
            cycle_corrections.append(dict(scenario_id=sid,phase=phase,observed_at_ms=new['observed_at_ms'],
                old_cycle=old['setup_cycle'],new_cycle=new['setup_cycle'],actions='wait',
                reason='pending_original_D1_side_retained_after_ATR_bypass_suppression',clock_unchanged=True))
    def context(sid,manual=True):
        c=cases[sid];result=dict(market_symbol=c['market_symbol'],market_category=c['market_category'])
        if manual:result.update({key:value.get(str(sid)) for key,value in reviews.items()})
        return result
    def ensure(sid,snapshot=None):
        if sid in histories:return
        c=cases[sid]
        histories[sid]={tf:p.load_case_history(p.COLLECTION,c,tf) for tf in ('daily','hourly')}
        for tf in ('daily','hourly'):assert p.digest(record(p.COLLECTION/c[f'source_{tf}_cache']))==c[f'source_{tf}_cache_sha256']
        snapshot=snapshot or next(s['snapshot'] for s in states if s['scenario_id']==sid)
        bounds[sid]=snapshot['sides']['long']['confirmation']['level_bounds']
        for manual in (True,False):
            kw=context(sid,manual);kw.pop('reverse_lp_atr_review',None);kw.pop('h1_false_breakout_review',None)
            ledger=p.build_daily_prerequisite_ledger(histories[sid]['daily'],c['level'],c['signal_d1_open_time_ms']+p.DAY,c['signal_d1_open_time_ms'],**kw)
            ledgers[sid,manual]=ledger;counts[sid,manual]=p.count_prerequisites(ledger['facts'],ledger['context_known_at_ms'])
    def fast(sid,cutoff,event,features,snapshot,policy='at_confirmation',manual=True):
        c,h=cases[sid],histories[sid];common=(h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'])
        kwargs=dict(level_bounds=bounds[sid],price_event=event);review=context(sid,manual)
        ledger={**ledgers[sid,manual],'cutoff_ms':cutoff};assessment=counts[sid,manual]
        base=p.execution_from_inputs(h['daily'],*common,model,features,snapshot,**kwargs)
        base=p.apply_prior_atr_chop(base,*common,**kwargs)
        base=p.apply_entry_revision(base,*common,**kwargs)
        base=p.apply_confirmation_zone_policy(base,*common,entry_policy=policy,**kwargs)
        base=p.apply_pre_daily_reclaim(base,*common,**kwargs)
        base=p.apply_daily_tie_confirmation(base,ledger,assessment,*common,level_bounds=bounds[sid])
        base=p.apply_reviewed_no_reaction_breakout(base,ledger,assessment,*common,**kwargs)
        base={**base,'daily_prerequisite_ledger':ledger,'majority_registry_complete':False,'candidate_promoted':False}
        base=p.apply_retained_chop_breakout(base,h['daily'],*common,entry_policy=policy,**kwargs)
        identity=dict(market_symbol=c['market_symbol'],market_category=c['market_category'])
        base=p.apply_reviewed_reverse_lp_atr(base,h['daily'],*common,entry_policy=policy,reverse_lp_atr_review=review.get('reverse_lp_atr_review'),**identity,**kwargs)
        base=p.apply_full_h1_zone_tie(base,h['daily'],*common,**kwargs)
        return apply_reviewed_h1_lp_veto(base,h['daily'],*common,h1_false_breakout_review=review.get('h1_false_breakout_review'),**identity,**kwargs)
    def automatic(sid,cutoff,event,inputs,manual=True,base=None):
        c,h=cases[sid],histories[sid]
        base=fast(sid,cutoff,event,*inputs,manual=manual) if base is None else base
        selection=select_automatic_confirmation_policy(base,h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],level_bounds=bounds[sid],price_event=event)
        result=base if selection['selected_policy']=='at_confirmation' else fast(sid,cutoff,event,*inputs,policy=selection['selected_policy'],manual=manual)
        return apply_automatic_confirmation_selection(base,result,selection,h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],
            level_bounds=bounds[sid],price_event=event)
    def public(sid,cutoff,event,manual=True):
        c,h=cases[sid],histories[sid]
        return predict_with_automatic_confirmation_zone(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],model,
            level_bounds=bounds[sid],price_event=event,**context(sid,manual))
    rows,changed,lost=[],[],[]
    totals={mode:{split:Counter() for split in ('train','validation','test')} for mode in ('reviewed','unconfigured','automatic','automatic_without_context_reviews')}
    focus=(95,103,129,143,145,159,173,177,181,185,195,260,262,264,273,283,307,311,312,323)
    for i,state in enumerate(sorted(states,key=lambda s:(s['scenario_id'],s['cutoff_ms']))):
        sid,cutoff=state['scenario_id'],state['cutoff_ms'];ensure(sid,state['snapshot'])
        event=dict(price=state['snapshot']['last_closed_price'],observed_at_ms=cutoff)
        inputs=(state['features'],state['snapshot'])
        raw=fast(sid,cutoff,event,*inputs)
        old=raw if sid not in policies else fast(sid,cutoff,event,*inputs,policy=policies[sid])
        assert p.describe(old)==saved[sid,cutoff]['reviewed']
        assert p.describe(raw)==saved[sid,cutoff]['without_explicit_policy']
        new=automatic(sid,cutoff,event,inputs,base=raw)
        bare=automatic(sid,cutoff,event,inputs,manual=False) if any(str(sid) in r for r in reviews.values()) else new
        check_clock(old,new,sid,'boundary')
        selection=new['automatic_confirmation_zone_selection']
        decisions=dict(reviewed=old,unconfigured=raw,automatic=new,automatic_without_context_reviews=bare)
        row=dict(scenario_id=sid,split=state['split'],cutoff_ms=cutoff,utc=p.utc(cutoff),label=state['label'],previous_label=original_labels[sid,cutoff],
            decisions={mode:p.describe(d) for mode,d in decisions.items()},selection=selection)
        rows.append(row)
        if p.describe(new)!=p.describe(old):changed.append(row)
        if sid in focus or p.describe(new)!=p.describe(old):
            assert public(sid,cutoff,event)==new,(sid,cutoff,'auto public mismatch')
            parity.append(dict(scenario_id=sid,cutoff_ms=cutoff,kind='boundary',exact_match=True))
        for mode,d in decisions.items():
            counter=totals[mode][state['split']];counter['states']+=1
            if state['label'] in ('long','short'):
                counter['positive_labels']+=1;counter['correct']+=d['action']==state['label'];counter['opposite']+=d['action'] not in ('wait',state['label'])
            elif state['label']=='wait':counter['verified_waits']+=1;counter['signals_on_wait']+=d['execution_signal']
            else:counter['unlabelled_not_scored']+=1
        if (old['action']==state['label'] and old['execution_signal'] and new['action']!=state['label']) or (state['label']=='wait' and new['execution_signal']) or (state['label'] in ('long','short') and new['action'] not in ('wait',state['label'])):lost.append(row)
        if (i+1)%400==0:print(f'Boundary {i+1}/{len(states)}',flush=True)
    write('boundary_predictions.json',rows)
    write('boundary_report.json',dict(states=len(states),cases=len(cases),modes=totals,changes=changed,regressions=lost,
        automatic_zone_selection_ids=sorted({r['scenario_id'] for r in rows if r['selection']['selected_policy']=='after_full_H1_zone'}),
        original_labels_preserved=True,effective_label_revision='label_revision.json',case_specific_policies_removed=True,unknown_states_not_scored=True))
    assert not lost,'boundary regression requires review'
    minute_specs={int(r['scenario_id']):Path(r['history_path']) for r in read(T/'confirmation_distance_20261002/minute_replay.json')}
    minute_specs[195]=T/'confirmation_distance_20261002/minutes/195.json'
    minute_specs[283]=T/'author_283_zone_20261002/minutes/283.json'
    for sid in (260,307,185):minute_specs[sid]=T/f'direction_entry_260_307_20261007/minutes/{sid}.json'
    # Re-run prior entry-family evidence, plus all zone cases and reviewed260/307/185.
    minute_rows=[]
    for sid,path in sorted(minute_specs.items()):
        ensure(sid);c,h=cases[sid],histories[sid]
        source=p.verify_minutes(record(path),c,h['hourly']);record(source['cache_path'])
        events=sorted([(b['open_time_ms'],1,b['open']) for b in source['bars']]+[(b['close_time_ms'],0,b['close']) for b in source['bars']])
        previous_price=next(b['close'] for b in h['hourly'] if b['close_time_ms']==source['start_ms'])
        cache={};memory_old=memory_new=None;emitted_old=[];emitted_new=[];action_changes=[];selected_count=0
        for at,_,price in events:
            cutoff=at//p.HOUR*p.HOUR;event=dict(price=price,previous_price=previous_price,observed_at_ms=at)
            if cutoff not in cache:cache[cutoff]=p.build_inputs(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],level_bounds=bounds[sid])
            inputs=cache[cutoff];raw=fast(sid,cutoff,event,*inputs)
            old=raw if sid not in policies else fast(sid,cutoff,event,*inputs,policy=policies[sid])
            new=automatic(sid,cutoff,event,inputs,base=raw)
            selected_count+=new['automatic_confirmation_zone_selection']['selected_policy']=='after_full_H1_zone'
            check_clock(old,new,sid,'M1')
            old_final,memory_old=p.consume_once(old,memory_old);new_final,memory_new=p.consume_once(new,memory_new)
            row=dict(observed_at_ms=at,utc=p.utc(at),price=price,old=p.describe(old_final),new=p.describe(new_final))
            if old_final['execution_signal']:emitted_old.append(row)
            if new_final['execution_signal']:emitted_new.append(row)
            if old_final['action']!=new_final['action']:action_changes.append(row)
            if old_final['execution_signal'] or new_final['execution_signal'] or old_final['action']!=new_final['action'] or at==cutoff:
                assert public(sid,cutoff,event)==new,(sid,at,'minute public mismatch')
                parity.append(dict(scenario_id=sid,observed_at_ms=at,kind='M1',exact_match=True))
            previous_price=price
        minute_rows.append(dict(scenario_id=sid,observations=len(events),start_ms=source['start_ms'],end_ms=source['end_ms_exclusive'],
            emitted_previous=emitted_old,emitted_automatic=emitted_new,action_changes=action_changes,zone_selected_observations=selected_count,
            source_sha256=p.digest(path),H1_aggregate_verified=True,opens_closes_only=True,exchange_fill_claimed=False))
        print(f'Minute {sid}: {len(events)} observations, changes={len(action_changes)}',flush=True)
    write('minute_replay.json',minute_rows)
    write('public_executor_parity.json',parity)
    assert not any(r['action_changes'] for r in minute_rows if r['scenario_id']!=103),'unrelated minute change requires review'
    by_id={r['scenario_id']:r for r in minute_rows}
    for sid,expected in {195:'2026-03-16T01:14:00+00:00',283:'2025-07-28T01:03:00+00:00',260:'2025-04-20T06:01:00+00:00',307:'2025-04-20T06:01:00+00:00',185:'2026-03-16T03:22:00+00:00'}.items():
        assert by_id[sid]['emitted_automatic'][0]['utc']==expected,(sid,'first entry changed')
    assert not by_id[129]['emitted_automatic']
    for row in by_id[103]['emitted_automatic']:
        assert .002-1e-12 <= row['price']/cases[103]['level']-1 <= .003+1e-12,'103 automatic entry must be in author zone'
    # Original sparse annotation boundaries do not cover a complete scenario.
    # Inspect all hourly observations through expiry in the four matching contexts.
    continuous=[]
    for sid in (103,129,195,283):
        c,h=cases[sid],histories[sid];permission=c['signal_d1_open_time_ms']+p.DAY
        for hour in range(31):
            cutoff=permission+hour*p.HOUR
            price=next(b['close'] for b in h['hourly'] if b['close_time_ms']==cutoff)
            event=dict(price=price,observed_at_ms=cutoff)
            new=public(sid,cutoff,event)
            old=predict_with_reviewed_h1_lp_veto(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],model,
                entry_policy=policies.get(sid,'at_confirmation'),level_bounds=bounds[sid],price_event=event,**context(sid))
            check_clock(old,new,sid,'continuous_H1')
            if hour==30:assert new['action']=='wait' and new['setup_expiry']['expired']
            continuous.append(dict(scenario_id=sid,hours_after_D1=hour,utc=p.utc(cutoff),price=price,
                reviewed=p.describe(old),automatic=p.describe(new),selection=new['automatic_confirmation_zone_selection'],
                label_status='additional_diagnostic_observation_not_new_author_label'))
        print(f'Continuous H1 {sid}: through original30h expiry',flush=True)
    write('continuous_30h.json',continuous)
    write('pending_cycle_corrections.json',cycle_corrections)
    for name,digest in previous['latest_continuation_code_sha256'].items():assert p.digest(ROOT/name)==digest,name
    write('verification.json',dict(all_checks_passed=True,source_sha256=sources,script_sha256=p.digest(Path(__file__)),
        new_module_sha256=p.digest(ROOT/'knowledge_bot/scenario_automatic_confirmation_zone.py'),
        boundary_states=len(states),cases=len(cases),minute_observations=sum(r['observations'] for r in minute_rows),minute_cases=len(minute_rows),
        continuous_hourly_observations=len(continuous),continuous_original30h_deadline_verified=True,
        pending_cycle_metadata_corrections=len(cycle_corrections),
        exact_public_parity_checks=len(parity),prior_artifacts_preserved=len(previous['artifacts_sha256']),prior_code_preserved=len(previous['latest_continuation_code_sha256']),
        models_retrained=False,original_labels_preserved=True,effective_label_changes=len(label_revision['changes']),profitability_recomputed=False))
    print('Complete',flush=True)


if __name__=='__main__':main()
