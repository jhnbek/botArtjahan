"""Paired selection trial on one preselected closed-day history for every available market."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from unittest.mock import patch
from pathlib import Path
from levels import HERE, OLD, TRAINING, date_of, digest, get_frame, read, save
from replay import DAY, WINDOW
from ranking_trial import experiment
from turn_comparison import labels
from candidate.engine import confirmed_turn_neighbor, channel_origin_role

FOLDER = HERE/'structure'


def plan():
    new = read(HERE/'plan.json')['jobs']
    previous = read(OLD/'combined_plan.json')['jobs']
    by_market = defaultdict(list)
    for job in new:
        by_market[job['symbol']].append((job, 'additional_201'))
    for job in previous:
        if not any(j['symbol'] == job['symbol'] for j in new):
            by_market[job['symbol']].append((job, 'original_203'))
    selected = []
    for market, group in sorted(by_market.items()):
        group.sort(key=lambda pair: pair[0]['at'])
        job, panel = group[(len(group)-1)//2]
        selected.append(dict(job=job, panel=panel, available=len(group)))
    assert len(selected) == len({j['symbol'] for j in new+previous})
    return dict(method='Lower median cutoff by timestamp on every available market. Prefer dates outside the previous '
                       '203-scenario level panel. Select from that panel only for instruments without additional cases.',
                trial_sha256=digest(OLD/'ranking_trial.py'), runs=selected)


def context(level, records):
    record = records[level.price]
    base = record['origin_evidence']
    own = record['independent_strength']
    contacts = own['touch_entry_evidence']
    return dict(price=level.price, origin=level.bsu_time[:10], turn=record['confirmed_inflection'],
        core_foundation=base.get('original_foundation_valid'), PN=base.get('confirmed_PN_research_route'),
        mirror=base.get('own_mirror_research_route'), own_reactions=bool(base.get('own_reactions')),
        stopping_group=bool(base.get('separated_stopping_group')), independent_hold=bool(record.get('independent_held_limit_basis')),
        ordinary=contacts['ordinary_contact_count'], LP=contacts['LP_pattern_count'])


def run(item):
    job = item['job']
    path = FOLDER/(job['key']+'.json')
    config = dict(item=item, trial_sha256=digest(OLD/'ranking_trial.py'), script_sha256=digest(Path(__file__)))
    if path.exists() and read(path)['configuration']==config:
        return job['key'], 'cached'
    source = TRAINING.parent/job['source']
    assert digest(source)==job['source_sha256']
    at = job['at']
    series = [r for r in read(source)['bars'] if at-WINDOW*DAY<=r['open_time_ms'] and r['open_time_ms']+DAY<=at]
    assert series[-1]['close_time_ms']==at and len(series)<=WINDOW
    original = confirmed_turn_neighbor.prefer_confirmed_turn_group
    base_channel = channel_origin_role.channel_origin_role
    pairs = []
    def witness(candidate,incumbent,records,bars):
        verdict=original(candidate,incumbent,records,bars)
        if bars[-1].open_time+DAY==at:
            pairs.append(dict(arm='native' if channel_origin_role.channel_origin_role is base_channel else 'trial',
                challenger=context(candidate,records), incumbent=context(incumbent,records), result=verdict))
        return verdict
    with patch.object(confirmed_turn_neighbor,'prefer_confirmed_turn_group',witness):
        native,trial,checks,channels=experiment(series,at)
    assert native.keys()==trial.keys()
    working=lambda rows:sorted({p for (day,p),v in rows.items() if v['decision']=='kept'})
    before,after=working(native),working(trial)
    changes=[dict(origin=k[0], price=k[1], native=native[k], trial=trial[k]) for k in sorted(native) if native[k]!=trial[k]]
    controls=[]
    if job['symbol']=='BTCUSDT':
        for k,ref in labels().items():
            if k in native:
                controls.append(dict(origin=k[0],price=k[1],author=ref,native=native[k],trial=trial[k]))
    save(path,dict(configuration=config,closed_days=len(series),history_start=series[0]['open_time'][:10],candidates=len(native),
                   baseline=before,trial=after,changes=changes,earlier_swing_checks=checks,channel_fallbacks=channels,
                   direct_spacing_comparisons=pairs,dated_author_turns=controls))
    return job['key'], (len(changes),len(pairs),len(set(after)^set(before)))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=1)
    parser.add_argument('--plan-only',action='store_true')
    args=parser.parse_args()
    FOLDER.mkdir(exist_ok=True)
    data=plan()
    save(HERE/'structure_plan.json',data)
    if args.plan_only:return
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(run,one) for one in data['runs']]
        for future in as_completed(futures):
            print(*future.result(),flush=True)


if __name__=='__main__':main()
