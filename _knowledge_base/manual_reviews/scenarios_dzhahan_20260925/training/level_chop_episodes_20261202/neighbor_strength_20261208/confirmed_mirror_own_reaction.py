"""Paired selection trial after an already formed mirror, a later foreign LP2 and two prior independent departures."""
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
from split_LP2_mirror_clock import split_consumer
from own_contact_cycles import describe

@contextmanager
def alternative(fn, raw, evidence):
    prefix=fn.__module__.partition('.')[0]+'.engine.'
    selection=import_module(prefix+'level_selection')
    group=import_module(prefix+'mirror_group_admission')
    discover=import_module(prefix+'level_discovery')
    original=selection.ordinary_departures
    applied={}
    checks={}
    def departures(bars,price,events,p,minimum=None,**arguments):
        stock=original(bars,price,events,p,minimum,**arguments)
        i=arguments.get('subject_origin_index')
        side=arguments.get('subject_origin_kind')
        if stock or i is None or arguments.get('attribution') is None or (price,bars[i].open_time) not in applied:
            return stock
        if not any(e.get('confirms_level') and e['index']==i and e['kind']==side for e in events):
            return stock
        # The same public price may be considered in different D1 coordinate windows.
        first_i=next((k for k,b in enumerate(raw) if b['open_time_ms']==bars[0].open_time),None)
        assert first_i is not None and all(raw[first_i+k]['open_time_ms']==b.open_time for k,b in enumerate(bars))
        identity=(price,bars[i].open_time)
        if identity not in checks:
            own_before=describe(raw[first_i:first_i+i],price)
            checks[identity]=own_before['early_movements']
        prior=checks[identity]
        if len(prior)<2:
            return stock
        # Reuse the normal threshold, minimum clock, stopping-context and
        # exclusion of gain attributed to the candidate price's own LP events.
        atrs=group.geometry.atr_series(bars,p.atr_period)
        own_policy=group.own_geometry_params(discover.structure_params(p))
        own=group.geometry.level_profile(bars,price,i,side,own_policy,atrs)
        if not any(e.get('confirms_level') and e['index']==i and e['kind']==side for e in own['events']):
            return stock
        chop=selection.interaction_chopping(bars,price,own['events'],atrs,p)
        ctx=selection.stopping_contexts(bars,price,own['events'],p,chop['runs'],origin_index=i,allow_corroborated_origin=True)
        measured=original(bars,price,own['events'],replace(p,working_breakout_attribution=False),minimum,
            contexts=ctx,attribution=None,role_events=own['events'],minimum_evidence=arguments.get('minimum_evidence'),
            subject_origin_index=i,subject_origin_kind=side)
        accepted=[r for r in measured if r['best']['index']==i and r['best']['kind']==side and r['best']['known_index']<len(bars)]
        if accepted:
            evidence[identity]=dict(prior_before_origin=prior,fast=accepted,
                known_at_ms=max(bars[r['best']['known_index']].open_time for r in accepted)+86_400_000,
                foreign=applied[identity])
        return accepted or stock
    with split_consumer(fn,applied),patch.object(selection,'ordinary_departures',departures):
        yield applied

def run(key,label,date=None):
    raw,at,_,sources=market_input(key)
    if label=='from_listing':
        extra,ref=older_repository_history(key.partition('_')[0],raw[0]['open_time_ms'])
        assert extra[-1]['close_time_ms']==raw[0]['open_time_ms']
        raw,sources=extra+raw,[ref,*sources]
    if label=='panel':
        raw=raw[-365:]
    if date:
        at=stamp(date)
        raw=[b for b in raw if b['close_time_ms']<=at]
    assert raw and raw[-1]['close_time_ms']==at
    stock=(HERE/'WLD_formation_clocks'/(label+'_'+date+'.json') if date and date!='2024-10-30' else
           HERE/'WLD_from_listing_native.json' if label=='from_listing' else
           HERE/('confirmed_returns_'+('panel' if label=='panel' else 'full'))/(key+'.json'))
    before=read(stock)
    cfg=before['configuration']
    fn,version,_=algorithm('confirmed_returns')
    assert cfg['clock']==at and cfg['sources']==sources and cfg['algorithm']==version
    dest=HERE/'confirmed_mirror_own_reactions';dest.mkdir(exist_ok=True)
    file=dest/(label+'_'+key+'_'+raw[-1]['open_time'][:10]+'.json')
    config=dict(version=version,method=digest(Path(__file__)),context_methods=[digest(HERE/name) for name in
        ('later_LP2_mirror_clock.py','split_LP2_mirror_clock.py','own_contact_cycles.py')],
        clock=at,days=len(raw),stock=digest(stock),sources=sources)
    if file.exists() and read(file)['configuration']==config:return read(file)
    evidence={}
    with cached_geometry(fn),alternative(fn,raw,evidence) as scoped:
        snap=fn(raw,at)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw) and snap['as_of_ms']==at
    working={r['price'] for r in snap['selection_audit'] if r['decision']=='kept'}
    public={r['price'] for r in snap['levels']}
    assert public<=working
    delta={}
    for name,after in [('working',working),('public',public)]:
        previous=set(before[name]);delta[name+'_added']=sorted(after-previous);delta[name+'_removed']=sorted(previous-after)
    if not scoped:assert not any(delta.values())
    prices={q for q,t in scoped}
    report=dict(configuration=config,scoped=[dict(price=q,origin=t,**x) for (q,t),x in scoped.items()],
        evidence=[dict(price=q,origin=t,**x) for (q,t),x in evidence.items()],
        named={r['price']:dict(reasons=r['reasons'],decision=r['decision'],valid_origin=r['origin_evidence']['valid'],
            own_score=r['independent_strength']['score'],ordinary_native_episodes=len(r['reaction_episodes']))
            for r in snap['selection_audit'] if r['price'] in prices},working=sorted(working),public=sorted(public),changes=delta)
    publish_record(file,report)
    return read(file)

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('history',choices=['from_listing','since_2024','panel'])
    p.add_argument('keys',nargs='+');p.add_argument('--date')
    args=p.parse_args()
    for key in args.keys:
        r=run(key,args.history,args.date)
        print(key,args.history,args.date,len(r['scoped']),len(r['evidence']),r['changes'],flush=True)
