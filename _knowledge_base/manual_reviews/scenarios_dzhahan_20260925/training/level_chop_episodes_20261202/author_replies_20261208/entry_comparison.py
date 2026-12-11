"""Compare the first admissible signal per original daily cycle for independently supplied D1 prices."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from decimal import Decimal
from functools import lru_cache

from review_data import HERE, STUDY, MARKETS, END, DAY, HOUR, MINUTE, stamp, utc, daily, history, read, save, digest
from level_entry_panel import engine
from level_entry_summary import dated_structural_stop
from local_outcomes import dec, barrier
from knowledge_bot.research_portfolio_report import STOP_VARIANTS
from knowledge_bot.scenario_intraday_breakout import price_within_breakout_limit

RUNS=HERE/'signals'

@lru_cache(maxsize=3)
def hours(market):
    start=stamp(MARKETS[market][0])-31*DAY
    rows,src=history(market,'1h',start,END)
    return rows, [r['close_time_ms'] for r in rows], {r['open_time_ms']:r for r in rows}, src

@lru_cache(maxsize=32)
def minutes(market,day):
    bars,src=history(market,'1m',day-MINUTE,day+DAY)
    by_hour=hours(market)[2]
    for i in range(1,len(bars),60):
        block=bars[i:i+60];h=by_hour[block[0]['open_time_ms']]
        assert (block[0]['open'],max(b['high'] for b in block),min(b['low'] for b in block),block[-1]['close'])==tuple(h[k] for k in ('open','high','low','close'))
    return bars,src

def job_list():
    plan=read(HERE/'plan.json')
    perms=set()
    for j in plan['jobs']:
        if j['cycle']!='D1':
            continue
        for perm in (j['start']-DAY,j['start']):
            if perm>=stamp(MARKETS[j['market']][0]):
                perms.add((j['market'],j['level'],perm))
    return sorted(perms)

def path_for(job):
    m,lv,at=job
    return RUNS/f"{m}_{lv}_{utc(at)[:10]}.json"

def run(job):
    market,level,permission=job;file=path_for(job)
    if file.exists():return
    scan,model=engine()
    d1,refs=daily(market);hs,hclos,hmap,hsrc=hours(market)
    initial=[b for b in d1 if b['close_time_ms']<=permission]
    ledger=scan['build_daily_prerequisite_ledger'](initial,level,permission,permission-DAY,market_symbol=market,
        market_category='linear',daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
    assessment=scan['count_prerequisites'](ledger['facts'],permission)
    opts=dict(market_symbol=market,market_category='linear',conditional_local_level=False)
    cap=Decimal(str(level));lo=cap*Decimal('.997');hi=cap*Decimal('1.003')
    refs=[*refs,hsrc];source_days=set();checked=0;parity=0;signal=None
    for at in range(permission,min(END,permission+30*HOUR),HOUR):
        # The completed range can prove that no M1 open could have been inside the
        # author's entry band. It is never supplied to features or the decision.
        h=hmap[at]
        if Decimal(str(h['high']))<lo or Decimal(str(h['low']))>hi:continue
        day=at//DAY*DAY;ms,mref=minutes(market,day)
        if day not in source_days:refs.append(mref);source_days.add(day)
        bars=[b for b in d1 if b['close_time_ms']<=at]
        hourly=hs[bisect_right(hclos,permission-15*DAY):bisect_right(hclos,at)]
        assert bars[-1]['close_time_ms']==day and hourly[-1]['close_time_ms']==at
        args=bars,hourly,level,at,permission-DAY
        features=snapshot=None
        start=1+(at-day)//MINUTE
        for i in range(start,start+60):
            b=ms[i];price=b['open']
            if not price_within_breakout_limit(price,level):continue
            if features is None:features,snapshot=scan['build_inputs'](*args)
            event=dict(observed_at_ms=b['open_time_ms'],price=price,previous_price=ms[i-1]['open'])
            partial=ms[start:i];checked+=1
            decision=scan['execute_cached'](*args,model,features,snapshot,ledger,assessment,event,intrahour_minutes=partial,**opts)
            if checked==1 or decision['execution_signal']:
                public=scan['predict_active_scenario'](*args,price_event=event,intrahour_minutes=partial,**opts)
                assert decision=={k:v for k,v in public.items() if k!='active_model'} and not decision['automatic_order_execution_allowed']
                parity+=1
            if decision['execution_signal']:
                signal=dict(market=market,direction=decision['action'],setup=decision['selected_setup'],
                    entry=price,level=level,observed_at_ms=b['open_time_ms'],utc=utc(b['open_time_ms']),
                    permission_ms=permission,cycle=decision['setup_cycle'],condition=decision['execution_condition'])
                break
        if signal:break
    save(file,dict(market=market,level=level,permission=permission,original_signal_day=utc(permission-DAY)[:10],
                   checked_in_band=checked,public_checks=parity,first_signal=signal,sources=refs))

def exit_for(signal,stop,market):
    at=signal['observed_at_ms'];side=signal['direction'];entry=dec(signal['entry'])
    target=entry+3*(entry-stop)
    assert stop<entry<target if side=='long' else target<entry<stop
    day=at//DAY*DAY;partial,src=minutes(market,day);refs=[src]
    def event(row,step):
        flag=barrier(row,stop,target,side)
        if flag:return dict(result=flag,from_utc=utc(row['open_time_ms']),known_utc=utc(row['open_time_ms']+step))
    for b in partial:
        if b['open_time_ms']>=at:
            result=event(b,MINUTE)
            if result:break
    else:
        result=None
        for h in hours(market)[0][bisect_right(hours(market)[1],day+DAY):]:
            result=event(h,HOUR)
            if result and result['result']=='intrabar_order_unknown':
                when=h['open_time_ms'];whole_day=when//DAY*DAY
                # A position may close on a date which has no near-level entry quotes.
                bars,ref=history(market,'1m',when,when+HOUR)
                assert (bars[0]['open'],max(v['high'] for v in bars),min(v['low'] for v in bars),bars[-1]['close'])==tuple(h[k] for k in ('open','high','low','close'))
                refs.append(ref)
                result=next(hit for b in bars if (hit:=event(b,MINUTE)))
            if result:break
    return dict(stop=float(stop),target=float(target),sources=refs,**(result or dict(result='open',known_utc=utc(END))))

def evaluate():
    specs=read(STUDY/'level_tick_sources.json')['instruments'];unique={};counts=Counter()
    for j in job_list():
        rec=read(path_for(j));s=rec['first_signal']
        if not s:continue
        ident=s['market'],s['level'],s['observed_at_ms'],s['direction'],s['entry']
        counts[ident]+=1
        if ident not in unique:unique[ident]=s.copy()
    rows=[]
    for ident,s in sorted(unique.items()):
        m,level,at,_,_=ident;h=hours(m)[0]
        d=daily(m)[0];exits={};meta=dict(market=m)
        for variant in STOP_VARIANTS:
            sources={}
            stop,proof=dated_structural_stop(meta,s,h,d,float(specs[m]['tick']),variant,sources,False)
            exits[variant]=dict(stop_evidence=proof,extra_stop_sources=sources,**(
                exit_for(s,dec(stop),m) if stop is not None else dict(result='no_causal_stop')))
        rows.append(dict(signal=s,overlapping_cycles=counts[ident],exits=exits))
    summary={}
    for m,(_,levels) in MARKETS.items():
        summary[m]={}
        for lv in levels:
            selected=[r for r in rows if r['signal']['market']==m and r['signal']['level']==lv]
            summary[m][str(lv)]=dict(signals=len(selected),setups=Counter(r['signal']['setup'] for r in selected),
                outcomes={v:Counter(r['exits'][v]['result'] for r in selected) for v in STOP_VARIANTS})
    save(HERE/'entry_results.json',dict(end_exclusive=utc(END),signals=rows,summary=summary,
        tick_sources={m:specs[m] for m in MARKETS},replayed_price_cycles=len(job_list()),counts_use_independent_positions=True,
        entry='First executable in-band M1 open per original D1 cycle, up to 30 hours, same instrument/price/time/side merged. Working-line permissions identical for alternatives. All emitted setup families admitted.',target_R=3))
    print(summary,flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('stage',choices=('run','results'));o=a.parse_args()
    if o.stage=='run':
        RUNS.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=3) as pool:
            jobs=job_list()
            pending=[pool.submit(run,j) for j in jobs if not path_for(j).exists()]
            for i,future in enumerate(as_completed(pending),1):
                future.result()
                if i%40==0:print(i,len(pending),flush=True)
    else:evaluate()
