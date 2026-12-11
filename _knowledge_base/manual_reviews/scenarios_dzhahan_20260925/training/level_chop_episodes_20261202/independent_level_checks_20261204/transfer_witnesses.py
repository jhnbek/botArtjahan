"""Look for independent actual neighbor decisions after dated post-turn contacts, outside the chart calendar."""
import argparse
import ast
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime,timezone
from functools import lru_cache
from inspect import getsource
from pathlib import Path
from unittest.mock import patch
from levels import HERE, OLD, TRAINING, date_of, digest, read, save
from entry_cases import DAY
from frames import PARAMS
from replay import WINDOW, discover_author_daily_levels
from candidate.engine import confirmed_turn_neighbor
from candidate.engine.level_discovery import Bar, author_atr_series
from candidate.engine.level_structure import level_events
from structure import context

DEST=HERE/'transfer_witnesses'


@lru_cache(maxsize=4)
def source(path,sha):
    f=TRAINING.parent/path
    assert digest(f)==sha
    return read(f)['bars']


def candidate_calendar(o,job,excluded):
    known=min(v['known_bar'] for v in o['occurrences'] if v['known_bar'])
    kinds={v['kind'] for v in o['occurrences']};assert len(kinds)==1
    kind=kinds.pop()
    raw=source(job['source'],job['source_sha256'])
    start=datetime.fromisoformat(o['origin']).replace(tzinfo=timezone.utc).timestamp()*1000
    span=[b for b in raw if start-WINDOW*DAY<=b['open_time_ms']<start+WINDOW*DAY]
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in span]
    events=level_events(bars,o['price'],PARAMS,author_atr_series(bars))
    ordinary=[e for e in events if e['kind']==kind and e['role'] in ('touch','near_touch') and e['confirms_level']]
    earlier=[e for e in ordinary if span[e['known_index']]['open_time'][:10]<o['origin']]
    lps=[e for e in events if e['role'] in ('false_breakout','false_breakout_two_bar')
         and span[e['known_index']]['open_time'][:10]<o['origin']]
    options={}
    if earlier and lps:
        for event in ordinary:
            day=span[event['index']]['open_time'][:10]
            if day<=known:continue
            known_at=max(event['known_index'],event.get('reaction_confirmed_index') or 0)
            at=span[known_at]['close_time_ms'];key=o['market']+'_'+date_of(at)
            if (key in excluded or start<at-WINDOW*DAY
                or not any(span[e['index']]['open_time_ms']>=at-WINDOW*DAY for e in earlier)
                or not any(span[e['index']]['open_time_ms']>=at-WINDOW*DAY for e in lps)):
                continue
            options[key]=dict(key=key,at=at,contact_day=day,known_bar=span[known_at]['open_time'][:10])
    keys=sorted(options)
    # First and last distinct witness; no trial decision or author chart is read.
    use=sorted({keys[0],keys[-1]}) if keys else []
    ident=dict(market=o['market'],origin=o['origin'],price=o['price'],kind=kind,
               native_turn_known_bar=known,prior_same_side_contacts=len(earlier),prior_LPs=len(lps))
    return ident,options,keys,use


def plan(panel):
    master={}
    for cfg in (read(OLD/'combined_plan.json'),read(HERE/'plan.json')):
        master.update((j['key'],j) for j in cfg['jobs'])
    pool=read(HERE/('turn_sources_'+panel+'.json'))['origins']
    coords=[];selected=defaultdict(list)
    prior=set()
    if panel=='additional_201':
        prior={r['key'] for r in read(HERE/'transfer_plan_original_203.json')['jobs']}
    for o in pool:
        if o['market']=='BTCUSDT' or o.get('previously_tested_origin'):continue
        job=master[o['earliest_clock']]
        ident,options,keys,use=candidate_calendar(o,job,master.keys() | prior)
        coords.append(dict(**ident,all_new_contact_clocks=[options[k] for k in keys],tested=use))
        for key in use:
            cfg=dict(key=key,symbol=o['market'],at=options[key]['at'],source=job['source'],source_sha256=job['source_sha256'])
            selected[key].append(dict(job=cfg,origin=ident,contact=options[key]))
    jobs=[dict(**group[0]['job'],witnesses=[dict(origin=r['origin'],contact=r['contact']) for r in group])
          for _,group in sorted(selected.items())]
    if panel=='original_203':
        j=master['BTCUSDT_2025-10-27']
        jobs.insert(0,dict(**j,witnesses=[],positive_instrumentation_control=True))
    return dict(panel=panel,scope='Targeted historical mechanism search. Origin identities come from actual native '
        'supplemental turns. Screen their observable-price history for prior same-side contacts, earlier LP, '
        'and a later independent contact while those prior events are still within the 365-bar native window. '
        'Re-run full native selection at the earliest and latest complete new contact clocks for each origin. '
        'This is a targeted mechanism search, not an exhaustive calendar or an unbiased trading sample. '
        'Results are decided only from historical bars closed at each replay cutoff.', origins=coords,jobs=jobs)


