"""Screen first hourly confirmations in both directions before the daily close on the five local BTC sessions."""
import runpy
from intraday_review import first_full_after_break
from local_breakouts import HERE,TRAINING,DAY,HOUR,MINUTE,load,read,save
from frames import ROOT
from knowledge_bot.scenario_intraday_breakout import quote_beyond_breakout, price_within_breakout_limit


def run():
    scan=runpy.run_path(str(TRAINING/'portfolio_sep_3r_current_20261014/scan_current.py'))
    source=read(TRAINING/'bybit_history/bybit_linear_BTCUSDT_1d_1704067200000_1790467200000.json')['bars']
    results=[]
    crossings=0
    crossing_signals=[]
    for c in read(HERE/'local_entry_evidence.json')['cases']:
        day=next(b for b in source if b['open_time'][:10]==c['day'])['open_time_ms']
        daily=[b for b in source if b['close_time_ms']<=day]
        assert daily[-1]['close_time_ms']==day
        price=c['level']
        bars=read(ROOT/read(HERE/c['source'])['hourly']['file'])['bars']
        observed={b['open_time_ms']:b['open'] for b in bars}
        prior=daily[-1]['open_time_ms']
        ledger=scan['build_daily_prerequisite_ledger'](daily,price,day,prior,market_symbol='BTCUSDT',
              market_category='linear',daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
        voting=scan['count_prerequisites'](ledger['facts'],day)
        counts=voting['counts'];found={}
        for at in range(day+HOUR,day+DAY,HOUR):
            history=[b for b in bars if b['close_time_ms']<=at]
            for side,opposite in [('long','short'),('short','long')]:
                if side in found:continue
                confirmation=first_full_after_break(history,price,day,side)
                if confirmation is None:continue
                assert at==confirmation['close_time_ms'] and daily[-1]['close_time_ms']<=at<day+DAY
                quote=observed[at]
                model=scan['predict_active_scenario'](daily,history,price,at,prior,market_symbol='BTCUSDT',
                     market_category='linear',conditional_local_level=True,price_event=dict(observed_at_ms=at,price=quote))
                relation='agrees' if counts[side]>counts[opposite] else 'opposes' if counts[side]<counts[opposite] else 'tie'
                found[side]=dict(known_at_UTC=confirmation['close_time'],bar=confirmation['open_time'],price=quote,
                    distance_pct=100*abs(price-quote)/price,previous_D1_relation=relation,
                    public_model_direction=model['action'],public_model_signal=model['execution_signal'],model_reason=model['reason'])
        results.append(dict(level=price,day=c['day'],prior_day=daily[-1]['open_time'][:10],votes=counts,
             prior_facts=[(v['prerequisite_id'],v['direction']) for v in voting['votes']],first_confirmations=found))
        start = day+DAY
        minutes,_ = load('1m',start-MINUTE,start+30*HOUR)
        for earlier,bar in zip(minutes,minutes[1:]):
            quote,previous = bar['open'],earlier['open']
            side = 'long' if quote>price else 'short'
            if (not price_within_breakout_limit(quote,price)
                    or not quote_beyond_breakout(quote,price,price,side)
                    or quote_beyond_breakout(previous,price,price,side)):
                continue
            crossings+=1
            at=bar['open_time_ms']
            event=dict(price=quote,previous_price=previous,observed_at_ms=at)
            decision=scan['predict_active_scenario'](source,bars,price,at//HOUR*HOUR,day,
                       price_event=event,market_category='linear',market_symbol='BTCUSDT',conditional_local_level=True)
            if decision['execution_signal']:
                crossing_signals.append(dict(setup_day=c['day'],level=price,utc=bar['open_time'],
                    direction=decision['action'],setup=decision['selected_setup'],trigger=decision['reason'],price=quote,previous=previous))
    save(HERE/'intraday_minute_crossings.json',dict(counts=dict(quotes=crossings,signals=len(crossing_signals)),
         observed_signals=crossing_signals,scope='Actual qualifying crossings between minute opens in the five post-D1 windows. Intraminute movements are not reconstructed.'))
    target=next(r for r in results if r['day']=='2025-09-22')['first_confirmations']['short']
    assert target['known_at_UTC']=='2025-09-22T02:00:00Z' and target['previous_D1_relation']=='agrees'
    save(HERE/'intraday_transfer.json',dict(cases=results,
        scope='Days originally sampled for a later daily breakout, so selection is retrospective. Inside each day the first H1 per side uses closed data only. '
              'Author confirmed the September 22 short only. These are research triggers at a supplied conditional local level, not executed trades.'))
    print([(r['day'],[(s,v['known_at_UTC'],v['previous_D1_relation']) for s,v in r['first_confirmations'].items()]) for r in results])


if __name__=='__main__':run()
