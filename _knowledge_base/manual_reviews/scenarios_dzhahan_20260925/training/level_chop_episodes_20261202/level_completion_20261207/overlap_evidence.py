"""Locate each competing price's own contacts and reaction interval; preserve evidence before any neighbor comparison."""
from local_pair import HERE,STUDY,TRAINING,DAY,digest,read,save
from departure_study import jobs
from replay import discover_author_daily_levels
from candidate.engine import level_selection
from unittest.mock import patch

def describe(row,bars):
    date=lambda i:bars[i]['open_time'][:10] if isinstance(i,int) and 0<=i<len(bars) else None
    own=row['independent_strength']
    def item(v):
        return dict(**v,dates={k:date(i) for k,i in v.items() if isinstance(i,int) and (k.endswith('index') or k.endswith('_bar'))})
    return dict(origin=row['bsu_time'][:10],price=row['price'],decision=row['decision'],reasons=row['reasons'],
        representative=row.get('representative_price'),stronger=row.get('stronger_price'),own_score=own['score'],
        origins=[item(v) for v in row['stopping_contacts'] if v['index']==row['bsu_index']],
        reactions=[item(v) for v in row['reaction_episodes']],
        ordinary=[item(v) for v in own['touch_entry_evidence']['ordinary_contacts']],
        LPs=[item(v) for v in own['touch_entry_evidence']['LP_confirmations']])

def inspect(key):
    plan=jobs()[key]['job']
    exact=read(HERE/'departure_trials'/(key+'.json'))
    if not any(r['intervened'] for r in exact['proposals']):return
    source=TRAINING.parent/plan['source'];assert digest(source)==plan['source_sha256']
    raw=[b for b in read(source)['bars'] if plan['at']-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=plan['at']]
    allowed={(r['origin_ms'],r['price'],r['kind']) for r in exact['proposals']}
    original=level_selection.previous_wick_passed_level
    def gate(b,i,p,k):
        return (b[i].open_time,p,k) not in allowed and original(b,i,p,k)
    with patch.object(level_selection,'previous_wick_passed_level',gate):
        trial=discover_author_daily_levels(raw,plan['at'])
    rows={r['price']:r for r in trial['selection_audit']}
    results=[]
    for r in exact['proposals']:
        if not r['intervened']:continue
        chain=[r['price']]
        while True:
            current=rows[chain[-1]]
            other=current.get('representative_price') or current.get('stronger_price')
            if other not in rows or other in chain:break
            chain.append(other)
        results.append(dict(subject=r['price'],chain=[describe(rows[p],raw) for p in chain]))
    dest=HERE/'overlap_evidence';dest.mkdir(exist_ok=True)
    save(dest/(key+'.json'),dict(clock=key,cutoff_ms=plan['at'],source=plan['source'],source_sha256=plan['source_sha256'],observations=results))
    for r in results:print(r['subject'],[v['price'] for v in r['chain']],flush=True)

if __name__=='__main__':
    import sys
    for key in sys.argv[1:]:inspect(key)
