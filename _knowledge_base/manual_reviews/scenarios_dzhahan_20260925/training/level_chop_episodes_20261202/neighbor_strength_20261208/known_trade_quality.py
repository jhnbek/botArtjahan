"""Count only outcomes available by the comparison time, with point-in-time price admission."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from entry_availability import HERE, REVIEW, collect, history, read, save, digest, utc
from history_scope import public_filter
from review_data import DAY, END, stamp
from d1_review import REVIEW as DECISION_DAYS

def identity(s):
    return s['market'],s['level'],s['observed_at_ms'],s['direction'],s['entry']

def main():
    report=read(REVIEW/'entry_results.json')
    cycles=defaultdict(set)
    dates=defaultdict(set)
    files=list((REVIEW/'signals').glob('*.json'))
    assert len(files)==report['replayed_price_cycles']
    for f in files:
        r=read(f)
        s=r['first_signal']
        if s:
            assert r['permission']==s['permission_ms'] and s['permission_ms']<=s['observed_at_ms']<s['permission_ms']+30*3600000
            cycles[identity(s)].add(r['permission'])
            dates[s['market'],r['permission']].add(s['level'])
    assert len(cycles)==len(report['signals']) and all(len(cycles[identity(r['signal'])])==r['overlapping_cycles'] for r in report['signals'])
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(collect,sorted(dates.items())))
    by_date={}
    for (m,clock),prices in dates.items():
        key=m+'_'+utc(clock)[:10]
        audit=read(HERE/'availability'/(key+'.json'))
        assert audit['identity']['prices']==sorted(prices)
        d1,_=history(m)
        raw=[b for b in d1 if clock-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=clock]
        public=set(public_filter(raw,[p for p in prices if audit['prices'][str(p)]['decision']=='kept']))
        for p in prices:
            state=audit['prices'][str(p)]['decision']
            by_date[m,p,clock]='public' if p in public else ('selected_outside_display' if state=='kept' else state)
    counts={}
    pos=[]
    for r in report['signals']:
        signal=r['signal']
        m,p,at,_,_=identity(signal)
        states=[dict(clock=utc(c),state=by_date[m,p,c]) for c in sorted(cycles[identity(signal)])]
        raw_seen=any(s['state']!='absent' for s in states)
        selected=any(s['state'] in ('public','selected_outside_display') for s in states)
        public=any(s['state']=='public' for s in states)
        pos.append(dict(market=m,price=p,entry=signal['utc'],direction=signal['direction'],cycle_states=states,
                       raw=raw_seen,selected=selected,public=public))
        for name,cutoff in (('at_comparison',stamp(DECISION_DAYS[m])),('through_review',END)):
            dest=counts.setdefault(m,{}).setdefault(str(p),{}).setdefault(name,{})
            if at>=cutoff:
                continue
            for variant,ex in r['exits'].items():
                if ex['result'] in ('target','stop','intrabar_order_unknown'):
                    assert ex.get('known_utc') and stamp(ex['known_utc'])>at
                    outcome=ex['result'] if stamp(ex['known_utc'])<=cutoff else 'unresolved'
                else:
                    outcome=ex['result']
                for scope,include in [('fixed_price',True),('raw_seen',raw_seen),('selection_kept',selected),('public',public)]:
                    bucket=dest.setdefault(variant,{}).setdefault(scope,Counter())
                    if include:
                        bucket[outcome]+=1
    save(HERE/'known_trade_quality.json',dict(signals=len(cycles),cycle_observations=sum(map(len,cycles.values())),
        market_dates=len(dates),positions=pos,outcomes=counts,selector_lookback_days=365,comparison_days=DECISION_DAYS,
        source_sha256=digest(REVIEW/'entry_results.json'),original_cycle_decisions=True,
        interpretation='One count per distinct first signal across overlapping 30h cycles. A published-line signal requires '
                  'at least one generating cycle whose normal 365-bar observation included this exact price after the native distance gate. '
                  'For a cutoff, only exits resolved by then count as wins or losses. These are isolated signals with two stop variants.'))
    print('signals',len(cycles),'cycle observations',sum(map(len,cycles.values())),'public',sum(s['public'] for s in pos),flush=True)

if __name__=='__main__':
    main()
