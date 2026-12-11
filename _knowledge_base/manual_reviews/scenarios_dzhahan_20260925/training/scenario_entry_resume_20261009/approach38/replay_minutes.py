"""Public W-model M1 replay of the source-reviewed two-to-two context in38.

The baseline is the frozen W-stage Q-manifest loop, with its explicit Q/W
inference binding. This file does not call it a historical1800 W loop.
Only this new directory receives outputs. Run after parent runtime freeze.
"""
from collections import Counter
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import time

OUT=Path(__file__).resolve().parent
S=OUT.parent
T=S.parent
W=T/'paranormal_range18_20261008'
V=T/'general_chop_minute_audit_20261008'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(ROOT),str(V)]
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
from minute_replay import (Inputs,HOUR,DAY,MINUTE,sha,utc,assert_sources,
                           validate_minutes,check_decision,describe)

W_SHA='00f70deddf7b287e7993919d8bed2732e9972f0c9597f230f47d74fc8db4597c'
Q_SHA='f25776cc4013b8bda642b6c601bf712f889c175c7a4725654c1fea1ee4662bd5'

def write(path,value):
    assert path.is_relative_to(OUT)
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')

class ReplayInputs(Inputs):
    def __init__(self):
        from knowledge_bot.active_scenario_model import load_active_model
        from knowledge_bot.train_market_scenario_models import load_prepared_cases
        self.sources={};self.calls=0
        self.code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
        for p in (Path(__file__),V/'minute_replay.py'):self.code[p.relative_to(ROOT).as_posix()]=sha(p)
        state=self.load(S/'source_checkpoint/TRAINING_STATE.json')
        self.old_reviews={k:self.load(T/p) for k,p in state['current_context_review_inputs'].items()}
        self.reviews=deepcopy(self.old_reviews)
        self.reviews['direction_prerequisite_review']=self.load(OUT/'direction_review_inputs.json')
        assert self.reviews['direction_prerequisite_review']['38']['schema']=='author_D1_prerequisite_reviews_v1'
        assert len(self.reviews['direction_prerequisite_review']['38']['reviews'])==2
        for k,old in self.old_reviews['direction_prerequisite_review'].items():
            if k!='38':assert self.reviews['direction_prerequisite_review'][k]==old
        assert self.reviews['reverse_lp_atr_review']=={}
        assert set(self.reviews['daily_direction_review'])=={'307'}
        def review_sources(item):
            if isinstance(item,dict):
                if item.get('source_ref'):
                    path=ROOT/item['source_ref']
                    if not path.exists():path=T.parent/item['source_ref']
                    self.record(path,item['source_sha256'])
                for v in item.values():review_sources(v)
            elif isinstance(item,list):
                for v in item:review_sources(v)
        review_sources(self.old_reviews);review_sources(self.reviews)
        self.manifest_path=self.record(T/'ACTIVE_SCENARIO_MODEL.json')
        manifest=self.load(self.manifest_path)
        assert manifest['model_sha256']==W_SHA
        self.record(ROOT/manifest['model_path'],W_SHA)
        self.model=load_active_model(self.manifest_path)
        assert self.model['fitting_states']==427 and 260 not in self.model['fitted_scenario_ids']
        assert self.model['feature_schema']=='joint_closed_context_author_ATR_003percent_v2'
        q=self.load(T/'d1_tie260_quarantine_20261008/model.json')
        self.record(T/'d1_tie260_quarantine_20261008/model.json',Q_SHA)
        differing=sorted(k for k in set(q)|set(self.model) if q.get(k)!=self.model.get(k))
        assert differing==['provenance','refit_kind'],differing
        self.baseline_binding=self.load(W/'minute_38_Q_W_model_binding.json')
        assert self.baseline_binding['all_checks_passed']
        assert self.baseline_binding['Q_model_sha256']==Q_SHA and self.baseline_binding['W_model_sha256']==W_SHA
        assert self.baseline_binding['all_other_model_fields_exactly_equal']
        self.baseline_proof=self.load(W/'minute_38_PN_verification.json')
        assert self.baseline_proof['all_checks_passed'] and self.baseline_proof['model_sha256']==Q_SHA
        for n,h in self.baseline_proof['artifacts_sha256'].items():self.record(W/n,h)
        self.baseline_report=self.load(W/'minute_38_PN_report.json')
        with gzip.open(self.record(W/'minute_38_PN_quotes.jsonl.gz'),'rt',encoding='utf-8') as f:
            self.old_quotes=[json.loads(line) for line in f]
        assert len(self.old_quotes)==1800
        cases,_,provenance=load_prepared_cases(feature_code_root=W/'source_code/knowledge_bot')
        self.cases={c['scenario_id']:c for c in cases}
        self.record(T/'market_v2/cases.jsonl',provenance['cases_sha256'])
        for n,h in provenance['feature_code_sha256'].items():self.record(W/'source_code/knowledge_bot'/n,h)
        self.record(W/'source_code/knowledge_bot/prepare_market_training.py',provenance['preparation_sha256'])
        labels=[json.loads(s) for s in self.record(T/state['latest_training_label_view']['path']).read_bytes().splitlines()]
        assert len(labels)==2433 and all(r['label']=='unlabelled' for r in labels if r['scenario_id']==260)
        self.bounds={}
        for row in labels:
            b=row['snapshot']['sides']['long']['confirmation']['level_bounds']
            assert self.bounds.setdefault(row['scenario_id'],b)==b
        self.histories={}

    def predict(self,cutoff,event,*,previous=False,history=None):
        from knowledge_bot.active_scenario_model import predict_active_scenario
        c=self.cases[38];h=self.history(38) if history is None else history
        reviews=self.old_reviews if previous else self.reviews
        result=predict_active_scenario(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],
            manifest_path=self.manifest_path,level_bounds=self.bounds[38],price_event=event,
            market_symbol=c['market_symbol'],market_category=c['market_category'],
            **{k:m.get('38') for k,m in reviews.items()})
        self.calls+=1
        assert result['active_model']['model_sha256']==W_SHA and result['active_model']['legacy_fallback_used'] is False
        return result

