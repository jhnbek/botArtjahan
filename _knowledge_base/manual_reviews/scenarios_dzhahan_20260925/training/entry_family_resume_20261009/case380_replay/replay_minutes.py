"""Full public W-model M1-open verifier for the reviewed380 entry family.

Run only after the parent installs and freezes the new public API. Baseline
is the immutable serialized S/case380 loop on the same1800 observed quotes.
No fake WAIT, model bypass, order, fill, profit model, or training edit.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time

OUT=Path(__file__).resolve().parent
E=OUT.parent
T=E.parent
C=T.parent
S=T/'scenario_entry_resume_20261009/case380'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
HOUR=3600000
DAY=86400000
MINUTE=60000
W_SHA='00f70deddf7b287e7993919d8bed2732e9972f0c9597f230f47d74fc8db4597c'
sources={}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def utc(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
def record(p,expected=None):
    value=sha(p)
    assert expected is None or value==expected,('source_SHA',str(p),value,expected)
    sources[p.relative_to(ROOT).as_posix()]=value
    return p
def load(p,expected=None):return json.loads(record(p,expected).read_text(encoding='utf-8'))
def save(name,data):
    with (OUT/name).open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def brief(raw):
    keys=('action','execution_signal','selected_setup','reason','predicted_direction',
          'chosen_direction','setup_cycle','duplicate_signal_suppressed','fill_confirmed')
    result={key:raw.get(key) for key in keys}
    result['D1_majority']=raw.get('prerequisite_majority')
    result['condition']=raw.get('execution_condition')
    readiness=raw.get('model_readiness',{})
    result['model_readiness']={k:readiness.get(k) for k in ('learned_action','probabilities','predicts_entry','predicts_entry_window_readiness','selected_setup','execution_signal')}
    result['automatic_chop_status']=raw.get('automatic_chop_atr',{}).get('status')
    result['setup_ready']=raw.get('setup_ready')
    result['execution_supported']=raw.get('execution_supported')
    return result


def verify_historical(proof):
    resolved=[]
    for group in ('source_sha256','code_sha256'):
        for rel,expected in proof[group].items():
            alternatives=[ROOT/rel]
            if rel.startswith('knowledge_bot/'):
                for stage in [E,T/'scenario_entry_resume_20261009',T/'paranormal_range18_20261008']:
                    alternatives.extend([stage/'source_code'/rel,stage/'source_checkpoint'/Path(rel).name])
            actual=next((p for p in alternatives if p.is_file() and sha(p)==expected),None)
            assert actual is not None,('missing_historical_SHA',rel,expected)
            record(actual,expected)
            resolved.append(dict(original_path=rel,expected_sha256=expected,
                resolved_path=actual.relative_to(ROOT).as_posix()))
    return resolved


def main():
    from knowledge_bot.active_scenario_model import predict_active_scenario,load_active_model
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.scenario_entry_execution import consume_once
    from knowledge_bot.scenario_author_atr import closed_author_atr
    from knowledge_bot.scenario_bybit_history import _hash
    started=time.monotonic()
    assert all(not (OUT/n).exists() for n in ['minute_report.json','minute_verification.json','minute_quotes.jsonl.gz'])
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    code[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
    historical=load(S/'verification.json');assert historical['all_checks_passed']
    resolution=verify_historical(historical)
    baseline=load(S/'report.json',historical['artifacts_sha256']['report.json'])
    assert baseline['observed_M1_opens']==1800 and baseline['counts']['raw_signals']==0
    assert baseline['model_sha256']==W_SHA
    with gzip.open(record(S/'quotes.jsonl.gz',historical['artifacts_sha256']['quotes.jsonl.gz']),'rt',encoding='utf-8') as f:
        old=[json.loads(line) for line in f]
    state=load(E/'source_checkpoint/TRAINING_STATE.json')
    manifest_path=record(T/'ACTIVE_SCENARIO_MODEL.json')
    manifest=load(manifest_path);assert manifest['model_sha256']==W_SHA
    record(ROOT/manifest['model_path'],W_SHA)
    model=load_active_model(manifest_path)
    assert model['feature_schema']=='joint_closed_context_author_ATR_003percent_v2'
    assert model['fitting_states']==427 and 260 not in model['fitted_scenario_ids']
    case=next(json.loads(line) for line in record(T/'market_v2/cases.jsonl').read_bytes().splitlines()
              if json.loads(line)['scenario_id']==380)
    assert (case['market_symbol'],case['market_category'])==('XLMUSDT','linear')
    histories={tf:load_case_history(C,case,tf) for tf in ('daily','hourly')}
    for tf in histories:record(C/case[f'source_{tf}_cache'],case[f'source_{tf}_cache_sha256'])
    labels=[json.loads(line) for line in record(T/state['latest_training_label_view']['path']).read_bytes().splitlines()]
    assert len(labels)==2433 and all(r['label']=='unlabelled' for r in labels if r['scenario_id']==260)
    rows=[r for r in labels if r['scenario_id']==380]
    bounds=rows[0]['snapshot']['sides']['long']['confirmation']['level_bounds']
    assert all(r['snapshot']['sides']['long']['confirmation']['level_bounds']==bounds for r in rows)
    mappings={key:load(T/path) for key,path in state['current_context_review_inputs'].items()}
    reviews={key:m.get('380') for key,m in mappings.items()}
    assert len(reviews)==7 and all(v is None for v in reviews.values())
    new_map=load(E/'entry_family_review_inputs.json')
    family=new_map['380'];assert family['entry_family']=='observed_one_H1_ATR_after_breakout'
    assert set(new_map)=={'74','380'}
    def review_sources(item):
        if isinstance(item,dict):
            if item.get('source_ref'):
                path=ROOT/item['source_ref']
                if not path.exists():path=C/item['source_ref']
                record(path,item['source_sha256'])
            for value in item.values():review_sources(value)
        elif isinstance(item,list):
            for value in item:review_sources(value)
    review_sources(mappings);review_sources(new_map)
    minutes=load(S/'minute_history.json');bars=minutes['bars']
    permission=case['signal_d1_open_time_ms']+DAY;deadline=permission+30*HOUR
    assert minutes['coverage_complete'] and not minutes['missing_ranges']
    assert (minutes['symbol'],minutes['category'],minutes['interval'])==('XLMUSDT','linear','1m')
    assert len(bars)==len(old)==1800
    assert [b['open_time_ms'] for b in bars]==list(range(permission,deadline,MINUTE))
    assert all(b['close_time_ms']==b['open_time_ms']+MINUTE and b['closed'] for b in bars)
    cached=load(ROOT/minutes['cache_path']);stored=cached.pop('cache_sha256')
    assert stored==_hash(cached)==minutes['source_cache_sha256']
    assert [{k:v for k,v in b.items() if k!='closed'} for b in bars]==cached['bars']
    h_by_open={b['open_time_ms']:b for b in histories['hourly']}
    aggregation=[]
    for at in range(permission,deadline,HOUR):
        chunk=bars[(at-permission)//MINUTE:(at-permission)//MINUTE+60]
        observed=(chunk[0]['open'],max(b['high'] for b in chunk),min(b['low'] for b in chunk),chunk[-1]['close'])
        expected=tuple(h_by_open[at][key] for key in ('open','high','low','close'))
        assert all(abs(a-b)<=1e-12 for a,b in zip(observed,expected))
        aggregation.append(dict(hour_open_ms=at,OHLC_equal=True))
    calls=0
    def predict(at,price,*,history=None,with_review=True):
        nonlocal calls
        data=histories if history is None else history
        raw=predict_active_scenario(data['daily'],data['hourly'],case['level'],at//HOUR*HOUR,
            case['signal_d1_open_time_ms'],manifest_path=manifest_path,level_bounds=bounds,
            price_event=dict(price=price,observed_at_ms=at),market_symbol=case['market_symbol'],
            market_category=case['market_category'],entry_family_review=family if with_review else None,**reviews)
        calls+=1
        assert raw['active_model']['model_sha256']==W_SHA and not raw['active_model']['legacy_fallback_used']
        assert raw['automatic_order_execution_allowed'] is False
        assert raw['setup_expiry']['deadline_ms']==deadline and raw['setup_expiry']['setup_known_at_ms']==permission
        assert raw['decision_time_ms']==at//HOUR*HOUR and raw['observed_at_ms']==at
        assert raw['prerequisite_majority']['counts']==dict(long=0,short=3)
        assert raw['prerequisite_majority']['chosen_direction']=='short'
        if raw['execution_signal']:
            assert at<deadline and raw['action']=='short'
            if raw['selected_setup']=='reviewed_explicit_entry_family':
                rule=raw['reviewed_entry_family']
                assert rule['threshold_met'] and rule['level_band_held']
                assert rule['closed_H1_ATR']['as_of_close_time_ms']==at//HOUR*HOUR
                assert not rule['ongoing_H1_extremes_used'] and not rule['prerequisite_votes_changed']
                assert not rule['model_probabilities_changed'] and not rule['expiry_clock_reset']
                assert not rule['prior_ATR_chop']['applies'] and not rule['prior_ATR_chop']['block_ATR_entry']
                assert raw['execution_condition']['current_price_piercing']['breakout_confirmed']
        return raw
    no_map=[]
    for offset in [0,19,60]:
        row=old[offset]
        raw=predict(row['at_ms'],row['price'],with_review=False)
        assert brief(raw)==row['raw'],('no_map_old_result_changed',offset)
        assert raw['action']=='wait' and not raw['execution_signal']
        no_map.append(dict(utc=row['utc'],price=row['price'],all_old_brief_fields_equal=True))
    print('No-map parity: three full public calls match old WAIT.',flush=True)
    memory=None;signals=[];counts=Counter();status_counts=Counter();selected={};changes=[];atr_cache={}
    selected_offsets={0,18,19,60,120,1799}
    with gzip.open(OUT/'minute_quotes.jsonl.gz','xt',encoding='utf-8') as f:
        for index,(bar,before) in enumerate(zip(bars,old)):
            at=bar['open_time_ms'];price=bar['open'];cut=at//HOUR*HOUR
            assert (at,price)==(before['at_ms'],before['price'])
            if cut not in atr_cache:atr_cache[cut]=closed_author_atr(histories['hourly'],cut,interval_ms=HOUR)
            raw=predict(at,price);consumed,memory=consume_once(raw,memory)
            assert raw['prerequisite_majority']==before['raw']['D1_majority']
            assert brief(raw)['model_readiness']==before['raw']['model_readiness']
            now=dict(raw=brief(raw),consumed=brief(consumed))
            raw_changed=(raw['action'],raw['execution_signal'])!=(before['raw']['action'],before['raw']['execution_signal'])
            emitted_changed=(consumed['action'],consumed['execution_signal'])!=(before['consumed']['action'],before['consumed']['execution_signal'])
            counts['raw_action_or_signal_changes']+=raw_changed;counts['consumed_action_or_signal_changes']+=emitted_changed
            counts['raw_signals']+=bool(raw['execution_signal']);counts['duplicates_suppressed']+=bool(consumed.get('duplicate_signal_suppressed'))
            status_counts[(raw.get('reviewed_entry_family')or{}).get('status','none')]+=1
            record_row=dict(at_ms=at,utc=utc(at),price=price,H1_cutoff_ms=cut,ATR=atr_cache[cut]['value'],
                SHORT_threshold=case['level']-atr_cache[cut]['value'],before=before,after=now)
            if raw_changed or emitted_changed:changes.append(dict(utc=utc(at),price=price,raw_changed=raw_changed,emitted_changed=emitted_changed))
            if consumed['execution_signal']:
                event=dict(at_ms=at,utc=utc(at),price=price,action=raw['action'],family=raw['reason'],decision=raw)
                signals.append(event)
                retry,memory2=consume_once(raw,deepcopy(memory))
                assert not retry['execution_signal'] and memory2==memory
                print(f'Consumed {raw["action"]} at{utc(at)} price{price}',flush=True)
            if index in selected_offsets:selected[str(index)]=dict(at_ms=at,utc=utc(at),price=price,decision=raw)
            f.write(json.dumps(record_row,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
            if (index+1)%100==0:
                elapsed=time.monotonic()-started
                print(f'380 newfamily {index+1}/1800; elapsed{elapsed:.1f}s; ETA{elapsed/(index+1)*(1800-index-1):.1f}s',flush=True)
    assert signals and signals[0]['at_ms']==permission+19*MINUTE and signals[0]['price']==0.24118
    assert selected['18']['decision']['execution_signal'] is False
    causal=[]
    for key in ['19','60']:
        ref=selected[key];cut=ref['at_ms']//HOUR*HOUR
        prefix={tf:[b for b in rows if b['close_time_ms']<=cut] for tf,rows in histories.items()}
        assert predict(ref['at_ms'],ref['price'],history=prefix)==ref['decision']
        poison=deepcopy(histories)
        for tf in poison:
            for b in poison[tf]:
                if b['close_time_ms']>cut:
                    for field in ('open','high','low','close'):b[field]='FUTURE_OHLC_NOT_READ'
        assert predict(ref['at_ms'],ref['price'],history=poison)==ref['decision']
        causal.append(dict(utc=ref['utc'],full_closed_prefix_equal=True,future_OHLC_poison_equal=True))
    expired=predict(deadline,bars[-1]['close'])
    assert expired['action']=='wait' and not expired['execution_signal'] and expired['setup_expiry']['expired']
    assert calls==1808,calls
    for rel,expected in {**sources,**code}.items():assert sha(ROOT/rel)==expected,('source_changed',rel)
    result=dict(schema='reviewed_entry_family380_W_public_M1_replay_v1',all_checks_passed=True,
        scenario_id=380,market_symbol=case['market_symbol'],market_category=case['market_category'],
        level=case['level'],level_bounds=bounds,model_sha256=W_SHA,
        observed_M1_opens=1800,actual_full_public_calls=calls,counts=dict(counts),status_counts=dict(status_counts),
        first_signal=signals[0],signals=signals,selected_observations=selected,changes=changes,
        first_signal_resolution='First sampled actualM1open, not first market tick or fill.',
        original_permission_ms=permission,original_deadline_ms=deadline,expiry=brief(expired),
        entry_family_review=family,current_context_reviews=reviews,
        baseline=dict(path=(S/'report.json').relative_to(ROOT).as_posix(),model_sha256=baseline['model_sha256'],
            original1800_calls_not_rerun=True,old_emitted_signals=0),
        no_map_old_WAIT_controls=no_map,causal_checks=causal,M1_H1_aggregation_checks=aggregation,
        known_H1_ATR_snapshots={str(k):v for k,v in atr_cache.items()},final_memory=memory,
        D1_votes_and_model_readiness_unchanged_at_all_1800_points=True,
        intended_family_scope='Source-reviewed breakout+observed1H1ATR, not D1body-break or positiveD1tie. Does not automatically select this family for new instruments.',
        preserved_controls=['original30h expiry','existing independent executions','opposite D1majority/author direction veto',
            'fullH1-zone/retest obligations','prior195 fullH1/zone obligations','riskyH1 veto','current quote and closed authorATR'],
        remaining_gap='Automatic family selection for unreviewed matching contexts remains unsupported. This fixes execution of the originally annotated380 family; it does not train a new family detector or establish profitability.',
        original_labels_not_rewritten=True,runtime_state_model_or_old_artifacts_modified=False,
        source_review_is_explicit_supervision_not_blind_detection=True,
        signals_are_not_fills=True,automatic_order_execution_allowed=False,profitability_evaluated=False,
        elapsed_seconds=time.monotonic()-started)
    save('minute_report.json',result)
    save('minute_verification.json',dict(all_checks_passed=True,public_calls=calls,minute_opens=1800,
        model_sha256=W_SHA,source_sha256=sources,code_sha256=code,historical_SHA_resolution=resolution,
        artifacts_sha256={n:sha(OUT/n) for n in ['minute_report.json','minute_quotes.jsonl.gz']},
        original_30h_expiry=True,closed_prefix_future_poison_equal=True,no_map_parity_controls=3,
        D1_votes_and_model_readiness_unchanged=True,identical_retry_suppressed=True,
        first_signal=dict(utc=signals[0]['utc'],price=signals[0]['price'],action=signals[0]['action'])))
    print(json.dumps(dict(complete=True,first=signals[0]['utc'],price=signals[0]['price'],
        calls=calls,counts=dict(counts),report_sha256=sha(OUT/'minute_report.json'))),flush=True)


if __name__=='__main__':main()
