"""Check D1 discovery at the permission time of each historical, independently generated BTC signal."""
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from candidate_validation import HERE, market_input, read, digest
from combined_daily_validation import algorithm
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry
from final_peer_replay import raw_identity

def measure(clock,prices,folder=None):
    day=datetime.fromtimestamp(clock/1000,timezone.utc).date().isoformat()
    key='BTCUSDT_'+day
    raw,at,_,sources=market_input(key)
    bars=raw[-365:]
    assert at==clock==bars[-1]['close_time_ms'] and len(bars)==365
    fn,version,_=algorithm('confirmed_returns')
    if folder is None:
        folder=HERE/'BTC_Jan14_utility_permissions'
    folder.mkdir(exist_ok=True)
    file=folder/(day+'.json')
    cfg=dict(algorithm=version,method=digest(Path(__file__)),clock=clock,days=len(bars),sources=sources,prices=sorted(prices))
    if file.exists() and read(file)['configuration']==cfg:return read(file)
    with cached_geometry(fn):
        snap=fn(bars,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==365 and snap['as_of_ms']==clock
    rows={r['price']:r for r in snap['selection_audit']}
    public={r['price'] for r in snap['levels']}
    working={q for q,r in rows.items() if r['decision']=='kept'}
    assert public<=working
    named={}
    for q in prices:
        r=rows.get(q,{})
        named[q]=dict(raw=q in rows,working=q in working,public=q in public,origin=r.get('bsu_time'),
                     reasons=r.get('reasons',[]),peer=r.get('representative_price') or r.get('stronger_price'))
    publish_record(file,dict(configuration=cfg,named=named,raw_hash=raw_identity(snap['selection_audit']),
                             working=sorted(working),public=sorted(public)))
    return read(file)

def main():
    source=HERE/'BTC_Jan14_level_utility.json'
    utility=read(source)
    cycle_files=utility['cycle_files']
    clocks=defaultdict(set)
    signals=defaultdict(list)
    for name,expected in cycle_files.items():
        file=HERE/'BTC_Jan14_trade_cycles'/name
        assert digest(file)==expected
        record=read(file)
        if record['first_signal']:
            s=record['first_signal'];at=record['permission'];q=s['level']
            clocks[at].add(q)
            signals[q,s['utc']].append(at)
    reports={at:measure(at,prices) for at,prices in sorted(clocks.items())}
    observations=[]
    for row in utility['signals']:
        signal=row['signal'];q=signal['level']
        states=[dict(permission=at,**reports[at]['named'][str(q)]) for at in signals[q,signal['utc']]]
        assert states
        observations.append(dict(level=q,entry=signal['utc'],direction=signal['direction'],cycles=states,
            selected=any(r['working'] for r in states),published=any(r['public'] for r in states),
            exits={v:x['result'] for v,x in row['exits'].items()}))
    publish_record(HERE/'BTC_Jan14_utility_available.json',dict(study=digest(Path(__file__)),utility=digest(source),
        levels='Stock 365-closed-D1 window at each permission clock; the fixed-price experiment does not authorize entries.',
        observations=observations))
    print([(r['level'],r['selected'],r['published'],[x['raw'] for x in r['cycles']]) for r in observations],flush=True)

if __name__=='__main__':main()
