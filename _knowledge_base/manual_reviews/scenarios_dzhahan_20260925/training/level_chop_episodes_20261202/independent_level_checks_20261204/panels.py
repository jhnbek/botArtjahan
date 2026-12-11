"""Load one causal selection snapshot at a time; keep chart labels outside the selector."""
from collections import defaultdict
from functools import lru_cache
from levels import HERE, OLD, TRAINING, analyse, get_frame, indexed_rows, read, source_cases


@lru_cache(maxsize=1)
def chart_inputs():
    refs=read(HERE.parent/'level_checks_100plus/blue_working_levels.json')['charts']
    return ({(r['scenario'],r['timeframe']):r for r in refs},
            {tf:indexed_rows(TRAINING/f'market_{kind}_alignment.jsonl') for tf,kind in [('1D','daily'),('1H','hourly')]},
            {c['scenario_id']:c for c in source_cases()})


def chart_bands(frame, assignments):
    charts, align, cases=chart_inputs()
    lines=[]
    for assignment in assignments:
        sid=assignment['scenario']
        for tf in ('1D','1H'):
            for r in analyse(charts[sid,tf],align[tf][sid],frame,cases[sid]):
                lines.append({k:r[k] for k in ('scenario','instrument','date','case_split','timeframe',
                                               'pixel_band','center','matches_reference_entry_level')})
    return lines


def panels(name):
    old=name=='original_203'
    plan=read(OLD/'combined_plan.json') if old else read(HERE/'plan.json')
    by_frame=defaultdict(list)
    for a in plan['assignments']:
        by_frame[a['key']].append(a)
    for job in plan['jobs']:
        key=job['key']
        frame=get_frame(key,[key] if old else plan['shared_keys'])
        assert frame['job']['at']==job['at'] and frame['job']['source_sha256']==job['source_sha256']
        yield job,frame,chart_bands(frame,by_frame[key])
