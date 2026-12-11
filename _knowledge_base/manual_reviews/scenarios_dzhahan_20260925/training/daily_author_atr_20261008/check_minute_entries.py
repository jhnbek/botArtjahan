"""Replay the four previously verified M1 windows with the required author ATR."""
import importlib.util
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('replay_helpers',T/'early_entry260_and_chart307_20261007/check_260_revision.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr


def main():
    checkpoint=p.read(OUT/'source_checkpoint/TRAINING_STATE.json')
    reviews={k:p.read(T/v) for k,v in checkpoint['current_context_review_inputs'].items()}
    cases={c['scenario_id']:c for c in p.load_prepared_cases(p.COLLECTION)[0]}
    model=p.read(T/'unified_setup_candidate/model.json')
    assert p.digest(T/'unified_setup_candidate/model.json')=='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    states=[json.loads(line) for line in (T/checkpoint['latest_training_label_view']['path']).read_bytes().splitlines()]
    specs={185:('direction_entry_260_307_20261007/minutes/185.json',2,4),
           260:('direction_entry_260_307_20261007/minutes/260.json',5,7),
           264:('no_reaction_264_20261006/minutes/264.json',2,3),
           307:('direction_entry_260_307_20261007/minutes/307.json',3,7)}
    previous={r['scenario_id']:r for r in p.read(T/'context_and_signal_resume_20261008/signal_resume_replay.json')}
    results=[];sources={}
    for sid,(name,start_hour,end_hour) in specs.items():
        c=cases[sid];h={tf:p.load_case_history(p.COLLECTION,c,tf) for tf in ('daily','hourly')}
        source=p.verify_minutes(T/name,c,h['hourly']);sources[(T/name).relative_to(ROOT).as_posix()]=p.digest(T/name)
        sources[str(Path(source['cache_path']).resolve().relative_to(ROOT)).replace('\\','/')]=p.digest(Path(source['cache_path']))
        permission=c['signal_d1_open_time_ms']+p.DAY;start=permission+start_hour*p.HOUR;end=permission+end_hour*p.HOUR
        bars=[b for b in source['bars'] if start<=b['open_time_ms'] and b['close_time_ms']<=end]
        events=sorted([(b['open_time_ms'],1,b['open']) for b in bars]+[(b['close_time_ms'],0,b['close']) for b in bars])
        bounds=next(s['snapshot']['sides']['long']['confirmation']['level_bounds'] for s in states if s['scenario_id']==sid)
        kw={k:v.get(str(sid)) for k,v in reviews.items()}
        kw.update(market_symbol=c['market_symbol'],market_category=c['market_category'])
        memory=None;rows=[];signals=[];prior=next(b['close'] for b in h['hourly'] if b['close_time_ms']==start)
        for at,_,price in events:
            cutoff=at//p.HOUR*p.HOUR;event=dict(price=price,previous_price=prior,observed_at_ms=at)
            raw=predict_with_author_daily_atr(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],model,
                level_bounds=bounds,price_event=event,**kw)
            assert raw['daily_prerequisite_ledger']['daily_scale_method']=='author_prior_closed_D1_ATR5'
            result,memory=p.consume_once(raw,memory)
            row=dict(utc=p.utc(at),price=price,action=result['action'],signal=result['execution_signal'],
                duplicate=result['duplicate_signal_suppressed'],setup_cycle=result['setup_cycle'],expiry=result['setup_expiry'])
            assert row==previous[sid]['decisions'][len(rows)],(sid,at,'minute decision changed')
            rows.append(row)
            if result['execution_signal']:signals.append(row)
            prior=price
        assert signals==previous[sid]['signals']
        results.append(dict(scenario_id=sid,observations=len(rows),signals=signals,all_prior_decisions_preserved=True,decisions=rows))
        print(f'M1 {sid}: {len(rows)} observations, signals preserved',flush=True)
    report=dict(all_checks_passed=True,cases=4,observations=sum(r['observations'] for r in results),
        source_sha256=sources,results=results,exact_fill_claimed=False,profitability_recomputed=False)
    (OUT/'minute_replay.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
