"""Count original daily chart matches for the tested turn change with pending replays kept explicit."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from archived_line_rejections import current_sets
from candidate_validation import HERE, TRAIN, read, digest, jobs
from current_chart_visibility import covered
from knowledge_bot.scenario_market_match import price_at_y
from combined_daily_validation import algorithm
from current_BTC_pair_choices import verified_quiet_panel
from december_selection import publish_record


def calculate():
    register=HERE/'daily_chart_price_coverage.json'
    labels=read(register)['lines']
    queue=read(HERE/'dated_turn_panel_queue.json')['dates']
    quiet=verified_quiet_panel()
    versions={arm:algorithm(arm)[1] for arm in ('trial','visits','confirmed_returns')}
    totals=defaultdict(Counter)
    changes=[]
    quotes={}
    receipts={}
    states=Counter()
    for key, screened in queue.items():
        native=HERE/'dated_turn_transfer'/(key+'.json')
        stock=current_sets(key,quiet,versions)
        if native.exists():
            row=read(native)
            assert row['configuration']['algorithm']==versions['confirmed_returns']
            trial={field:set(row[field]) for field in ('working','public')}
            assert trial['public']<=trial['working']
            for field in trial:
                assert sorted(trial[field]-stock[field])==row['changes'][field+'_added']
                assert sorted(stock[field]-trial[field])==row['changes'][field+'_removed']
            state='native';receipts[native.name]=digest(native)
        elif screened['status']=='native_check':
            state='pending';trial=None
        else:
            state=screened['status'];trial=stock
        states[state]+=1
        quotes[key]=stock,trial,state
    for original in labels:
        key=original['key']
        stock,trial,state=quotes[key]
        lo,hi=original['band']
        for field in ('working','public'):
            before=any(lo<=q<=hi for q in stock[field])
            after=None if trial is None else any(lo<=q<=hi for q in trial[field])
            if after is not None and before!=after:
                changes.append(dict(key=key,scenario=original['scenario'],split=original['split'],band=[lo,hi],
                                    field=field,before=before,after=after))
            for split in ('all',original['split']):
                summary=totals[split+'/'+field]
                summary['original_bands']+=1
                summary['baseline_matches']+=before
                if after is None:
                    summary['pending_bands']+=1
                    summary['pending_baseline_matches']+=before
                else:
                    summary['evaluated_bands']+=1
                    summary['baseline_matches_on_evaluated']+=before
                    summary['trial_matches_on_evaluated']+=after
    assert len(labels)==833 and totals['test/working']['original_bands']==154
    assert totals['all/working']['baseline_matches']==32 and totals['all/public']['baseline_matches']==24
    assert totals['test/working']['baseline_matches']==3 and totals['test/public']['baseline_matches']==2
    for item in totals.values():
        assert item['original_bands']==item['pending_bands']+item['evaluated_bands']
        assert item['baseline_matches']==item['pending_baseline_matches']+item['baseline_matches_on_evaluated']
    axis_file=TRAIN/'market_daily_alignment.jsonl'
    with axis_file.open(encoding='utf-8-sig') as file:
        axes={r['scenario_id']:r for r in map(json.loads,file) if r['accepted']}
    by_case=defaultdict(list)
    for row in labels:
        by_case[row['scenario']].append(row['band'])
    visibility=defaultdict(Counter)
    changes_in_view=[]
    for key,job in jobs().items():
        stock,trial,state=quotes[key]
        for tag in job['labels']:
            case,split=tag['scenario'],tag['split']
            if case not in axes:
                assert not by_case[case]
                continue
            axis=axes[case]
            lo,hi=sorted([price_at_y(axis,0),price_at_y(axis,axis['fingerprint']['height']-1)])
            for field in ('working','public'):
                before={q for q in stock[field] if lo<=q<=hi}
                after={q for q in trial[field] if lo<=q<=hi} if trial is not None else None
                if after is not None and before!=after:
                    changes_in_view.append(dict(key=key,scenario=case,split=split,field=field,axis=[lo,hi],
                        added=sorted(after-before),removed=sorted(before-after),original_bands=by_case[case]))
                for category in ('all',split):
                    measure=visibility[category+'/'+field]
                    if after is None:
                        measure['pending_charts']+=1
                        continue
                    measure['evaluated_charts']+=1
                    measure['baseline_visible']+=len(before)
                    measure['trial_visible']+=len(after)
                    measure['baseline_unmarked']+=len(before)-len(covered(by_case[case],before))
                    measure['trial_unmarked']+=len(after)-len(covered(by_case[case],after))
    btc=read(HERE/'BTC_pair_origin_decisions.json')
    pairs=Counter()
    for item in btc['rows']:
        good,other=item['prices']
        stock,trial,_=quotes[item['key']]
        if trial is None:
            pairs[item['outcome']+' -> pending']+=1
            continue
        def status(chosen):
            if good in chosen:return 'both' if other in chosen else 'preferred_only'
            return 'other_only' if other in chosen else 'neither'
        assert status(stock['working'])==item['outcome']
        pairs[item['outcome']+' -> '+status(trial['working'])]+=1
    assert sum(pairs.values())==182
    return dict(observed=states,source_bands=digest(register),queue=digest(HERE/'dated_turn_panel_queue.json'),
                method=digest(Path(__file__)),direct_snapshots=receipts,
                counts={k: dict(v) for k,v in totals.items()},changed_bands=changes,BTC_preference_pairs=pairs,
                axis_sha256=digest(axis_file),visual_coverage={k:dict(c) for k,c in visibility.items()},
                changed_quotes_inside_chart=changes_in_view)


def refresh():
    data=calculate()
    publish_record(HERE/'dated_turn_chart_scores.json',data)
    print(data['observed'],data['counts']['test/working'],data['BTC_preference_pairs'],flush=True)
    return data


def follow():
    from time import sleep
    queue=read(HERE/'dated_turn_panel_queue.json')['dates']
    scheduled={key for key,entry in queue.items() if entry['status']=='native_check'}
    previous=set()
    while True:
        finished={file.stem for file in (HERE/'dated_turn_transfer').glob('*.json')}
        if not previous or len(finished-previous)>=4 or scheduled<=finished:
            report=refresh()
            previous={Path(name).stem for name in report['direct_snapshots']}
            if report['observed']['pending']==0:
                return
        sleep(45)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--follow', action='store_true', help='Publish after each four new dated results and once at completion')
    if parser.parse_args().follow:
        follow()
    else:
        refresh()
