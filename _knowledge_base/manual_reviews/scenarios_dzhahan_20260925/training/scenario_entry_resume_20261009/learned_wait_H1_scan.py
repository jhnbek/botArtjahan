"""Scan original 30h H1-close grid for the26 positive learned-WAIT labels.

Actual current public executor, current source-bound reviews, fixed W weights.
This is a sparse closed-H1 observation scan, not an intrabar/fill backtest.
"""
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import time

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
W=T/'paranormal_range18_20261008'
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.prepare_market_training import DAY,HOUR

sources={}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def record(path,expected=None):
    actual=sha(path)
    assert expected is None or actual==expected,(str(path),actual,expected)
    sources[path.relative_to(ROOT).as_posix()]=actual
    return path
def read(path):return json.loads(record(path).read_text(encoding='utf8'))
def rows(path):return [json.loads(line) for line in record(path).read_bytes().splitlines()]
def write(name,value):
    with (OUT/name).open('x',encoding='utf8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def utc(at):return datetime.fromtimestamp(at/1000,timezone.utc).isoformat()
def small(raw):
    keys=('action','execution_signal','predicted_direction','chosen_direction','selected_setup','reason',
          'setup_cycle','setup_expiry','duplicate_signal_suppressed')
    result={k:raw.get(k) for k in keys}
    result['D1_counts']=(raw.get('prerequisite_majority') or {}).get('counts')
    result['automatic_chop_status']=(raw.get('automatic_chop_atr') or {}).get('status')
    result['automatic_confirmation_policy']=(raw.get('automatic_confirmation_zone_selection') or {}).get('selected_policy')
    return result


def main():
    began=time.perf_counter()
    record(Path(__file__))
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    state=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    manifest_path=OUT/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json'
    manifest=read(manifest_path)
    assert manifest['model_sha256']=='00f70deddf7b287e7993919d8bed2732e9972f0c9597f230f47d74fc8db4597c'
    record(ROOT/manifest['model_path'],manifest['model_sha256'])
    baseline_proof=read(W/'PN_verification.json')
    baseline=read(record(W/'PN_boundary_predictions.json',baseline_proof['outputs_sha256']['PN_boundary_predictions.json']))
    chosen=[r for r in baseline if r['label'] in ('long','short') and r['current']['reason']=='learned_wait']
    ids=[r['scenario_id'] for r in chosen]
    assert len(chosen)==len(set(ids))==26 and 260 not in ids
    labels={(r['scenario_id'],r['cutoff_ms']):r for r in rows(T/state['latest_training_label_view']['path'])}
    assert all(v['label']=='unlabelled' for (sid,_),v in labels.items() if sid==260)
    prepared,_,provenance=load_prepared_cases(COLLECTION,feature_code_root=W/'source_code/knowledge_bot')
    cases={c['scenario_id']:c for c in prepared}
    record(T/'market_v2/cases.jsonl',provenance['cases_sha256'])
    for name,digest in provenance['feature_code_sha256'].items():record(W/'source_code/knowledge_bot'/name,digest)
    record(W/'source_code/knowledge_bot/prepare_market_training.py',provenance['preparation_sha256'])
    visual={r['scenario_id']:r for r in rows(COLLECTION/'visual_analysis/scenario_analysis.jsonl')}
    reviews={k:read(T/name) for k,name in state['current_context_review_inputs'].items()}
    assert set(reviews['daily_direction_review'])=={'307'}
    for mapping in reviews.values():
        for review in mapping.values():
            if review.get('source_ref'):
                path=ROOT/review['source_ref']
                if not path.is_file():path=COLLECTION/review['source_ref']
                record(path,review['source_sha256'])
    observations=[];summaries=[];raw_at_labels={};status_counts=Counter();total_calls=0
    for index,old in enumerate(chosen):
        sid=old['scenario_id'];case=cases[sid];label=labels[sid,old['cutoff_ms']]
        assert label['label']==old['label'] and label['split']==old['split']
        history={tf:load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly')}
        for tf in history:record(COLLECTION/case[f'source_{tf}_cache'],case[f'source_{tf}_cache_sha256'])
        for path,digest in case['source_images_sha256'].items():record(COLLECTION/path,digest)
        anchor_path=COLLECTION/case['source_review_file']
        if anchor_path.suffix=='.jsonl':
            anchor=next(r for r in rows(anchor_path) if r['scenario_id']==sid)
        else:
            scope=read(anchor_path)
            override=scope['entry_overrides'][str(sid)]
            anchor=dict(scenario_id=sid,entry_override=override,
                decision_timing=case['entry_resolution'],
                source_kind='author_entry_override_resolved_against_market_history',
                approximate_decision=not bool(case.get('author_exact_execution_hour_verified')))
            source=override.get('source')
            if isinstance(source,str) and (COLLECTION/source).is_file():record(COLLECTION/source)
        start=case['signal_d1_open_time_ms']+DAY;end=start+30*HOUR
        hourly={b['close_time_ms']:b for b in history['hourly']}
        memory=None;raw_signals=[];consumed_signals=[];reason_counts=Counter();case_observations=[]
        for at in range(start,end+HOUR,HOUR):
            bar=hourly[at];price=bar['close']
            raw=predict_active_scenario(history['daily'],history['hourly'],case['level'],at,
                case['signal_d1_open_time_ms'],manifest_path=manifest_path,
                level_bounds=label['snapshot']['sides']['long']['confirmation']['level_bounds'],
                price_event=dict(price=price,observed_at_ms=at),
                market_symbol=case['market_symbol'],market_category=case['market_category'],
                **{k:mapping.get(str(sid)) for k,mapping in reviews.items()})
            total_calls+=1
            assert raw['active_model']['model_sha256']==manifest['model_sha256']
            assert raw['active_model']['legacy_fallback_used'] is False
            assert raw['observed_at_ms']==raw['decision_time_ms']==at
            expiry=raw['setup_expiry']
            assert expiry['setup_known_at_ms']==start and expiry['deadline_ms']==end
            assert raw['automatic_order_execution_allowed'] is False and raw['research_only'] is True
            if at==end:assert not expiry['active'] and not raw['execution_signal'] and raw['action']=='wait'
            emitted,memory=consume_once(raw,memory)
            info=dict(at_ms=at,utc=utc(at),hour_offset=(at-start)//HOUR,price=price,
                quote_kind='actual_closed_H1_close',action=raw['action'],selected_setup=raw['selected_setup'],
                reason=raw['reason'],setup_cycle=raw['setup_cycle'])
            if raw['execution_signal']:raw_signals.append(info)
            if emitted['execution_signal']:consumed_signals.append(info)
            reason_counts[raw['reason']]+=1
            row=dict(scenario_id=sid,**info,raw=small(raw),consumed=small(emitted))
            case_observations.append(row);observations.append(row)
            if at==label['cutoff_ms']:
                assert price==label['snapshot']['last_closed_price'],(sid,'label_quote_mismatch')
                assert all(raw.get(k)==old['current'].get(k) for k in ('action','execution_signal','reason','selected_setup'))
                raw_at_labels[str(sid)]=raw
        same=next((r for r in raw_signals if r['action']==label['label']),None)
        at=label['cutoff_ms']
        relation=('no_same_direction_signal_on_closed_H1_grid' if same is None else
                  'same_direction_signal_before_label_point' if same['at_ms']<at else
                  'same_direction_signal_at_label_point' if same['at_ms']==at else
                  'same_direction_signal_after_label_point')
        status_counts[relation]+=1
        summaries.append(dict(scenario_id=sid,symbol=case['market_symbol'],split=label['split'],level=case['level'],
            label=label['label'],label_cutoff_ms=at,label_cutoff_utc=utc(at),
            signal_daily_open_ms=case['signal_d1_open_time_ms'],original_start_ms=start,original_deadline_ms=end,
            entry_resolution=case['entry_resolution'],case_decision_time_ms=case['decision_time_ms'],
            approximate_decision=anchor.get('approximate_decision'),decision_timing=anchor.get('decision_timing'),
            entry_variant=anchor.get('entry_variant'),author_exact_execution_hour_verified=case.get('author_exact_execution_hour_verified'),
            annotation_anchor_review=anchor,
            tentative_annotation_hour=dict(start_ms=case['decision_time_ms'],end_ms_exclusive=case['decision_time_ms']+HOUR,
                convention='pre_hour_proxy window only; not a verified exact execution interval')
                if case['entry_resolution']=='pre_hour_proxy_not_exact_intrabar_entry' else None,
            raw_first_chronological_signal=raw_signals[0] if raw_signals else None,
            consumed_first_chronological_signal=consumed_signals[0] if consumed_signals else None,
            first_raw_signal_per_side={side:next((r for r in raw_signals if r['action']==side),None) for side in ('long','short')},
            first_consumed_signal_per_side={side:next((r for r in consumed_signals if r['action']==side),None) for side in ('long','short')},
            raw_signals=raw_signals,consumed_signals=consumed_signals,reason_counts=dict(reason_counts),
            first_same_direction_relation=relation,
            first_same_direction_offset_from_label_hours=(same['at_ms']-at)/HOUR if same else None,
            sparse_scan_proves_missed_trade=False,opposite_signals_require_source_context_review=True,
            source_caption_transcription={k:visual[sid].get(k) for k in ('daily_pattern','hourly_entry','annotations','ambiguity')},
            caption_source_kind='stored_assistant_visual_transcription; candidate original images require fresh inspection',
            source_images_sha256=case['source_images_sha256']))
        print(f'H1 scan {index+1}/26 case{sid} first={raw_signals[0] if raw_signals else None}; {relation}; elapsed{time.perf_counter()-began:.1f}s',flush=True)
    assert total_calls==806 and len(raw_at_labels)==26
    for name,digest in {**sources,**code}.items():assert sha(ROOT/name)==digest,('source_changed',name)
    write('learned_wait_H1_observations.json',observations)
    write('learned_wait_H1_target_outputs.json',raw_at_labels)
    report=dict(schema='positive_learned_wait_original_30h_closed_H1_scan_v1',all_checks_passed=True,
        model_sha256=manifest['model_sha256'],cases=26,selected_scenario_ids=ids,public_calls=806,
        grid='H1 close quotes at offsets0..29h; offset30 is expiry control only',
        current_reviews_preserved=True,supervision_excluded260_not_scored=True,
        no_future_M1_or_H1_high_low_used_as_price_event=True,signals_are_not_fills=True,
        latest_positive_label_actions_reproduced=True,status_counts=dict(status_counts),results=summaries,
        elapsed_seconds=time.perf_counter()-began,
        limitations=['No same-direction H1-close signal does not prove an intrabar missed entry.',
            'Earlier valid entry is not automatically premature relative to an approximate annotation/repeat-entry proxy.',
            'First chronological event and first event per side are reported separately; consume_once suppresses same-side cycle repeats.',
            'No model, label, historical artifact, rule or order was modified. Profitability not evaluated.'])
    write('learned_wait_H1_report.json',report)
    write('learned_wait_H1_verification.json',dict(all_checks_passed=True,code_sha256=code,source_sha256=sources,
        artifact_sha256={n:sha(OUT/n) for n in ('learned_wait_H1_observations.json','learned_wait_H1_target_outputs.json','learned_wait_H1_report.json')},
        model_sha256=manifest['model_sha256'],actual_public_calls=806,unique_scenarios=26,expiry_controls=26,
        source_changes_during_replay=[],source_H1_close_at_label_equal_to_frozen_snapshot=True))
    print(json.dumps(dict(complete=True,cases=26,public_calls=806,status_counts=dict(status_counts),
        report_sha256=sha(OUT/'learned_wait_H1_report.json'))),flush=True)


if __name__=='__main__':main()
