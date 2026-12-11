"""Check whether an adjacent undershoot is being counted as an independent confirming touch."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from replay import HERE, TRAINING, DAY, frame, read, save
from frames import MARKET, load_frames
from price_check import contact_keys
from coverage_check import choose


def flags(row, bars):
    roles={(day,side):role for day,side,role in row['touches']}
    result=[]
    for (day,side),role in roles.items():
        if role!='near_touch':continue
        prior=(date.fromisoformat(day)-timedelta(days=1)).isoformat()
        if roles.get((prior,side))!='touch':continue
        b,a=bars[day],bars[prior]
        field='low' if side=='L' else 'high'
        sign=1 if side=='L' else -1
        gap=sign*(b[field]-row['price'])
        if gap>abs(a[field]-row['price']) and sign*(b['close']-a['close'])>0:
            result.append((day,side))
    return result


def audit(frames, histories):
    affected=[]
    counts=Counter()
    for f in frames:
        sym=f.get('symbol','WLDUSDT' if f['tag']=='WLD' else 'BTCUSDT')
        hist=histories[sym]
        for r in f['rows']:
            matching=flags(r,hist)
            counts['candidate_observations']+=1
            counts['ordinary_contact_observations']+=len(contact_keys(r))
            counts['flagged_observations']+=len(matching)
            for d,s in matching:
                affected.append(dict(symbol=sym,frame=f['tag'],market_date=d,side=s,price=r['price'],
                                     origin=r['origin'],working=r['decision']=='kept'))
    return dict(counts=dict(counts),flags=affected)


def impacts(snapshots, lookup):
    rows=[]
    for s in snapshots:
        by_price={r['price']:r for r in s['rows']}
        bars=lookup[s['job']['symbol']]
        deductions={p:len(flags(r,bars)) for p,r in by_price.items()}
        choices=defaultdict(set)
        for win in s['winners']:
            a,b=win['native'],win['candidate']
            if len(contact_keys(by_price[b]))-deductions[b]>=len(contact_keys(by_price[a]))-deductions[a]:
                choices[a].add(b)
        replacements=choose(choices)
        trial=(set(s['variants']['native'])-replacements.keys())|set(replacements.values())
        assert len(trial)==len(s['variants']['native'])
        prev=set(s['variants']['count'])
        rows.append(dict(key=s['job']['key'],flags=sum(deductions.values()),removed_vs_count=sorted(prev-trial),
                         added_vs_count=sorted(trial-prev)))
    return rows


def hourly_control():
    first='2026-03-22'
    second='2026-03-23'
    path=TRAINING/'bybit_history/bybit_linear_BTCUSDT_1h_1770422400000_1774742400000.json'
    h=read(path)['bars']
    daily={b['open_time'][:10]:b for b in read(MARKET)['bars']}
    lows=[]
    for d in (first,second):
        hour=[b for b in h if b['open_time'][:10]==d]
        assert len(hour)==24
        actual=(hour[0]['open'],max(b['high'] for b in hour),min(b['low'] for b in hour),hour[-1]['close'])
        assert actual==tuple(daily[d][k] for k in ('open','high','low','close'))
        lowest=[b for b in hour if b['low']==actual[2]]
        assert len(lowest)==1
        lows.append(lowest[0])
    between=[b for b in h if lows[0]['open_time_ms']<b['open_time_ms']<lows[1]['open_time_ms']]
    return dict(source=path.relative_to(TRAINING).as_posix(),daily_extrema=[(b['open_time'],b['low']) for b in lows],
        intervening_full_hours=[(b['open_time'],b['low'],b['high']) for b in between],
        author_scope='J0136 rejects the second bar as an independent limit confirmation for 67287.8 only.')


def main():
    baseline=load_frames()
    transfer_dir=HERE.parent/'level_checks_100plus/transfer'
    baseline.extend(read(f) for f in sorted(transfer_dir.glob('*USDT.json')))
    sources={p.name.split('_')[2]:p for p in (TRAINING/'bybit_history').glob('bybit_linear_*_1d_1704067200000_1790467200000.json')}
    histories={s:{b['open_time'][:10]:b for b in read(f)['bars']} for s,f in sources.items()}
    result=audit(baseline,histories)
    result['hourly']=hourly_control()
    result['exact_reviewed_match']=[r for r in result['flags'] if r['price']==67287.8 and
        r['market_date']=='2026-03-23' and r['origin']=='2026-03-28' and r['side']=='L']
    result['unapproved_neighbor_affected']=[r for r in result['flags'] if r['price']==67300.1 and
        r['market_date']=='2026-03-23' and r['origin']=='2026-03-22']
    assert result['exact_reviewed_match'] and result['unapproved_neighbor_affected']
    result['panel_effects']=impacts((frame(f.name[:-8]) for f in sorted((HERE/'frames').glob('*.json.gz'))),histories)
    result['scope']='Diagnostic only. Optional deduction changes only the experimental count guard. No independent author labels for other flagged bars.'
    save(HERE/'adjacent_credit.json',result)
    print(result['counts'],len(result['panel_effects']),flush=True)


if __name__=='__main__': main()
