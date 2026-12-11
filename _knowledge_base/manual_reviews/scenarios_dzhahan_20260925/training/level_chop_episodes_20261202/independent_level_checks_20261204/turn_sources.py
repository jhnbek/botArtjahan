"""Check the earliest actually observed snapshot of each distinct supplemental turn origin."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from levels import HERE, OLD, get_frame, read, save
import structure

DEST=HERE/'turn_sources'


def collect(panel):
    old=panel=='original_203'
    plan=read(OLD/'combined_plan.json') if old else read(HERE/'plan.json')
    previous=set()
    if not old:
        previous={(r['market'],r['origin'],r['price']) for r in read(HERE/'turn_sources_original_203.json')['origins']}
    occurrences=defaultdict(list)
    jobs={j['key']:j for j in plan['jobs']}
    for j in sorted(jobs.values(),key=lambda j:(j['at'],j['symbol'])):
        f=get_frame(j['key'],[j['key']] if old else plan['shared_keys'])
        for r in f['rows']:
            if r['own_leg']['type']:
                key=j['symbol'],r['origin'],r['price']
                occurrences[key].append(dict(clock=j['key'],selected=r['decision']=='kept',
                    kind=r['own_leg']['kind'],decision=r['decision'],known_bar=r['own_leg']['known_day']))
    medians={r['job']['key'] for r in read(HERE/'structure_plan.json')['runs']}
    origins=[];targeted=defaultdict(list)
    for key,rows in sorted(occurrences.items()):
        chosen=rows[0]['clock']
        rec=dict(market=key[0],origin=key[1],price=key[2],occurrences=rows,earliest_clock=chosen,
                 previously_tested_origin=key in previous)
        origins.append(rec)
        if key not in previous:
            targeted[chosen].append(dict(origin=key[1],price=key[2]))
    runs=[dict(job=jobs[k],panel=panel,selected_origins=v,planned_in_median_panel=k in medians)
          for k,v in sorted(targeted.items())]
    return dict(panel=panel,method='Find every distinct market, origin date and wick price with a native supplemental '
         'current-leg role. Test the earliest observed cutoff once, reuse planned median-market comparisons and skip '
         'origins already targeted on the first panel. Selection uses native provenance, never the author chart or trial verdict.',
         origins=origins,runs=runs)


def run_one(item):
    structure.FOLDER=DEST
    return structure.run(item)


def report(panel):
    data=read(HERE/f'turn_sources_{panel}.json')
    outcome=[]
    for item in data['runs']:
        path=(HERE/'structure' if item['planned_in_median_panel'] else DEST)/(item['job']['key']+'.json')
        r=read(path)
        assert r['configuration']['item']['job']['at']==item['job']['at']
        changed={(x['origin'],x['price']):x for x in r['changes']}
        for origin in item['selected_origins']:
            k=origin['origin'],origin['price']
            comparisons=[v for v in r['earlier_swing_checks'] if (v['day'],v['price'])==k]
            outcome.append(dict(market=item['job']['symbol'],clock=item['job']['key'],**origin,
                earlier_swing=comparisons,change=changed.get(k),working_before=r['baseline'],working_after=r['trial']))
    assert len(outcome)==len({(r['market'],r['origin'],r['price']) for r in outcome})
    save(HERE/f'turn_results_{panel}.json',dict(checked_distinct_origins=len(outcome),outcomes=outcome,
        changes=sum(r['change'] is not None for r in outcome),
        changed_working_clocks=sorted({r['clock'] for r in outcome if r['working_before']!=r['working_after']})))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('panel',choices=('original_203','additional_201'))
    parser.add_argument('--report',action='store_true');parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args()
    if args.report:report(args.panel)
    else:
        DEST.mkdir(exist_ok=True)
        data=collect(args.panel);save(HERE/f'turn_sources_{args.panel}.json',data)
        tasks=[j for j in data['runs'] if not j['planned_in_median_panel']]
        print('distinct origins',len(data['origins']),'new jobs',len(tasks),flush=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for f in as_completed([pool.submit(run_one,j) for j in tasks]):print(*f.result(),flush=True)
