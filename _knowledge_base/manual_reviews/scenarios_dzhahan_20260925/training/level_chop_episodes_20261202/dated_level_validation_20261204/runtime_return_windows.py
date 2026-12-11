"""Trace later closed H1 observations after the price cap first blocks an archived signal."""
from datetime import datetime, timezone
from runtime_audit import bars
from replay import DAY, HERE, read, save, source_cases
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.scenario_intraday_breakout import price_within_breakout_limit

HOUR = 3600000


def utc(t):
    return datetime.fromtimestamp(t/1000, timezone.utc).isoformat()


def run():
    originals = {r['scenario_id']:r for r in source_cases()}
    rows = []
    for decision in read(HERE/'runtime_audit.json')['rows']:
        if not (decision['before']['execution_signal'] and decision['after']['reason']=='breakout_entry_too_far_from_level'):
            continue
        case = originals[decision['scenario']]
        daily, hourly = [bars(case['source_'+tf+'_cache']) for tf in ('daily','hourly')]
        at, level = decision['info_cutoff'], case['level']
        source_open = case['signal_d1_open_time_ms']
        deadline = source_open+DAY+30*HOUR
        side = decision['before']['action']
        zone = sorted((level, level + (1 if side=='long' else -1)*level*.003))
        history = [b for b in hourly if at <= b['open_time_ms'] and b['close_time_ms'] <= deadline]
        assert [b['open_time_ms'] for b in history]==list(range(at,at+len(history)*HOUR,HOUR))
        intersects = next((b for b in history if b['high']>=zone[0] and b['low']<=zone[1]), None)
        first = None
        for b in history:
            cutoff = b['close_time_ms']
            if cutoff >= deadline:
                continue
            result = predict_active_scenario(daily,hourly,level,cutoff,source_open,
                         market_symbol=case['market_symbol'],market_category=case['market_category'])
            if result['execution_signal'] and result['action']==side:
                px=b['close']
                first=dict(utc=utc(cutoff),price=px,distance_pct=abs(px-level)/level*100,setup=result['selected_setup'],
                           within_limit=price_within_breakout_limit(px,level))
                break
        rows.append(dict(scenario=case['scenario_id'],level=level,side=side,blocked_at=utc(at),
                         entry_distance_pct=decision['distance_pct'],first_later_same_side_signal_at_H1_close=first,
                         later_H1_bars=len(history),window_end=utc(deadline),complete=bool(history and history[-1]['close_time_ms']==deadline),
                         first_hour_spanning_admissible_area=intersects['open_time'] if intersects else None))
    counts=dict(rejected=len(rows),full_windows=sum(r['complete'] for r in rows),
                range_met=sum(r['first_hour_spanning_admissible_area'] is not None for r in rows),
                observed_same_side_signal=sum(r['first_later_same_side_signal_at_H1_close'] is not None for r in rows))
    save(HERE/'runtime_return_windows.json',dict(counts=counts,cases=rows,
          scope='Only later H1 closes available in the archived scenario. Intrabar range is a price observation only. '
                'Later signals may have another setup; no minute-by-minute fills or target outcomes are inferred.'))
    print(counts)


if __name__=='__main__':
    run()
