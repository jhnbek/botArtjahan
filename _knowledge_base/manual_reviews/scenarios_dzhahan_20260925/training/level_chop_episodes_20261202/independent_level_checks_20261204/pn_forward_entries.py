"""Replay every dated LP during the fixed 30-D1 follow-up, holding each pair of prospective quotes fixed."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from entry_cases import DAY,HOUR,HERE,TRAINING,digest,inputs,market_range,read,save,stamp
from frames import ROOT
from level_entry_panel import engine
from entry_scan import run_job
from level_entry_summary import main as exits

ARMS=('new_PN_origin','nearest_original_level')
PLAN=HERE/'pn_forward_entry_plan.json'
FOLDER=HERE/'pn_forward_entries'


def prepare():
    f=HERE/'pn_forward_visits.json';observed=read(f)
    rows={};counts={role:Counter() for role in ARMS}
    for origin in observed['rows']:
        for role in ARMS:
            for quote in origin['views'][role]:
                price=quote['price'];counts[role]['price_windows']+=1;counts[role]['observed_calendar_days']+=quote['closed_days']
                first=True
                for visit in quote['observations']:
                    for side,facts in visit['D1_LP'].items():
                        day=visit['day'];permission=stamp(visit['known_at'])
                        assert permission==stamp(day+'T00:00:00+00:00')+DAY
                        key=f"{origin['market']}_{day}_{price}_{side}"
                        j=rows.setdefault(key,dict(key=key,market=origin['market'],level=price,side=side,local=False,
                            permission=permission,start=permission,end=permission+30*HOUR,day=day,clock=origin['market']+'_'+day,
                            role='fixed_pair_after_observed_D1_LP',methods=[],scenario_ids=[],
                            daily=origin['source'],daily_digest=origin['source_sha256'],D1_evidence=facts,origin_windows=[]))
                        assert j['daily_digest']==origin['source_sha256'] and facts==j['D1_evidence']
                        if role not in j['methods']:j['methods'].append(role);counts[role]['distinct_closed_D1_LPs']+=1
                        j['origin_windows'].append(dict(selected_on=origin['first_saved_publication'],added_origin=origin['origin'],
                            added_price=origin['price'],role=role,first_LP_in_window=first));first=False
    assert all(counts[k]['distinct_closed_D1_LPs']==observed['counts'][k]['unique_market_level_LP_day_side'] for k in ARMS)
    return dict(counts=counts,jobs=sorted(rows.values(),key=lambda x:x['key']),frozen_visits_sha256=digest(f),
        scope='All first and later D1 LPs within 30 archived daily bars after the first saved publication of each origin. '
              'Each signal has its own 30-hour expiration. The same market, level, closed D1 and direction is replayed once.')


def previous(j):
    for folder in ('level_entries','pn_changed_entries'):
        path=HERE/folder/(j['key']+'.json')
        if path.is_file():
            data=read(path);old=data['job']
            assert all(old[k]==j[k] for k in ('market','level','side','local','permission','start','end','daily_digest'))
            return path,data
    return None,None


def sources(fetch):
    base=read(PLAN);windows={};jobs=[]
    for original in base['jobs']:
        j=dict(original);old_path,old=previous(j)
        if old:
            j['hourly']=old['job']['hourly'];j['hourly_digest']=old['job']['hourly_digest']
        else:
            _,ref=market_range(j['market'],'1h',j['permission']-15*DAY,j['end'],fetch)
            j['hourly']=(ROOT/ref['file']).relative_to(TRAINING.parent).as_posix();j['hourly_digest']=ref['sha256']
        _,h,m,refs=inputs(j,fetch)
        windows[j['key']]=dict(sources=refs,usable_closed_hours_before_permission=sum(b['close_time_ms']<=j['permission'] for b in h),
             observed_minutes=len(m)-1,matching_archived_job=old_path.relative_to(HERE).as_posix() if old else None)
        jobs.append(j)
    save(HERE/'pn_forward_entry_sources.json',dict(windows=windows))
    save(HERE/'pn_forward_entry_bound_plan.json',{**base,'jobs':jobs})
    print('bound',len(jobs),'events',len({j['clock'] for j in jobs}),'market dates')


def perform(j):
    dest=FOLDER/(j['key']+'.json')
    if dest.exists():
        assert read(dest)['job']==j
        return j['key'],'cached'
    path,old=previous(j)
    if old:
        _,_,_,refs=inputs(j)
        assert old['sources']==refs and old['job']['hourly_digest']==j['hourly_digest']
        record=dict(old,job=j,reused_identical_inputs=path.relative_to(HERE).as_posix())
    else:
        record=run_job(j,*engine(),first_only=True)
    save(dest,record)
    return j['key'],(record.get('first_signal') or {}).get('utc')


def later_close_subset(data,jobs):
    earliest={}
    for panel in ('original_203','additional_201'):
        for change in read(HERE/('pn_later_rank_results_'+panel+'.json'))['changes']:
            key=change['clock'];rec=read(HERE/'pn_admission'/(key+'.json'))
            for price in change['added']:
                origin=next(r['origin'] for r in rec['candidates'] if r['price']==price)
                identity=rec['configuration']['item']['job']['symbol'],origin,price
                earliest[identity]=min(earliest.get(identity,key),key)
    base={(r['market'],r['origin'],r['price']):r['first_saved_publication'] for r in read(HERE/'pn_forward_visits.json')['rows']}
    assert all(base.get(ident)==clock for ident,clock in earliest.items()), 'New or shifted origin needs its own dated follow-up.'
    counts={role:Counter() for role in ARMS}
    included=[]
    for r in data['events']:
        j=jobs[r['key']]
        roles={v['role'] for v in j['origin_windows'] if earliest.get((j['market'],v['added_origin'],v['added_price']))==v['selected_on']}
        if roles:included.append(r['key'])
        for role in roles:
            c=counts[role];c['D1_LPs']+=1;c['first_signals']+=bool(r['signal'])
            for variant,g in r.get('exit_checks',{}).items():
                if not g['barriers']:c[variant+'_no_usable_structural_stop']+=1
                for x in g['barriers']:c[variant+'_'+str(x['multiple_R'])+'R_'+x['result']]+=1
    return dict(origins_at_identical_start_clocks=len(earliest),events=included,counts=counts)


def summary(fetch):
    plan=read(HERE/'pn_forward_entry_bound_plan.json')
    out=HERE/'pn_forward_entry_results.json'
    exits('fixed_first_publication_forward_30D',fetch,supplied_plan=plan,folder=FOLDER,arms=ARMS,output=out)
    data=read(out);jobs={j['key']:j for j in plan['jobs']};firsts={role:Counter() for role in ARMS}
    scan,_=engine()
    for row in data['events']:
        j=jobs[row['key']]
        if row['signal']:
            d,_,_,_=inputs(j);at=j['permission']
            ledger=scan['build_daily_prerequisite_ledger']([b for b in d if b['close_time_ms']<=at],j['level'],at,at-DAY,
                market_symbol=j['market'],market_category='linear',daily_scale_method=scan['AUTHOR_DAILY_SCALE'])
            assessment=scan['count_prerequisites'](ledger['facts'],at)
            assert assessment['counts']==read(FOLDER/(j['key']+'.json'))['prerequisite_counts']
            direction=row['signal']['direction'];opposite='short' if direction=='long' else 'long'
            assert assessment['counts'][direction]>=assessment['counts'][opposite]
            row['permission_D1']=dict(counts=assessment['counts'],facts=[
                {k:f[k] for k in ('prerequisite_id','direction','confirmed','known_at_ms')} for f in ledger['facts']])

        for role in row['methods']:
            if any(v['role']==role and v['first_LP_in_window'] for v in j['origin_windows']):
                c=firsts[role];c['distinct_first_LPs']+=1;c['first_signals']+=bool(row['signal'])
                for variant,g in row.get('exit_checks',{}).items():
                    for b in g['barriers']:
                        if b['multiple_R']==3:c[variant+'_3R_'+b['result']]+=1
    data.update(first_LP_per_window=firsts,later_close_subset=later_close_subset(data,jobs),scope=plan['scope']+' Covered previously replayed events use exactly the same historical H1 and M1 files. '
        'Other events use a verified H1 archive covering at least the preceding 15 days. First signals and barrier outcomes are observations on fixed quoted lines.')
    save(out,data);print(firsts)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('plan','sources','run','summary'))
    p.add_argument('--workers',type=int,default=1);p.add_argument('--fetch',action='store_true');a=p.parse_args()
    if a.mode=='plan':
        data=prepare();save(PLAN,data);print(data['counts'])
    elif a.mode=='sources':sources(a.fetch)
    elif a.mode=='summary':summary(a.fetch)
    else:
        FOLDER.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for f in as_completed([ex.submit(perform,j) for j in read(HERE/'pn_forward_entry_bound_plan.json')['jobs']]):print(*f.result(),flush=True)
