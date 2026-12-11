"""Replay dated LDO level selections from closed Bybit linear D1 bars, without supplying author labels."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent/'independent_level_checks_20261204'
sys.path.insert(0,str(STUDY))
from entry_cases import DAY, TRAINING, digest, read, save
from replay import discover_author_daily_levels

LEVEL = 0.3331
CASE_CUTOFF = '2026-06-04'
DATES = ('2026-06-02','2026-08-02','2026-08-04','2026-11-10')
STRONG = {'2026-06-02','2026-08-04'}
CLOCKS = ('2026-06-03',CASE_CUTOFF,'2026-08-03','2026-08-05','2026-11-11')


def market_history():
    archive = read(STUDY/'LDO_359_20260523.json')
    paths = [TRAINING.parent/archive['source'],
             HERE/'market/bybit_linear_LDOUSDT_1d_1790467200000_1794268800000.json',
             HERE/'market/bybit_linear_LDOUSDT_1d_1794268800000_1794355200000.json']
    assert digest(paths[0])==archive['source_sha256']
    bars = []
    refs = []
    for path in paths:
        payload = read(path)
        identity = payload['identity']
        assert (identity['symbol'],identity['category'],identity['interval'])==('LDOUSDT','linear','1d')
        assert all(b['close_time_ms']<=payload['exchange_snapshot_ms'] for b in payload['bars'])
        bars.extend(payload['bars'])
        refs.append(dict(path=path.relative_to(TRAINING.parent).as_posix(),sha256=digest(path),
                         first=payload['bars'][0]['open_time'],last=payload['bars'][-1]['open_time']))
    assert all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(bars,bars[1:]))
    return bars,refs


def as_of(clock):
    bars,_ = market_history()
    at = int(datetime.fromisoformat(clock).replace(tzinfo=timezone.utc).timestamp()*1000)
    window = [b for b in bars if at-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=at]
    assert len(window)==365 and window[-1]['close_time_ms']==at
    result = discover_author_daily_levels(window,at)
    rows = result['selection_audit']
    exact = [r for r in rows if r['price']==LEVEL]
    assert len(exact)<=1
    kept = sorted(r['price'] for r in rows if r['decision']=='kept')
    out = dict(cutoff_utc=clock,exact_selected=LEVEL in kept,exact_generated=bool(exact),
               nearest_working_price=min(kept,key=lambda p:abs(p-LEVEL)) if kept else None)
    if exact:
        row = exact[0]
        origin = row['bsu_index']
        own = row['independent_strength']
        out.update(origin=row['bsu_time'][:10],decision=row['decision'],reasons=row['reasons'],
                   representative=row.get('representative_price'),stronger=row.get('stronger_price'),
                   origin_stopping_context=[c for c in row['stopping_contacts'] if c['index']==origin],
                   reaction_episodes=len(row['reaction_episodes']),
                   source_roles={})
        for event in own['profile']['events']:
            date = window[event['index']]['open_time'][:10]
            if date in DATES:
                out['source_roles'].setdefault(date,[]).append(dict(
                    kind=event['kind'],role=event['role'],confirms_level=event.get('confirms_level') is True,
                    reaction_atr=event.get('reaction_atr'),known_on=window[event['known_index']]['open_time'][:10]))
    return out


def main():
    bars,refs = market_history()
    by_date = {b['open_time'][:10]:b for b in bars}
    evidence = []
    for day in DATES:
        b = by_date[day]
        evidence.append(dict(day=day,known_after_utc=b['close_time'],available_at_original_scenario=b['close_time'][:10]<=CASE_CUTOFF,
            author_highlighted_strong_start=day in STRONG,
            **{k:b[k] for k in ('open','high','low','close')},high_minus_level=b['high']-LEVEL,
            close_move_from_level_pct=100*(b['close']-LEVEL)/LEVEL))
    with ProcessPoolExecutor(max_workers=3) as pool:
        runs=list(pool.map(as_of,CLOCKS))
    reference=read(STUDY/'LDO_359_20260523.json')
    assert runs[1]['cutoff_utc']==CASE_CUTOFF and runs[1]['exact_generated']
    assert runs[1]['exact_selected']==(LEVEL in reference['original'])
    assert [e['day'] for e in evidence if e['available_at_original_scenario']]==['2026-06-02']
    save(HERE/'ldo_author_bars.json',dict(scenario=359,level=LEVEL,category='linear',daily_timezone='UTC',
        original_decision_utc=CASE_CUTOFF,author_bars=evidence,sources=refs,native_replays=runs,
        chart_sha256=reference['source_chart_sha256'],script_sha256=digest(Path(__file__))))
    for r in runs:
        print(r['cutoff_utc'],r.get('decision','not_generated'),r['nearest_working_price'],r.get('reasons',[]))


if __name__=='__main__':
    main()
