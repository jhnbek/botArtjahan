"""Replay BTC intraday using only prices known at the clock, through both execution paths."""
from datetime import datetime
import runpy

from local_breakouts import HERE, TRAINING, DAY, HOUR, MINUTE, load, read, save
from frames import ROOT


def first_full_after_break(closed, level, day_open, direction='short'):
    if direction not in ('short', 'long'):
        raise ValueError(direction)
    sign = 1 if direction == 'long' else -1
    crossed = False
    for bar in closed:
        if bar['open_time_ms'] < day_open:
            continue
        near = bar['low'] if direction == 'long' else bar['high']
        if crossed and sign * (near - level) > 0:
            return bar
        if sign * (bar['open'] - level) <= 0 < sign * (bar['close'] - level):
            crossed = True
        elif sign * (bar['close'] - level) <= 0:
            crossed = False
    return None


def dual_prediction(scan, model, daily, hourly, level, permission, event, minutes):
    cutoff = event['observed_at_ms'] // HOUR * HOUR
    signal_open = permission - DAY
    by_cutoff = [b for b in daily if b['close_time_ms'] <= cutoff]
    closed = [b for b in hourly if b['close_time_ms'] <= cutoff]
    assert by_cutoff[-1]['close_time_ms'] <= cutoff == closed[-1]['close_time_ms']
    observed = [b for b in minutes if cutoff <= b['open_time_ms'] and b['close_time_ms'] <= event['observed_at_ms']]
    options = dict(intrahour_minutes=observed, conditional_local_level=True,
                   market_symbol='BTCUSDT', market_category='linear')
    args = by_cutoff, closed, level, cutoff, signal_open
    public = scan['predict_active_scenario'](*args, price_event=event, **options)
    ledger = scan['build_daily_prerequisite_ledger'](by_cutoff, level, permission, signal_open,
                market_symbol='BTCUSDT', market_category='linear', daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
    assessment = scan['count_prerequisites'](ledger['facts'], permission)
    features, snapshot = scan['build_inputs'](*args)
    cached = scan['execute_cached'](*args, model, features, snapshot, ledger, assessment, event, **options)
    assert cached == {k:v for k,v in public.items() if k != 'active_model'}
    assert not public['automatic_order_execution_allowed']
    return dict(observed_at_ms=event['observed_at_ms'], price=event['price'], action=public['action'],
                execution_signal=public['execution_signal'], setup=public['selected_setup'], reason=public['reason'],
                distance_pct=abs(event['price']-level)/level*100, public_cached_match=True), assessment


def run():
    archive = read(HERE/'local_entry_evidence.json')['cases']
    case = next(r for r in archive if r['day'] == '2025-09-22')
    level = case['level']
    day = case['condition']['daily_signal_bar']['open_time_ms']
    hourly = read(ROOT/read(HERE/case['source'])['hourly']['file'])['bars']
    daily = read(TRAINING/'bybit_history/bybit_linear_BTCUSDT_1d_1704067200000_1790467200000.json')['bars']
    minutes, source = load('1m', day, day + 4*HOUR)
    for i in range(4):
        chunk = minutes[i*60:(i+1)*60]
        hour = next(b for b in hourly if b['open_time_ms'] == day+i*HOUR)
        assert [chunk[0]['open'],max(b['high'] for b in chunk),min(b['low'] for b in chunk),chunk[-1]['close']] == [
               hour[k] for k in ('open','high','low','close')]
    scan = runpy.run_path(str(TRAINING/'portfolio_sep_3r_current_20261014/scan_current.py'))
    model = scan['load_active_model']()
    confirmation = first_full_after_break([b for b in hourly if b['close_time_ms'] <= day+2*HOUR], level, day)
    at = confirmation['close_time_ms']
    assert confirmation['open_time_ms'] == day+HOUR and at == day+2*HOUR
    assert confirmation['high'] == 114692.7 and confirmation['close'] == 114204.3
    zone = [level * (1-.003), level * (1-.002)]
    first_range = next(b for b in minutes if b['open_time_ms'] >= at and b['low'] <= zone[1] and b['high'] >= zone[0])
    first_open = next(b for b in minutes if b['open_time_ms'] >= at and zone[0] <= b['open'] <= zone[1])
    rows = []
    for i in (0,60,120,121):
        b = minutes[i]
        event = dict(observed_at_ms=b['open_time_ms'], price=b['open'])
        if i:
            event['previous_price'] = minutes[i-1]['open']
        row, votes = dual_prediction(scan, model, daily, hourly, level, day, event, minutes)
        rows.append(dict(utc=b['open_time'], **row))
    assert [r['execution_signal'] for r in rows] == [False,False,False,True] and rows[-1]['action'] == 'short'
    assert first_range['open_time_ms'] == at and first_open['open_time_ms'] == at + MINUTE
    assert rows[-1]['price'] == first_open['open'] == 114395.5
    later = []
    for item in archive:
        signal = item['signal']
        if not signal:
            continue
        t = int(datetime.fromisoformat(signal['time']).timestamp() * 1000)
        permission = int(datetime.fromisoformat(item['day']+'T00:00:00+00:00').timestamp()*1000)+DAY
        prices,_ = load('1m', permission-MINUTE, permission+30*HOUR)
        joined = {b['open_time_ms']:b for b in prices}
        event = dict(observed_at_ms=t,price=joined[t]['open'],previous_price=joined[t-MINUTE]['open'])
        hours = read(ROOT/read(HERE/item['source'])['hourly']['file'])['bars']
        new,_ = dual_prediction(scan,model,daily,hours,item['level'],permission,event,prices)
        assert new['price'] == signal['price'] and not new['execution_signal']
        later.append(dict(level=item['level'],day=item['day'],former_signal=signal,now=new))
    assert len(later) == 4
    late = next(r for r in later if r['day'] == case['day'])
    save(HERE/'BTC_114710_author_intraday.json',dict(level=level,market='BTCUSDT',
         status='author_confirmed_short_setup_and_general_distance_limit',confirmation_at_UTC=confirmation['close_time'],
         first_breaking_H1=next(b for b in hourly if b['open_time_ms'] == day),confirmation_H1=confirmation,
         executable_at_confirmation=False,confirmation_distance_pct=rows[-2]['distance_pct'],
         zone=zone,first_minute_range_in_zone=first_range,first_eligible_M1_open_utc=first_open['open_time'],
         first_eligible_M1_open=first_open['open'],first_eligible_M1_distance_pct=rows[-1]['distance_pct'],
         prior_D1_counts=votes['counts'],prior_D1_votes=[(v['prerequisite_id'],v['direction']) for v in votes['votes']],
         prices=rows,minute_source=source,rejected_next_midnight=late,
         scope='Last completed D1 and closed H1 only. Minute range locates the first contact to one minute; '
               'minute opens are observable quotes and do not establish fills.'))
    save(HERE/'runtime_breakout_check.json',dict(ordinary_breakout_max_distance_pct=.3,
         intraday=rows,former_first_signals=later,public_vs_cached_checks=len(rows)+len(later),
         scope='Archived first-signal clocks and four intraday observations. Later reentries were not tested.'))
    print([(r['utc'],r['action'],r['reason']) for r in rows])
    print([(r['day'],r['now']['reason']) for r in later])


if __name__ == '__main__':
    run()