def traced_function():
    original=confirmed_turn_neighbor.prefer_confirmed_turn_group
    code=getsource(original)
    tree=ast.parse(code)
    rejected=[]
    class Reasons(ast.NodeTransformer):
        def visit_Return(self,node):
            if isinstance(node.value,ast.Constant) and node.value.value is None:
                node.value=ast.Call(func=ast.Name(id='note_rejection',ctx=ast.Load()),args=[ast.Constant(value=node.lineno)],keywords=[])
            return node
    def note_rejection(line):
        rejected.append(line)
        return None
    namespace={**original.__globals__,'note_rejection':note_rejection}
    exec(compile(ast.fix_missing_locations(Reasons().visit(tree)),'<native_pair_control_flow>','exec'),namespace)
    return original,namespace[original.__name__],rejected,code


def run(job):
    dest=DEST/(job['key']+'.json')
    if dest.exists() and read(dest)['job']==job:return job['key'],'cached'
    at=job['at'];series=[r for r in source(job['source'],job['source_sha256'])
                         if at-WINDOW*DAY<=r['open_time_ms'] and r['close_time_ms']<=at]
    assert series and series[-1]['close_time_ms']==at
    original,trace,stages,source_code=traced_function()
    pairs=[]
    def record(left,right,rows,bars):
        verdict=original(left,right,rows,bars)
        if bars[-1].open_time+DAY==at:
            stages.clear();repeated=trace(left,right,rows,bars);assert repeated==verdict
            pairs.append(dict(challenger=context(left,rows),incumbent=context(right,rows),
                              outcome=verdict,rejection_source_lines=list(stages)))
        return verdict
    with patch.object(confirmed_turn_neighbor,'prefer_confirmed_turn_group',record):
        selected=discover_author_daily_levels(series,at)
    target={(r['origin']['origin'],r['origin']['price']) for r in job['witnesses']}
    subjects=[dict(origin=r['bsu_time'][:10],price=r['price'],decision=r['decision'],reasons=r['reasons'],
                   native_turn=r['confirmed_inflection']) for r in selected['selection_audit']
              if (r['bsu_time'][:10],r['price']) in target]
    if job.get('positive_instrumentation_control'):
        assert any(p['outcome'] and p['outcome']['preferred_price']==107432.6 for p in pairs)
    save(dest,dict(job=job,closed_days=len(series),subjects=subjects,directed_native_checks=pairs,
                   published=sorted(r['price'] for r in selected['selection_audit'] if r['decision']=='kept'),
                   unmodified_predicate_sha256=digest(Path(confirmed_turn_neighbor.__file__)),
                   rejection_line_context={str(i):source_code.splitlines()[max(i-3,0):i] for i in sorted({
                       n for p in pairs for n in p['rejection_source_lines']})}))
    return job['key'],(len(pairs),sum(bool(e['outcome']) for e in pairs))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=('original_203','additional_201'))
    p.add_argument('mode',choices=('plan','run'));p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    f=HERE/('transfer_plan_'+a.panel+'.json')
    if a.mode=='plan':
        data=plan(a.panel);save(f,data);print('origins',len(data['origins']),'cutoffs',len(data['jobs']))
    else:
        DEST.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for result in as_completed([ex.submit(run,j) for j in read(f)['jobs']]):print(*result.result(),flush=True)
