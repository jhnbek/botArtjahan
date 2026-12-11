"""Test ordinary breakouts for the author-labelled 114710/114061.7 pair, on the same days as daily LPs."""
from concurrent.futures import ProcessPoolExecutor,as_completed
import argparse
from local_pair import HERE, STUDY, PLAN, digest, inputs, read, save
import local_intraday_panel as panel
from local_intraday_summary import main as summarize

OUTPUT=HERE/'ordinary_pair'
CONFIG=HERE/'ordinary_pair_plan.json'

def prepare():
    lp=read(PLAN)
    audit=lp['author_pair']
    plan=panel.prepare(prices=[(audit['preferred_price'],'author_conditional_local'),(audit['disfavored_price'],'rejected_counterfactual')],
                       first_day=lp['start'])
    assert all(j['start']>=audit['disfavored_observed_identity']['actual_close_time_ms'] for j in plan['jobs'])
    assert plan['calendar_days_per_level']==398
    plan.update(source_preference=audit['id'],daily_LP_plan_sha256=digest(PLAN))
    save(CONFIG,plan)
    print(len(plan['jobs']))

def replay(j):
    panel.FOLDER=OUTPUT
    prev=STUDY/'local_intraday'/(j['key']+'.json')
    if prev.is_file():
        rec=read(prev)
        if rec['job']==j:
            save(OUTPUT/prev.name,rec)
            return j['key'],'identical prior replay'
    return panel.run(j)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('plan','sources','run','summary'));p.add_argument('--fetch',action='store_true')
    opt=p.parse_args()
    if opt.mode=='plan':prepare()
    elif opt.mode=='sources':
        windows={}
        for j in read(CONFIG)['jobs']:
            if j['day'] not in windows:
                _,_,bars,refs=inputs(j,opt.fetch)
                windows[j['day']]=dict(observations=len(bars)-1,sources=refs)
        save(HERE/'ordinary_pair_sources.json',windows);print(len(windows))
    elif opt.mode=='run':
        OUTPUT.mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=2) as ex:
            for f in as_completed([ex.submit(replay,j) for j in read(CONFIG)['jobs']]):
                print(*f.result(),flush=True)
    else:
        summarize(opt.fetch,plan_path=CONFIG,results_folder=OUTPUT,output=HERE/'ordinary_pair_results.json')
