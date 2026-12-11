"""Compare historical successful entries on the same nine days after both XAUT daily level proposals existed."""
from pathlib import Path
from collections import Counter
from decimal import Decimal
from functools import lru_cache
import virtual_entries as x
from candidate_validation import HERE, market_input, read, digest
from december_selection import publish_record

MARKET='XAUTUSDT'
PRICES=(3344.29,3375.26,3376.00,3375.18,3376.61)
FIRST=x.stamp('2025-07-21');END=x.stamp('2025-07-30')

def setup():
    raw,at,_,sources=market_input('XAUTUSDT_2025-07-30')
    assert at==END
    x.MARKET=MARKET;x.PRICES=PRICES;x.FIRST=FIRST;x.END=END
    x.RUNS=HERE/'XAUT275_entry_cycles'; x.daily_sources=lambda market:(raw,sources)
    x.setup()
    @lru_cache(maxsize=1)
    def hours(market):
        h,src=x.data.history(market,'1h',x.stamp('2025-06-26'),END)
        assert h[0]['open_time_ms']<=FIRST-15*x.DAY
        return h,[b['close_time_ms'] for b in h],{b['open_time_ms']:b for b in h},src
    x.replay.hours=hours
    bars,mref=x.data.history(MARKET,'1m',FIRST-x.MINUTE,END)
    assert bars[0]['open_time_ms']==FIRST-x.MINUTE and bars[-1]['close_time_ms']==END
    def bounded(market,tf,start,end):
        assert market==MARKET and tf=='1m' and FIRST-x.MINUTE<=start<end<=END
        lo=(start-FIRST+x.MINUTE)//x.MINUTE;hi=(end-FIRST+x.MINUTE)//x.MINUTE
        part=bars[lo:hi]
        assert len(part)*x.MINUTE==end-start and part[0]['open_time_ms']==start
        return part,mref
    x.replay.history=bounded
    return raw,sources,mref

def main():
    raw,sources,mref=setup()
    clocks,windows=x.jobs();completed=[]
    for price in PRICES:
        jobs=[j for j in clocks if j[1]==price]
        for j in jobs:x.replay.run(j)
        signals={}
        for job in jobs:
            s=read(x.replay.path_for(job))['first_signal']
            if s:signals.setdefault((s['utc'],s['direction'],s['entry']),s)
        rows=[]
        for s in signals.values():
            exits={}
            for variant in x.replay.STOP_VARIANTS:
                stop,proof=x.dated_structural_stop(dict(market=MARKET),s,x.replay.hours(MARKET)[0],raw,.01,variant,{},False)
                e=x.replay.exit_for(s,Decimal(str(stop)),MARKET) if stop is not None else dict(result='no_causal_stop')
                assert not e.get('known_utc') or x.stamp(e['known_utc'])<=END
                exits[variant]={**e,'stop_proof':proof}
            rows.append(dict(signal=s,exits=exits))
        counts={v:Counter(r['exits'][v]['result'] for r in rows) for v in x.replay.STOP_VARIANTS}
        completed.append(dict(price=price,cycles=len(jobs),counts=counts,signals=rows))
        publish_record(HERE/'XAUT275_successful_entries.json',dict(utc_start=x.utc(FIRST),cutoff=x.utc(END),market=MARKET,
            study=digest(Path(__file__)),D1=sources,M1=mref,target_R=3,completed_prices=completed,all_prices=list(PRICES),
            scope='Fixed-price hypothetical entries under equal cycle permissions, only after July 20 closed. Prices inside the upper D1 band are a sensitivity check. Unknown intraminute order and positions open as of cutoff remain separate.'))
        print(price,counts,flush=True)

if __name__=='__main__':main()
