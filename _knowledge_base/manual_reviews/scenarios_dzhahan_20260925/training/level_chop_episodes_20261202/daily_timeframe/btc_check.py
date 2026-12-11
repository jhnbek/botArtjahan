"""Verify the dated BTC decisions and the closure of daily chop on their own clocks."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
TRAINING=HERE.parent.parent
ROOT=next(p for p in TRAINING.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.false_breakout_context import level_piercing_confirmed
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_daily_chop import unresolved_daily_chop

LEVEL=114710.
SOURCE=TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def read(path):
    return json.loads(path.read_bytes())


def check_signal(daily, day, at, hpath, mpath):
    cutoff=int(datetime.fromisoformat(at).timestamp()*1000)
    signal=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)
    hours=[b for b in read(hpath)['bars'] if b['close_time_ms']<=cutoff]
    minutes={b['open_time_ms']:b for b in read(mpath)['bars']}
    clock=hours[-1]['close_time_ms']
    assert clock<=cutoff<clock+HOUR
    d=[b for b in daily if b['close_time_ms']<=cutoff]
    price=minutes[cutoff]['open']
    result=predict_active_scenario(d,hours,LEVEL,clock,signal,market_symbol='BTCUSDT',market_category='linear',
        conditional_local_level=True, intrahour_minutes=[minutes[t] for t in range(clock,cutoff,60000)],
        price_event=dict(observed_at_ms=cutoff,price=price,previous_price=minutes[cutoff-60000]['open']))
    return dict(observed=at,price=price,action=result['action'],setup=result['selected_setup'],
        reason=result['reason'],chop=result.get('daily_chop_guard') or result.get('daily_chop_observation'),
        last_closed_D1=d[-1]['open_time'],last_closed_H1=hours[-1]['open_time'])


def main():
    daily=[dict(b,close_time_ms=b['open_time_ms']+DAY) for b in read(SOURCE)['bars']]
    source=HERE.parent/'local_watch/entry_114710_2025-10-26.json'
    original=read(source)
    oct_hours,oct_minutes=[ROOT/original[k]['file'] for k in ('hourly','minutes')]
    october=check_signal(daily,'2025-10-26',original['first_signal']['time'],oct_hours,oct_minutes)
    assert october['action']=='long' and october['chop'] is None
    sep=HERE.parent/'local_114710_sep15'
    september=check_signal(daily,'2025-09-15',read(sep/'entry.json')['first_signal']['at_utc'],
        next((sep/'market').glob('*_1h_*.json')),next((sep/'market').glob('*_1m_*.json')))
    assert september['action']=='long' and not september['chop']
    d1=[dict(day=b['open_time'][:10],closed_utc=datetime.fromtimestamp(b['close_time_ms']/1000,timezone.utc).isoformat(),
             low=b['low'],high=b['high'],active=bool(unresolved_daily_chop(daily,LEVEL,b['close_time_ms'])))
        for b in daily if '2025-10-26'<=b['open_time'][:10]<='2025-10-29']
    assert [b['active'] for b in d1]==[False,True,True,False]
    m=[b for b in read(oct_minutes)['bars'] if b['open_time'][:10]=='2025-10-27']
    touch=next(b for b in m if b['low']<=LEVEL<=b['high'])
    before=check_signal(daily,'2025-10-26',touch['open_time'],oct_hours,oct_minutes)
    after=check_signal(daily,'2025-10-26',touch['close_time'],oct_hours,oct_minutes)
    assert before['chop'] is None and after['chop'] is None
    first_high=next(b['open_time'] for b in m if level_piercing_confirmed(LEVEL,b['high'],'long'))
    first_open=next(b['open_time'] for b in m if level_piercing_confirmed(LEVEL,b['open'],'long'))
    review=read(HERE.parent/'local_watch/author_oct27_at_decision.json')
    assert review['level']==LEVEL and review['entry_permitted_at_decision'] and review['direction']==october['action']
    assert datetime.fromisoformat(review['decision_utc'])==datetime.fromisoformat(october['observed'])
    report=dict(october_author_long_at_decision=True,october_matches_author=True,level=LEVEL,daily=d1,first_touch_minute=touch,at_minute_open=before,at_minute_close=after,
                first_minute_containing_second_cross=first_high,
                first_sampled_M1_open_beyond_boundary=first_open,october=october,september=september)
    (HERE/'btc_closed_D1.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(october,september)


if __name__=='__main__':
    main()
