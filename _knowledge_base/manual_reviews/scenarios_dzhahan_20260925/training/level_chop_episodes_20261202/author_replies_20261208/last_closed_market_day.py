"""Extend the previous non-BTC survey by the single new fully closed D1 on the same instruments."""
from collections import Counter
import sys
from review_data import HERE, PREVIOUS, DAY, END, read, save, utc, digest, history, TRAIN
sys.path.insert(0,str(PREVIOUS))
from recent_turns import saved_sources, sources, Bar, raw_windows, inspect_window, replay

def main():
    report=[]
    for spec in sources():
        old,f,recent=saved_sources(spec);m=spec['symbol']
        new,extra=history(m,'1d',END-DAY,END)
        assert len(new)==1 and recent[-1]['close_time_ms']==new[0]['open_time_ms'] and new[-1]['close_time_ms']==END
        raw=(old+recent+new)[-365:]
        assert all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(raw,raw[1:]))
        bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
        possible=raw_windows(bars).get(len(bars),[]);counts=Counter()
        targets=inspect_window(bars,0,len(bars),possible,counts) if possible else []
        check=replay(raw,END,targets) if targets else None
        report.append(dict(market=m,closed_until=utc(END),days=len(bars),eligible=targets,native=check,
            sources=[dict(file=spec['source'],sha256=spec['source_sha256']),dict(file=f.relative_to(TRAIN.parent).as_posix(),sha256=digest(f)),extra]))
    assert len(report)==28
    save(HERE/'additional_closed_day.json',dict(rows=report,markets=len(report),
        with_eligible_targets=sum(bool(r['eligible']) for r in report),substitutions=[dict(market=r['market'],decision=v) for r in report if r['native'] for v in r['native']['positive']]))
if __name__=='__main__':main()
