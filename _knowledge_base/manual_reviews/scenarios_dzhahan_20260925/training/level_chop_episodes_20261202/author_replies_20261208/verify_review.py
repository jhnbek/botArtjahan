"""Audit clocks, data lineage, separate independent signals from positions already open, and validate replay coverage."""
from collections import Counter
from pathlib import Path
from review_data import HERE, PREVIOUS, TRAIN, MARKETS, DAY, END, stamp, read, save, digest, utc
from entry_comparison import hours, daily, job_list, path_for, minutes
from apply_review import eligible
from knowledge_bot.scenario_intraday_breakout import price_within_breakout_limit

def main():
    report=read(HERE/'entry_results.json');jobs=job_list()
    assert len({path_for(j) for j in jobs})==report['replayed_price_cycles']
    sources={};signals=set();parity=checked=0
    for j in jobs:
        r=read(path_for(j));checked+=r['checked_in_band'];parity+=r['public_checks']
        for src in r['sources']:
            path,checksum=src['file'],src['sha256']
            if path in sources:assert sources[path]==checksum
            else:
                assert digest(TRAIN.parent/path)==checksum
                sources[path]=checksum
        if (s:=r['first_signal']):
            assert r['public_checks'] and r['permission']<=s['observed_at_ms']<r['permission']+30*3600000
            assert price_within_breakout_limit(s['entry'],s['level'])
            signals.add((s['market'],s['level'],s['observed_at_ms'],s['direction'],s['entry']))
    emitted=[r['signal'] for r in report['signals']]
    assert len(signals)==len(emitted)
    assert signals=={(s['market'],s['level'],s['observed_at_ms'],s['direction'],s['entry']) for s in emitted}
    checks=0
    for m in MARKETS:
        hs=hours(m)[2]
        for b in daily(m)[0]:
            if b['open_time_ms'] not in hs:continue
            chunk=[hs[b['open_time_ms']+i*3600000] for i in range(24)]
            assert (chunk[0]['open'],max(x['high'] for x in chunk),min(x['low'] for x in chunk),chunk[-1]['close'])==tuple(b[k] for k in ('open','high','low','close'))
            checks+=1
    comparison={}
    cuts={'BTCUSDT':'2025-12-04','LDOUSDT':'2026-06-04','VIRTUALUSDT':'2026-09-28'}
    for m,(_,levels) in MARKETS.items():
        comparison[m]={}
        for lv in levels:
            rows=sorted((r for r in report['signals'] if r['signal']['level']==lv and r['signal']['market']==m),key=lambda r:r['signal']['observed_at_ms'])
            views={}
            for variant in report['summary'][m][str(lv)]['outcomes']:
                before=Counter();forward=Counter();skipped=[];until=0
                for r in rows:
                    s=r['signal'];ex=r['exits'][variant];state=ex['result']
                    if state=='no_causal_stop':
                        if s['observed_at_ms']<stamp(cuts[m]):before[state]+=1
                        if s['observed_at_ms']>=until:forward[state]+=1
                        continue
                    assert all(ts<=s['observed_at_ms'] for ts in ex['stop_evidence']['anchor_known_times_ms'])
                    if ex.get('known_utc'):
                        assert s['observed_at_ms']<=stamp(ex['known_utc'])<=END
                    if s['observed_at_ms']<stamp(cuts[m]):
                        before[state if stamp(ex['known_utc'])<=stamp(cuts[m]) else 'open_at_cutoff']+=1
                    if s['observed_at_ms']<until:
                        skipped.append(s['utc']);continue
                    forward[state]+=1;until=stamp(ex['known_utc'])
                views[variant]=dict(known_at_review=before,one_position_per_level=forward,skipped_while_open=skipped)
            comparison[m][str(lv)]=views
    anchors=read(HERE/'D1_anchors.json')
    for r in anchors:
        time=stamp(r['first_available_after_close'])
        assert eligible(r,time) and not eligible(r,time-1)
        try:eligible({**r,'formation_timeframe':'1H'},time)
        except ValueError:pass
        else:raise AssertionError('Hourly origin accepted')
    for m in MARKETS:
        record=read(HERE/(m+'_D1.json'))
        assert all('/bybit_linear_'+m+'_1d_' in src['file'] for src in record['sources'])
    save(HERE/'verification.json',dict(checked_M1_open_quotes=checked,public_entry_checks=parity,price_cycles=len(jobs),
        distinct_signals=len(signals),D1_verified_against_all_24_hours=checks,market_files_verified=len(sources),
        historical_views=comparison,asof_dates=cuts))
if __name__=='__main__':main()
