"""Full public M1-open replay of38 after final Decimal/range PN migration.

Uses unchanged Q weights through an explicit candidate manifest. Historical V
predictions are read, not recomputed. No runtime, labels, orders or PnL changes.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
T = OUT.parent
V = T/'general_chop_minute_audit_20261008'
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path[:0] = [str(ROOT), str(V)]
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
from minute_replay import (Inputs, MODEL_SHA, HOUR, DAY, MINUTE, sha, read, utc,
    assert_sources, validate_minutes, check_decision, describe)


def write(path, value):
    assert path.is_relative_to(OUT)
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')


class CandidateInputs(Inputs):
    def __init__(self):
        from knowledge_bot.active_scenario_model import load_active_model
        from knowledge_bot.train_market_scenario_models import load_prepared_cases
        self.sources = {}
        self.code = {p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
        for path in (Path(__file__), V/'minute_replay.py'):
            self.code[path.relative_to(ROOT).as_posix()] = sha(path)
        pn_audit = self.load(OUT/'final_PN_callsite_audit.json')
        assert not pn_audit['blocking_findings']
        assert_sources(pn_audit['code_sha256'])
        state = self.load(OUT/'source_checkpoint/TRAINING_STATE.json')
        self.reviews = {key:self.load(T/name) for key,name in state['current_context_review_inputs'].items()}
        assert self.reviews['reverse_lp_atr_review']=={}
        assert set(self.reviews['daily_direction_review'])=={'307'}
        # Both author corrections are explicitly selected from the completed V stage.
        for key,name in (('direction_prerequisite_review','direction_review_inputs.json'),
                         ('intraday_accumulation_review','accumulation_review_inputs.json')):
            expected = self.load(V/name)
            assert self.reviews[key]==expected, ('checkpoint_review_mismatch',key)
        for mapping in self.reviews.values():
            for review in mapping.values():
                if review.get('source_ref'):
                    path = ROOT/review['source_ref']
                    if not path.exists():
                        path = T.parent/review['source_ref']
                    self.record(path,review['source_sha256'])
        self.manifest_path = OUT/'minute_Q_candidate_manifest.json'
        model_path = T/'d1_tie260_quarantine_20261008/model.json'
        self.record(model_path,MODEL_SHA)
        manifest = dict(schema='active_author_ATR_scenario_model_v1',
            model_path=model_path.relative_to(ROOT).as_posix(),model_sha256=MODEL_SHA,
            feature_schema='joint_closed_context_author_ATR_003percent_v2',
            automatic_order_execution_allowed=False,
            purpose='Independent final-PN minute replay using unchanged Q weights; not publication.')
        if self.manifest_path.exists():
            assert read(self.manifest_path)==manifest
        else:
            write(self.manifest_path,manifest)
        self.record(self.manifest_path)
        self.model = load_active_model(self.manifest_path)
        assert self.model['fitting_states']==427 and 260 not in self.model['fitted_scenario_ids']
        cases,_,provenance = load_prepared_cases(feature_code_root=OUT/'source_code/knowledge_bot')
        self.cases = {c['scenario_id']:c for c in cases}
        self.record(T/'market_v2/cases.jsonl',provenance['cases_sha256'])
        for name,digest in provenance['feature_code_sha256'].items():
            self.record(OUT/'source_code/knowledge_bot'/name,digest)
        self.record(OUT/'source_code/knowledge_bot/prepare_market_training.py',provenance['preparation_sha256'])
        labels = [json.loads(line) for line in self.record(T/state['latest_training_label_view']['path']).read_bytes().splitlines()]
        assert len(labels)==2433 and all(s['label']=='unlabelled' for s in labels if s['scenario_id']==260)
        self.bounds = {}
        for s in labels:
            bounds = s['snapshot']['sides']['long']['confirmation']['level_bounds']
            assert self.bounds.setdefault(s['scenario_id'],bounds)==bounds
        self.histories = {}

    def predict(self,sid,cutoff,event,*,history=None):
        from knowledge_bot.active_scenario_model import predict_active_scenario
        c = self.cases[sid]
        h = self.history(sid) if history is None else history
        result = predict_active_scenario(h['daily'],h['hourly'],c['level'],cutoff,
            c['signal_d1_open_time_ms'],manifest_path=self.manifest_path,
            level_bounds=self.bounds[sid],price_event=event,
            market_symbol=c['market_symbol'],market_category=c['market_category'],
            **{key:mapping.get(str(sid)) for key,mapping in self.reviews.items()})
        assert result['active_model']['model_sha256']==MODEL_SHA
        assert result['active_model']['legacy_fallback_used'] is False
        return result


def context_checks(raw):
    majority = raw['prerequisite_majority']
    assert majority['counts']=={'long':2,'short':1} and majority['chosen_direction']=='long'
    votes = majority['votes']
    assert not any(v['prerequisite_id']=='D1.close_at_extreme' and v['direction']=='long' for v in votes)
    assert not any('paranormal' in v['prerequisite_id'].lower() for v in votes)
    extreme = raw['daily_prerequisite_ledger']['close_at_extreme']
    assert extreme['paranormal'] is True
    assert extreme['intraday_accumulation_confirmed'] is True
    assert extreme['confirmed'] is False and extreme['body_wick_qualifies'] is False
    assert extreme['paranormal_minimum_range_ATR']==1.8
    assert extreme['body_used_for_PN_classification'] is False
    if raw['execution_signal']:
        assert raw['action']=='long'
        assert raw['selected_setup']!='automatic_tied_D1_chop_ATR'
    return extreme


def main():
    from knowledge_bot.scenario_entry_execution import consume_once
    x = CandidateInputs()
    sid = 38
    c = x.cases[sid]
    start = c['signal_d1_open_time_ms']+DAY
    bars,aggregate_checks = validate_minutes(x,sid)
    previous_proof = x.load(V/'minute_38_author_context_verification.json')
    assert previous_proof['all_checks_passed'] and previous_proof['model_sha256']==MODEL_SHA
    for name,digest in previous_proof['artifacts_sha256'].items():
        x.record(V/name,digest)
    previous = x.load(V/'minute_38_author_context_report.json')
    with gzip.open(x.record(V/previous['quote_file'],previous['quote_sha256']),'rt',encoding='utf-8') as f:
        old_quotes = [json.loads(line) for line in f]
    assert len(bars)==len(old_quotes)==1800
    memory,signals,rows,selected = None,[],[],{}
    counts = Counter()
    started = time.perf_counter()
    for i,(bar,old) in enumerate(zip(bars,old_quotes)):
        at,price = bar['open_time_ms'],bar['open']
        assert (old['at_ms'],old['actual_M1_open'])==(at,price)
        cutoff = at-at%HOUR
        raw = x.predict(sid,cutoff,dict(price=price,observed_at_ms=at))
        check_decision(raw,c,cutoff,at)
        extreme = context_checks(raw)
        emitted,memory = consume_once(raw,memory)
        current = dict(raw=describe(raw),consumed=describe(emitted))
        prior = old['after_author_context']
        counts['raw_action_or_emission_changes'] += (prior['raw']['action'],prior['raw']['execution_signal'])!=(raw['action'],raw['execution_signal'])
        counts['consumed_action_or_emission_changes'] += (prior['consumed']['action'],prior['consumed']['execution_signal'])!=(emitted['action'],emitted['execution_signal'])
        counts['raw_signals'] += raw['execution_signal']
        counts['raw_SHORT_signals'] += raw['execution_signal'] and raw['action']=='short'
        counts['duplicate_signals_suppressed'] += emitted['duplicate_signal_suppressed']
        rows.append(dict(at_ms=at,utc=utc(at),actual_M1_open=price,cutoff_ms=cutoff,
                         previous_V=prior,current_W_Q_weights=current))
        if emitted['execution_signal']:
            signals.append(dict(at_ms=at,utc=utc(at),price=price,action=emitted['action'],
                selected_setup=emitted['selected_setup'],decision=raw,signal_is_not_fill=True))
            print(f'W38 signal {utc(at)} {price} {emitted["action"]}',flush=True)
        if at in (start,start+3*HOUR,start+7*HOUR+9*MINUTE,start+18*HOUR):
            selected[utc(at)]=dict(price=price,raw=raw)
        if (i+1)%100==0:
            elapsed=time.perf_counter()-started
            print(f'W38 {i+1}/1800; {elapsed:.1f}s; ETA {elapsed/(i+1)*(1800-i-1):.1f}s',flush=True)
    deadline = start+30*HOUR
    history = x.history(sid)
    price = next(b['close'] for b in history['hourly'] if b['close_time_ms']==deadline)
    expiry = x.predict(sid,deadline,dict(price=price,observed_at_ms=deadline))
    context_checks(expiry)
    check_decision(expiry,c,deadline,deadline)
    assert expiry['action']=='wait' and not expiry['execution_signal'] and not expiry['setup_expiry']['active']
    at = start+7*HOUR+9*MINUTE
    cutoff = at-at%HOUR
    ref = selected[utc(at)]
    poisoned=deepcopy(history)
    for tf,interval in (('daily',DAY),('hourly',HOUR)):
        for b in poisoned[tf]:
            if b['open_time_ms']+interval>cutoff:
                for key in ('open','high','low','close'):
                    b[key]='future_payload_not_read'
    assert x.predict(sid,cutoff,dict(price=ref['price'],observed_at_ms=at),history=poisoned)==ref['raw']
    prefix={tf:[b for b in history[tf] if b['open_time_ms']+interval<=cutoff]
            for tf,interval in (('daily',DAY),('hourly',HOUR))}
    assert x.predict(sid,cutoff,dict(price=ref['price'],observed_at_ms=at),history=prefix)==ref['raw']
    assert len(signals)==1 and (signals[0]['at_ms'],signals[0]['action'])==(start+18*HOUR,'long')
    assert counts['raw_action_or_emission_changes']==counts['consumed_action_or_emission_changes']==0
    assert_sources(x.code)
    assert_sources(x.sources)
    quotes=OUT/'minute_38_PN_quotes.jsonl.gz'
    with gzip.open(quotes,'xt',encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
    report=dict(schema='final_range_PN38_public_M1_replay_v1',scenario_id=sid,
        symbol=c['market_symbol'],category=c['market_category'],level=c['level'],
        model_sha256=MODEL_SHA,manifest_path=x.manifest_path.relative_to(ROOT).as_posix(),
        original_permission_ms=start,original_deadline_ms=deadline,observed_M1_opens=1800,
        actual_full_public_calls=1803,counts=dict(counts),signals=signals,final_memory=memory,
        first_chronological_signal=signals[0],first_per_side=dict(long=signals[0],short=None),
        selected_observations=selected,PN_observation=extreme,expiry=describe(expiry),
        M1_H1_aggregation_checks=aggregate_checks,PN_true_and_author_H1_accumulation_true=True,
        strict_wick_10percent_still_required=True,original_30h_expiry=True,
        SHORT_and_0709_early_LONG_absent=True,previous_V_first_signal_preserved=True,
        future_OHLC_poison_and_prefix_full_output_equal=True,
        quote_file=quotes.name,quote_sha256=sha(quotes),
        elapsed_seconds=time.perf_counter()-started,all_checks_passed=True,
        scope='Final Decimal PN runtime; Q fitted weights; candidate manifest only. W refit binding is a separate verification.',
        signals_are_not_fills=True,profitability_not_evaluated=True,
        exact_first_tick_not_claimed='First sampled actual M1 open only.',
        runtime_labels_or_old_artifacts_modified=False)
    report_path=OUT/'minute_38_PN_report.json'
    write(report_path,report)
    proof=OUT/'minute_38_PN_verification.json'
    write(proof,dict(all_checks_passed=True,model_sha256=MODEL_SHA,
        public_calls=1803,minute_opens=1800,code_sha256=x.code,source_sha256=x.sources,
        artifacts_sha256={quotes.name:sha(quotes),report_path.name:sha(report_path)},
        original30h_expiry=True,PN_true=True,H1_accumulation_confirmed=True,
        execution_changes_from_V=0,model_comparison_required_for_W_refit=True))
    print(json.dumps(dict(complete=True,report_sha256=sha(report_path),verification_sha256=sha(proof),
        first=dict(utc=signals[0]['utc'],price=signals[0]['price'],action=signals[0]['action']),counts=dict(counts))),flush=True)


if __name__=='__main__':
    main()
