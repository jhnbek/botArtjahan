"""Retain an established own-price mirror when a different price completes its two-bar false breakout one day later."""
from argparse import ArgumentParser
from contextlib import contextmanager
from dataclasses import replace
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, market_input, read, stamp, digest
from combined_daily_validation import algorithm
from december_selection import publish_record
from later_wick_availability import older_repository_history
from snapshot_runtime_check import cached_geometry

DAY=86_400_000

@contextmanager
def historical_mirror_scope(fn, applied):
    prefix=fn.__module__.partition('.')[0]+'.engine.'
    group=import_module(prefix+'mirror_group_admission')
    delayed=import_module(prefix+'delayed_mirror_lp2')
    native=group.pair_params
    def scope(params,cert,bars):
        normal=native(params,cert,bars)
        formation=cert['formation_group']
        end=formation['known_index']
        endpoint=cert['technical_price_endpoint']
        price=cert['price']
        if (cert.get('schema')==delayed.SCHEMA or endpoint['index']!=end or end+1>=len(bars)
                or formation['known_at_ms']!=bars[end].open_time+DAY):
            return normal
        side=endpoint['kind']
        later=[s for s in params.automatic_origin_events if s.get('role')=='false_breakout_two_bar'
               and s.get('known_index')==end+1 and s.get('index')==end and s.get('kind')==side
               and any(c['index']==end and c['kind']==side and c['price']==price for c in s.get('suppressed_contacts',[]))]
        if not later:
            return normal
        atrs=group.geometry.atr_series(bars,params.atr_period)
        actual=end+1
        if any(delayed._lp2_owner(bars,actual,price,side,owner,params,atrs,group.geometry) is not None for owner in later):
            return normal
        contacts=[c for c in formation['contacts'] if c['index']==end and c['kind']==side and c['price']==price]
        if len(contacts)!=1 or not atrs[end]:
            return normal
        if any(c[0]==bars[end].open_time and c[1]==side and abs(c[2]-price)<=params.merge_atr*atrs[end]
               for c in params.excluded_contacts):
            return normal
        # The normal pair may already have independently released its other endpoint.
        # Maintain the complete source and exclusion records for the new LP2;
        # project its first bar only when every remaining owner of this wick is known.
        permissible=[*cert['foreign_context_evidence'],*later]
        current=[s for s in normal.automatic_origin_events if
                 any(c['index']==end and c['kind']==side and abs(c['price']-price)<=params.merge_atr*atrs[end]
                     for c in s.get('suppressed_contacts',[]))]
        if not current or any(s not in permissible for s in current) or not all(s in current for s in later):
            return normal
        confirmation=dict(schema=delayed.SCOPE,price=price,ready=actual,known_at_ms=bars[actual].open_time+DAY,
            contacts=contacts,sources=current,bars_binding=delayed._bar_view(bars[:actual+1]),
            atrs_binding=tuple(atrs[:actual+1]),geometry_binding=delayed._geometry_view(normal))
        candidate=replace(normal,delayed_mirror_endpoint_scopes=(*normal.delayed_mirror_endpoint_scopes,confirmation))
        if not all(delayed.scoped_endpoint(bars,price,end,side,s,candidate,atrs) for s in later):
            return normal
        # scoped_source independently checks the second bar if its wick is near
        # this price. A second unproved contact therefore keeps its guard.
        applied[(price,bars[end].open_time)]=dict(source_prices=sorted({s['origin_price'] for s in later}),
            mirror_closed=formation['known_at_ms'],foreign_LP2_closed=confirmation['known_at_ms'],
            first_bar_in_own_mirror=True,second_bar_shared_scope=any(
                delayed.scoped_endpoint(bars,price,actual,side,s,candidate,atrs) for s in later),
            source_event_projected_at_price=all(delayed.scoped_source(bars,price,s,candidate,atrs) for s in later))
        return candidate
    with patch.object(group,'pair_params',scope):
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
    out=HERE/'later_LP2_mirror_clocks'
    out.mkdir(exist_ok=True)
    file=out/(label+'_'+main+'_'+day+'.json')
    cfg=dict(algorithm=version,method=digest(Path(__file__)),key=key,clock=at,days=len(bars),source=sources,
             historical_input=label,stock=digest(previous))
    if file.exists() and read(file)['configuration']==cfg:return read(file)
    applied={}
    with cached_geometry(fn),historical_mirror_scope(fn,applied):
        snap=fn(bars,at)
    assert snap['as_of_ms']==at and snap['closed_D1_count']==len(bars) and snap['no_teacher_inputs']
    working=sorted(r['price'] for r in snap['selection_audit'] if r['decision']=='kept')
    visible=sorted(r['price'] for r in snap['levels'])
    watch=set(p for p,t in applied)
    records={r['price']:dict(origin=r['bsu_time'][:10],reasons=r['reasons'],decision=r['decision'],
             basis=r.get('origin_evidence',{}).get('valid'),public=r['price'] in visible)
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
