"""Test all remaining compatible dated prefixes for the ten preidentified non-BTC origins."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
from dataclasses import replace
from inspect import getsourcefile
from pathlib import Path
import sys
from unittest.mock import patch
from entry_cases import DAY,HERE,digest,read,save,utc
from daily_turn_search import opportunity,other_clocks
from monthly_turn_sources import sources
from transfer_witnesses import confirmed_turn_neighbor,discover_author_daily_levels,source,traced_function
from candidate.engine import level_discovery as detector
from candidate.engine.level_discovery import Bar,DiscoveryParams,author_atr_series,inflection_anchors

PLAN=HERE/'interval_neighbor_plan.json'
FOLDER=HERE/'interval_neighbor_results'


def plan():
    existing=other_clocks()
    selected={j['key'] for j in read(HERE/'daily_transfer_plan.json')['jobs']}
    by_market=[]
    for market in sources():
        rows=read(HERE/'daily_turn_screen'/(market['symbol']+'.json'))['selection']
        if not rows:continue
        raw=source(market['source'],market['source_sha256'])
        bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in raw]
        idx={b['open_time'][:10]:i for i,b in enumerate(raw)}
        atrs=author_atr_series(bars);params=DiscoveryParams()
        possible=defaultdict(list);subjects={}
        for r in rows:
            i=idx[r['origin']];kind=r['kind'];d=opportunity(raw,bars,atrs,i,kind)
            assert d and d['price']==r['price']
            for end in range(d['first_clock_index'],d['last_clock_index']+1):
                possible[end].append((i,kind,d['post']))
            subjects[i,kind]=r
        counts=Counter();jobs=[]
        for end,targets in sorted(possible.items()):
            at=raw[end-1]['close_time_ms'];key=market['symbol']+'_'+utc(at)[:10]
            if key in existing:continue
            start=max(0,end-365);part=bars[start:end]
            anchors=inflection_anchors(part,params);baseline=None;found=[]
            for i,k,post in targets:
                witness=anchors.get((i-start,k))
                if not (witness and witness.get('current_leg_reaction') and witness.get('status')=='confirmed'):continue
                if baseline is None:baseline=inflection_anchors(part,replace(params,current_leg_inflection=False))
                ctx=witness['context'];parent=baseline.get((ctx['parent_index'],ctx['parent_kind']))
                if not parent or parent['confirmation_index']>=i-start:continue
                if not any(j>start+witness['confirmation_index'] and known<end for j,known in post):continue
                r=subjects[i,k];counts[i,k]+=1
                found.append(dict(origin=r['origin'],price=r['price'],kind=k))
            if found and key not in selected:jobs.append(dict(key=key,at=at,subjects=found))
        assert all(counts[k]==r['compatible_new_cutoffs'] for k,r in subjects.items())
        by_market.append(dict(**market,jobs=jobs,origin_cutoffs=sum(counts.values())))
    assert sum(b['origin_cutoffs'] for b in by_market)==sum(r['compatible_new_cutoffs']
        for m in sources() for r in read(HERE/'daily_turn_screen'/(m['symbol']+'.json'))['selection'])
    save(PLAN,dict(markets=by_market,previously_selected=len(selected),remaining_clocks=sum(len(r['jobs']) for r in by_market),
        rule='All other compatible prefixes for the preidentified raw structural origins, with each price, origin and calendar date keyed explicitly.'))
    print(len(by_market),sum(len(m['jobs']) for m in by_market))


class NoEligibleOrigin(Exception):
    pass


def one(m,job):
    at=job['at'];raw=[b for b in source(m['source'],m['source_sha256']) if at-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=at]
    assert raw[-1]['close_time_ms']==at
    targets={(r['origin'],r['price']) for r in job['subjects']};gates=[];pairs=[];calls=0
    native_replace=detector.replace;original,trace,reasons,_=traced_function()
    def observe_replace(params,**kwargs):
        if set(kwargs)=={'own_current_leg_evidence'}:
            frame=sys._getframe(1);bars=frame.f_locals.get('bars')
            if frame.f_globals is vars(detector) and bars and bars[-1].open_time+DAY==at:
                for fact in kwargs['own_current_leg_evidence']:
                    key=(utc(bars[fact['index']].open_time)[:10],fact['price'])
                    if key in targets:
                        gates.append(dict(origin=key[0],price=key[1],confirmed=utc(bars[fact['confirmation_index']].open_time)[:10]))
                if not gates:raise NoEligibleOrigin
        return native_replace(params,**kwargs)
    def observe_pair(left,right,records,bars):
        nonlocal calls
        verdict=original(left,right,records,bars)
        if bars[-1].open_time+DAY==at:
            calls+=1
            if (left.bsu_time[:10],left.price) in targets or verdict:
                reasons.clear();second=trace(left,right,records,bars);assert second==verdict
                pairs.append(dict(origin=left.bsu_time[:10],price=left.price,rival=right.price,
                    rival_origin=right.bsu_time[:10],is_target=(left.bsu_time[:10],left.price) in targets,
                    rejection_lines=list(reasons),verdict=verdict))
        return verdict
    with patch.object(detector,'replace',observe_replace),patch.object(confirmed_turn_neighbor,'prefer_confirmed_turn_group',observe_pair):
        try:
            result=discover_author_daily_levels(raw,at)
        except NoEligibleOrigin:
            assert not gates
            return dict(key=job['key'],gate=[],target_rows=[],all_pair_calls=None,target_or_positive_pairs=[],phase='no_required_own_origin_proof')
    assert gates,job
    audit=[dict(origin=r['bsu_time'][:10],price=r['price'],decision=r['decision'],reasons=r['reasons'],
                turn=r['confirmed_inflection']) for r in result['selection_audit'] if (r['bsu_time'][:10],r['price']) in targets]
    return dict(key=job['key'],gate=gates,target_rows=audit,all_pair_calls=calls,target_or_positive_pairs=pairs,phase='full_selector')


def calibration():
    candidates=sorted((HERE/'transfer_witnesses').glob('*.json'))
    pos=next(read(p) for p in candidates if p.stem.startswith('BTC') and read(p)['job'].get('positive_instrumentation_control'))
    neg=read(HERE/'transfer_witnesses/LTCUSDT_2025-10-19.json')
    checks=[]
    for base in (pos,neg):
        j=base['job'];refs=[w['origin'] for w in j['witnesses']]
        if j.get('positive_instrumentation_control'):
            expected=next(r for r in base['directed_native_checks'] if r['outcome'])['outcome']['preferred_price']
            if not refs:refs=[dict(origin='2025-08-29',price=expected)]
        test=one(j,dict(at=j['at'],key=j['key'],subjects=refs))
        intended={(r['origin'],r['price']) for r in refs}
        known=[(r['challenger']['price'],r['incumbent']['price'],r['outcome']) for r in base['directed_native_checks']
               if (r['challenger']['origin'],r['challenger']['price']) in intended or r['outcome']]
        got=[(r['price'],r['rival'],r['verdict']) for r in test['target_or_positive_pairs']]
        if test['phase']=='full_selector':assert known==got,(known,got)
        else:assert not any(x[2] for x in known)
        if j.get('positive_instrumentation_control'):assert any(x[2] and x[0]==107432.6 for x in got)
        checks.append(dict(key=j['key'],phase=test['phase'],positive=sum(bool(r['verdict']) for r in test['target_or_positive_pairs'])))
    save(HERE/'interval_neighbor_controls.json',dict(controls=checks));print(checks)


def run(m):
    path=FOLDER/(m['symbol']+'.json')
    script=digest(Path(__file__));plan_digest=digest(PLAN);method=digest(Path(getsourcefile(detector)))
    plan_rows={j['key']:j for j in m['jobs']};saved={}
    if path.is_file():
        prior=read(path)
        assert (script,plan_digest,method)==(prior['script_sha256'],prior['plan_sha256'],prior['engine_sha256'])
        saved.update((r['key'],r) for r in prior['results'])
    def flush():
        out=path.with_suffix('.part')
        save(out,dict(market=m['symbol'],script_sha256=script,plan_sha256=plan_digest,engine_sha256=method,
                     planned=len(plan_rows),results=list(saved.values())))
        out.replace(path)
    for key,j in plan_rows.items():
        if key in saved:continue
        saved[key]=one(m,j)
        if len(saved)%10==0:flush()
    flush()
    return m['symbol'],len(saved),sum(r['phase']=='full_selector' for r in saved.values())


def summary():
    totals=Counter();gates=[];positive=[];rejections=Counter();markets=[]
    for m in read(PLAN)['markets']:
        d=read(FOLDER/(m['symbol']+'.json'));assert d['planned']==len(d['results'])==len(m['jobs'])
        assert {j['key'] for j in m['jobs']}=={r['key'] for r in d['results']}
        c=Counter()
        for r in d['results']:
            c['additional_clocks']+=1;c[r['phase']]+=1
            c['direct_comparisons_at_full_clocks']+=r['all_pair_calls'] or 0
            for g in r['gate']:gates.append((m['symbol'],g['origin'],g['price']))
            for pair in r['target_or_positive_pairs']:
                c['target_directed_comparisons']+=pair['is_target']
                if pair['verdict']:positive.append(dict(clock=r['key'],**pair))
                elif pair['is_target']:rejections.update(set(pair['rejection_lines']))
        totals.update(c);markets.append(dict(market=m['symbol'],counts=c))
    save(HERE/'interval_neighbor_summary.json',dict(counts=totals,unique_context_validated_origins=len(set(gates)),
        markets=markets,overrides=positive,rejection_source_lines=rejections,controls=read(HERE/'interval_neighbor_controls.json'),
        scope='Each early exit is only for the nominated origins on that dated prefix. A missing required native witness '
              'excludes the specified preference for those origins. Unrelated comparisons on skipped prefixes are unmeasured.'))
    print(totals,len(positive))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('plan','control','run','summary'));p.add_argument('--workers',type=int,default=1)
    a=p.parse_args()
    if a.mode=='plan':plan()
    elif a.mode=='control':calibration()
    elif a.mode=='summary':summary()
    else:
        FOLDER.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for f in as_completed([ex.submit(run,m) for m in read(PLAN)['markets']]):print(*f.result(),flush=True)
