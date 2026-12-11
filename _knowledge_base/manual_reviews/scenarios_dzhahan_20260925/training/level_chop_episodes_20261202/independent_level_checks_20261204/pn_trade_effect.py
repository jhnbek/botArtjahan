"""Replay only the D1 false-breakout opportunities added or removed by isolated PN admission."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
from entry_cases import DAY, HOUR, HERE, OLD, digest, inputs, read, save, utc
from levels import get_frame, source_cases
from level_entry_panel import engine, market_cache
from entry_scan import run_job
from level_entry_summary import main as summarize
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr

ARMS=('added','removed')
FOLDER=HERE/'pn_changed_entries'


def plan(panel,population_path=None):
    original=panel=='original_203'
    native=read(HERE/('level_entry_plan_'+panel+'.json'))
    population_path=population_path or HERE/('pn_population_results_'+panel+'.json')
    population=read(population_path)
    cfg=read(OLD/'combined_plan.json') if original else read(HERE/'plan.json')
    cases={c['scenario_id']:c for c in source_cases()}
    indices=defaultdict(list)
    for a in cfg['assignments']:indices[a['key']].append(cases[a['scenario']])
    dates={j['key']:j for j in cfg['jobs']}
    events=[];counts={k:Counter() for k in ARMS}
    for change in population['changes']:
        key=change['clock'];job=dates[key];at=job['at'];cc=indices[key]
        frame=get_frame(key,[key] if original else cfg['shared_keys'])
        rows={r['price']:r for r in frame['rows']}
        prefix=[b for b in market_cache(job['source'],job['source_sha256']) if b['close_time_ms']<=at+DAY]
        assert prefix[-1]['open_time_ms']==at
        earliest=min(cc,key=lambda c:c['scenario_id'])
        for role in ARMS:
            for price in change[role]:
                counts[role]['working_price_days']+=1
                if not any(b['low']<=price<=b['high'] for b in prefix[-2:]):continue
                counts[role]['in_last_two_D1_ranges']+=1
                ev=analyze_prerequisites_with_author_atr(prefix,price)['evidence']
                for side,facts in ev.items():
                    if not facts:continue
                    assert all(x['known_at_ms']==at+DAY and x['code'] in ('false_breakout','false_breakout_two_bar') for x in facts)
                    counts[role]['confirmed_D1_LPs']+=1
                    tag=f"{job['symbol']}_{utc(at)[:10]}_{price}_{side}"
                    events.append(dict(key=tag,market=job['symbol'],level=price,side=side,local=False,
                        role='changed_working_price_after_PN_admission',permission=at+DAY,start=at+DAY,end=at+DAY+30*HOUR,
                        daily=job['source'],daily_digest=job['source_sha256'],hourly=earliest['source_hourly_cache'],
                        hourly_digest=earliest['source_hourly_cache_sha256'],clock=key,origin=rows[price]['origin'],
                        scenario_ids=sorted(c['scenario_id'] for c in cc),methods=[role],day=utc(at)[:10],
                        D1_evidence=[dict(code=x['code'],dates=[prefix[i]['open_time'][:10] for i in x['bar_indices']]) for x in facts]))
    native_lookup={r['key'] for r in native['jobs'] if 'native' in r['methods']}
    assert all((r['key'] in native_lookup)==(r['methods']==['removed']) for r in events)
    assert counts['added']['working_price_days']==population['counts']['added_line_days']
    assert counts['removed']['working_price_days']==population['counts']['lost_line_days']
    return dict(panel=panel,counts=counts,jobs=events,
        population_sha256=digest(population_path),
        scope='Only changed published prices. Unchanged opportunities, including unrelated prices at the same clock, are not counted again.')


def perform(j):
    dest=FOLDER/(j['key']+'.json')
    if dest.exists():
        assert read(dest)['job']==j, ('unequal inputs for one dated LP',j['key'])
        return j['key'],'cached'
    other=HERE/'level_entries'/(j['key']+'.json')
    if other.is_file():
        old=read(other)
        # Membership and origin labels are study metadata. All trading inputs must be identical.
        for k in ('market','level','side','local','permission','start','end','daily','daily_digest','hourly','hourly_digest'):
            assert old['job'][k]==j[k]
        result=dict(old,job=j,reused_identical_signal_from=other.relative_to(HERE).as_posix())
    else:
        result=run_job(j,*engine(),first_only=True)
    save(dest,result)
    return j['key'],(result['first_signal'] or {}).get('utc')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=('original_203','additional_201'))
    p.add_argument('mode',choices=('plan','sources','run','summary'));p.add_argument('--workers',type=int,default=1)
    p.add_argument('--fetch',action='store_true');p.add_argument('--later-close',action='store_true');a=p.parse_args()
    prefix='pn_later_trade_' if a.later_close else 'pn_trade_'
    population=HERE/('pn_later_rank_results_'+a.panel+'.json') if a.later_close else None
    path=HERE/(prefix+'plan_'+a.panel+'.json')
    if a.mode=='plan':
        d=plan(a.panel,population);save(path,d);print(d['counts'])
    else:
        d=read(path)
        if a.mode=='sources':
            refs={}
            for j in d['jobs']:
                if j['clock'] not in refs:
                    _,_,m,r=inputs(j,a.fetch);refs[j['clock']]=dict(sources=r,minutes=len(m)-1)
            save(HERE/(prefix+'sources_'+a.panel+'.json'),dict(windows=refs))
        elif a.mode=='run':
            FOLDER.mkdir(exist_ok=True)
            with ProcessPoolExecutor(max_workers=a.workers) as pool:
                for f in as_completed([pool.submit(perform,j) for j in d['jobs']]):print(*f.result(),flush=True)
        else:summarize(a.panel,a.fetch,supplied_plan=d,folder=FOLDER,arms=ARMS,output=HERE/(prefix+'results_'+a.panel+'.json'))
