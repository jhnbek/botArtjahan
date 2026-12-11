"""Compare versioned daily ATR on the complete corpus, preserving model features."""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('replay_helpers',T/'early_entry260_and_chart307_20261007/check_260_revision.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
old_spec=importlib.util.spec_from_file_location('knowledge_bot._old_daily_ledger',OUT/'source_checkpoint/scenario_daily_prerequisite_ledger.py')
old=importlib.util.module_from_spec(old_spec);old_spec.loader.exec_module(old)
from knowledge_bot.scenario_automatic_confirmation_zone import select_automatic_confirmation_policy, apply_automatic_confirmation_selection, predict_with_automatic_confirmation_zone
from knowledge_bot.scenario_reviewed_h1_lp_veto import apply_reviewed_h1_lp_veto
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
from knowledge_bot.scenario_daily_prerequisite_ledger import AUTHOR_DAILY_SCALE, LEGACY_DAILY_SCALE


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    baseline=p.read(OUT/'source_checkpoint/TRAINING_STATE.json')
    for name,digest in baseline['artifacts_sha256'].items():
        path=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
        assert p.digest(path)==digest,name
    changed=[]
    for name,digest in baseline['latest_continuation_code_sha256'].items():
        path=ROOT/name
        if p.digest(path)!=digest:
            assert p.digest(OUT/'source_checkpoint'/path.name)==digest,name
            changed.append(name)
    sources={}
    def record(path):
        path=Path(path).resolve();sources[path.relative_to(ROOT).as_posix()]=p.digest(path);return path
    def read(path):return p.read(record(path))
    cases,_,provenance=p.load_prepared_cases(p.COLLECTION)
    cases={c['scenario_id']:c for c in cases}
    for group in ('source_sha256','review_sources_sha256'):
        for name,digest in provenance[group].items():assert p.digest(record(p.COLLECTION/name))==digest,name
    model=read(T/'unified_setup_candidate/model.json')
    assert p.digest(T/'unified_setup_candidate/model.json')=='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    states=[json.loads(line) for line in record(T/baseline['latest_training_label_view']['path']).read_bytes().splitlines()]
    reviews={k:read(T/v) for k,v in baseline['current_context_review_inputs'].items()}
    saved={(r['scenario_id'],r['cutoff_ms']):r['revised'] for r in read(T/'remove_pn264_20261008/boundary_predictions.json')}
    histories,bounds,ledgers,counts,errors={},{},{},{},{}
    rows,changes,comparison,parity=[],[],[],[]
    scores={m:{s:Counter() for s in ('train','validation','test')} for m in ('legacy','author')}
    def context(sid):
        c=cases[sid]
        return dict(market_symbol=c['market_symbol'],market_category=c['market_category'],**{k:v.get(str(sid)) for k,v in reviews.items()})
    def ensure(sid,snapshot):
        if sid in histories:return
        c=cases[sid];permission=c['signal_d1_open_time_ms']+p.DAY
        histories[sid]={tf:p.load_case_history(p.COLLECTION,c,tf) for tf in ('daily','hourly')}
        for tf in histories[sid]:assert p.digest(record(p.COLLECTION/c[f'source_{tf}_cache']))==c[f'source_{tf}_cache_sha256']
        bounds[sid]=snapshot['sides']['long']['confirmation']['level_bounds']
        kw=context(sid);kw.pop('reverse_lp_atr_review');kw.pop('h1_false_breakout_review')
        args=(histories[sid]['daily'],c['level'],permission,c['signal_d1_open_time_ms'])
        ledgers[sid]={'legacy':p.build_daily_prerequisite_ledger(*args,**kw)}
        assert ledgers[sid]['legacy']==old.build_daily_prerequisite_ledger(*args,**kw),(sid,'legacy ledger changed')
        try:
            ledgers[sid]['author']=p.build_daily_prerequisite_ledger(*args,**kw,daily_scale_method=AUTHOR_DAILY_SCALE)
            poisoned=(args[0]+[dict(close_time_ms=permission+p.DAY)],*args[1:])
            assert p.build_daily_prerequisite_ledger(*poisoned,**kw,daily_scale_method=AUTHOR_DAILY_SCALE)==ledgers[sid]['author']
        except ValueError as e:
            errors[sid]=str(e)
        counts[sid]={m:p.count_prerequisites(l['facts'],permission) for m,l in ledgers[sid].items()}
        item=dict(scenario_id=sid,split=c['split'],market_symbol=c['market_symbol'],level=c['level'],signal_D1_open_utc=p.utc(c['signal_d1_open_time_ms']))
        for m,l in ledgers[sid].items():
            item[m]=dict(scale=l.get('scale_value',l['scale_prior_TR']),daily_ATR=l.get('daily_ATR'),
                counts=counts[sid][m]['counts'],chosen_direction=counts[sid][m]['chosen_direction'],
                facts=l['facts'],close_at_extreme=l['close_at_extreme'],near_level_close=l['near_level_close'])
            if m=='author':
                item[m].update(uncertain_false_breakouts=l['uncertain_false_breakouts'],
                    piercing_observations=l['piercing_observations'])
        item['candidate_error']=errors.get(sid)
        comparison.append(item)
    def fast(sid,cutoff,event,features,snapshot,method,policy='at_confirmation'):
        c,h=cases[sid],histories[sid];common=(h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'])
        kw=dict(level_bounds=bounds[sid],price_event=event)
        ledger={**ledgers[sid][method],'cutoff_ms':cutoff};assessment=counts[sid][method]
        base=p.execution_from_inputs(h['daily'],*common,model,features,snapshot,
            daily_scale_method=LEGACY_DAILY_SCALE if method=='legacy' else AUTHOR_DAILY_SCALE,**kw)
        base=p.apply_prior_atr_chop(base,*common,**kw)
        base=p.apply_entry_revision(base,*common,**kw)
        base=p.apply_confirmation_zone_policy(base,*common,entry_policy=policy,**kw)
        base=p.apply_pre_daily_reclaim(base,*common,**kw)
        base=p.apply_daily_tie_confirmation(base,ledger,assessment,*common,level_bounds=bounds[sid])
        base=p.apply_reviewed_no_reaction_breakout(base,ledger,assessment,*common,**kw)
        base={**base,'daily_prerequisite_ledger':ledger,'majority_registry_complete':False,'candidate_promoted':False}
        base=p.apply_retained_chop_breakout(base,h['daily'],*common,entry_policy=policy,**kw)
        identity=dict(market_symbol=c['market_symbol'],market_category=c['market_category']);review=context(sid)
        base=p.apply_reviewed_reverse_lp_atr(base,h['daily'],*common,entry_policy=policy,reverse_lp_atr_review=review['reverse_lp_atr_review'],**identity,**kw)
        base=p.apply_full_h1_zone_tie(base,h['daily'],*common,**kw)
        return apply_reviewed_h1_lp_veto(base,h['daily'],*common,h1_false_breakout_review=review['h1_false_breakout_review'],**identity,**kw)
    def automatic(sid,cutoff,event,inputs,method):
        c,h=cases[sid],histories[sid];args=(h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'])
        kw=dict(level_bounds=bounds[sid],price_event=event)
        raw=fast(sid,cutoff,event,*inputs,method)
        selection=select_automatic_confirmation_policy(raw,*args,**kw)
        result=raw if selection['selected_policy']=='at_confirmation' else fast(sid,cutoff,event,*inputs,method,policy=selection['selected_policy'])
        result=apply_automatic_confirmation_selection(raw,result,selection,*args,**kw)
        return result
    def public(sid,cutoff,event,method):
        c,h=cases[sid],histories[sid]
        fn=predict_with_automatic_confirmation_zone if method=='legacy' else predict_with_author_daily_atr
        return fn(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],model,level_bounds=bounds[sid],price_event=event,**context(sid))
    for i,state in enumerate(sorted(states,key=lambda r:(r['scenario_id'],r['cutoff_ms']))):
        sid,cutoff=state['scenario_id'],state['cutoff_ms'];ensure(sid,state['snapshot'])
        event=dict(price=state['snapshot']['last_closed_price'],observed_at_ms=cutoff)
        inputs=(state['features'],state['snapshot']);results={}
        for method in ledgers[sid]:
            result=automatic(sid,cutoff,event,inputs,method);results[method]=p.describe(result)
            if method=='legacy':assert results[method]==saved[sid,cutoff],(sid,cutoff,'legacy decision changed')
            if sid in (103,129,145,185,195,260,262,264,273,283,307) or (method=='author' and results[method]!=results['legacy']):
                assert public(sid,cutoff,event,method)==result,(sid,cutoff,method,'public parity')
                parity.append(dict(scenario_id=sid,cutoff_ms=cutoff,method=method))
            score=scores[method][state['split']];score['states']+=1
            if state['label'] in ('long','short'):
                score['positive_states']+=1;score['correct']+=result['action']==state['label'];score['opposite']+=result['action'] not in ('wait',state['label'])
            elif state['label']=='wait':
                score['verified_waits']+=1;score['signals_on_wait']+=result['execution_signal']
            else:score['unknown_not_scored']+=1
        row=dict(scenario_id=sid,cutoff_ms=cutoff,utc=p.utc(cutoff),label=state['label'],split=state['split'],decisions=results)
        rows.append(row)
        if results.get('author')!=results['legacy']:changes.append(row)
        if (i+1)%500==0:print(f'Compared {i+1}/{len(states)}',flush=True)
    # Recheck complete original 30h windows where the daily majority changes.
    continuous=[]
    for sid in sorted({r['scenario_id'] for r in changes} | {262}):
        c,h=cases[sid],histories[sid]
        memories={'legacy':None,'author':None};signals={'legacy':[],'author':[]}
        observations=[]
        for hour in range(31):
            cutoff=c['signal_d1_open_time_ms']+p.DAY+hour*p.HOUR
            price=next(b['close'] for b in h['hourly'] if b['close_time_ms']==cutoff)
            event=dict(price=price,observed_at_ms=cutoff)
            inputs=p.build_inputs(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],level_bounds=bounds[sid])
            decisions={}
            for method in memories:
                raw=automatic(sid,cutoff,event,inputs,method)
                if raw['execution_signal'] or hour in (0,30):
                    assert public(sid,cutoff,event,method)==raw,(sid,hour,method,'continuous public parity')
                    parity.append(dict(scenario_id=sid,cutoff_ms=cutoff,method=method,phase='continuous'))
                emitted,memories[method]=p.consume_once(raw,memories[method])
                decisions[method]=p.describe(emitted)
                if emitted['execution_signal']:signals[method].append(dict(utc=p.utc(cutoff),price=price,decision=p.describe(emitted)))
                if hour==30:assert emitted['action']=='wait' and emitted['setup_expiry']['expired']
            observations.append(dict(utc=p.utc(cutoff),hour=hour,price=price,decisions=decisions))
        continuous.append(dict(scenario_id=sid,signals=signals,observations=observations,
            scope='31 hourly closes, not all intrabar prices or fills'))
    write('continuous_30h.json',continuous)
    write('daily_ledger_comparison.json',comparison)
    write('boundary_predictions.json',rows)
    write('boundary_report.json',dict(states=len(states),scenarios=len(cases),changes=changes,scores=scores,candidate_errors=errors))
    write('public_parity.json',parity)
    write('verification.json',dict(all_comparisons_completed=True,source_sha256=sources,
        script_sha256=p.digest(Path(__file__)),states=len(states),cases=len(cases),
        changed_prior_modules=changed,legacy_ledger_equality_cases=len(cases),
        legacy_boundary_decisions_equal=True,public_parity_checks=len(parity),
        author_scale_candidate_errors=errors,D1_future_poison_checks=len(cases)-len(errors),
        changed_boundary_metadata=len(changes),
        changed_boundary_actions=sum(r['decisions']['legacy']['action']!=r['decisions'].get('author',{}).get('action') for r in changes),
        changed_boundary_execution_signals=sum(r['decisions']['legacy']['execution_signal']!=r['decisions'].get('author',{}).get('execution_signal') for r in changes),
        continuous_hourly_observations=sum(len(r['observations']) for r in continuous),
        model_and_frozen_feature_sources_unchanged=True,
        labels_changed=False,weights_retrained=False,profitability_recomputed=False,
        scope='Observed annotated scenarios, not blind accuracy or trade outcome validation',candidate_promoted=False))
    print(json.dumps(dict(states=len(states),errors=errors,changes=len(changes),change_ids=sorted({r['scenario_id'] for r in changes}),scores=scores),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
