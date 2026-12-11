"""Screen the previous D1 admission trial for an independent, already finished earlier rebound."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent/'level_completion_20261207'
sys.path[:0] = [str(PREVIOUS), str(HERE.parent/'author_replies_20261208')]
from departure_study import jobs
from levels import get_frame
from review_data import DAY, TRAIN, digest, read, save
from d1_review import geometry, discovery, OWN

@lru_cache(maxsize=32)
def market_source(path, sha):
    source = TRAIN.parent/path
    assert digest(source)==sha
    return read(source)['bars']

def prior_reactions(raw, proposal):
    bars = [discovery.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0) for r in raw if r['open_time_ms'] < proposal['origin_ms']]
    dates = {b.open_time:i for i,b in enumerate(bars)}
    assert list(dates)==sorted(dates)
    atrs = discovery.author_atr_series(bars)
    price,side = proposal['price'],proposal['kind']
    events = geometry.level_events(bars,price,OWN,atrs)
    found = []
    for e in events:
        idx=e['index']
        if not e.get('confirms_level') or e['kind']!=side or idx>=len(bars)-1 or e['known_index']>=len(bars)-1:
            continue
        dep=geometry.ordinary_held_departure(bars,idx,price,side,OWN,atrs)
        if dep and dep['known_index'] < len(bars)-1:
            found.append(dict(day=raw[idx]['open_time'][:10],known=raw[dep['known_index']]['close_time'],move_ATR=dep['ordinary_reaction_atr']))
    return found

def main():
    records={}
    coverage=Counter()
    for key,item in jobs().items():
        job=item['job']
        report=read(PREVIOUS/'departure_trials'/(key+'.json'))
        assert report['configuration']['code']==digest(PREVIOUS/'departure_study.py')
        assert report['configuration']['source']==job['source_sha256'] and report['configuration']['clock']==job['at']
        coverage['all_dates']+=1
        acted=[r for r in report['proposals'] if r['intervened']]
        coverage['initial_veto_used']+=len(acted)
        if not acted:
            continue
        raw=[b for b in market_source(job['source'],job['source_sha256']) if job['at']-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=job['at']]
        fr=get_frame(key,[key] if item['shared'] else [])
        assert raw[0]['open_time'][:10]==fr['history_start'] and len(raw)==fr['closed_days']
        decisions=[]
        for r in acted:
            prior=prior_reactions(raw,r)
            assert all(v['day'] in r['prior_days'] for v in prior)
            coverage['prior_independent_reaction']+=bool(prior)
            decisions.append(dict(price=r['price'],kind=r['kind'],origin=r['origin'],origin_ms=r['origin_ms'],
                matched_prior=prior,earlier_native_trial=r['after']))
        records[key]=decisions
    save(HERE/'prior_reactions.json',dict(coverage=coverage,by_date=records,
        source_code=digest(PREVIOUS/'departure_study.py'),script_sha256=digest(Path(__file__)),
        required_history='Earlier same-side, ordinary D1 confirmation and a completed LP-excluded departure before the immediately preceding D1; measured on the prefix preceding the candidate PN.'))
    print(dict(coverage),flush=True)
    for k,rs in records.items():
        print(k,[(r['price'],[v['day'] for v in r['matched_prior']]) for r in rs],flush=True)

if __name__=='__main__':
    main()
