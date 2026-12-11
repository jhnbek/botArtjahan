"""Replay the three isolated BTC LPs at minute opens with the original 30-hour clock."""
import argparse
import hashlib
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
from check import DAY, HOUR, HERE, MARKET, STAGE, TRAINING, day_start, read, save

MINUTE=60_000
LEVEL=100688.


def run(day):
    setup=day_start(day)
    start=setup+DAY
    stop=start+30*HOUR
    scenario=next(r for r in read(HERE/'local.json')['local_100688']['isolated_one_bar_LP_replays'] if r['day']==day)
    source=HERE/'market'/f'bybit_linear_BTCUSDT_1m_{start-MINUTE}_{stop}.json'
    minute_source=read(source)
    assert minute_source['identity']['symbol']=='BTCUSDT' and minute_source['identity']['category']=='linear'
    minute={b['open_time_ms']:b for b in minute_source['bars']}
    assert sorted(minute)==list(range(start-MINUTE,stop,MINUTE))
    hourly=read(TRAINING/scenario['hourly_source'])['bars']
    by_end={b['close_time_ms']:b for b in hourly}
    verify=runpy.run_path(str(STAGE/'local_114710_sep15/check_entry.py'))['verify_ohlc']
    for t in range(start,stop,HOUR):
        verify([minute[ts] for ts in range(t,t+HOUR,MINUTE)],by_end[t+HOUR])
    daily=[dict(b,close_time_ms=b['open_time_ms']+DAY) for b in read(MARKET)['bars']]
    author_source=HERE/'closed_D1_review.json'
    source_bytes=author_source.read_bytes()
    answers=json.loads(source_bytes)
    reviewed=next((row for row in answers['entries'] if row['signal_daily_bar']['open_time_ms']==setup),None)
    options=dict(market_symbol='BTCUSDT',market_category='linear')
    if reviewed:
        binding={k:v for k,v in reviewed.items() if k!='question_id'}
        options['entry_family_review']=dict(binding,schema=answers['schema'],explicit_author_supervision=True,
            source_ref=author_source.relative_to(TRAINING).as_posix(),source_sha256=hashlib.sha256(source_bytes).hexdigest())
    api=runpy.run_path(str(TRAINING/'portfolio_sep_3r_current_20261014/scan_current.py'))
    model=api['load_active_model']()
    ledger=api['build_daily_prerequisite_ledger'](daily,LEVEL,start,setup,market_symbol='BTCUSDT',
        market_category='linear',daily_scale_method=api['AUTHOR_DAILY_SCALE'])
    assessment=api['count_prerequisites'](ledger['facts'],start)
    results={}
    for key,strict in [('as_supplied_local',False),('if_gated_as_excellent_only',True)]:
        first=None
        count=0
        for cutoff in range(start,stop,HOUR):
            d=[b for b in daily if b['close_time_ms']<=cutoff]
            h=[b for b in hourly if b['close_time_ms']<=cutoff]
            features,snapshot=api['build_inputs'](d,h,LEVEL,cutoff,setup)
            observed=[]
            for at in range(cutoff,cutoff+HOUR,MINUTE):
                event=dict(observed_at_ms=at,price=minute[at]['open'],previous_price=minute[at-MINUTE]['open'])
                decision=api['execute_cached'](d,h,LEVEL,cutoff,setup,model,features,snapshot,ledger,assessment,
                    event,intrahour_minutes=observed,conditional_local_level=strict,**options)
                count+=1
                if decision['execution_signal'] or at==cutoff:
                    actual=api['predict_active_scenario'](d,h,LEVEL,cutoff,setup,
                        price_event=event,intrahour_minutes=observed,conditional_local_level=strict,**options)
                    actual.pop('active_model')
                    assert actual==decision and not decision['automatic_order_execution_allowed']
                if decision['execution_signal']:
                    first=dict(utc=minute[at]['open_time'],price=event['price'],direction=decision['action'],
                        reason=decision['reason'],trigger=decision['execution_condition']['trigger'],
                        distance_percent=100*(event['price']/LEVEL-1),
                        open_daily_chop=decision.get('daily_chop_observation'))
                    break
                observed.append(minute[at])
            if first:break
        results[key]=dict(observations=count,first_signal=first)
    first_touch=next((b['open_time'] for ts,b in minute.items() if ts>=start and b['low']<=LEVEL<=b['high']),None)
    from knowledge_bot.scenario_daily_chop import unresolved_daily_chop
    first_full=next((b for b in hourly if start<=b['open_time_ms']<stop and b['low']>LEVEL),None)
    if reviewed:
        for outcome in results.values():
            entry=outcome['first_signal']
            assert entry['direction']=='long' and entry['trigger']=='full_closed_H1'
            assert entry['utc']==minute[first_full['close_time_ms']]['open_time']
            assert not unresolved_daily_chop(daily,LEVEL,first_full['close_time_ms'])
    daily_states=[dict(cutoff_ms=at,chop=unresolved_daily_chop(daily,LEVEL,at))
                  for at in (start,start+DAY-1,start+DAY)]
    save(f'closed_D1_minutes_{day}.json',dict(day=day,hourly_source=scenario['hourly_source'],level=LEVEL,
        minute_source=source.relative_to(TRAINING).as_posix(),market_cache_sha256=minute_source['cache_sha256'],
        review=options.get('entry_family_review'),first_full_H1=first_full,daily_states=daily_states,
        H1_aggregates_checked=30,first_touch_minute=first_touch,results=results))
    print(day,results,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('day',choices=['2025-06-05','2025-06-22','2025-11-04'])
    run(parser.parse_args().day)
