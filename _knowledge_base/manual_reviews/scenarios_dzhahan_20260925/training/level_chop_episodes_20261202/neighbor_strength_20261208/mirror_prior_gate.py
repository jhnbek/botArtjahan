"""Apply the independent prior-visit requirement before changing either use of a mirrored daily wick."""
from argparse import ArgumentParser
from bisect import bisect_left
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

from candidate_validation import HERE, digest, market_input, read
from combined_daily_validation import algorithm
from confirmed_mirror_own_reaction import alternative
from december_selection import publish_record
from later_wick_availability import older_repository_history
from own_contact_cycles import describe
from snapshot_runtime_check import cached_geometry

DAY=86_400_000

@contextmanager
def gated(fn,raw,evidence):
    group=import_module(fn.__module__.partition('.')[0]+'.engine.mirror_group_admission')
    native=group.pair_params
    raw_times=[bar['open_time_ms'] for bar in raw]
    prior={}
    refused={}
    with alternative(fn,raw,evidence) as applied:
        proposed=group.pair_params
        def scoped(params,certificate,bars):
            result=proposed(params,certificate,bars)
            if result.delayed_mirror_endpoint_scopes==params.delayed_mirror_endpoint_scopes:
                return result
            endpoint=certificate['technical_price_endpoint']
            i=endpoint['index']
            identity=(certificate['price'],bars[i].open_time)
            if identity not in applied:
                return result
            start=bisect_left(raw_times,bars[0].open_time)
            assert raw_times[start:start+i+1]==[b.open_time for b in bars[:i+1]]
            key=(raw_times[start],*identity)
            if key not in prior:
                prior[key]=describe(raw[start:start+i],identity[0])['early_movements'] if i else []
            if len(prior[key])>=2:
                return result
            refused[identity]=dict(prior_episodes=prior[key],window_start=raw_times[start],foreign=applied.pop(identity))
            return native(params,certificate,bars)
        with patch.object(group,'pair_params',scoped):
            yield applied,refused

def run(previous):
    broad=read(previous)
    cfg=broad['configuration']
    name=previous.stem
    scope,symbol,original_date,last_date=name.rsplit('_',3)
    key=symbol+'_'+original_date
    raw,_,_,refs=market_input(key)
    if scope=='from_listing':
        extra,ref=older_repository_history(symbol,raw[0]['open_time_ms'])
        assert extra[-1]['close_time_ms']==raw[0]['open_time_ms']
        raw,refs=extra+raw,[ref,*refs]
    if scope=='panel':
        raw=raw[-365:]
    bars=[b for b in raw if b['close_time_ms']<=cfg['clock']]
    assert len(bars)==cfg['days'] and bars[-1]['close_time_ms']==cfg['clock'] and cfg['sources']==refs
    if scope=='panel':
        base=HERE/'confirmed_returns_panel'/(key+'.json')
    elif cfg['clock']!=raw[-1]['close_time_ms']:
        day=bars[-1]['close_time'][:10]
        base=HERE/'WLD_formation_clocks'/(scope+'_'+day+'.json')
    else:
        base=HERE/'WLD_from_listing_native.json'
    assert digest(base)==cfg['stock']
    baseline=read(base)
    fn,version,_=algorithm('confirmed_returns')
    assert version==cfg['version']
    folder=HERE/'mirror_prior_gate';folder.mkdir(exist_ok=True)
    file=folder/previous.name
    configuration=dict(key=key,clock=cfg['clock'],supplied_D1=len(bars),version=version,sources=refs,
        study=digest(Path(__file__)),baseline=digest(base),previous=digest(previous),
        antecedents=[digest(HERE/f) for f in ('confirmed_mirror_own_reaction.py','later_LP2_mirror_clock.py','split_LP2_mirror_clock.py','own_contact_cycles.py')])
    if file.exists() and read(file)['configuration']==configuration:return read(file)
    evidence={}
    with cached_geometry(fn),gated(fn,bars,evidence) as (applied,refused):
        snap=fn(bars,cfg['clock'])
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars) and snap['as_of_ms']==cfg['clock']
    sets=dict(working=sorted(r['price'] for r in snap['selection_audit'] if r['decision']=='kept'),
              public=sorted(r['price'] for r in snap['levels']))
    assert set(sets['public'])<=set(sets['working'])
    changes={}
    for field,values in sets.items():
        changes[field+'_added']=sorted(set(values)-set(baseline[field]))
        changes[field+'_removed']=sorted(set(baseline[field])-set(values))
    if not applied:assert not any(changes.values())
    result=dict(configuration=configuration,changes=changes,**sets,
        gated=[dict(price=q,origin=t,**x) for (q,t),x in applied.items()],
        blocked=[dict(price=q,origin=t,**x) for (q,t),x in refused.items()],
        recovered_reactions=[dict(price=q,origin=t,**x) for (q,t),x in evidence.items()])
    publish_record(file,result)
    return read(file)

if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('patterns',nargs='*',default=['*.json'])
    args=parser.parse_args()
    files=dict.fromkeys(f for pattern in args.patterns for f in sorted((HERE/'confirmed_mirror_own_reactions').glob(pattern)))
    for f in files:
        r=run(f);print(f.stem,len(r['gated']),len(r['blocked']),r['changes'],flush=True)
