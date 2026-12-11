"""Measure all LP contexts; a broad chop match is not trading permission."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent; T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR,closed_prefix
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger,AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_breakout_state import replay_breakout_state
from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
from knowledge_bot.scenario_lp_response_trace import trace_lp_response
from knowledge_bot.active_scenario_model import predict_active_scenario

SOURCES={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(p):
    p=Path(p).resolve();assert p.is_relative_to(ROOT)
    SOURCES[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(record(p).read_text(encoding='utf8'))
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def write(name,value):
    with (OUT/name).open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)


def main():
    checkpoint=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    for name,expected in checkpoint['artifacts_sha256'].items():
        p=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
        assert sha(p)==expected,name
    for name,expected in checkpoint['latest_continuation_code_sha256'].items():
        assert sha(ROOT/name)==expected,name
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    maps={k:read(T/v) for k,v in checkpoint['current_context_review_inputs'].items()}
    for mapping in maps.values():
        for review in mapping.values():
            if review.get('source_ref'):
                source=ROOT/review['source_ref']
                if not source.exists():source=COLLECTION/review['source_ref']
                assert sha(record(source))==review['source_sha256']
    label_path=record(T/'d1_tie260_quarantine_20261008/training_states.jsonl')
    labels=[json.loads(line) for line in label_path.read_bytes().splitlines()]
    bounds={r['scenario_id']:r['snapshot']['sides']['long']['confirmation']['level_bounds'] for r in labels}
    records=[];all_states=0
    for c in load_prepared_cases(COLLECTION)[0]:
        sid=c['scenario_id'];permission=c['signal_d1_open_time_ms']+DAY;level=c['level']
        hist={tf:load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')}
        for tf in hist:
            assert sha(record(COLLECTION/c['source_'+tf+'_cache']))==c['source_'+tf+'_cache_sha256']
        d,h=hist['daily'],hist['hourly']
        kwargs={k:v.get(str(sid)) for k,v in maps.items()}
        ledger=build_daily_prerequisite_ledger(d,level,permission,c['signal_d1_open_time_ms'],
            daily_scale_method=AUTHOR_DAILY_SCALE,market_symbol=c['market_symbol'],market_category=c['market_category'],
            **{k:kwargs[k] for k in ('intraday_accumulation_review','direction_prerequisite_review','no_reaction_review')})
        counts=count_prerequisites(ledger['facts'],permission)
        lp=[f for f in counts['votes'] if f['prerequisite_id']=='D1.false_breakout']
        row=dict(scenario_id=sid,market_symbol=c['market_symbol'],split=c['split'],level=level,
                 original_D1_close_utc=utc(permission),D1_counts=counts['counts'],
                 D1_chosen_direction=counts['chosen_direction'],D1_vote_names=[(f['prerequisite_id'],f['direction']) for f in counts['votes']],
                 LP_sides=[f['direction'] for f in lp],excluded_action_supervision=sid==260,
                 automatic_entry_permission=False)
        if len(lp)!=1:
            row['status']='not_one_D1_LP_side';records.append(row);continue
        direction='short' if lp[0]['direction']=='long' else 'long';sign=1 if direction=='long' else -1
        last=min(permission+30*HOUR,max(b['close_time_ms'] for b in h))
        trace=trace_lp_response(d,h,level,last,c['signal_d1_open_time_ms'],level_bounds=bounds[sid])
        row.update(status='measured_D1_LP',opposite_breakout_direction=direction,
            trace_status=trace['status'],signal_D1_bar=trace['signal_daily_bar'],
            signal_D1_reaction_extreme=trace['signal_D1_reaction_extreme'],
            unique_D1_LP_event_count=trace['unique_D1_LP_event_count'],
            post_D1_coverage_hours=(last-permission)//HOUR)
        # The frozen detector never resets its first post-D1 contact. Its first
        # subsequent range contact marks the first chop observation. This is
        # a diagnostic derivation, verified below against actual prefix replay.
        state=replay_breakout_state(h,level,last,permission,direction,pullback_measure='body')
        first=state['first_contact']
        first_chop=next((b['close_time_ms'] for b in h if first is not None
            and first['bar_open_time_ms']<b['open_time_ms']<last and b['low']<=level<=b['high']),None)
        if first_chop is not None:
            assert replay_breakout_state(h,level,first_chop,permission,direction,pullback_measure='body')['chop_active']
            assert not replay_breakout_state(h,level,first_chop-HOUR,permission,direction,pullback_measure='body')['chop_active']
        row.update(first_contact=first,first_chop_known_at_ms=first_chop,
            first_chop_utc=None if first_chop is None else utc(first_chop),
            final_chop_state=state['status'],automatic_no_reaction_classification=None,
            automatic_nearby_retest_classification=None)
        points=[];first_match=None
        for hour in range(1,int((last-permission)//HOUR)+1):
            at=permission+hour*HOUR;b=next(x for x in h if x['close_time_ms']==at)
            all_states+=1;atr=closed_author_atr(h,at,interval_ms=HOUR)['value']
            distances=sign*(b['close']-level)/atr
            partial=next((x for x in trace['trace'] if x['known_at_ms']==at),None)
            lost=any((1 if lp[0]['direction']=='long' else -1)*(x['close']-level)<=0
                     for x in h if permission<x['close_time_ms']<=at)
            aligned=counts['counts'][direction]>0 and counts['counts'][direction]>=counts['counts'][lp[0]['direction']]
            override=kwargs['daily_direction_review']
            if override is not None and override['confirmed_direction']!=direction:aligned=False
            geometry_match=bool(hour<30 and lost and first_chop is not None and first_chop<=at
                and distances>=1 and sign*(b['close']-(bounds[sid][1] if sign==1 else bounds[sid][0]))>0 and aligned)
            prior=assess_prior_atr_chop(h,level,at,c['signal_d1_open_time_ms'],direction,level_bounds=bounds[sid]) if geometry_match else None
            protected=kwargs['confirmation_zone_review'] is not None or bool(prior and prior['applies'])
            diagnostic_match=geometry_match and not protected
            point=dict(hour=hour,cutoff_ms=at,utc=utc(at),price=b['close'],distance_H1_ATR=distances,
                original_LP_return_lost=lost,D1_votes_allow_opposite=aligned,
                first_chop_already_observed=first_chop is not None and first_chop<=at,
                prior_ATR_or_reviewed_zone_obligation=protected,
                broad_geometry_matches=diagnostic_match,not_authorized_entry=True,
                signal_D1_extreme_updated=None if partial is None else partial['signal_D1_reaction_extreme_updated'],
                reaction_from_D1_close=None if partial is None else partial['expected_reaction_excursion_from_D1_close'])
            if diagnostic_match and first_match is None:
                first_match=point.copy()
                actual=predict_active_scenario(d,h,level,at,c['signal_d1_open_time_ms'],
                    level_bounds=bounds[sid],price_event=dict(price=b['close'],observed_at_ms=at),
                    market_symbol=c['market_symbol'],market_category=c['market_category'],**kwargs)
                first_match['current_public_decision']={k:actual.get(k) for k in ('action','selected_setup','reason','execution_signal')}
            points.append(point)
        row.update(observations=points,first_broad_geometry_match=first_match,
            final_response_trace=trace,source_daily_cache=c['source_daily_cache'],source_hourly_cache=c['source_hourly_cache'])
        records.append(row)
        if len(records)%25==0:print(f'Measured {len(records)}/404 contexts',flush=True)
    write('LP_context_measurements.json',records)
    matches=[{k:r[k] for k in ('scenario_id','market_symbol','split','opposite_breakout_direction','D1_counts',
        'first_chop_utc','first_broad_geometry_match','excluded_action_supervision')} for r in records if r.get('first_broad_geometry_match')]
    write('broad_geometry_matches.json',dict(matches=matches,
        automatic_entry_permission=False,new_supervised_labels_created=False,
        scope='Diagnostic LP return loss + post-D1 chop + observed closed-price one H1 ATR; no no-reaction or retest classifier assumed.'))
    for name,value in {**SOURCES,**code}.items():assert sha(ROOT/name)==value,name
    write('scan_verification.json',dict(all_checks_passed=True,cases=len(records),measured_H1_states=all_states,
        unique_LP_side_cases=sum(r['status']=='measured_D1_LP' for r in records),broad_geometry_match_cases=len(matches),
        source_sha256=SOURCES,code_sha256=code,script_sha256=sha(Path(__file__)),
        outputs_sha256={n:sha(OUT/n) for n in ('LP_context_measurements.json','broad_geometry_matches.json')},
        active_model_runtime_or_labels_changed=False,unreviewed_cases_not_negative_labels=True))
    print(json.dumps(dict(cases=len(records),states=all_states,broad_match_ids=[r['scenario_id'] for r in matches])),flush=True)


if __name__=='__main__':main()
