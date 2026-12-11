"""Installed public74 boundary replay with causal probes and38 no-review control.

This script must be run only after the entry-family wrapper is installed.
No model/market cache/label/review/global state is modified.
"""
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time

OUT=Path(__file__).resolve().parent
E=OUT.parent
T=E.parent
ROOT=next(p for p in E.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
from knowledge_bot.active_scenario_model import predict_active_scenario,load_active_model
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_entry_execution import consume_once
from tests.corpus_fixture import load_prepared_cases

sources={}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(p,expected=None):
    actual=sha(p)
    assert expected is None or actual==expected,(str(p),expected,actual)
    sources[p.relative_to(ROOT).as_posix()]=actual
    return p
def read(p):return json.loads(record(p).read_text(encoding='utf-8'))
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def utc(at):return datetime.fromtimestamp(at/1000,timezone.utc).isoformat()
def small(x):
    return {k:x.get(k) for k in ('action','reason','selected_setup','execution_signal',
        'setup_cycle','decision_time_ms','observed_at_ms','duplicate_signal_suppressed')}


def main():
    began=time.perf_counter()
    assert 'entry_family_review' in inspect.signature(predict_active_scenario).parameters,'new_wrapper_not_installed'
    record(Path(__file__))
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    state=read(E/'source_checkpoint/TRAINING_STATE.json')
    manifest_path=E/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json'
    manifest=read(manifest_path)
    assert manifest['model_sha256']=='00f70deddf7b287e7993919d8bed2732e9972f0c9597f230f47d74fc8db4597c'
    record(ROOT/manifest['model_path'],manifest['model_sha256'])
    reviews={key:read(T/value) for key,value in state['current_context_review_inputs'].items()}
    family=read(E/'entry_family_review_inputs.json')
    assert family['74']==read(E/'case74/review_inputs.json')['74']
    for mapping in [*reviews.values(),family]:
        for review in mapping.values():
            for child in review.get('reviews',[review]):
                source=ROOT/child['source_ref']
                if not source.is_file():source=COLLECTION/child['source_ref']
                record(source,child['source_sha256'])
    prepared,_,provenance=load_prepared_cases(COLLECTION)
    record(T/'market_v2/cases.jsonl',provenance['cases_sha256'])
    cases={c['scenario_id']:c for c in prepared}
    label_path=record(T/state['latest_training_label_view']['path'])
    labels=[json.loads(line) for line in label_path.read_bytes().splitlines()]
    selected={}
    for sid in (74,38):
        case=cases[sid]
        data={tf:load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly')}
        for tf in data:record(COLLECTION/case[f'source_{tf}_cache'],case[f'source_{tf}_cache_sha256'])
        bound=next(r for r in labels if r['scenario_id']==sid)['snapshot']['sides']['long']['confirmation']['level_bounds']
        kwargs=dict(level_bounds=bound,market_symbol=case['market_symbol'],market_category=case['market_category'],
            **{key:mapping.get(str(sid)) for key,mapping in reviews.items()})
        selected[sid]=(case,data,kwargs)
    call_count=0

    def public(sid,cutoff,price,at=None,*,with_review=True,data_override=None):
        nonlocal call_count
        case,data,kwargs=selected[sid]
        if data_override is not None:data=data_override
        event=dict(price=price,observed_at_ms=cutoff if at is None else at)
        raw=predict_active_scenario(data['daily'],data['hourly'],case['level'],cutoff,
            case['signal_d1_open_time_ms'],manifest_path=manifest_path,price_event=event,
            entry_family_review=family.get(str(sid)) if with_review else None,**kwargs)
        call_count+=1
        assert raw['active_model']['model_sha256']==manifest['model_sha256']
        assert raw['active_model']['legacy_fallback_used'] is False
        assert raw['research_only'] is True and raw['automatic_order_execution_allowed'] is False
        permission=case['signal_d1_open_time_ms']+DAY
        assert raw['setup_expiry']['setup_known_at_ms']==permission
        assert raw['setup_expiry']['deadline_ms']==permission+30*HOUR
        return raw

    case,data,kwargs=selected[74]
    known=case['signal_d1_open_time_ms']+DAY
    byclose={b['close_time_ms']:b for b in data['hourly']}
    memory=None;rows=[];full_outputs=[];raw_signals=[];signals=[];raw_at={};duplicate=None
    for hour in range(31):
        cutoff=known+hour*HOUR
        price=byclose[cutoff]['close']
        raw=public(74,cutoff,price)
        emitted,memory=consume_once(raw,memory)
        raw_at[hour]=raw
        row=dict(hour_offset=hour,at_ms=cutoff,at_UTC=utc(cutoff),price=price,
            observation='actual_closed_H1_close_not_intrabar_fill',raw=small(raw),consumed=small(emitted))
        rows.append(row);full_outputs.append(raw)
        if raw['execution_signal']:raw_signals.append(row)
        if emitted['execution_signal']:signals.append(row)
        if hour<4:assert raw['execution_signal'] is False
        if hour==4:
            assert raw['action']=='long' and raw['reason']=='closed_H1_body_breakout'
            assert emitted['execution_signal'] is True
            again,_=consume_once(raw,deepcopy(memory))
            assert again['action']=='wait' and again['duplicate_signal_suppressed'] is True
            duplicate=small(again)
        if hour==5:
            assert emitted['execution_signal'] is False
        if hour==30:
            assert raw['setup_expiry']['active'] is False and raw['action']=='wait'
    assert [(r['hour_offset'],r['consumed']['action']) for r in signals]==[(4,'long')]
    probes={}
    price=byclose[known+4*HOUR]['close']
    late=public(74,known+4*HOUR,price,known+4*HOUR+60_000)
    assert late['execution_signal'] is False and late['action']=='wait'
    probes['04_01_cannot_redeem_old_body_close']=late
    prefix={tf:[b for b in bars if b['close_time_ms']<=known+4*HOUR] for tf,bars in data.items()}
    prefixed=public(74,known+4*HOUR,price,data_override=prefix)
    assert prefixed==raw_at[4]
    probes['closed_prefix04_exact_equal']=True
    for hour in (3,4):
        cutoff=known+hour*HOUR
        poison=deepcopy(data)
        for bars in poison.values():
            for bar in bars:
                if bar['close_time_ms']>cutoff:
                    bar.update(open=float('nan'),high=-1.,low=999999.,close='future')
        poisoned=public(74,cutoff,byclose[cutoff]['close'],data_override=poison)
        assert poisoned==raw_at[hour]
        probes[f'future_OHLC_poison_{hour:02d}_exact_equal']=True
    without=public(74,known+4*HOUR,price,with_review=False)
    assert without['action']=='wait' and without['reason']=='learned_wait'
    assert without['model_readiness']==raw_at[4]['model_readiness']
    assert without['daily_prerequisite_ledger']==raw_at[4]['daily_prerequisite_ledger']
    probes['74_no_review_WAIT_and_model_ledger_unchanged']=without
    case38,data38,args38=selected[38]
    known38=case38['signal_d1_open_time_ms']+DAY
    price38=next(b['close'] for b in data38['hourly'] if b['close_time_ms']==known38)
    raw38=public(38,known38,price38,with_review=False)
    assert raw38['prerequisite_majority']['counts']==dict(long=2,short=2)
    assert 'reviewed_entry_family' not in raw38
    archive=record(E/'source_code/knowledge_bot/scenario_author_daily_atr.py')
    spec=importlib.util.spec_from_file_location('knowledge_bot._pre_family_author_wrapper',archive)
    previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
    old38=previous.predict_with_author_daily_atr(data38['daily'],data38['hourly'],case38['level'],known38,
        case38['signal_d1_open_time_ms'],load_active_model(manifest_path),price_event=dict(price=price38,observed_at_ms=known38),**args38)
    assert old38=={key:value for key,value in raw38.items() if key!='active_model'}
    probes['38_no_review_exact_archived_wrapper_parity']=dict(counts=raw38['prerequisite_majority']['counts'],
        prediction=small(raw38),exact_non_active_model_metadata_equal=True,
        comparison_scope='Archived before-family wrapper with the same frozen current dependencies and W weights; no synthetic base or feature cache.')
    for name,digest in {**sources,**code}.items():assert sha(ROOT/name)==digest,('changed',name)
    write('public_H1_rows.json',rows)
    write('public_H1_full_outputs.json',full_outputs)
    write('public_causal_probes.json',probes)
    write('public_summary.json',dict(schema='independent_case74_installed_public_boundary_replay_v1',
        all_checks_passed=True,actual_public_calls=call_count,H1_boundary_calls=31,
        model_sha256=manifest['model_sha256'],review_sha256=sha(E/'case74/review_inputs.json'),
        first_raw_signal=raw_signals[0],raw_signals=raw_signals,
        first_consumed_signal=signals[0],consumed_signals=signals,duplicate04=duplicate,
        original_expiry_offset_hours=30,expiry_control_passed=True,
        next05_old_raw_signal_cannot_duplicate_first04=True,
        no_future_data_used_as_price_event=True,signals_are_not_fills=True,
        no_M1_first_entry_search=True,models_labels_state_runtime_modified=False,
        no_review38_counts=dict(long=2,short=2),no_review38_exact_archived_wrapper_parity=True,
        old_wrapper_comparison_calls=1,elapsed_seconds=time.perf_counter()-began))
    artifacts={p.name:sha(p) for p in OUT.glob('*.json')}
    write('public_verification.json',dict(all_checks_passed=True,actual_public_calls=call_count,
        source_sha256=sources,code_sha256=code,artifact_sha256=artifacts,
        runtime_source_changes=[],model_sha256=manifest['model_sha256']))
    print(json.dumps(dict(all_checks_passed=True,public_calls=call_count,
        first_signal_UTC=signals[0]['at_UTC'],summary_sha256=sha(OUT/'public_summary.json'))))


if __name__=='__main__':main()
