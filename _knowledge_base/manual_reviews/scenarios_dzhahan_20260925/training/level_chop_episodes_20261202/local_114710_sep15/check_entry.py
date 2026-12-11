"""Replay the reviewed local price after the 15 September 2025 D1 false breakout."""
from collections import Counter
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
START, LEVEL = 1757980800000, 114710.0
END = START + 30 * HOUR


def quotes(interval, start):
    cache = HERE / 'market'
    assert (cache / f'bybit_linear_BTCUSDT_{interval}_{start}_{END}.json').is_file()
    result = BybitHistoryClient(cache_dir=cache).fetch_range(
        'BTCUSDT', interval, start, END, category='linear', as_of_ms=END)
    assert result['cache_hit'] and result['coverage_complete']
    return result['bars'], result['source_cache_sha256']


def verify_ohlc(source_bars, target):
    ohlc = [source_bars[0]['open'], max(b['high'] for b in source_bars),
            min(b['low'] for b in source_bars), source_bars[-1]['close']]
    assert ohlc == [target[k] for k in ('open', 'high', 'low', 'close')]


def main():
    scanner = runpy.run_path(str(TRAINING / 'portfolio_sep_3r_current_20261014/scan_current.py'))
    model = scanner['load_active_model']()
    source = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    daily = [dict(b, close_time_ms=b['open_time_ms'] + DAY) for b in json.loads(source.read_bytes())['bars']
             if b['open_time_ms'] + DAY <= END]
    hourly, hour_hash = quotes('1h', START - 15 * DAY)
    minutes, minute_hash = quotes('1m', START - MINUTE)
    minute = {b['open_time_ms']: b for b in minutes}
    for b in hourly:
        opened = b['open_time_ms']
        if START <= opened < END:
            verify_ohlc([minute[t] for t in range(opened, opened + HOUR, MINUTE)], b)
    for b in daily[-3:]:
        span = [h for h in hourly if b['open_time_ms'] <= h['open_time_ms'] < b['close_time_ms']]
        assert len(span) == 24
        verify_ohlc(span, b)
    signal = START - DAY
    closed = [b for b in daily if b['close_time_ms'] <= START]
    previous, setup = closed[-2:]
    assert previous['low'] > LEVEL and setup['low'] < LEVEL < min(setup['open'], setup['close'])
    ledger = scanner['build_daily_prerequisite_ledger'](closed, LEVEL, START, signal,
        market_symbol='BTCUSDT', market_category='linear', daily_scale_method=scanner['AUTHOR_DAILY_SCALE'])
    assessment = scanner['count_prerequisites'](ledger['facts'], START)
    reasons = Counter()
    observations = public_checks = 0
    signal_result = None
    first_zone = None
    rejection_in_zone = Counter()
    for cutoff in range(START, END, HOUR):
        d = [b for b in daily if b['close_time_ms'] <= cutoff]
        h = [b for b in hourly if b['close_time_ms'] <= cutoff]
        features, snapshot = scanner['build_inputs'](d, h, LEVEL, cutoff, signal)
        for at in range(cutoff, cutoff + HOUR, MINUTE):
            event = dict(observed_at_ms=at, price=minute[at]['open'], previous_price=minute[at - MINUTE]['open'])
            observed = [minute[t] for t in range(cutoff,at,MINUTE)]
            decision = scanner['execute_cached'](d,h,LEVEL,cutoff,signal,model,features,snapshot,ledger,assessment,event,
                                                  intrahour_minutes=observed, conditional_local_level=True)
            in_zone = 1.002 * LEVEL <= event['price'] <= 1.003 * LEVEL
            public = scanner['predict_active_scenario'](d,h,LEVEL,cutoff,signal,price_event=event,
                                                        market_symbol='BTCUSDT',market_category='linear',
                                                        intrahour_minutes=observed, conditional_local_level=True)
            provenance = public.pop('active_model')
            assert public == decision and not decision['automatic_order_execution_allowed']
            public_checks += 1
            observations += 1
            data = dict(at_utc=scanner['utc'](at),price=event['price'],reason=decision['reason'],
                        action=decision['action'],setup=decision.get('selected_setup'),
                        condition=decision.get('execution_condition'),execution_signal=decision['execution_signal'])
            if in_zone and first_zone is None:
                first_zone = data
            if decision['execution_signal']:
                signal_result = data
                break
            reasons[decision['reason']] += 1
            if in_zone:
                rejection_in_zone[decision['reason']] += 1
        if signal_result:
            break
    first_range = next((b for b in minutes if START <= b['open_time_ms'] < END
                        and b['low'] <= LEVEL * 1.003 and b['high'] >= LEVEL * 1.002), None)
    report = dict(scenario_D1=setup, prior_D1=previous, level=LEVEL,
                  start_utc=scanner['utc'](START),end_exclusive_utc=scanner['utc'](END),
                  tick_source='actual M1 opens, observed on their timestamp after closed D1/H1',
                  scope='local quote supplied conditionally for comparison to the author-reviewed setup',
                  daily_counts=assessment['counts'], daily_assessment=assessment, first_zone=first_zone,
                  first_minute_range_intersecting_zone=first_range,
                  first_signal=signal_result, observations=observations, public_parity_checks=public_checks,
                  wait_reasons=dict(reasons), wait_reasons_inside_long_zone=dict(rejection_in_zone),
                  model=provenance, cache_hashes={'H1':hour_hash,'M1':minute_hash})
    (HERE / 'entry.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(assessment['counts'], observations, signal_result['at_utc'] if signal_result else None, reasons)


if __name__ == '__main__':
    main()
