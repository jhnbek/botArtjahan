"""Isolated admission experiment for mirror groups with independently observed departures on both sides."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
from inspect import getsource
from pathlib import Path
from unittest.mock import patch
from entry_cases import DAY, HERE, OLD, TRAINING, digest, read, save, utc
from levels import date_of, source_cases
from replay import WINDOW, discover_author_daily_levels
from turn_comparison import public_roles
from candidate.engine import level_selection
from candidate.engine.level_structure import ordinary_held_departure

FOLDER=HERE/'groups'


def proof(series,level,profile,confluence,params,atrs):
    if not {'limit_level','mirror_level','paranormal_bar'}<=set(confluence['types']) or not profile.get('mirror_pair'):
        return None
    ordinary=[e for e in profile['events'] if e.get('confirms_level') and e['role'] in ('touch','near_touch')
              and e['index']>=level.bsu_index and e['known_index']<len(series)]
    if {e['kind'] for e in ordinary}!={'L','H'}:return None
    # A move after the next visit cannot be credited to the earlier visit.
    visits=sorted({i for e in profile['events'] if e['index']>=level.bsu_index
                   for i in e.get('indices',[e['index']])})
    departures=[]
    for e in sorted(ordinary,key=lambda event:event['index']):
        i=e['index']
        if not atrs[i]:continue
        rebound=ordinary_held_departure(series,i,level.price,e['kind'],params,atrs)
        if not rebound:continue
        last=rebound['known_index']
        if any(i<j<=last for j in visits):continue
        departures.append(dict(index=i,day=date_of(series[i].open_time),kind=e['kind'],
            known=max(last,e['known_index']),reaction_bar=date_of(series[last].open_time),
            distance_atr=rebound['ordinary_reaction_atr'],LP_gain_excluded=rebound['LP_positive_gain_excluded']))
    for a in departures:
        for b in departures:
            if a['kind']==b['kind'] or a['known']>=b['index']:continue
            # There has to be an actual departure between separate visits.
            if not any(c.low>level.price if a['kind']=='L' else c.high<level.price
                       for c in series[a['index']+1:b['index']]):continue
            return dict(earlier=a,later=b,known_at_ms=series[b['known']].open_time+DAY)
    return None


def trial(series,at):
    # Keep the archived module immutable. Compile its exact selection function
    # with one research-only branch. All ranking, scoring and spacing then use
    # the native implementation. Neither a fast episode nor a hold is injected.
    native=level_selection.select_working_levels
    text=getsource(native)
    anchor="        own_leg = next((a for a in p.own_current_leg_evidence"
    assert text.count(anchor)==1
    observations={}
    def observed(bars,level,profile,confluence,params,atrs):
        evidence=proof(bars,level,profile,confluence,params,atrs)
        if evidence and bars[-1].open_time+DAY==at:
            observations[(level.bsu_time[:10],level.price)]=evidence
        return evidence is not None
    snippet=("        if reasons == ['no_fast_strong_reaction'] and same_line_departures("
             "bars, level, profile, confluence, own_params, atrs):\n"
             "            reasons.clear()\n")
    scope={**native.__globals__,'same_line_departures':observed}
    exec(compile(text.replace(anchor,snippet+anchor),'<separate_departure_research>','exec'),scope)
    with patch.object(level_selection,'select_working_levels',scope[native.__name__]):
        result=discover_author_daily_levels(series,at)
    assert result['closed_D1_count']==len(series) and result['no_teacher_inputs']
    return public_roles(result['selection_audit']),observations,sha256(text.encode()).hexdigest()


def prepare():
    jobs={item['job']['key']:item['job'] for item in read(HERE/'structure_plan.json')['runs']}
    cases={c['scenario_id']:c for c in source_cases()}
    c=cases[198]
    bars=read(TRAINING.parent/c['source_daily_cache'])['bars']
    dates={r['open_time'][:10]:r['open_time_ms'] for r in bars}
    # Include the following day as a closed follow-up to the final named contact.
    days=[r['clock'] for r in read(OLD/'author_working_levels.json')['ADA']['later_checks']]+['2026-04-19']
    for day in days:
        key='ADAUSDT_'+day
        jobs[key]=dict(key=key,symbol='ADAUSDT',at=dates[day],source=c['source_daily_cache'],source_sha256=c['source_daily_cache_sha256'])
    return sorted(jobs.values(),key=lambda j:(j['key'] not in {'ADAUSDT_'+d for d in days},j['key']))


def run(job):
    source=TRAINING.parent/job['source']
    assert digest(source)==job['source_sha256']
    path=FOLDER/(job['key']+'.json')
    config=dict(job=job,script_sha256=digest(Path(__file__)))
    if path.exists() and read(path)['config']==config:return job['key'],'cached'
    at=job['at']
    raw=[b for b in read(source)['bars'] if at-WINDOW*DAY<=b['open_time_ms'] and b['close_time_ms']<=at]
    assert raw and raw[-1]['close_time_ms']==at
    rows,proofs,code=trial(raw,at)
    baseline=(HERE/'structure'/(job['key']+'.json'))
    if baseline.exists():
        base=read(baseline)['baseline']
    else:
        base=sorted({r['price'] for r in discover_author_daily_levels(raw,at)['selection_audit'] if r['decision']=='kept'})
    selected=sorted({p for (_,p),r in rows.items() if r['decision']=='kept'})
    qualified=[dict(day=key[0],price=key[1],evidence=v,final_decision=rows.get(key)) for key,v in sorted(proofs.items())]
    assert all(r['evidence']['known_at_ms']<=at for r in qualified)
    save(path,dict(config=config,selection_function_sha256=code,baseline=base,trial=selected,qualified=qualified,
                   added=sorted(set(selected)-set(base)),removed=sorted(set(base)-set(selected))))
    return job['key'],(len(qualified),len(set(base)^set(selected)))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args();FOLDER.mkdir(exist_ok=True)
    jobs=prepare();save(HERE/'group_plan.json',dict(jobs=jobs,scope='Paired trial on prespecified market cutoffs and seven dated ADA probes.'))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for f in as_completed([pool.submit(run,j) for j in jobs]):print(*f.result(),flush=True)
