"""Read-only case380 public-API replay on actual M1 opens, original30h clock."""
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
T=OUT.parent.parent
C=T.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.scenario_author_atr import closed_author_atr

HOUR=3600000
DAY=86400000
MINUTE=60000
sources={}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def utc(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
def load(p):
    sources[p.relative_to(ROOT).as_posix()]=sha(p)
    return json.loads(p.read_text(encoding='utf8'))
def save(name,data):
    with (OUT/name).open('x',encoding='utf8') as f:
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


def main():
    started=time.monotonic()
    for name in ('report.json','verification.json','quotes.jsonl.gz'):
        assert not (OUT/name).exists(),name
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    code[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
    state=load(OUT.parent/'source_checkpoint/TRAINING_STATE.json')
    manifest=load(T/'ACTIVE_SCENARIO_MODEL.json')
    assert manifest['model_path']==(T/'paranormal_range18_20261008/model.json').relative_to(ROOT).as_posix()
    assert sha(ROOT/manifest['model_path'])==manifest['model_sha256']
    load(ROOT/manifest['model_path'])
    cases=[json.loads(line) for line in (T/'market_v2/cases.jsonl').read_bytes().splitlines()]
    sources[(T/'market_v2/cases.jsonl').relative_to(ROOT).as_posix()]=sha(T/'market_v2/cases.jsonl')
    case=next(row for row in cases if row['scenario_id']==380)
    assert (case['market_symbol'],case['market_category'])==('XLMUSDT','linear')
    histories={tf:load_case_history(C,case,tf) for tf in ('daily','hourly')}
    for tf in histories:
        path=C/case[f'source_{tf}_cache'];assert sha(path)==case[f'source_{tf}_cache_sha256'];load(path)
    labels_path=T/state['latest_training_label_view']['path']
    sources[labels_path.relative_to(ROOT).as_posix()]=sha(labels_path)
    labelled=[json.loads(line) for line in labels_path.read_bytes().splitlines()]
    rows=[r for r in labelled if r['scenario_id']==380]
    bounds=rows[0]['snapshot']['sides']['long']['confirmation']['level_bounds']
    assert all(row['snapshot']['sides']['long']['confirmation']['level_bounds']==bounds for row in rows)
    reviews={key:load(T/path).get('380') for key,path in state['current_context_review_inputs'].items()}
    for review in reviews.values():
        if review and review.get('source_ref'):
            path=ROOT/review['source_ref']
            if not path.exists():path=C/review['source_ref']
            assert sha(path)==review['source_sha256'];load(path)
    minutes=load(OUT/'minute_history.json');bars=minutes['bars']
    permission=case['signal_d1_open_time_ms']+DAY;deadline=permission+30*HOUR
    assert minutes['coverage_complete'] and not minutes['missing_ranges']
    assert (minutes['symbol'],minutes['category'],minutes['interval'])==('XLMUSDT','linear','1m')
    assert len(bars)==1800 and [b['open_time_ms'] for b in bars]==list(range(permission,deadline,MINUTE))
    assert all(b['close_time_ms']==b['open_time_ms']+MINUTE for b in bars)
    cache_path=ROOT/minutes['cache_path'];cached=load(cache_path)
    from knowledge_bot.scenario_bybit_history import _hash
    stored=cached.pop('cache_sha256');assert stored==_hash(cached)==minutes['source_cache_sha256']
    assert [{k:v for k,v in b.items() if k!='closed'} for b in bars]==cached['bars']
    h_by_open={b['open_time_ms']:b for b in histories['hourly']}
    aggregation=[]
    for at in range(permission,deadline,HOUR):
        group=bars[(at-permission)//MINUTE:(at-permission)//MINUTE+60]
        h=h_by_open[at]
        observed=(group[0]['open'],max(b['high'] for b in group),min(b['low'] for b in group),group[-1]['close'])
        expected=tuple(h[key] for key in ('open','high','low','close'))
        assert all(abs(a-b)<=1e-9 for a,b in zip(observed,expected)),(at,observed,expected)
        aggregation.append(dict(hour_open_ms=at,OHLC_equal=True))
    def predict(at,price,history=None):
        data=histories if history is None else history
        result=predict_active_scenario(data['daily'],data['hourly'],case['level'],at//HOUR*HOUR,
            case['signal_d1_open_time_ms'],level_bounds=bounds,price_event=dict(price=price,observed_at_ms=at),
            market_symbol=case['market_symbol'],market_category=case['market_category'],**reviews)
        assert result['active_model']['model_sha256']==manifest['model_sha256']
        assert result['automatic_order_execution_allowed'] is False
        assert result['setup_expiry']['deadline_ms']==deadline
        return result
    memory=None;signals=[];raw_signals=[];selected=[];counts=Counter();first=None;previous=None
    threshold_first=None;first_1m_range=None;atr_cache={}
    with gzip.open(OUT/'quotes.jsonl.gz','xt',encoding='utf8') as quotes:
        for index,bar in enumerate(bars):
            at=bar['open_time_ms'];price=bar['open'];cutoff=at//HOUR*HOUR
            if cutoff not in atr_cache:atr_cache[cutoff]=closed_author_atr(histories['hourly'],cutoff,interval_ms=HOUR)
            atr=atr_cache[cutoff]['value'];threshold=case['level']-atr
            raw=predict(at,price);consumed,memory=consume_once(raw,memory)
            counts['public_calls']+=1;counts['raw_signals']+=bool(raw['execution_signal'])
            counts['duplicate_suppressed']+=bool(consumed.get('duplicate_signal_suppressed'))
            record=dict(at_ms=at,utc=utc(at),price=price,H1_cutoff_ms=cutoff,ATR=atr,SHORT_threshold=threshold,
                        raw=brief(raw),consumed=brief(consumed))
            if threshold_first is None and price<=threshold:
                threshold_first=record
                save('first_threshold_full_output.json',raw)
            if first_1m_range is None and bar['low']<=threshold:
                first_1m_range=dict(open_ms=at,close_ms=at+MINUTE,low=bar['low'],threshold=threshold,
                    interpretation='Retrospective closed-M1 range reached the threshold; no intraminute order/path/fill claimed.')
            if raw['execution_signal']:raw_signals.append(dict(at_ms=at,utc=utc(at),price=price,action=raw['action'],setup=raw['selected_setup']))
            if consumed['execution_signal']:
                signals.append(record)
                if first is None:
                    first=record
                    selected.extend([p for p in (previous,record) if p is not None])
                    save('first_signal_full_output.json',raw)
            if at in (permission,permission+HOUR,permission+2*HOUR):
                selected.append(record)
                save(f'boundary_{(at-permission)//HOUR}_full_output.json',raw)
            quotes.write(json.dumps(record,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
            previous=record
            if (index+1)%300==0:print(f'380 M1 {index+1}/1800 first={None if first is None else first["utc"]}',flush=True)
    expired=predict(deadline,bars[-1]['close']);counts['public_calls']+=1
    assert expired['action']=='wait' and expired['execution_signal'] is False and expired['setup_expiry']['expired']
    check=first or threshold_first or selected[0];at=check['at_ms'];cutoff=at//HOUR*HOUR
    reference=predict(at,check['price']);counts['public_calls']+=1
    prefix={tf:[b for b in history if b['close_time_ms']<=cutoff] for tf,history in histories.items()}
    assert predict(at,check['price'],prefix)==reference;counts['public_calls']+=1
    poisoned=deepcopy(histories)
    for tf in poisoned:
        for b in poisoned[tf]:
            if b['close_time_ms']>cutoff:
                for key in ('open','high','low','close'):b[key]=float('nan')
    assert predict(at,check['price'],poisoned)==reference;counts['public_calls']+=1
    for path,value in {**sources,**code}.items():assert sha(ROOT/path)==value,('source_changed',path)
    result=dict(schema='current_W_case380_causal_M1_open_replay_v1',all_checks_passed=True,
        scenario_id=380,market_symbol=case['market_symbol'],market_category=case['market_category'],level=case['level'],level_bounds=bounds,
        model_sha256=manifest['model_sha256'],review_inputs=reviews,
        window=dict(start_ms=permission,start_utc=utc(permission),end_exclusive_ms=deadline,end_exclusive_utc=utc(deadline)),
        observed_M1_opens=1800,counts=dict(counts),first_chronological_signal=first,signals=signals,
        raw_signals=raw_signals,selected_observations=selected,first_observed_SHORT_threshold_quote=threshold_first,
        first_retrospective_M1_range_threshold=first_1m_range,final_memory=memory,expiry=brief(expired),
        original30h_expiry_verified=True,full_future_OHLC_poison_and_prefix_equality=True,
        M1_H1_aggregation=aggregation,known_H1_ATR_snapshots={str(k):v for k,v in atr_cache.items()},
        no_runtime_labels_tests_state_or_model_edits=True,signals_are_not_fills=True,
        profitability_evaluated=False,first_exact_tick_claimed=False,previous_validation_case_not_blind=True,
        elapsed_seconds=time.monotonic()-started)
    save('report.json',result)
    save('verification.json',dict(all_checks_passed=True,source_sha256=sources,code_sha256=code,
        artifacts_sha256={name:sha(OUT/name) for name in ('report.json','quotes.jsonl.gz')},
        public_calls=counts['public_calls'],M1_opens=1800,raw_signals=len(raw_signals),emitted_signals=len(signals)))
    print(json.dumps(dict(completed=True,first=None if first is None else {k:first[k] for k in ('utc','price')},
        signals=len(signals),counts=dict(counts)),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
