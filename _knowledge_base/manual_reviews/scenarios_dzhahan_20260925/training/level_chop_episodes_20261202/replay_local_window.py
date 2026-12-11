"""Conditional execution audit of the reviewed local price on the actual 30-hour window."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.scenario_bybit_history import BybitHistoryClient

MINUTE,HOUR,DAY=60000,3600000,86400000
OPEN=1759276800000
END=OPEN+30*HOUR
LEVEL=114710.


def read(path):
    return json.loads(path.read_bytes())


def load(interval,start):
    result=BybitHistoryClient(cache_dir=OUT/'market').fetch_range('BTCUSDT',interval,start,END,
                                                                  category='linear',as_of_ms=END)
    assert result['coverage_complete'] and result['bar_count']==result['expected_closed_bar_count']
    return result['bars'],result['source_cache_sha256']


def main():
    before=read(OUT/'local_before_2025-09-30.json')
    origin=next(r for r in before['rows'] if r['price']==LEVEL)
    assert origin['found_before_open'] and not origin['working_before_pattern']
    state=read(T/'contact_LP_credit_20261202/source_preferences_v53.json')
    local=next(r for r in state['author_optional_working_level_reviews']
               if r['id']=='A20261120_114710_LOCAL_ONLY_EXCELLENT_ENTRY')
    assert local['price']==LEVEL and origin['origin'][:10]==local['bsu_date']
    scanfile=T/'portfolio_sep_3r_current_20261014/scan_current.py'
    scan=runpy.run_path(str(scanfile))
    model=scan['load_active_model']()
    daily=[{**r,'close_time_ms':r['open_time_ms']+DAY} for r in read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
           if r['open_time_ms']+DAY<=END]
    hourly,hhash=load('1h',OPEN-15*DAY)
    minutes,mhash=load('1m',OPEN-MINUTE)
    minute={b['open_time_ms']:b for b in minutes}
    h_by_time={b['open_time_ms']:b for b in hourly}
    for cutoff in range(OPEN,END,HOUR):
        chunk=[minute[at] for at in range(cutoff,cutoff+HOUR,MINUTE)]
        hourly_bar=h_by_time[cutoff]
        agg=(chunk[0]['open'],max(b['high'] for b in chunk),min(b['low'] for b in chunk),chunk[-1]['close'])
        assert agg==tuple(hourly_bar[k] for k in ('open','high','low','close'))
    for b in daily[-2:]:
        span=[h_by_time[b['open_time_ms']+i*HOUR] for i in range(24)]
        assert (span[0]['open'],max(r['high'] for r in span),min(r['low'] for r in span),span[-1]['close'])==tuple(b[k] for k in ('open','high','low','close'))
    signal_open=OPEN-DAY
    initial=[b for b in daily if b['close_time_ms']<=OPEN]
    ledger=scan['build_daily_prerequisite_ledger'](initial,LEVEL,OPEN,signal_open,
                market_symbol='BTCUSDT',market_category='linear',daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
    assessment=scan['count_prerequisites'](ledger['facts'],OPEN)
    first=None
    reasons=Counter()
    observations=0
    public_checks=0
    for cutoff in range(OPEN,END,HOUR):
        d=[b for b in daily if b['close_time_ms']<=cutoff]
        h=[b for b in hourly if b['close_time_ms']<=cutoff]
        features,snapshot=scan['build_inputs'](d,h,LEVEL,cutoff,signal_open)
        for at in range(cutoff,cutoff+HOUR,MINUTE):
            event=dict(price=minute[at]['open'],previous_price=minute[at-MINUTE]['open'],observed_at_ms=at)
            observed=[minute[t] for t in range(cutoff,at,MINUTE)]
            decision=scan['execute_cached'](d,h,LEVEL,cutoff,signal_open,model,features,snapshot,ledger,assessment,event,
                                            intrahour_minutes=observed,conditional_local_level=True)
            observations+=1
            if decision['execution_signal'] or at==cutoff or at==cutoff+HOUR-MINUTE:
                direct=scan['predict_active_scenario'](d,h,LEVEL,cutoff,signal_open,price_event=event,
                                                       market_symbol='BTCUSDT',market_category='linear',
                                                       intrahour_minutes=observed,conditional_local_level=True)
                provenance=direct.pop('active_model')
                assert direct==decision and not decision['automatic_order_execution_allowed']
                public_checks+=1
            if decision['execution_signal']:
                first=dict(at=at,utc=scan['utc'](at),price=event['price'],direction=decision['action'],
                           setup=decision['selected_setup'],condition=decision['execution_condition'])
                break
            reasons[decision['reason']]+=1
        if first:
            break
    report=dict(price=LEVEL,scope='Conditional on separately allowing the source-reviewed local quote; the native main working chart excluded it.',
                scenario_open=scan['utc'](signal_open),window_start=scan['utc'](OPEN),window_end_exclusive=scan['utc'](END),
                all_30h_observed=observations==1800,minutes_checked_until_first_or_expiry=observations,first_signal=first,
                reasons=dict(reasons),daily_prerequisites=assessment['counts'],public_parity_checks=public_checks,
                quote_sampling='actual minute opens with previous minute open',model=provenance,
                bar_source_hashes={'H1':hhash,'M1':mhash},historical_working=origin['working_before_pattern'],
                local_source=local['author_source'],outcome_or_excellent_entry_label=None)
    (OUT/'local_window.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(assessment['counts'],observations,first,reasons,flush=True)


if __name__=='__main__':
    main()
