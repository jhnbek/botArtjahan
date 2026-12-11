"""Independent supplied BTC local/weak pair from the author's May-origin review."""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
from levels import HERE, TRAINING, get_frame, read, save, digest
from entry_cases import inputs
import local_intraday_panel
import local_intraday_summary

FOLDER=HERE/'local_intraday_100688'
PLAN=HERE/'local_100688_pair_plan.json'


def plan():
    review=TRAINING/'local_level_revision_20261020/author_reply.json'
    labels=read(review)
    pos,neg=labels['local_level'],labels['weak_level']
    jobs=[j for j in read(HERE/'plan.json')['jobs'] if j['symbol']=='BTCUSDT']
    choices=[]
    for j in jobs:
        day=j['key'].split('_')[-1]
        if day<=max(pos['origin_date_UTC'],neg['origin_date_UTC']):continue
        frame=get_frame(j['key'])
        native=next((r for r in frame['rows'] if r['price']==pos['price'] and r['origin']==pos['origin_date_UTC']),None)
        if native and native['decision']=='kept':choices.append((day,j))
    day,j=min(choices,key=lambda x:x[0])
    bars=read(TRAINING.parent/j['source'])['bars'];lookup={b['open_time'][:10]:b for b in bars}
    for side in (pos,neg):
        assert lookup[side['origin_date_UTC']]['low']==side['price'] and side['wick']=='L'
    weak_raw=[r for r in get_frame(j['key'])['rows'] if r['price']==neg['price'] and r['origin']==neg['origin_date_UTC']]
    snapshot=HERE/'frames'/(j['key']+'.json.gz')
    base=local_intraday_panel.prepare(prices=[(pos['price'],'author_conditional_local'),(neg['price'],'rejected_counterfactual')],
                                     first_day=day,snapshot_digest=digest(snapshot))
    base.update(source_review=str(review.relative_to(TRAINING).as_posix()),source_review_sha256=digest(review),
        observation_start_job=j,weak_exact_raw_origin_in_start_frame=bool(weak_raw),
        start_policy='First additional frozen BTC snapshot where the supplied 100688 origin is published and '
                    'both exact source wicks have closed. The 101333 weak line is supplied counterfactually; '
                    'this comparison cannot show that an autonomous selector would have published it.')
    return base


def run(j):
    local_intraday_panel.FOLDER=FOLDER
    return local_intraday_panel.run(j)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('plan','sources','run','summary'));p.add_argument('--fetch',action='store_true')
    p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    if a.mode=='plan':
        cfg=plan();save(PLAN,cfg);print(cfg['start'],len(cfg['jobs']))
    elif a.mode=='sources':
        windows={}
        for j in read(PLAN)['jobs']:
            if j['day'] not in windows:
                _,_,m,refs=inputs(j,a.fetch)
                windows[j['day']]=dict(minute_opens=len(m)-1,sources=refs)
        save(HERE/'local_100688_pair_sources.json',dict(windows=windows));print(len(windows))
    elif a.mode=='run':
        FOLDER.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for f in as_completed([ex.submit(run,j) for j in read(PLAN)['jobs']]):print(*f.result(),flush=True)
    else:
        # Previously reviewed local D1-LP decisions require a fresh full H1.
        # Present these days separately; neither review chose a trade on 101333.
        local_intraday_summary.main(a.fetch,plan_path=PLAN,results_folder=FOLDER,output=HERE/'local_100688_pair_results.json',
            check_september_control=False,reviewed_other_family_days=('2025-06-23','2025-11-05'))
