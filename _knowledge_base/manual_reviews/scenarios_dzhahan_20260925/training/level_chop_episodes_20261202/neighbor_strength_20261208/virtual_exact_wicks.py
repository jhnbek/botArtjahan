"""Compare the two other exact wick coordinates encountered in the native VIRTUAL price group."""
from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal
from pathlib import Path
import virtual_entries as ref
from virtual_entries import HERE, MARKET, FIRST, END, DAY, replay, setup, read, save, digest, stamp, utc, dated_structural_stop

PRICES=(.6637,.6726)
RUNS=HERE/'virtual_exact_wick_cycles'

def configure():
    setup()
    ref.PRICES=PRICES
    RUNS.mkdir(exist_ok=True)
    replay.RUNS=RUNS

def build_plan():
    configure()
    cycles,windows=ref.jobs()
    available=ref.data.inventory()[MARKET,'1m']
    missing=[(utc(a),utc(b)) for a,b in windows if not ref.covers(a,b,available)]
    save(HERE/'virtual_exact_wick_plan.json',dict(prices=PRICES,market=MARKET,from_utc=utc(FIRST),cutoff=utc(END),
         cycles=len(cycles),minute_days=len(windows),missing_local_windows=missing))
    print(len(cycles),len(windows),missing,flush=True)

def evaluate():
    configure()
    jobs,windows=ref.jobs()
    for j in jobs:
        replay.run(j)
    unique={}
    sources={}
    for j in jobs:
        f=replay.path_for(j)
        case=read(f)
        assert case['permission']==j[2]
        sources[f.name]=digest(f)
        signal=case['first_signal']
        if signal:
            k=(j[1],signal['observed_at_ms'],signal['direction'],signal['entry'])
            assert signal['market']==MARKET and signal['level']==j[1]
            record=unique.setdefault(k,dict(signal=signal,cycles=[]))
            record['cycles'].append(j[2])
    tick=read(ref.data.STUDY/'level_tick_sources.json')['instruments'][MARKET]['tick']
    bars=replay.daily(MARKET)[0]
    hours=replay.hours(MARKET)[0]
    signals=[]
    for (p,at,direction,entry),e in sorted(unique.items()):
        s=e['signal']
        exits={}
        for name in replay.STOP_VARIANTS:
            stop,proof=dated_structural_stop(dict(market=MARKET),s,hours,bars,float(tick),name,{},False)
            result=(replay.exit_for(s,Decimal(str(stop)),MARKET) if stop is not None else dict(result='no_causal_stop'))
            if result.get('known_utc'):
                assert stamp(result['known_utc'])<=END
            exits[name]={**result,'stop_proof':proof}
        signals.append(dict(price=p,utc=utc(at),direction=direction,entry=entry,cycles=e['cycles'],exits=exits))
    counts={str(p):{s:dict(Counter(r['exits'][s]['result'] for r in signals if r['price']==p))
                    for s in replay.STOP_VARIANTS} for p in PRICES}
    save(HERE/'virtual_exact_wick_entries.json',dict(cutoff=utc(END),from_utc=utc(FIRST),prices=PRICES,
         compared_level_rule='Only evaluate exact D1 wick prices from the previously observed comparison chain.',
         counts=counts,signals=signals,cycle_sha256=sources,dated_inventory='D1 detection must be verified separately.'))
    print(counts,flush=True)

if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('mode',choices=('plan','fetch','run'))
    mode=parser.parse_args().mode
    if mode=='plan':build_plan()
    elif mode=='fetch':
        configure()
        for start,end in ref.jobs()[1]:
            rows,source=ref.exact_minutes(MARKET,'1m',start,end)
            assert len(rows)==1441
        print('all minute windows available',flush=True)
    else:evaluate()
