"""Compare the public executor before/after the intraday rule at each archived case's original decision clock."""
from collections import Counter
from functools import lru_cache
from unittest.mock import patch
from replay import HERE, TRAINING, read, save, source_cases
from knowledge_bot.active_scenario_model import predict_active_scenario


@lru_cache(maxsize=8)
def bars(source):
    return read(TRAINING.parent/source)['bars']


def run():
    rows=[]
    counts=Counter()
    for r in sorted(source_cases(),key=lambda r:(r['market_symbol'],r['decision_time_ms'])):
        at=r['decision_time_ms']
        args=(bars(r['source_daily_cache']),bars(r['source_hourly_cache']),r['level'],at,r['signal_d1_open_time_ms'])
        kwargs=dict(market_symbol=r['market_symbol'],market_category=r['market_category'])
        with patch('knowledge_bot.scenario_author_daily_atr.apply_intraday_breakout', lambda base,*a,**kw:base), \
             patch('knowledge_bot.scenario_author_daily_atr.apply_breakout_entry_distance', lambda base,*a,**kw:base):
            old=predict_active_scenario(*args,**kwargs)
        new=predict_active_scenario(*args,**kwargs)
        def summary(v):
            return {k:v[k] for k in ('action','execution_signal','selected_setup','reason','predicted_direction')}
        counts['scenarios']+=1
        counts['signals_before']+=bool(old['execution_signal'])
        counts['signals_after']+=bool(new['execution_signal'])
        counts['action_changed']+=new['action']!=old['action']
        counts['signal_changed']+=new['execution_signal']!=old['execution_signal']
        if (new['execution_signal'] and new['action']!=r['direction']):counts['new_signals_opposite_chart_direction']+=1
        if (old['execution_signal'] and old['action']!=r['direction']):counts['old_signals_opposite_chart_direction']+=1
        last_close=next(b['close'] for b in bars(r['source_hourly_cache']) if b['close_time_ms']==at)
        rows.append(dict(scenario=r['scenario_id'],market=r['market_symbol'],split=r['split'],info_cutoff=at,
                         level=r['level'],closed_H1_price=last_close,distance_pct=100*abs(last_close-r['level'])/r['level'],
                         original_chart_side=r['direction'],before=summary(old),after=summary(new)))
    assert counts['scenarios']==404
    save(HERE/'runtime_audit.json',dict(counts=counts,rows=rows,
         scope='One original archived decision clock per scenario, no manual review inputs or intrabar quotes. '
               'These clocks can differ from later corrected timing labels. Not trade accuracy or profitability.'))
    print(counts,[r['scenario'] for r in rows if r['before']['action']!=r['after']['action']])


if __name__=='__main__':run()
