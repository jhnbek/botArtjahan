"""Recheck only 2024 windows whose inputs changed after earlier contiguous exchange data became available."""
from concurrent.futures import ProcessPoolExecutor,as_completed
import argparse
from collections import Counter
import remaining_turn_history as previous
from recent_turns import HERE,TRAINING,DAY,Bar,digest,read,save,utc,raw_windows,inspect_window,source
from early_turns import END
FOLDER=HERE/'history_join'

def plan(item):
    market=item['item']['symbol'];old_plan=read(HERE/'earlier_universe'/(market+'_plan.json'))
    prior_path=TRAINING.parent/old_plan['source']['source'];assert digest(prior_path)==old_plan['source']['source_sha256']
    old=read(prior_path)['bars'][-364:]
    recent=source(item['item']['source'],item['item']['source_sha256'])[:364]
    assert old and old[-1]['close_time_ms']==END==recent[0]['open_time_ms']
    raw=old+recent;assert all(a['close_time_ms']==b['open_time_ms'] for a,b in zip(raw,raw[1:]))
    merged=FOLDER/(market+'_joined_input.json')
    save(merged,dict(earlier=old_plan['source'],later=item['item'],bars=raw))
    joined=dict(symbol=market,source=merged.relative_to(TRAINING.parent).as_posix(),source_sha256=digest(merged))
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    windows=raw_windows(bars);counts=Counter();jobs=[]
    for end in range(len(old)+1,len(bars)+1):
        start=max(0,end-365);assert start<len(old)
        counts['clocks']+=1
        if end not in windows:continue
        counts['exact_window']+=1
        targets=inspect_window(bars,start,end,windows[end],counts)
        if targets:
            at=raw[end-1]['close_time_ms']
            jobs.append(dict(key=market+'_'+utc(at)[:10],at=at,subjects=targets))
    save(FOLDER/(market+'_plan.json'),dict(market=market,source=joined,earlier_days=len(old),previous_archive_end_at_first_cutoff=1,
        first_changed_cutoff=recent[0]['close_time'],last_changed_cutoff=recent[-1]['close_time'],counts=counts,jobs=jobs))
    return market,len(recent),len(jobs)

def summarize(items):
    counts=Counter();phases=Counter();origins=set();overrides=[];refs={}
    for item in items:
        m=item['item']['symbol'];f=FOLDER/(m+'_plan.json');cfg=read(f);native=FOLDER/(m+'_native.json');r=read(native)
        assert r['plan_sha256']==digest(f) and {q['key'] for q in r['rows']}=={j['key'] for j in cfg['jobs']}
        counts.update(cfg['counts']);counts['preselected_clocks']+=len(cfg['jobs'])
        origins.update((m,s['origin'],s['price']) for j in cfg['jobs'] for s in j['subjects'])
        phases.update(row['phase'] for row in r['rows'])
        overrides.extend(dict(market=m,clock=row['key'],**s) for row in r['rows'] for s in row['target_or_positive_pairs'] if s['verdict'])
        refs[m]=dict(plan=digest(f),native=digest(native))
    save(HERE/'joined_turn_history.json',dict(markets=refs,counts=counts,phases=phases,distinct_eligible_origins=len(origins),actual_overrides=overrides,
        direct_candidate_checks=sum(phases.values())-phases['independent_group_proved_absent'],
        independent_group_certificates=phases['independent_group_proved_absent'],
        scope='These are replacement 2024 windows with newly available pre-2024 input, not additional trading dates. '
              'First 364 observed daily closes only; from the 365th close onward the original 365-bar stream is identical.'))
    print(counts,phases,len(overrides))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('screen','native','summary'));p.add_argument('--workers',type=int,default=2)
    a=p.parse_args();FOLDER.mkdir(exist_ok=True);items=[i for i in previous.inventory() if i['continuous_extension_possible']]
    if a.mode=='summary':summarize(items)
    elif a.mode=='native':
        previous.RESULTS=FOLDER;previous.run_all_native(items,a.workers)
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for f in as_completed([ex.submit(plan,i) for i in items]):print(*f.result(),flush=True)
