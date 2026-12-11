"""Actual1800M1 public replay after the author's exact H1-LP veto in38.

The baseline is S/approach38's published two-to-two loop. The new review
adds an H1 context annotation and rejects its exact SHORT confirmation;
D1 votes, model, original clock and independent LONG family stay intact.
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
E=OUT.parent
T=E.parent
S=T/'scenario_entry_resume_20261009/approach38'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
spec=importlib.util.spec_from_file_location('old_approach38_replay_utilities',S/'replay_minutes.py')
util=importlib.util.module_from_spec(spec);spec.loader.exec_module(util)
HOUR,DAY,MINUTE=util.HOUR,util.DAY,util.MINUTE
sha,utc,describe,check_decision=util.sha,util.utc,util.describe,util.check_decision


def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


class Inputs(util.ReplayInputs):
    def __init__(self):
        super().__init__()
        # The inherited input loader verifies original histories, unchangedW,
        # labels, all teacher sources, and Q/W historical baseline provenance.
        self.code[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
        state=self.load(E/'source_checkpoint/TRAINING_STATE.json')
        current={k:self.load(T/p) for k,p in state['current_context_review_inputs'].items()}
        assert current==self.reviews
        self.old_reviews=deepcopy(current)
        self.reviews=deepcopy(current)
        self.reviews['h1_false_breakout_review']=self.load(E/'h1_false_breakout_review_inputs.json')
        assert self.reviews['h1_false_breakout_review']['307']==current['h1_false_breakout_review']['307']
        assert set(self.reviews['h1_false_breakout_review'])=={'38','307'}
        item=self.reviews['h1_false_breakout_review']['38']
        self.record(ROOT/item['source_ref'],item['source_sha256'])
        self.author=self.load(E/'author_38_adhesion_resolution.json')
        assert self.author['interpretation']['D1_counts_remain']==dict(long=2,short=2)
        assert item['hourly_prerequisite']['direction']=='long'
        proof=self.load(S/'minute_verification.json');assert proof['all_checks_passed']
        for name,h in proof['artifacts_sha256'].items():self.record(S/name,h)
        self.baseline=self.load(S/'minute_report.json')
        assert self.baseline['source_bound_D1_counts']==dict(long=2,short=2)
        with gzip.open(self.record(S/'minute_quotes.jsonl.gz'),'rt',encoding='utf-8') as f:
            self.old_quotes=[json.loads(line) for line in f]
        assert len(self.old_quotes)==1800
        # Keep an explicit archival binding for each original production file.
        self.baseline_code_resolution=[]
        for rel,h in proof['code_sha256'].items():
            paths=[ROOT/rel]
            if rel.startswith('knowledge_bot/'):
                paths.extend([E/'source_code'/rel,T/'scenario_entry_resume_20261009/source_code'/rel])
            path=next((p for p in paths if p.is_file() and sha(p)==h),None)
            assert path is not None,('baseline_source_unresolved',rel,h)
            self.record(path,h)
            self.baseline_code_resolution.append(dict(original_path=rel,sha256=h,resolved_path=path.relative_to(ROOT).as_posix()))


def main():
    from knowledge_bot.scenario_entry_execution import consume_once
    x=Inputs();started=time.monotonic();c=x.cases[38]
    permission=c['signal_d1_open_time_ms']+DAY;deadline=permission+30*HOUR
    bars,aggregate=util.validate_minutes(x,38);history=x.history(38)
    controls=[]
    for offset in [180,429]:
        old=x.old_quotes[offset];at=old['at_ms'];price=old['actual_M1_open']
        raw=x.predict(at-at%HOUR,dict(price=price,observed_at_ms=at),previous=True)
        util.context_checks(raw)
        assert describe(raw)==old['after_approach38']['raw']
        controls.append(dict(utc=utc(at),price=price,action=raw['action'],full_compact_result_equal=True))
    assert [r['action'] for r in controls]==['short','long']
    print('38 no-new-veto controls: oldSHORT03 and oldLONG07:09 retained.',flush=True)
    memory=None;signals=[];counts=Counter();reasons=Counter();changes=[];selected={};veto_counts=Counter()
    with gzip.open(OUT/'minute_quotes.jsonl.gz','xt',encoding='utf-8') as f:
        for i,(bar,old) in enumerate(zip(bars,x.old_quotes)):
            at=bar['open_time_ms'];price=bar['open'];cut=at-at%HOUR
            assert (at,price)==(old['at_ms'],old['actual_M1_open'])
            raw=x.predict(cut,dict(price=price,observed_at_ms=at))
            check_decision(raw,c,cut,at);util.context_checks(raw)
            before=old['after_approach38'];consumed,memory=consume_once(raw,memory)
            now=dict(raw=describe(raw),consumed=describe(consumed))
            changed=(raw['action'],raw['execution_signal'])!=(before['raw']['action'],before['raw']['execution_signal'])
            consumed_changed=(consumed['action'],consumed['execution_signal'])!=(before['consumed']['action'],before['consumed']['execution_signal'])
            counts['raw_action_or_signal_changes']+=changed;counts['consumed_action_or_signal_changes']+=consumed_changed
            counts['raw_signals']+=raw['execution_signal'];counts['raw_SHORT_signals']+=raw['execution_signal'] and raw['action']=='short'
            counts['duplicates_suppressed']+=bool(consumed.get('duplicate_signal_suppressed'))
            reasons[raw['reason']]+=1
            veto=raw.get('reviewed_H1_LP_direction_veto') or {}
            veto_counts[str(veto.get('applied'))]+=1
            row=dict(at_ms=at,utc=utc(at),price=price,cutoff_ms=cut,before=before,after=now,
                     reviewed_H1_veto_applied=veto.get('applied'),H1_context=(veto.get('review') or {}).get('hourly_prerequisite'))
            if changed or consumed_changed:changes.append(row)
            if consumed['execution_signal']:
                signals.append(dict(at_ms=at,utc=utc(at),price=price,action=raw['action'],decision=raw))
                retry,again=consume_once(raw,deepcopy(memory));assert not retry['execution_signal'] and again==memory
                print(f'38 consumed{raw["action"]} {utc(at)} @{price}',flush=True)
            if i in [0,179,180,181,239,240,428,429,430,1080,1799]:
                selected[str(i)]=dict(at_ms=at,utc=utc(at),price=price,decision=raw)
            f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
            if (i+1)%100==0:
                elapsed=time.monotonic()-started
                print(f'38 newveto {i+1}/1800; elapsed{elapsed:.1f}s; ETA{elapsed/(i+1)*(1800-i-1):.1f}s',flush=True)
    assert selected['180']['decision']['action']=='wait' and not selected['180']['decision']['execution_signal']
    assert selected['180']['decision']['reviewed_H1_LP_direction_veto']['applied'] is True
    assert selected['180']['decision']['reviewed_H1_LP_direction_veto']['review']['hourly_prerequisite']['direction']=='long'
    assert selected['429']['decision']['action']=='long' and selected['429']['decision']['execution_signal']
    assert signals[0]['at_ms']==permission+429*MINUTE and signals[0]['price']==2810.88
    # Later opposite signals are evidence to report, not suppressed by a test
    # or converted into an invented all-day direction lock.
    causal=[]
    for key in ['180','429']:
        ref=selected[key];at=ref['at_ms'];cut=at-at%HOUR;event=dict(price=ref['price'],observed_at_ms=at)
        prefix={tf:[b for b in rows if b['close_time_ms']<=cut] for tf,rows in history.items()}
        assert x.predict(cut,event,history=prefix)==ref['decision']
        poisoned=deepcopy(history)
        for tf in poisoned:
            for b in poisoned[tf]:
                if b['close_time_ms']>cut:
                    for k in ['open','high','low','close']:b[k]='FUTURE_NOT_READ'
        assert x.predict(cut,event,history=poisoned)==ref['decision']
        causal.append(dict(utc=ref['utc'],full_closed_prefix_equal=True,future_OHLC_poison_equal=True))
    expiry=x.predict(deadline,dict(price=bars[-1]['close'],observed_at_ms=deadline))
    assert expiry['action']=='wait' and not expiry['execution_signal'] and expiry['setup_expiry']['expired']
    assert x.calls==1807,x.calls
    util.assert_sources(x.code);util.assert_sources(x.sources)
    report=dict(schema='case38_explicit_H1_no_reaction_veto_M1_v1',all_checks_passed=True,
        scenario_id=38,model_sha256=util.W_SHA,observed_M1_opens=1800,actual_full_public_calls=x.calls,
        original_permission_ms=permission,original_deadline_ms=deadline,
        author_source=x.author,D1_counts_unchanged=dict(long=2,short=2),
        H1_premise_not_added_to_D1_votes=True,no_immediate_LONG_from_H1_annotation=True,
        counts=dict(counts),reason_counts=dict(reasons),veto_counts=dict(veto_counts),signals=signals,
        first_signal=signals[0],raw_SHORT_signals_after_review=counts['raw_SHORT_signals'],
        no_SHORT_anywhere_in_30h=counts['raw_SHORT_signals']==0,
        first_LONG_preserved_at_0709=True,SHORT_0300_removed=True,
        no_new_review_controls=controls,selected_observations=selected,changes=changes,
        M1_H1_aggregation_checks=aggregate,causal_checks=causal,expiry=describe(expiry),final_memory=memory,
        baseline_path=(S/'minute_report.json').relative_to(ROOT).as_posix(),
        baseline_was_original_1800_M1_public_loop=True,new_1800_M1_loop_is_full_public_API=True,
        source_bound_context_not_an_automatic_adhesion_detector=True,
        general_all_day_H1_direction_lock_not_inferred=True,
        exact_fill_or_profitability_not_claimed=True,automatic_order_execution_allowed=False,
        original_labels_state_model_runtime_and_old_artifacts_unchanged=True,
        elapsed_seconds=time.monotonic()-started)
    write('minute_report.json',report)
    write('minute_verification.json',dict(all_checks_passed=True,public_calls=x.calls,minute_opens=1800,
        model_sha256=util.W_SHA,source_sha256=x.sources,code_sha256=x.code,
        historical_code_resolution=x.baseline_code_resolution,
        artifacts_sha256={n:sha(OUT/n) for n in ['minute_report.json','minute_quotes.jsonl.gz']},
        original_30h_expiry=True,future_poison_and_closed_prefix_equal=True,
        D1_counts=dict(long=2,short=2),SHORT_0300_removed=True,LONG_0709_preserved=True,
        no_new_review_controls=2,identical_retry_suppressed=True,
        raw_SHORT_signals_after_review=counts['raw_SHORT_signals']))
    print(json.dumps(dict(complete=True,calls=x.calls,counts=dict(counts),
        signals=[{k:s[k] for k in ['utc','price','action']} for s in signals],
        report_sha256=sha(OUT/'minute_report.json'))),flush=True)


if __name__=='__main__':main()