def context_checks(raw,*,old=False):
    m=raw['prerequisite_majority']
    assert m['counts']==dict(long=2,short=1 if old else 2)
    assert m['chosen_direction']==('long' if old else None)
    v=Counter((x['prerequisite_id'],x['direction']) for x in m['votes'])
    expected={('D1.compression','long'):1,('D1.parabolic_rounding','long'):1,('D1.false_breakout','short'):1}
    if not old:expected[('D1.long_uninterrupted_approach','short')]=1
    assert v==Counter(expected),(v,expected)
    ex=raw['daily_prerequisite_ledger']['close_at_extreme']
    assert ex['paranormal'] is True and ex['intraday_accumulation_confirmed'] is True
    assert ex['confirmed'] is False and ex['body_wick_qualifies'] is False
    assert ex['paranormal_minimum_range_ATR']==1.8 and ex['body_used_for_PN_classification'] is False
    assert not any('paranormal' in p.lower() or 'pullback' in p.lower() for p,_ in v)
    if not old:
        approach=raw['daily_prerequisite_ledger']['automatic_daily_uninterrupted_approach']
        assert approach['registry_vote_applied'] and approach['origin_to_level_ATR']>=2
    return ex

def main():
    from knowledge_bot.scenario_entry_execution import consume_once
    started=time.perf_counter();x=ReplayInputs();c=x.cases[38];start=c['signal_d1_open_time_ms']+DAY
    bars,aggregate=validate_minutes(x,38);history=x.history(38)
    assert len(bars)==len(x.old_quotes)==1800
    selected_times={start,start+3*HOUR,start+7*HOUR+9*MINUTE,start+18*HOUR}
    old_parity=[]
    for old in x.old_quotes:
        at=old['at_ms']
        if at not in selected_times:continue
        price=old['actual_M1_open'];cut=at-at%HOUR
        raw=x.predict(cut,dict(price=price,observed_at_ms=at),previous=True)
        check_decision(raw,c,cut,at);context_checks(raw,old=True)
        assert describe(raw)==old['current_W_Q_weights']['raw'],('old_single_review_parity',utc(at))
        old_parity.append(dict(utc=utc(at),price=price,all_compact_decision_fields_equal=True,
                               current_W_manifest_and_old_single_review=True))
    assert len(old_parity)==4
    print('Four old-single-review W controls match historical Q/W-bound decisions.',flush=True)
    memory=None;signals=[];first_raw={};first_consumed={};rows=[];selected={};counts=Counter();changes=[];reason_counts=Counter();first_chop={}
    for i,(bar,old) in enumerate(zip(bars,x.old_quotes)):
        at=bar['open_time_ms'];price=bar['open'];cut=at-at%HOUR
        assert (at,price)==(old['at_ms'],old['actual_M1_open'])
        raw=x.predict(cut,dict(price=price,observed_at_ms=at))
        check_decision(raw,c,cut,at);extreme=context_checks(raw)
        emitted,memory=consume_once(raw,memory)
        now=dict(raw=describe(raw),consumed=describe(emitted));before=old['current_W_Q_weights']
        raw_changed=(before['raw']['action'],before['raw']['execution_signal'])!=(raw['action'],raw['execution_signal'])
        emitted_changed=(before['consumed']['action'],before['consumed']['execution_signal'])!=(emitted['action'],emitted['execution_signal'])
        counts['raw_action_or_signal_changes']+=raw_changed;counts['consumed_action_or_signal_changes']+=emitted_changed
        counts['raw_signals']+=raw['execution_signal'];counts['duplicates_suppressed']+=emitted['duplicate_signal_suppressed']
        reason_counts[raw['reason']]+=1
        row=dict(at_ms=at,utc=utc(at),actual_M1_open=price,cutoff_ms=cut,before_W_historical_Q_binding=before,after_approach38=now)
        rows.append(row)
        if raw_changed or emitted_changed:changes.append(dict(at_ms=at,utc=utc(at),price=price,before=before,after=now))
        event=dict(at_ms=at,utc=utc(at),price=price,action=raw['action'],selected_setup=raw['selected_setup'],reason=raw['reason'],
                   quote_comparison=(raw.get('automatic_chop_atr')or{}).get('quote_comparison'),setup_cycle=raw['setup_cycle'])
        if raw['execution_signal'] and raw['action'] not in first_raw:
            first_raw[raw['action']]={**event,'decision':raw}
            print(f'First raw {raw["action"]}: {utc(at)} @{price}',flush=True)
        if emitted['execution_signal']:
            signals.append({**event,'decision':raw,'signal_is_not_fill':True})
            first_consumed.setdefault(emitted['action'],signals[-1])
            print(f'Consumed {emitted["action"]}: {utc(at)} @{price}',flush=True)
            # A retry of this same eligible observation must not mint a second signal.
            retried,retained=consume_once(raw,deepcopy(memory))
            assert retried['execution_signal'] is False and retained==memory
        observation=(raw.get('automatic_chop_atr')or{}).get('market_observation')or{}
        if observation.get('first_post_D1_chop_known_at_ms') is not None:
            side=observation['direction']
            if side not in first_chop:
                first=observation.get('first_contact')or{};second=observation['first_post_D1_chop']
                bar_times={first.get('bar_open_time_ms'),second.get('bar_open_time_ms')}
                first_chop[side]=dict(first_recorded_quote_utc=utc(at),observation=observation,
                    source_bars=[b for b in history['hourly'] if b['open_time_ms'] in bar_times])
        if at in selected_times:selected[utc(at)]=dict(price=price,raw=raw)
        if (i+1)%100==0:
            elapsed=time.perf_counter()-started
            print(f'approach38 {i+1}/1800; {elapsed:.1f}s; ETA {elapsed/(i+1)*(1800-i-1):.1f}s',flush=True)
    deadline=start+30*HOUR
    price=next(b['close'] for b in history['hourly'] if b['close_time_ms']==deadline)
    expiry=x.predict(deadline,dict(price=price,observed_at_ms=deadline));check_decision(expiry,c,deadline,deadline);context_checks(expiry)
    assert expiry['action']=='wait' and not expiry['execution_signal'] and not expiry['setup_expiry']['active']
    causal_checks=[]
    for at in [start+3*HOUR,start+7*HOUR+9*MINUTE]:
        cut=at-at%HOUR;ref=selected[utc(at)];poison=deepcopy(history)
        for tf,interval in [('daily',DAY),('hourly',HOUR)]:
            for b in poison[tf]:
                if b['open_time_ms']+interval>cut:
                    for key in ['open','high','low','close']:b[key]='future_payload_not_read'
        event=dict(price=ref['price'],observed_at_ms=at)
        assert x.predict(cut,event,history=poison)==ref['raw']
        prefix={tf:[b for b in history[tf] if b['open_time_ms']+interval<=cut] for tf,interval in [('daily',DAY),('hourly',HOUR)]}
        assert x.predict(cut,event,history=prefix)==ref['raw']
        causal_checks.append(dict(utc=utc(at),future_OHLC_poison_equal=True,closed_prefix_full_result_equal=True))
    assert x.calls==1809,x.calls
    assert_sources(x.code);assert_sources(x.sources)
    quotes=OUT/'minute_quotes.jsonl.gz'
    with gzip.open(quotes,'xt',encoding='utf-8') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
    report=dict(schema='approach38_source_review_public_M1_replay_v1',scenario_id=38,model_sha256=W_SHA,
        observed_M1_opens=1800,actual_full_public_calls=x.calls,old_single_review_W_controls=old_parity,
        baseline=dict(path=(W/'minute_38_PN_quotes.jsonl.gz').relative_to(ROOT).as_posix(),
           loop_manifest_model_sha256=Q_SHA,W_numeric_equivalence_binding=(W/'minute_38_Q_W_model_binding.json').relative_to(ROOT).as_posix(),
           historical_1800_W_loop_not_claimed=True,old_first_signal=x.baseline_report['first_chronological_signal']),
        original_permission_ms=start,original_deadline_ms=deadline,counts=dict(counts),reason_counts=dict(reason_counts),
        signals=signals,first_raw_per_side=first_raw,first_consumed_per_side=first_consumed,
        first_chop_per_side=first_chop,selected_observations=selected,changes=changes,
        final_memory=memory,expiry=describe(expiry),PN_observation=extreme,
        M1_H1_aggregation_checks=aggregate,causal_checks=causal_checks,
        all_checks_passed=True,source_bound_D1_counts=dict(long=2,short=2),
        one_approach_and_one_rounding_vote_each=True,PN_true_accumulation_true_bodywick_false=True,
        no_PN_pullback_vote=True,original_30h_expiry=True,identical_observation_retry_suppressed=True,
        quote_file=quotes.name,quote_sha256=sha(quotes),elapsed_seconds=time.perf_counter()-started,
        runtime_labels_state_or_old_artifacts_modified=False,signals_are_not_fills=True,profitability_not_evaluated=True,
        first_signal_resolution='First actual sampled M1 open; not first market tick.',
        old_labels_not_rewritten=True,whole_corpus_evaluation_owned_by_parent=True)
    write(OUT/'minute_report.json',report)
    write(OUT/'minute_verification.json',dict(all_checks_passed=True,public_calls=x.calls,minute_opens=1800,
        model_sha256=W_SHA,code_sha256=x.code,source_sha256=x.sources,
        artifacts_sha256={quotes.name:sha(quotes),'minute_report.json':sha(OUT/'minute_report.json')},
        original30h_expiry=True,future_poison_and_closed_prefix_equal=True,
        source_bound_counts=dict(long=2,short=2),old_single_review_controls=4,
        old_runtime_not_reexecuted_for1800_baseline=True,historical_Q_W_binding_explicit=True))
    print(json.dumps(dict(complete=True,report_sha256=sha(OUT/'minute_report.json'),counts=dict(counts),
        consumed_signals=[dict(utc=r['utc'],price=r['price'],action=r['action']) for r in signals])),flush=True)

if __name__=='__main__':main()
