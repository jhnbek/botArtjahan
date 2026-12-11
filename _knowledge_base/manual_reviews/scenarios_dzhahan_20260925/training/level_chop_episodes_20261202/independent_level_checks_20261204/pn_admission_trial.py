"""Feed screened isolated PN origins through the native ranking and spacing rules."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
from inspect import getsource
from pathlib import Path
from unittest.mock import patch
from entry_cases import DAY, HERE, OLD, TRAINING, digest, read, save
from levels import get_frame
from panels import chart_bands
from pn_anchor_screen import REASONS, screen
from replay import WINDOW, discover_author_daily_levels
from turn_comparison import public_roles
from candidate.engine import level_selection

FOLDER=HERE/'pn_admission'


def plan():
    medians=read(HERE/'structure_plan.json')['runs']
    selected={r['job']['key']:(r['panel'],'prespecified_median') for r in medians}
    labels={198,171,156}
    dates={}
    for panel,folder,file in [('original_203',OLD,'combined_plan.json'),('additional_201',HERE,'plan.json')]:
        cfg=read(folder/file)
        for job in cfg['jobs']:
            key=job['key']
            by_key=[v for v in cfg['assignments'] if v['key']==key]
            if any(a['scenario'] in labels for a in by_key):
                selected.setdefault(key,(panel,'reviewed_price_or_screening_match'))
            dates[key]=dict(job=job,panel=panel,shared=(panel=='original_203' or key in cfg.get('shared_keys',[])),
                            assignments=by_key)
    return [{**dates[k],'selection':reason} for k,(_,reason) in sorted(selected.items(),
             key=lambda kv:(kv[1][1]=='prespecified_median',kv[0]))]


def run(item):
    job=item['job'];key=job['key']
    cfg=dict(item=item,trial_sha256=digest(Path(__file__)),screen_sha256=digest(HERE/'pn_anchor_screen.py'))
    out=FOLDER/(key+'.json')
    if out.exists() and read(out)['configuration']==cfg:return key,'cached'
    frame=get_frame(key,[key] if item['shared'] else [])
    assert frame['job']['at']==job['at']
    source=TRAINING.parent/job['source'];assert digest(source)==job['source_sha256']
    raw=read(source)['bars']
    before=set(frame['variants']['native'])
    proposed=[v for v in screen(frame,raw) if v['departure']]
    eligible={(v['origin'],v['price']) for v in proposed}
    native=level_selection.select_working_levels
    original=getsource(native)
    captures={}
    def permitted(bars,level,reasons):
        if bars[-1].open_time+DAY!=job['at'] or not reasons or not set(reasons)<=REASONS:
            return False
        identity=(level.bsu_time[:10],level.price)
        if identity not in eligible:return False
        captures[identity]=list(reasons)
        return True
    marker="        own_leg = next((a for a in p.own_current_leg_evidence"
    assert original.count(marker)==1
    snippet="        if single_PN_departure(bars,level,reasons):\n            reasons.clear()\n"
    scope={**native.__globals__,'single_PN_departure':permitted}
    exec(compile(original.replace(marker,snippet+marker),'<single_pn_departure_research>','exec'),scope)
    if not eligible:
        after=before
        details=[]
    else:
        window=[b for b in raw if job['at']-WINDOW*DAY<=b['open_time_ms'] and b['close_time_ms']<=job['at']]
        assert len(window)==frame['closed_days'] and window[-1]['close_time_ms']==job['at']
        with patch.object(level_selection,'select_working_levels',scope[native.__name__]):
            result=discover_author_daily_levels(window,job['at'])
        assert result['no_teacher_inputs'] and result['closed_D1_count']==len(window)
        audit=public_roles(result['selection_audit'])
        assert set(captures)==eligible
        after={p for (o,p),r in audit.items() if r['decision']=='kept'}
        details=[dict(**r,admission_reasons_before=captures[(r['origin'],r['price'])],
                      final=audit[(r['origin'],r['price'])]) for r in proposed]
    lines=[]
    for l in chart_bands(frame,item['assignments']):
        lo,hi=l['pixel_band']
        lines.append(dict(**l,native=any(lo<=p<=hi for p in before),trial=any(lo<=p<=hi for p in after)))
    save(out,dict(configuration=cfg,native_selector_sha256=sha256(original.encode()).hexdigest(),
         original=sorted(before),selected=sorted(after),added=sorted(after-before),removed=sorted(before-after),
         candidates=details,chart_lines=lines))
    return key,(len(eligible),len(after-before),len(before-after))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=1)
    p.add_argument('--subset',choices=('named','median','all'),default='all')
    a=p.parse_args();jobs=plan();save(HERE/'pn_admission_plan.json',dict(runs=jobs))
    if a.subset=='named':
        jobs=[j for j in jobs if any(v['scenario'] in (198,171,156) for v in j['assignments'])]
    elif a.subset=='median':jobs=[j for j in jobs if j['selection']=='prespecified_median']
    FOLDER.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(run,j) for j in jobs]):print(*f.result(),flush=True)
