"""Measure the dated hourly path around neighboring daily anchors; do not infer which line caused a move."""
import argparse
from collections import defaultdict
from local_pair import HERE,TRAINING,STUDY,DAY,HOUR,digest,read,save,utc
from entry_cases import stamp,market_range
from replay import source_cases
from candidate.engine.level_discovery import Bar,author_atr_at

PANELS=[
    (359,'2026-06-01','2026-06-04','2026-06-02','short',(.3331,.3349)),
    (218,'2025-11-21','2025-11-26','2025-11-21','long',(.003952,.003984)),
    (218,'2025-12-01','2025-12-04','2025-12-02','long',(.003952,.003984)),
]
def check(c,start,end,day,direction,prices,fetch):
    t=stamp(start+'T00:00:00+00:00');u=stamp(end+'T00:00:00+00:00')
    h,src=market_range(c['market_symbol'],'1h',t,u,fetch)
    file=TRAINING.parent/c['source_daily_cache'];assert digest(file)==c['source_daily_cache_sha256']
    daily=read(file)['bars'];day_index=next(i for i,b in enumerate(daily) if b['open_time'][:10]==day)
    bb=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in daily[:day_index+1]]
    atr=author_atr_at(bb,day_index)
    sign=1 if direction=='long' else -1
    extreme='low' if direction=='long' else 'high'
    daily_rows=[]
    for b in daily:
        if not t<=b['open_time_ms']<u:continue
        hs=[v for v in h if b['open_time_ms']<=v['open_time_ms']<b['close_time_ms']]
        assert len(hs)==24 and (hs[0]['open'],max(x['high'] for x in hs),min(x['low'] for x in hs),hs[-1]['close'])==tuple(b[a] for a in ('open','high','low','close'))
        daily_rows.append(dict(day=b['open_time'][:10],OHLC={k:b[k] for k in ('open','high','low','close')},
                  hours_setting_daily_extreme=[v['open_time'] for v in hs if v[extreme]==b[extreme]],
                  distances_to_lines=[dict(price=p,signed_extreme_minus_price=b[extreme]-p,
                      pct=100*(b[extreme]-p)/p,close_departure_ATR=sign*(b['close']-p)/atr) for p in prices]))
    anchor_daily=daily[day_index]
    anchor_hour=next(q for q in h if q['open_time'][:10]==day and q[extreme]==anchor_daily[extreme])
    after=[q for q in h if q['open_time_ms']>=anchor_hour['open_time_ms']]
    # A common move from both prices, measured by a one-ATR H1 *close* using the same pre-day D1 scale.
    first=next((q for q in after if all(sign*(q['close']-p)>=atr for p in prices)),None)
    time=first['close_time_ms'] if first else u
    exact={str(p):[q['open_time'] for q in h if q['close_time_ms']<=time and q['low']<=p<=q['high']] for p in prices}
    return dict(scenario=c['scenario_id'],market=c['market_symbol'],start=start,end_exclusive=end,anchor_day=day,
        first_hour_of_anchor_extreme=anchor_hour['open_time'],anchor_extreme_final_at=anchor_daily['close_time'],
        alternative_price_was_future_on_Nov21=(c['scenario_id']==218 and day=='2025-11-21'),
        direction_of_observed_move=direction,common_prior_D1_ATR=atr,prices=prices,days=daily_rows,
        first_hour_closed_one_daily_ATR_from_both={k:first[k] for k in ('open_time','close_time','open','high','low','close')} if first else None,
        hours_trading_through_each_price_before_benchmark=exact,D1_sha256=digest(file),H1=src)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--fetch',action='store_true');opt=parser.parse_args()
    cases={c['scenario_id']:c for c in source_cases()}
    rows=[check(cases[k],a,b,d,side,ps,opt.fetch) for k,a,b,d,side,ps in PANELS]
    save(HERE/'hourly_reactions.json',dict(rows=rows,scope='The one-prior-D1-ATR reporting benchmark only locates the same observed price path. '
         'It does not classify a new level, create an entry, or suppress independent touches of either price.'))
    for r in rows:print(r['scenario'],r['anchor_day'],r['common_prior_D1_ATR'],(r['first_hour_closed_one_daily_ATR_from_both'] or {}).get('close_time'))
