"""Account for local-line entry evidence only when the trade and its later outcome became observable."""
from collections import Counter,defaultdict
from datetime import datetime
from functools import lru_cache
from entry_cases import DAY, HERE, TRAINING, digest, read, save, utc
from frames import PARAMS
from candidate.engine.level_discovery import Bar, author_atr_series
from candidate.engine.level_structure import level_events
from knowledge_bot.research_portfolio_report import STOP_VARIANTS


def timestamp(value):
    return int(datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()*1000)


def collect(ordinary_file="local_intraday_results.json", daily_lp_file="local_outcomes.json", excluded_permission_days=()):
    rows={}
    def add(role,level,sig,family,scenario,outcomes):
        if not sig:return
        at=timestamp(sig['utc'])
        identity=level,at,sig['direction'],sig['entry']
        item=rows.setdefault(identity,dict(level=level,at=at,utc=sig['utc'],side=sig['direction'],price=sig['entry'],
                                      role=role,setup=sig['setup'],occurrences=[],outcomes={}))
        item['occurrences'].append(dict(family=family,case=scenario))
        assert item['role']==role
        for variant,series in outcomes.items():
            current=item['outcomes'].setdefault(variant,{})
            for x in series:
                multiple=str(x.get('R',x.get('multiple_R')))
                end=x.get('interval_end_exclusive_utc',x.get('interval_end_utc'))
                if not end:
                    rec=dict(result=x['result'],known_by=None,stop=x['stop'],target=x['target'])
                else:
                    rec=dict(result=x['result'],known_by=timestamp(end),stop=x['stop'],target=x['target'])
                prior=current.get(multiple)
                if prior:
                    # A duplicate setup clock can yield a finer time bracket in the second replay window.
                    assert all(prior[k]==rec[k] for k in ('result','stop','target')),(identity,prior,rec)
                    if prior['known_by'] is not None and rec['known_by'] is not None:
                        rec['known_by']=min(prior['known_by'],rec['known_by'])
                assert rec['known_by'] is None or rec['known_by']>at
                current[multiple]=rec
    for row in read(HERE/ordinary_file)['episodes']:
        if row['day'] in excluded_permission_days:continue
        r=row['first_ordinary_signal']
        role='conditional' if row['role']=='author_conditional_local' else 'counterfactual'
        add(role,row['level'],r,'ordinary_breakout_during_D1',row['key'],{v:q['barriers'] for v,q in row['exits'].items()})
    daily=read(HERE/daily_lp_file)
    for row in daily.get('episodes',[]):
        role='conditional' if row['role']=='author_conditional_local' else 'counterfactual'
        add(role,row['level'],row['first_signal'],'after_closed_D1_LP',row['key'],row['outcomes'])
    for row in daily.get('events',[]):
        lp_day=row['clock'].rsplit('_',1)[-1]
        next_day=utc(timestamp(lp_day+'T00:00:00+00:00')+DAY)[:10]
        if next_day in excluded_permission_days:continue
        role='conditional' if row['methods']==['author_conditional_local'] else 'counterfactual'
        add(role,row['level'],row['signal'],'after_closed_D1_LP',row['key'],
            {v:q['barriers'] for v,q in row.get('exit_checks',{}).items()})
    return sorted(rows.values(),key=lambda r:(r['at'],r['level']))


@lru_cache(maxsize=32)
def closed_d1_contacts(day_clock,subjects=None,first_clock=None):
    plan=read(HERE/'entry_plan.json')
    job=next(j for j in plan['jobs'] if j['local'])
    source=TRAINING.parent/job['daily']
    assert digest(source)==job['daily_digest']
    raw=[b for b in read(source)['bars'] if day_clock-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=day_clock]
    assert raw[-1]['close_time_ms']==day_clock
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in raw]
    atrs=author_atr_series(bars)
    subjects=subjects or sorted({j['level'] for j in plan['jobs'] if j['local']})
    observed_from=first_clock if first_clock is not None else timestamp(plan['local_start'])
    result={}
    for level in subjects:
        # Evaluate each price on its own, before ranking or suppressing against the neighbor.
        visits=level_events(bars,level,PARAMS,atrs)
        windows={}
        for name,start in [('last_365_closed_D1',bars[0].open_time),('since_paired_observation_start',observed_from)]:
            rows=[v for v in visits if bars[v['index']].open_time>=start and bars[v['known_index']].open_time+DAY<=day_clock]
            ordinary=[v for v in rows if v['role'] in ('touch','near_touch') and v['confirms_level']]
            lp=[v for v in rows if v['role'] in ('false_breakout','false_breakout_two_bar')]
            windows[name]=dict(ordinary_contacts=len({(v['index'],v['kind']) for v in ordinary}),
                D1_LP_patterns=len({(tuple(v['indices']),v['kind']) for v in lp}))
        result[str(level)]=windows
    return dict(last_closed_D1=raw[-1]['open_time'][:10],prices=result)


