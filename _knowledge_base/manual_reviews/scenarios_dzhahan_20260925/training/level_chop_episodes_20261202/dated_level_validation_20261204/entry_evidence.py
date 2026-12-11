"""Read the condition from the active public predictor at the first observed open of each signal."""
from datetime import datetime
import runpy
from local_breakouts import HERE, TRAINING, DAY, HOUR, MINUTE, before_intraday_revision, load, read, save


def evidence():
    scan=runpy.run_path(str(TRAINING/'portfolio_sep_3r_current_20261014/scan_current.py'))
    history=read(TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    results=[]
    for f in sorted((HERE/'local_entries').glob('*.json')):
        report=read(f)
        start=int(datetime.fromisoformat(report['start_utc']).timestamp()*1000)
        end=start+30*HOUR
        price=report['level']
        minutes,_=load('1m',start-MINUTE,end)
        short_or_long='long' if next(b for b in history if b['open_time_ms']==start-DAY)['close']>price else 'short'
        sign=1 if short_or_long=='long' else -1
        def in_zone(value):
            return .002<=sign*(value-price)/price<=.003
        zone=[b['open_time'] for b in minutes if start<=b['open_time_ms']<end and in_zone(b['open'])]
        zone_prices=sorted([price*(1+sign*fraction) for fraction in (.002,.003)])
        intersections=[b['open_time'] for b in minutes if start<=b['open_time_ms']<end and
                       b['low']<=zone_prices[1] and b['high']>=zone_prices[0]]
        result=dict(day=report['D1_open'],level=price,side_of_daily_close=short_or_long,
                    source=f.relative_to(HERE).as_posix(),daily_evidence=report['votes'],signal=report['first_signal'],
                    zone=zone_prices,first_minute_open_in_zone=zone[0] if zone else None,
                    first_minute_range_intersects_zone=intersections[0] if intersections else None,
                    price_observations=report['observations'],public_parity_checks=report['public_checks'])
        if report['first_signal']:
            signal=report['first_signal']
            t=int(datetime.fromisoformat(signal['time']).timestamp()*1000)
            cutoff=t//HOUR*HOUR
            assert start<=t<end
            by_time={b['open_time_ms']:b for b in minutes}
            event=dict(observed_at_ms=t,price=by_time[t]['open'],previous_price=by_time[t-MINUTE]['open'])
            hourly,_=load('1h',start-15*DAY,end)
            daily=[dict(b,close_time_ms=b['open_time_ms']+DAY) for b in history if b['open_time_ms']+DAY<=cutoff]
            closed_h=[b for b in hourly if b['close_time_ms']<=cutoff]
            observed=[b for b in minutes if cutoff<=b['open_time_ms'] and b['close_time_ms']<=t]
            decision=scan['predict_active_scenario'](daily,closed_h,price,cutoff,start-DAY,price_event=event,
                market_symbol='BTCUSDT',market_category='linear',intrahour_minutes=observed,conditional_local_level=True)
            assert decision['execution_signal'] and decision['action']==signal['direction'] and event['price']==signal['price']
            assert not decision['automatic_order_execution_allowed']
            result.update(condition=decision['execution_condition'],distance_pct=100*abs(signal['price']/price-1),
                          price_at_decision=event['price'],closed_H1=closed_h[-1],public_reason=decision['reason'])
        results.append(result)
    assert len(results)==len(read(HERE/'local_breakout_cases.json')['cases'])
    save(HERE/'local_entry_evidence.json',dict(scope='Zone is an observed price interval for discussion. '
        'It is not assumed to be a general rule for every breakout or a modeled limit fill.',cases=results))
    for r in results: print(r['day'],round(r.get('distance_pct',0),3),r.get('condition',{}).get('trigger'),
                            r['first_minute_open_in_zone'])


if __name__=='__main__':
    with before_intraday_revision():
        evidence()
