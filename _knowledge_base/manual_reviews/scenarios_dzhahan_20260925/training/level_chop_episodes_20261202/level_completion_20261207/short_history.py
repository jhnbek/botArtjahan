"""Run LIT on its entire available contiguous prefix when it has fewer than 365 daily bars."""
from collections import Counter
from recent_turns import HERE,DAY,Bar,sources,saved_sources,raw_windows,inspect_window,replay,digest,save,utc

def main():
    spec=next(j for j in sources() if j['symbol']=='LITUSDT')
    old,file,new=saved_sources(spec);full=old+new
    assert len(full)<365 and all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(full,full[1:]))
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in full]
    possible=raw_windows(bars);counts=Counter();trial=[]
    for end in range(len(old)+1,len(full)+1):
        if end not in possible:
            counts['no_wick_group']+=1;continue
        counts['exact_window']+=1
        observed=inspect_window(bars,0,end,possible[end],counts)
        if observed:trial.append(replay(full[:end],full[end-1]['close_time_ms'],observed))
    save(HERE/'LIT_short_native.json',dict(market=spec['symbol'],source=spec,added_source_sha256=digest(file),received_days=len(new),
        first_available=full[0]['open_time'],history_days_at_first_new_cutoff=len(old)+1,history_days_at_last_cutoff=len(full),
        counts=counts,trials=trial))
    print(len(old),len(new),counts,len(trial))
if __name__=='__main__':main()
