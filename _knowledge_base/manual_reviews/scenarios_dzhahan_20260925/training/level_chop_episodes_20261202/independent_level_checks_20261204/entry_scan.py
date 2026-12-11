"""Compare first observed M1 prices under the current model, keeping the original D1 clock."""
import argparse
from collections import Counter
import runpy
from entry_cases import HERE, TRAINING, MINUTE, HOUR, DAY, inputs, read, save, utc
from frames import ROOT
from knowledge_bot.research_portfolio_report import STOP_VARIANTS, structural_stop

SCAN_PATH=TRAINING/'portfolio_sep_3r_current_20261014/scan_current.py'


def run_job(j,scan,model, *, family_review=None,first_only=False):
    first_only=first_only or j['local']
    daily,hourly,minute,refs=inputs(j)
    start,end,permission,level=j['start'],j['end'],j['permission'],j['level']
    observed={b['open_time_ms']:b for b in minute}
    options=dict(market_symbol=j['market'],market_category='linear',conditional_local_level=j['local'])
    if family_review is not None:
        options['entry_family_review']=family_review
    original_open=permission-DAY
    initial=[b for b in daily if b['close_time_ms']<=permission]
    ledger=scan['build_daily_prerequisite_ledger'](initial,level,permission,original_open,market_symbol=j['market'],
                 market_category='linear',daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
    assessment=scan['count_prerequisites'](ledger['facts'],permission)
    first,first_same=None,None
    checks,count,eligible_count=0,0,0
    close_prices=[]
    reasons=Counter()
    for cutoff in range(start,end,HOUR):
        h=[b for b in hourly if b['close_time_ms']<=cutoff]
        d=[b for b in daily if b['close_time_ms']<=cutoff]
        assert h[-1]['close_time_ms']==cutoff and d[-1]['close_time_ms']==cutoff//DAY*DAY
        features,snapshot=scan['build_inputs'](d,h,level,cutoff,original_open)
        args=d,h,level,cutoff,original_open
        partial=[]
        for at in range(cutoff,min(cutoff+HOUR,end),MINUTE):
            b=observed[at]
            price=b['open']
            event=dict(observed_at_ms=at,price=price,previous_price=observed[at-MINUTE]['open'])
            decision=scan['execute_cached'](*args,model,features,snapshot,ledger,assessment,event,intrahour_minutes=partial,**options)
            count+=1
            if decision['execution_signal'] or at==cutoff or at+MINUTE==cutoff+HOUR:
                public=scan['predict_active_scenario'](*args,price_event=event,intrahour_minutes=partial,**options)
                assert {k:v for k,v in public.items() if k!='active_model'}==decision
                assert not decision['automatic_order_execution_allowed']
                checks+=1
            sign=1 if j['side']=='long' else -1
            dist=sign*(price-level)/level
            if dist>=0 and scan['price_within_breakout_limit'](price,level):
                eligible_count+=1
                if len(close_prices)<3:close_prices.append(dict(utc=utc(at),price=price,action=decision['action'],setup=decision['selected_setup'],reason=decision['reason']))
            if decision['execution_signal']:
                signal=dict(market=j['market'],direction=decision['action'],entry=price,observed_at_ms=at,utc=utc(at),
                            distance_pct=100*abs(price-level)/level,level=level,permission_ms=permission,
                            setup=decision['selected_setup'],reason=decision['reason'],condition=decision['execution_condition'])
                if first is None:first=signal
                if signal['direction']==j['side'] and first_same is None:first_same=signal
            else:reasons[decision['reason']]+=1
            if (first if first_only else first_same) is not None:break
            partial.append(b)
        if (first if first_only else first_same) is not None:break
    stops={}
    if j['local'] and first:
        spec=read(TRAINING/'portfolio_aug_sep_2026/data/instruments.json')['instruments']['BTCUSDT']
        for variant in STOP_VARIANTS:
            price,evidence=structural_stop(first,hourly,daily,float(spec['priceFilter']['tickSize']),variant)
            stops[variant]=dict(stop=price,source=evidence)
    data=dict(job=j,sources=refs,checked_minute_opens=count,public_checks=checks,
              prerequisite_counts=assessment['counts'],original_cycle_deadline_utc=utc(end),
              first_signal=first,first_same_side=first_same,first_observed_prices_in_cap=close_prices,
              in_cap_prices_on_original_side=eligible_count,wait_reasons=reasons,stops=stops)
    if (first if first_only else first_same) is None:
        assert count==(end-start)//MINUTE
    return data


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--group',choices=('all','local','archive'),default='all')
    args=parser.parse_args()
    scan=runpy.run_path(str(SCAN_PATH))
    model=scan['load_active_model']()
    folder=HERE/'entries';folder.mkdir(exist_ok=True)
    jobs=read(HERE/'entry_plan.json')['jobs']
    for j in jobs:
        if args.group!='all' and (args.group=='local')!=j['local']:continue
        row=run_job(j,scan,model)
        save(folder/(j['key']+'.json'),row)
        print(j['key'],row['checked_minute_opens'],[(k,v['utc'],v['direction']) for k in ('first_signal','first_same_side') if (v:=row[k])],flush=True)


if __name__=='__main__':main()