def timeline_at_signals(signals,subjects=None,first_clock=None):
    observed=sorted({r['at'] for r in signals})
    cutoffs=[*observed,max([t for r in signals for v in r['outcomes'].values() for q in v.values()
                            if (t:=q['known_by']) is not None])+1]
    timeline=[]
    for at in cutoffs:
        evidence={variant:{role:Counter() for role in ('conditional','counterfactual')} for variant in STOP_VARIANTS}
        for r in signals:
            if r['at']>=at:continue
            for variant in STOP_VARIANTS:
                c=evidence[variant][r['role']];c['prior_distinct_signals']+=1
                for mult in ('2','3'):
                    out=r['outcomes'].get(variant,{}).get(mult)
                    if not out:status='no_usable_stop_at_entry'
                    elif out['known_by'] is None or out['known_by']>at:status='outcome_still_unknown'
                    else:status=out['result']
                    c[mult+'R_'+status]+=1
        timeline.append(dict(as_of_utc=utc(at),new_signals=[dict(level=r['level'],side=r['side'],price=r['price'])
             for r in signals if r['at']==at],previously_observable=evidence,independent_D1_prices=closed_d1_contacts(at//DAY*DAY,subjects,first_clock)))
    return timeline


def main():
    signals=collect()
    timeline=timeline_at_signals(signals)
    save(HERE/'local_prospective_evidence.json',dict(distinct_signals=len(signals),
         originating_records=sum(len(r['occurrences']) for r in signals),signals=signals,timeline=timeline,
         sources={f:digest(HERE/f) for f in ('local_intraday_results.json','local_outcomes.json')},
         scope='The same BTC level, side, entry price and timestamp is one signal even when present in both studies. '
               'At each actual signal compare counts known strictly before that entry; an outcome is known by the '
               'closing time of the resolving M1, H1 or D1 interval. Known stop and target counts, unresolved exits '
               'and absent structural anchors are separate. The final row is a retrospective total, never an input '
               'for earlier decisions. These observations do not establish a generic quality threshold.'))
    print(len(signals),sum(len(r['occurrences']) for r in signals))


def second():
    ordinary='local_100688_pair_results.json'
    after_lp='local_100688_lp_results.json'
    local=read(HERE/ordinary)
    start=timestamp(read(HERE/'local_100688_pair_plan.json')['start']+'T00:00:00+00:00')
    subjects=tuple(sorted({r['level'] for r in local['episodes']}))
    views={}
    for name,omit in [('all_mechanical_signals',()),('other_dates_only',local['reviewed_other_family_days'])]:
        signals=collect(ordinary,after_lp,omit)
        views[name]=dict(excluded_permissions=omit,distinct_signals=len(signals),signals=signals,
            timeline=timeline_at_signals(signals,subjects,start) if signals else [])
    save(HERE/'local_100688_prospective_evidence.json',dict(views=views,
        sources={f:digest(HERE/f) for f in (ordinary,after_lp,'local_100688_pair_plan.json')},
        scope='Two counterfactual supplied BTC lines over the same calendar. In the second view the two '
              'already reviewed dates requiring a new H1 are excluded from both families and both prices. '
              'The mechanical first signal is not substituted for either author-reviewed decision.'))
    print({k:v['distinct_signals'] for k,v in views.items()})


if __name__=='__main__':
    import sys
    if len(sys.argv)==1:main()
    elif sys.argv[1:] == ['second']:second()
    else:raise ValueError(sys.argv)
