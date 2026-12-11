"""Observe the active scenario model on actual minute opens for a supplied local level."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(parent for parent in TRAINING.parents if (parent / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.scenario_bybit_history import BybitHistoryClient

MINUTE, HOUR, DAY = 60000, 3600000, 86400000


def load_bars(interval, start, end):
    covering = []
    for folder in (HERE / 'market', TRAINING / 'bybit_history'):
        for path in folder.glob(f'bybit_linear_BTCUSDT_{interval}_*.json'):
            first, last = map(int, path.stem.rsplit('_', 2)[-2:])
            if first <= start and last >= end:
                covering.append((last - first, first, last, path))
    _, first, last, path = min(covering)
    data = BybitHistoryClient(cache_dir=path.parent).fetch_range(
        'BTCUSDT', interval, first, last, category='linear', as_of_ms=end)
    bars = [b for b in data['bars'] if start <= b['open_time_ms'] < end]
    step = HOUR if interval == '1h' else MINUTE
    assert data['cache_hit'] and [b['open_time_ms'] for b in bars] == list(range(start, end, step))
    return bars, dict(file=path.relative_to(ROOT).as_posix(), digest=data['source_cache_sha256'])


def run(setup_day, price, output=None):
    signal = int(datetime.strptime(setup_day,'%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp()*1000)
    start, end = signal + DAY, signal + DAY + 30*HOUR
    scan = runpy.run_path(str(TRAINING / 'portfolio_sep_3r_current_20261014/scan_current.py'))
    verify_ohlc = runpy.run_path(str(HERE.parent / 'local_114710_sep15/check_entry.py'))['verify_ohlc']
    model = scan['load_active_model']()
    source = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    daily = [dict(b,close_time_ms=b['open_time_ms']+DAY) for b in json.loads(source.read_bytes())['bars']
             if b['open_time_ms']+DAY <= end]
    h, hsource = load_bars('1h', start - 15*DAY, end)
    m, msource = load_bars('1m', start - MINUTE, end)
    minute = {b['open_time_ms']:b for b in m}
    for b in daily[-3:]:
        span = [r for r in h if b['open_time_ms'] <= r['open_time_ms'] < b['close_time_ms']]
        assert len(span)==24
        verify_ohlc(span,b)
    for bar in h:
        at = bar['open_time_ms']
        if at >= start:
            verify_ohlc([minute[t] for t in range(at,at+HOUR,MINUTE)],bar)

    initial = [b for b in daily if b['close_time_ms']<=start]
    ledger = scan['build_daily_prerequisite_ledger'](initial,price,start,signal,market_symbol='BTCUSDT',
                market_category='linear',daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
    assessment = scan['count_prerequisites'](ledger['facts'],start)
    reasons = Counter()
    checks = count = 0
    hit = None
    for cutoff in range(start,end,HOUR):
        closed_d = [b for b in daily if b['close_time_ms']<=cutoff]
        closed_h = [b for b in h if b['close_time_ms']<=cutoff]
        features,snap = scan['build_inputs'](closed_d,closed_h,price,cutoff,signal)
        for t in range(cutoff,cutoff+HOUR,MINUTE):
            event = dict(observed_at_ms=t,price=minute[t]['open'],previous_price=minute[t-MINUTE]['open'])
            observed = [minute[ts] for ts in range(cutoff,t,MINUTE)]
            decision = scan['execute_cached'](closed_d,closed_h,price,cutoff,signal,model,features,snap,
                                              ledger,assessment,event, intrahour_minutes=observed,
                                              conditional_local_level=True)
            count += 1
            if decision['execution_signal'] or t in (cutoff,cutoff+HOUR-MINUTE):
                public = scan['predict_active_scenario'](closed_d,closed_h,price,cutoff,signal,
                                 price_event=event,market_symbol='BTCUSDT',market_category='linear',
                                 intrahour_minutes=observed,conditional_local_level=True)
                provenance = public.pop('active_model')
                assert public==decision and not decision['automatic_order_execution_allowed']
                checks += 1
            if decision['execution_signal']:
                hit = dict(time=scan['utc'](t),price=event['price'],direction=decision['action'],
                           reason=decision['reason'],setup=decision['selected_setup'])
                break
            reasons[decision['reason']] += 1
        if hit:
            break
    report = dict(level=price,D1_open=setup_day,start_utc=scan['utc'](start),end_exclusive_utc=scan['utc'](end),
        entry_model=provenance,local_supplied_conditionally=True,observations=count,public_checks=checks,
        sampled='real M1 opens until first signal or 30h expiry',daily_counts=assessment['counts'],
        votes=[(v['prerequisite_id'],v['direction']) for v in assessment['votes']],
        first_signal=hit,wait_reasons=dict(reasons),hourly=hsource,minutes=msource)
    (output or HERE/f'entry_{int(price)}_{setup_day}.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(setup_day,price,count,hit)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('day')
    cli.add_argument('price',type=float)
    cli.add_argument('--output',type=Path)
    args = cli.parse_args()
    run(args.day,args.price,args.output)
