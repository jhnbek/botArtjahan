"""Retain an established own-price mirror when a different price completes its two-bar false breakout one day later."""
from argparse import ArgumentParser
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, market_input, read, stamp, digest
from combined_daily_validation import algorithm
from december_selection import publish_record
from later_wick_availability import older_repository_history
from snapshot_runtime_check import cached_geometry

from later_LP2_mirror_clock import historical_mirror_scope

@contextmanager
def split_consumer(fn, applied):
    prefix=fn.__module__.partition('.')[0]+'.engine.'
    group=import_module(prefix+'mirror_group_admission')
    delayed=import_module(prefix+'delayed_mirror_lp2')
    contextual=group.geometry.contextual_entry_events
    def endpoint_context(bars,price,params,atrs):
        events=contextual(bars,price,params,atrs)
        if not params.delayed_mirror_endpoint_scopes:
            return events
        by_identity={(s['origin_index'],s['index'],s['kind'],s['known_index']):s for s in params.automatic_origin_events
                     if s.get('role')=='false_breakout_two_bar'}
        changed=[]
        for event in events:
            if event.get('role')!='false_breakout_two_bar' or not event.get('entry_context_only'):
                changed.append(event)
                continue
            first=event['index'];second=event['known_index'];side=event['kind']
            source=by_identity.get((event['origin_index'],first,side,second))
            group_key=(price,bars[first].open_time)
            if (source is None or group_key not in applied or second!=first+1 or event['indices']!=[first,second]
                or not delayed.scoped_endpoint(bars,price,first,side,source,params,atrs)
                or delayed.scoped_endpoint(bars,price,second,side,source,params,atrs)):
                changed.append(event)
                continue
            # Keep the protected LP2 at its own price unchanged. In the view of
            # this independently formed mirror, reserve just the unproved wick.
            # The normal price geometry classifies the first wick again.
            value=bars[second].high if side=='H' else bars[second].low
            changed.append(dict(event,index=second,indices=[second],price=value,atr=atrs[second],
                time=group.geometry.time_of(bars[second]),gap_atr=abs(value-price)/atrs[second],
                protected_event_indices=list(event['indices']),protected_formation_bar_index=first,
                projected_guard_only=True))
            applied[group_key]['first_wick_independently_reclassified']=True
        return changed
    with historical_mirror_scope(fn,applied),patch.object(group.geometry,'contextual_entry_events',endpoint_context):
        yield

def measure(key,label,date):
    bars,at,_,sources=market_input(key)
    if label=='from_listing':
        extra,ref=older_repository_history(key.partition('_')[0],bars[0]['open_time_ms'])
        assert extra[-1]['close_time_ms']==bars[0]['open_time_ms']
        bars,sources=extra+bars,[ref,*sources]
    if label=='panel':
        bars=bars[-365:]
    if date:
        at=stamp(date)
        bars=[b for b in bars if b['close_time_ms']<=at]
    assert bars[-1]['close_time_ms']==at
    day=bars[-1]['open_time'][:10]
    main=key.partition('_')[0]
    if main=='WLDUSDT' and date and date!='2024-10-30':
        previous=HERE/'WLD_formation_clocks'/(label+'_'+date+'.json')
    elif label=='from_listing':
        previous=HERE/'WLD_from_listing_native.json'
    else:
        previous=HERE/('confirmed_returns_'+('panel' if label=='panel' else 'full'))/(key+'.json')
    before=read(previous)
    config=before['configuration']
    assert config.get('clock',config.get('as_of'))==at and config['sources']==sources
    fn,version,_=algorithm('confirmed_returns')
    assert config.get('algorithm',config.get('version'))==version
    out=HERE/'split_LP2_mirror_clocks'
    out.mkdir(exist_ok=True)
    file=out/(label+'_'+main+'_'+day+'.json')
    cfg=dict(algorithm=version,method=digest(Path(__file__)),scope_method=digest(HERE/'later_LP2_mirror_clock.py'),key=key,clock=at,days=len(bars),source=sources,
             historical_input=label,stock=digest(previous))
    if file.exists() and read(file)['configuration']==cfg:return read(file)
    applied={}
    with cached_geometry(fn),split_consumer(fn,applied):
        snap=fn(bars,at)
    assert snap['as_of_ms']==at and snap['closed_D1_count']==len(bars) and snap['no_teacher_inputs']
    working=sorted(r['price'] for r in snap['selection_audit'] if r['decision']=='kept')
    visible=sorted(r['price'] for r in snap['levels'])
    watch=set(p for p,t in applied)
    records={r['price']:dict(origin=r['bsu_time'][:10],reasons=r['reasons'],decision=r['decision'],
             basis=r.get('origin_evidence',{}).get('valid'),current_mirror_ordinary=r.get('origin_evidence',{}).get('mirror_group_current_pair_available'),public=r['price'] in visible)
             for r in snap['selection_audit'] if r['price'] in watch}
    changes={}
    for name,after in [('working',working),('public',visible)]:
        changes[name+'_added']=sorted(set(after)-set(before[name]))
        changes[name+'_removed']=sorted(set(before[name])-set(after))
    if not applied:assert not any(changes.values())
    result=dict(configuration=cfg,applied=[dict(price=p,origin_ms=t,**x) for (p,t),x in sorted(applied.items())],
        decisions=records,working=working,public=visible,changes=changes,entry_model_connected=snap['active_model_connected'])
    assert not result['entry_model_connected']
    publish_record(file,result)
    return read(file)

if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('key')
    parser.add_argument('history',choices=['from_listing','since_2024','panel'])
    parser.add_argument('dates',nargs='*')
    args=parser.parse_args()
    for date in args.dates or [None]:
        report=measure(args.key,args.history,date)
        print(args.key,args.history,date,len(report['applied']),report['changes'],flush=True)
