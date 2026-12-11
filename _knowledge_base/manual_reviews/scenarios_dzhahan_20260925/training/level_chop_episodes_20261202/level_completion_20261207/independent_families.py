"""Check whether local-level comparisons can interpret a first signal without supplying the author's entry family."""
import argparse
from local_pair import HERE,STUDY,TRAINING,DAY,HOUR,inputs,digest,read,save,utc
from entry_scan import run_job
from level_entry_panel import engine
from replay import source_cases
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr

FAMILIES={156:'D1_LP_proximity',177:'new_full_H1_or_1ATR',292:'D1_LP_proximity'}
SRC=TRAINING/'author_daily_false_breakout_20260929.json'

def cases():
    teaching=read(SRC)['author_teaching']
    for c in source_cases():
        sid=c['scenario_id']
        if sid not in FAMILIES:continue
        assert str(sid) in teaching
        day=c['signal_d1_open_time_ms']
        at=day+DAY
        yield dict(key='control_'+str(sid),clock=c['market_symbol']+'_'+utc(day)[:10],market=c['market_symbol'],
                   permission=at,start=at,end=at+30*HOUR,level=c['level'],local=False,side=c['direction'],scenario_ids=[sid],
                   methods=['without_supplied_family'],day=utc(day)[:10],daily=c['source_daily_cache'],daily_digest=c['source_daily_cache_sha256'],
                   hourly=c['source_hourly_cache'],hourly_digest=c['source_hourly_cache_sha256'],source_level_method=c['level_method'])

def main(fetch):
    rows=[]
    for j in cases():
        d,h,m,refs=inputs(j,fetch);at=j['permission'];p=j['level'];sid=j['scenario_ids'][0]
        daily=[b for b in d if b['close_time_ms']<=at];hourly=[b for b in h if b['close_time_ms']<=at]
        events=analyze_prerequisites_with_author_atr(daily,p)['evidence'][j['side']]
        assert daily[-1]['close_time_ms']==hourly[-1]['close_time_ms']==at
        confirms=0
        for bar in reversed(hourly):
            confirmed=bar['low']>p if j['side']=='long' else bar['high']<p
            if not confirmed:break
            confirms+=1
        rec=run_job(j,*engine(),first_only=True)
        rows.append(dict(scenario=sid,author_family=FAMILIES[sid],level=j['level'],level_source=j['source_level_method'],
            close_utc=utc(at),market=j['market'],
            D1_close_distance_pct=100*abs(daily[-1]['close']-p)/p,whole_H1_at_close=confirms,
            D1_LP=[r['code'] for r in events if r['known_at_ms']==at],first_signal=rec['first_signal'],
            first_observed_price=m[1]['open'],source_hashes=refs,public_checks=rec['public_checks'],
            counts=rec['prerequisite_counts'],minute_observations=rec['checked_minute_opens'],
            in_cap_prices=rec['in_cap_prices_on_original_side'],wait_reasons=rec['wait_reasons']))
    reference=read(STUDY.parent/'remaining_levels/pre_entry_comparison.json')
    btc_file=STUDY.parent/'author_answers_20261207/BTC_results.json'
    btc=read(btc_file)
    save(HERE/'independent_families.json',dict(controls=rows,local_predecision_comparisons=reference['rows'],
        local_first_signal_comparisons=btc,
        source_hashes={f.name:digest(f) for f in (SRC,STUDY.parent/'remaining_levels/pre_entry_comparison.json',btc_file)},
        scope='Independent of these BTC price pairs. These are previously taught entry examples, revisited only to interpret entry evidence for level comparisons. '
              'Same active model, original chart-estimated prices, no entry-family binding, no teacher input to the runtime. These results do not train a scenario model.'))
    for r in rows:print(r['scenario'],r['D1_LP'],r['whole_H1_at_close'],round(r['D1_close_distance_pct'],3),(r['first_signal'] or {}).get('utc'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fetch',action='store_true');main(p.parse_args().fetch)
