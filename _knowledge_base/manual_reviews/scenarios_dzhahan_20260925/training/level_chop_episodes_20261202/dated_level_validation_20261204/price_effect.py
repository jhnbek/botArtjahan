"""Compare dated daily false-breakout and chop observations at two nearby prices."""
from datetime import date, timedelta
from replay import HERE, TRAINING, DAY, read, save
from knowledge_bot.prepare_market_training import closed_prefix
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_daily_chop import unresolved_daily_chop


def observation(history, level, cutoff):
    visible=closed_prefix(history,cutoff,DAY)
    assert visible[-1]['close_time_ms']==cutoff
    result=analyze_prerequisites_with_author_atr(visible,level)
    signals=[(side,e['code']) for side,events in result['evidence'].items() for e in events]
    for events in result['evidence'].values():
        for e in events:
            assert e['known_at_ms']==cutoff
    chop=unresolved_daily_chop(history,level,cutoff)
    return dict(range_touch=visible[-1]['low']<=level<=visible[-1]['high'],
                daily_false_breakouts=signals,active_daily_chop=bool(chop))


def compare(name,symbol,prices,first,dates):
    source=TRAINING/f'bybit_history/bybit_linear_{symbol}_1d_1704067200000_1790467200000.json'
    history=read(source)['bars']
    first=date.fromisoformat(first)
    future={str(first+timedelta(days=i)) for i in range(30)}
    assert not set(dates)&future
    by_day={b['open_time'][:10]:b for b in history}
    rows=[]
    for day in sorted(set(dates)|future):
        bar=by_day[day]
        cutoff=bar['open_time_ms']+DAY
        left,right=[observation(history,p,cutoff) for p in prices]
        rows.append(dict(day=day,period='next_30_daily_bars' if day in future else 'earlier_reviewed_contacts',
            open=bar['open'],high=bar['high'],low=bar['low'],close=bar['close'],known_at_ms=cutoff,
            preferred_or_native=left,alternative=right,changed_fields=[k for k in left if left[k]!=right[k]]))
    counts={}
    for period in set(r['period'] for r in rows):
        group=[r for r in rows if r['period']==period]
        counts[period]={k:sum(k in r['changed_fields'] for r in group) for k in left}
        counts[period]['dates']=len(group)
    return dict(name=name,market=symbol,prices=prices,first_day_after_cutoff=str(first),
                daily_counts=counts,observations=rows)


if __name__=='__main__':
    reviewed=read(HERE.parent/'level_checks_100plus/author_decision_check.json')['WLD']
    assert reviewed['preferred']==2.46 and reviewed['same_working_level_prices']==[2.457,2.46]
    tests=[compare('same_author_area_WLD','WLDUSDT',[2.460,2.457],'2024-10-30',
                   ['2024-02-12','2024-06-18','2024-07-26']),
           compare('earlier_WLD_preference','WLDUSDT',[2.145,2.148],'2024-10-30',
                   ['2024-07-03','2024-07-23','2024-08-01','2024-09-25','2024-10-23','2024-10-29']),
           compare('same_author_area_BTC','BTCUSDT',[81787.,82055.6],'2026-05-12',
                   ['2025-02-26','2026-05-05','2026-05-10','2026-05-11']),
           compare('unlabelled_SOL_pair','SOLUSDT',[176.028,175.76],'2024-10-30',
                   ['2024-03-21','2024-04-02','2024-04-10','2024-04-12','2024-05-18','2024-06-05'])]
    save(HERE/'price_effect.json',dict(scope='A daily LP or chop observation is not an entry, fill or return. '
         'The 30 bars following each analysis date were excluded at original selection. '
         'Earlier contacts are a targeted diagnostic and have different denominators.',pairs=tests))
    for r in tests:print(r['name'],r['daily_counts'])
