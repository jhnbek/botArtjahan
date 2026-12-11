"""Ordinary breakout observations at both neighboring supplied BTC local lines on identical calendar coverage."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from decimal import Decimal
from entry_cases import HERE, TRAINING, DAY, HOUR, MINUTE, inputs, digest, read, save, utc
from level_entry_panel import engine
from knowledge_bot.scenario_intraday_breakout import BREAKOUT_SETUPS, MAX_ENTRY_FRACTION, price_within_breakout_limit

FOLDER=HERE/'local_intraday'


def prepare(*, prices=None, first_day=None, snapshot_digest=None):
    previous=read(HERE/'entry_plan.json')
    local=next(j for j in previous['jobs'] if j['local'])
    path=TRAINING.parent/local['daily']
    assert digest(path)==local['daily_digest']
    full=read(path)['bars']
    start=first_day or previous['local_start'][:10];end=previous['local_end_exclusive'][:10]
    window=[b for b in full if start<=b['open_time'][:10]<end]
    assert [b['open_time_ms'] for b in window]==list(range(window[0]['open_time_ms'],window[-1]['close_time_ms'],DAY))
    rows=[]
    if prices is None:
        prices=[(114710.,'author_conditional_local'),(116123.,'rejected_counterfactual')]
    for price,role in prices:
        bound=Decimal(str(price));cap=Decimal(str(MAX_ENTRY_FRACTION))
        last=None;visit=0
        for b in window:
            if not (Decimal(str(b['low']))<=bound*(1+cap) and Decimal(str(b['high']))>=bound*(1-cap)):
                continue
            clock=b['open_time_ms']
            if last!=clock-DAY:visit+=1
            last=clock
            rows.append(dict(key='BTC_'+str(int(price))+'_'+b['open_time'][:10],day=b['open_time'][:10],
                             market='BTCUSDT',level=price,role=role,visit=visit,first_day_left_censored=clock==window[0]['open_time_ms'],
                             permission=clock,start=clock,end=clock+DAY,daily=local['daily'],daily_digest=local['daily_digest'],
                             local=True,side=None))
    return dict(start=start,end_exclusive=end,calendar_days_per_level=len(window),bounded_by_confirmed_local_snapshot=
        snapshot_digest or previous['local_snapshot'],jobs=rows,
        scope='Two independently supplied potential lines for the same calendar span; the rejected line is entered '
              'counterfactually with identical local permission. Test every UTC trading day whose D1 extrema could admit '
              'an ordinary breakout at the 0.3% limit. All other dates are provable zeroes for this entry family. '
              'Use only completed D1/H1 and actual minute-opening prices at the decision. Days are observation units, '
              'without holding a simultaneous portfolio; consecutive eligible days are also reported as a descriptive visit. '
              'The open D1 bar is not used to grant permission. Its final range is used only to skip dates with no possible quote.')


def run(job):
    path=FOLDER/(job['key']+'.json')
    if path.is_file() and read(path)['job']==job:return job['key'],'cached'
    scan,model=engine()
    daily,hourly,minute,refs=inputs(job)
    at=job['permission'];level=job['level'];signal_open=at-DAY
    d=[b for b in daily if b['close_time_ms']<=at]
    assert d[-1]['close_time_ms']==at
    ledger=scan['build_daily_prerequisite_ledger'](d,level,at,signal_open,market_symbol=job['market'],
                 market_category='linear',daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
    assessment=scan['count_prerequisites'](ledger['facts'],at)
    options=dict(conditional_local_level=True,market_symbol=job['market'],market_category='linear')
    by_time={b['open_time_ms']:b for b in minute}
    checks,quotes,other=0,0,Counter()
    found=None
    for hstart in range(at,at+DAY,HOUR):
        hs=[h for h in hourly if h['close_time_ms']<=hstart]
        assert hs[-1]['close_time_ms']==hstart
        args=d,hs,level,hstart,signal_open
        features=snapshot=None;partial=[]
        for clock in range(hstart,hstart+HOUR,MINUTE):
            b=by_time[clock];price=b['open']
            if price_within_breakout_limit(price,level):
                quotes+=1
                if features is None:features,snapshot=scan['build_inputs'](*args)
                ev=dict(observed_at_ms=clock,price=price,previous_price=by_time[clock-MINUTE]['open'])
                choice=scan['execute_cached'](*args,model,features,snapshot,ledger,assessment,ev,intrahour_minutes=partial,**options)
                if choice['execution_signal'] or clock==hstart or quotes==1:
                    public=scan['predict_active_scenario'](*args,price_event=ev,intrahour_minutes=partial,**options)
                    assert choice=={k:v for k,v in public.items() if k!='active_model'}
                    assert not choice['automatic_order_execution_allowed'];checks+=1
                if choice['execution_signal'] and choice['selected_setup'] in BREAKOUT_SETUPS:
                    found=dict(market=job['market'],direction=choice['action'],entry=price,observed_at_ms=clock,
                               utc=utc(clock),level=level,permission_ms=at,setup=choice['selected_setup'],
                               reason=choice['reason'],condition=choice['execution_condition'],
                               distance_pct=100*abs(price-level)/level)
                    break
                if choice['execution_signal']:other[choice['selected_setup']]+=1
            partial.append(b)
        if found:break
    save(path,dict(job=job,sources=refs,D1_votes=assessment['counts'],first_ordinary_signal=found,
                   in_cap_prices_evaluated=quotes,public_comparisons=checks,other_family_quote_counts=other))
    return job['key'],found and found['utc']


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('plan','sources','run'));p.add_argument('--fetch',action='store_true')
    p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    if a.mode=='plan':
        plan=prepare();save(HERE/'local_intraday_plan.json',plan);print(len(plan['jobs']))
    else:
        jobs=read(HERE/'local_intraday_plan.json')['jobs']
        if a.mode=='sources':
            windows={}
            for j in jobs:
                if j['day'] in windows:continue
                _,_,m,refs=inputs(j,a.fetch)
                windows[j['day']]=dict(sources=refs,minute_opens=len(m)-1)
            save(HERE/'local_intraday_sources.json',dict(windows=windows));print(len(windows))
        else:
            FOLDER.mkdir(exist_ok=True)
            with ProcessPoolExecutor(max_workers=a.workers) as pool:
                for f in as_completed([pool.submit(run,j) for j in jobs]):print(*f.result(),flush=True)
