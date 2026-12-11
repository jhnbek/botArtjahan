"""Actual1840public-call verifier of source-reviewed H1 direction in case38.

Compare the exact E-stage1800M1 observations. Thirty no-new-review H1 model
references prove the learned fields remain identical at every cutoff. Live
execution_trigger quote/time are not treated as constant within an hour. The
new filter cannot mint LONG from WAIT or change the original D1 facts.
Run only after the parent's production/input freeze.
"""
from collections import Counter
from copy import deepcopy
import gzip
import importlib.util
import json
from pathlib import Path
import sys
import time

OUT=Path(__file__).resolve().parent
T=OUT.parent
E=T/'entry_family_resume_20261009'
BASE=E/'case38_replay'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf8')
spec=importlib.util.spec_from_file_location('E_case38_replay_utilities',BASE/'replay_minutes.py')
util=importlib.util.module_from_spec(spec);spec.loader.exec_module(util)
HOUR,DAY,MINUTE=util.HOUR,util.DAY,util.MINUTE
sha,utc,describe,check_decision=util.sha,util.utc,util.describe,util.check_decision


def save(name,value):
    with (OUT/name).open('x',encoding='utf8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


class Inputs(util.Inputs):
    def __init__(self):
        super().__init__()
        self.code[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
        state=self.load(OUT/'source_checkpoint/TRAINING_STATE.json')
        current={k:self.load(T/p) for k,p in state['current_context_review_inputs'].items()}
        for k,v in self.reviews.items():assert current[k]==v
        assert set(current)-set(self.reviews)=={'entry_family_review'}
        assert current['entry_family_review'].get('38') is None
        self.old_reviews=deepcopy(current)
        self.reviews=deepcopy(current)
        self.reviews['hourly_direction_review']=self.load(OUT/'hourly_direction_review_inputs.json')
        assert set(self.reviews['hourly_direction_review'])=={'38'}
        item=self.reviews['hourly_direction_review']['38']
        self.record(ROOT/item['source_ref'],item['source_sha256'])
        self.author=self.load(OUT/'author_instruction.json')
        proof=self.load(BASE/'minute_verification.json');assert proof['all_checks_passed']
        for name,h in proof['artifacts_sha256'].items():self.record(BASE/name,h)
        self.baseline=self.load(BASE/'minute_report.json')
        assert self.baseline['D1_counts_unchanged']==dict(long=2,short=2)
        assert self.baseline['counts']['raw_SHORT_signals']==187
        with gzip.open(self.record(BASE/'minute_quotes.jsonl.gz'),'rt',encoding='utf8') as f:
            self.old_quotes=[json.loads(line) for line in f]
        assert len(self.old_quotes)==1800
        self.baseline_code_resolution=[]
        for rel,h in proof['code_sha256'].items():
            paths=[ROOT/rel]
            if rel.startswith('knowledge_bot/'):
                paths.extend([OUT/'source_code'/rel,E/'source_code'/rel])
            path=next((p for p in paths if p.is_file() and sha(p)==h),None)
            assert path is not None,('baseline_code_SHA_unresolved',rel,h)
            self.record(path,h)
            self.baseline_code_resolution.append(dict(original_path=rel,sha256=h,resolved_path=path.relative_to(ROOT).as_posix()))

    def predict(self,cutoff,event,*,previous=False,history=None):
        from knowledge_bot.active_scenario_model import predict_active_scenario
        c=self.cases[38];h=self.history(38) if history is None else history
        mapping=self.old_reviews if previous else self.reviews
        raw=predict_active_scenario(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],
            manifest_path=self.manifest_path,level_bounds=self.bounds[38],price_event=event,
            market_symbol=c['market_symbol'],market_category=c['market_category'],
            **{k:m.get('38') for k,m in mapping.items()})
        self.calls+=1
        assert raw['active_model']['model_sha256']==util.util.W_SHA and raw['active_model']['legacy_fallback_used'] is False
        return raw


def guard(raw):
    return raw.get('hourly_direction_guard') or {}


LEARNED_FIELDS=('probabilities','learned_action','predicted_direction','predicts_entry_window_readiness')
def learned_output(raw):
    return {key:deepcopy(raw['model_readiness'][key]) for key in LEARNED_FIELDS}


def main():
    from knowledge_bot.scenario_entry_execution import consume_once
    x=Inputs();started=time.monotonic();c=x.cases[38]
    permission=c['signal_d1_open_time_ms']+DAY;deadline=permission+30*HOUR
    derived_known=permission+7*HOUR
    bars,aggregation=util.util.validate_minutes(x,38);history=x.history(38)
    controls=[]
    for offset in [180,429,608]:
        old=x.old_quotes[offset];at=old['at_ms'];event=dict(price=old['price'],observed_at_ms=at)
        raw=x.predict(at-at%HOUR,event,previous=True)
        assert describe(raw)==old['after']['raw'],('old_E_control',offset)
        if offset in (180,429):full=x.baseline['selected_observations'][str(offset)]['decision']
        else:full=next(s['decision'] for s in x.baseline['signals'] if s['at_ms']==at)
        assert raw==full,('old_E_full_control',offset)
        controls.append(dict(utc=utc(at),price=old['price'],action=raw['action'],full_old_E_result_equal=True))
    assert [v['action'] for v in controls]==['wait','long','short']
    model_refs={};D1facts=None;D1votes=None
    for hour in range(30):
        old=x.old_quotes[hour*60];at=old['at_ms']
        raw=x.predict(at,dict(price=old['price'],observed_at_ms=at),previous=True)
        assert describe(raw)==old['after']['raw']
        model_refs[at]=learned_output(raw)
        facts=raw['daily_prerequisite_ledger']['facts'];votes=raw['prerequisite_majority']['votes']
        if D1facts is None:D1facts,D1votes=facts,votes
        assert facts==D1facts and votes==D1votes
    print('33 no-new-context controls: exact E decisions/model references verified.',flush=True)
    memory=None;signals=[];counts=Counter();status_counts=Counter();changes=[];selected={}
    with gzip.open(OUT/'minute_quotes.jsonl.gz','xt',encoding='utf8') as f:
        for i,(bar,old) in enumerate(zip(bars,x.old_quotes)):
            at=bar['open_time_ms'];price=bar['open'];cut=at-at%HOUR
            assert (at,price)==(old['at_ms'],old['price'])
            raw=x.predict(cut,dict(price=price,observed_at_ms=at))
            check_decision(raw,c,cut,at);util.util.context_checks(raw)
            assert raw['daily_prerequisite_ledger']['facts']==D1facts
            assert raw['prerequisite_majority']['votes']==D1votes
            assert learned_output(raw)==model_refs[cut]
            g=guard(raw)
            assert g,('missing_new_context_evidence',utc(at))
            status_counts[g.get('status','none')]+=1
            before=old['after'];consumed,memory=consume_once(raw,memory)
            assert raw['predicted_direction']==before['raw']['predicted_direction']
            now=dict(raw=describe(raw),consumed=describe(consumed))
            raw_changed=(raw['action'],raw['execution_signal'])!=(before['raw']['action'],before['raw']['execution_signal'])
            emitted_changed=(consumed['action'],consumed['execution_signal'])!=(before['consumed']['action'],before['consumed']['execution_signal'])
            counts['raw_action_or_signal_changes']+=raw_changed;counts['consumed_action_or_signal_changes']+=emitted_changed
            counts['raw_signals']+=raw['execution_signal'];counts['raw_SHORT_signals']+=raw['execution_signal'] and raw['action']=='short'
            counts['duplicates_suppressed']+=bool(consumed.get('duplicate_signal_suppressed'))
            if before['raw']['action']=='wait' and not before['raw']['execution_signal']:
                assert raw['action']=='wait' and not raw['execution_signal'],('new_entry_from_WAIT',utc(at))
            if before['raw']['action']=='long' and before['raw']['execution_signal']:
                assert raw['action']=='long' and raw['execution_signal'],('independent_LONG_removed',utc(at))
            if cut<derived_known:
                assert not g.get('applied',False),('future_H1_context_applied',utc(at))
                assert g.get('confirmed_hourly_direction') is None
                assert g.get('hourly_prerequisites')==[]
            else:
                assert raw['action']!='short' or not raw['execution_signal']
                assert g['observation']['known_at_ms']==derived_known
                assert g['confirmed_hourly_direction']=='long' and raw['chosen_direction']=='long'
                facts=g['hourly_prerequisites']
                assert len(facts)==3 and all(v['direction']=='long' and v['timeframe']=='H1' and v['known_at_ms']==derived_known for v in facts)
                assert [v['name'] for v in facts]==[v['name'] for v in x.reviews['hourly_direction_review']['38']['confirmed_prerequisites']]
                assert g['hourly_assessment']['counts']==dict(long=3,short=0)
            row=dict(at_ms=at,utc=utc(at),price=price,cutoff_ms=cut,before=before,after=now,H1_direction_context=g)
            if raw_changed or emitted_changed:changes.append(dict(utc=utc(at),price=price,
                before_action=before['raw']['action'],after_action=raw['action'],raw_changed=raw_changed,emitted_changed=emitted_changed))
            if consumed['execution_signal']:
                signals.append(dict(at_ms=at,utc=utc(at),price=price,action=raw['action'],decision=raw))
                retry,memory2=consume_once(raw,deepcopy(memory));assert not retry['execution_signal'] and memory2==memory
                print(f'Consumed {raw["action"]} {utc(at)} @{price}',flush=True)
            if i in [0,180,360,419,420,428,429,608,660,1799]:selected[str(i)]=dict(at_ms=at,utc=utc(at),price=price,decision=raw)
            f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
            if (i+1)%100==0:
                elapsed=time.monotonic()-started
                print(f'38 H1context {i+1}/1800; elapsed{elapsed:.1f}s; ETA{elapsed/(i+1)*(1800-i-1):.1f}s',flush=True)
    assert counts['raw_SHORT_signals']==0 and counts['raw_action_or_signal_changes']==187
    assert len(signals)==1 and signals[0]['at_ms']==permission+429*MINUTE and signals[0]['price']==2810.88
    assert selected['180']['decision']['action']=='wait' and selected['608']['decision']['action']=='wait'
    causal=[]
    for key in ['360','429','608']:
        ref=selected[key];at=ref['at_ms'];cut=at-at%HOUR;event=dict(price=ref['price'],observed_at_ms=at)
        prefix={tf:[b for b in rows if b['close_time_ms']<=cut] for tf,rows in history.items()}
        assert x.predict(cut,event,history=prefix)==ref['decision']
        poison=deepcopy(history)
        for tf in poison:
            for b in poison[tf]:
                if b['close_time_ms']>cut:
                    for k in ['open','high','low','close']:b[k]='FUTURE_NOT_READ'
        assert x.predict(cut,event,history=poison)==ref['decision']
        causal.append(dict(utc=ref['utc'],full_closed_prefix_equal=True,future_OHLC_poison_equal=True))
    expiry=x.predict(deadline,dict(price=bars[-1]['close'],observed_at_ms=deadline))
    assert expiry['action']=='wait' and not expiry['execution_signal'] and expiry['setup_expiry']['expired']
    assert x.calls==1840,x.calls
    util.util.assert_sources(x.code);util.util.assert_sources(x.sources)
    result=dict(schema='case38_reviewed_H1_direction_W_public_M1_replay_v1',all_checks_passed=True,
        scenario_id=38,model_sha256=util.util.W_SHA,observed_M1_opens=1800,actual_full_public_calls=x.calls,
        original_permission_ms=permission,original_deadline_ms=deadline,expected_derived_H1_known_at_ms=derived_known,
        author_source=x.author,review=x.reviews['hourly_direction_review']['38'],
        counts=dict(counts),guard_status_counts=dict(status_counts),signals=signals,first_signal=signals[0],
        no_SHORT_anywhere_in_30h=True,original0300veto_preserved=True,old1008SHORT_removed=True,
        all_187_old_raw_SHORT_observations_suppressed=True,independent_LONG_0709_preserved=True,
        no_NEW_LONG_from_WAIT=True,D1_counts_unchanged=dict(long=2,short=2),
        D1_fact_objects_and_vote_roster_exactly_unchanged_at_all_1800_points=True,
        learned_fields_equal_to_30_no_review_references_at_all_1800_points=True,
        learned_fields_compared=list(LEARNED_FIELDS),
        live_execution_trigger_not_assumed_constant_within_H1=True,
        full_old_E_result_equal_only_at_three_same_quote_controls=True,
        superseded_verifier_attempt='initial_attempts/model_trigger_reference_failure/diagnosis.json',
        model_references_by_cutoff={str(k):v for k,v in model_refs.items()},
        selected_observations=selected,changes=changes,no_new_review_controls=controls,
        M1_H1_aggregation_checks=aggregation,causal_checks=causal,expiry=describe(expiry),final_memory=memory,
        baseline_path=(BASE/'minute_report.json').relative_to(ROOT).as_posix(),
        baseline_reused_not_full_rerun=True,original_W_model_same=True,
        source_bound_H1_context_not_automatic_adhesion_or_retest_detection=True,
        derived_timing_is_not_a_manual_entry_time=True,
        H1_context_selection_not_new_D1_votes=True,
        signals_are_not_fills=True,automatic_order_execution_allowed=False,profitability_evaluated=False,
        production_state_model_labels_and_old_artifacts_modified=False,
        elapsed_seconds=time.monotonic()-started)
    save('minute_report.json',result)
    save('minute_verification.json',dict(all_checks_passed=True,public_calls=x.calls,minute_opens=1800,
        model_sha256=util.util.W_SHA,source_sha256=x.sources,code_sha256=x.code,
        historical_code_resolution=x.baseline_code_resolution,
        artifacts_sha256={n:sha(OUT/n) for n in ['minute_report.json','minute_quotes.jsonl.gz']},
        original30h_expiry=True,closed_prefix_future_poison_equal=True,no_new_review_controls=3,
        no_review_model_reference_cutoffs=30,D1_facts_votes_and_learned_fields_unchanged=True,
        learned_fields_compared=list(LEARNED_FIELDS),
        all187rawSHORTsuppressed=True,LONG0709preserved=True,no_entry_from_WAIT=True,
        identical_retry_suppressed=True))
    print(json.dumps(dict(complete=True,calls=x.calls,counts=dict(counts),report_sha256=sha(OUT/'minute_report.json'))),flush=True)


if __name__=='__main__':main()
