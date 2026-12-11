"""Exercise both competing supplemental turn labels at the normal ranking entry point."""
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from unittest.mock import patch
import sys
from replay import HERE, TRAINING, DAY, date_of, discover_author_daily_levels, read, save
from frames import MARKET
from turn_comparison import CUTOFFS, WING, ARCHIVE, labels, public_roles
from candidate.engine import channel_origin_role, level_selection
from candidate.engine.level_discovery import swing_pivots


def experiment(bars, at):
    checked = {}
    baseline = {}
    channel_recoveries = []
    original_select = level_selection.select_working_levels
    original_channel = channel_origin_role.channel_origin_role

    def guarded_select(series, levels, params, *args, **kwargs):
        # Discovery up to ranking is common to both variants. Selection mutates
        # levels and attribution dictionaries, so run the native arm on a copy.
        assert not baseline and not args and kwargs['audit'] is not None
        base_series,base_levels,base_params,base_kwargs=deepcopy((series,levels,params,kwargs))
        original_select(base_series,base_levels,base_params,**base_kwargs)
        baseline.update(public_roles(base_kwargs['audit']))
        del base_series,base_levels,base_params,base_kwargs
        restricted = set()
        for witness in params.own_current_leg_evidence:
            i,side = witness['index'],witness['kind']
            parent = witness['context']['parent_index']
            earlier = [j for j,k in swing_pivots(series[:parent+1],WING) if k==side]
            if not earlier:
                continue
            j = earlier[-1]
            assert j+WING<=parent<i and witness['context']['parent_confirmation_index']<i
            beyond = series[i].close<series[j].close if side=='L' else series[i].close>series[j].close
            key=(i,side,witness['price'])
            checked[key]=dict(index=i,day=date_of(series[i].open_time),kind=side,price=witness['price'],
                parent=date_of(series[parent].open_time),previous_swing=date_of(series[j].open_time),
                close=series[i].close,reference_close=series[j].close,passes=beyond)
            if not beyond: restricted.add(key)
        retained=tuple(w for w in params.own_current_leg_evidence if (w['index'],w['kind'],w['price']) not in restricted)

        def guarded_channel(series,level,profile,*args,**kwargs):
            role=original_channel(series,level,profile,*args,**kwargs)
            key=level.bsu_index,profile.get('kind'),level.price
            if role and key in restricted:
                channel_recoveries.append(dict(day=date_of(series[level.bsu_index].open_time),price=level.price,
                    first_visit=date_of(series[role['context']['first_visit_index']].open_time),
                    opposite_visit=date_of(series[role['context']['last_opposite_visit_index']].open_time)))
                return None
            return role
        with patch.object(channel_origin_role,'channel_origin_role',guarded_channel):
            return original_select(series,levels,replace(params,own_current_leg_evidence=retained),*args,**kwargs)

    with patch.object(level_selection,'select_working_levels',guarded_select):
        snap=discover_author_daily_levels(bars,at)
    return baseline,public_roles(snap['selection_audit']),list(checked.values()),channel_recoveries


def check(day):
    raw=[b for b in read(MARKET)['bars'] if b['open_time'][:10]<day]
    at=raw[-1]['open_time_ms']+DAY
    assert date_of(at)==day
    a,b,contexts,channels=experiment(raw,at)
    if day==CUTOFFS[0]:
        independent=public_roles(discover_author_daily_levels(raw,at)['selection_audit'])
        assert a==independent
    assert a.keys()==b.keys()
    refs=labels()
    c=next(c for c in read(ARCHIVE)['cases'] if c['id']=='case_05')
    refs[c['bsu_date'],c['robot_price']]=dict(id=c['id'],turn=False,reason=c['reason'])
    changes=[dict(day=k[0],price=k[1],native=a[k],trial=b[k]) for k in sorted(a) if a[k]!=b[k]]
    controls=[dict(day=k[0],price=k[1],author=label,native=a.get(k),trial=b.get(k)) for k,label in refs.items() if k[0]<day]
    selected=lambda rows:{k[1] for k,v in rows.items() if v['decision']=='kept'}
    before,after=selected(a),selected(b)
    earlier=read(HERE/'turn_replays'/(day+'.json'))
    assert len(a)==earlier['native_count'] and sorted(before)==earlier['native_working']
    assert all(a.get((v['day'],v['price']))==v['native'] for v in earlier['changes']+earlier['control_cases'])
    folder=HERE/'ranking_replays'
    folder.mkdir(exist_ok=True)
    save(folder/(day+'.json'),dict(as_of=day,native_candidate_count=len(a),earlier_swing_checks=contexts,
        channel_fallbacks_blocked=channels,reviewed=controls,changes=changes,
        before=sorted(before),after=sorted(after),removed=sorted(before-after),added=sorted(after-before)))
    print(day,'changes',len(changes),'working',sorted(before-after),sorted(after-before),flush=True)


if __name__=='__main__':
    days=sys.argv[1:]
    if not days or len(set(days))!=len(days) or not set(days)<=set(CUTOFFS):
        raise ValueError(days)
    if len(days)==1:
        check(days[0])
    else:
        # Start the longest history while shorter dates are verified independently.
        order=[max(days),*(day for day in days if day!=max(days))]
        with ProcessPoolExecutor(max_workers=2) as workers:
            list(workers.map(check,order))
