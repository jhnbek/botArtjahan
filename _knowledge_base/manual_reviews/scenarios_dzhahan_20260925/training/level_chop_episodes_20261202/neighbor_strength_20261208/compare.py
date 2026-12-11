"""Replay the native daily selector with isolated changes to the same-area ordering."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'author_replies_20261208'))
from review_data import DAY, TRAIN, daily, digest, read, save, stamp
from d1_review import geometry, discovery, OWN
from levels import get_frame
from transfer_witnesses import discover_author_daily_levels
from candidate.engine import level_structure

EXAMPLES = {
    'VIRTUALUSDT_2026-09-28': [.6724, .6642, .678],
    'LDOUSDT_2026-06-04': [.3331, .3349, .3421],
    'BTCUSDT_2025-10-27': [107432.6, 108455.1],
    'BTCUSDT_2025-12-04': [85211.1, 86148.4],
    'BTCUSDT_2026-01-19': [97963.2],
}


def own_departures(profile, bars, atrs):
    intervals = []
    ordinary = {e['index']: e for e in profile['events'] if e.get('confirms_level')}
    for i, event in ordinary.items():
        dep = geometry.ordinary_held_departure(bars, i, profile['price'], event['kind'], OWN, atrs)
        if dep:
            intervals.append((i, dep['known_index']))
    groups = []
    for start, end in sorted(intervals):
        if groups and start <= groups[-1][1]:
            groups[-1][1] = max(groups[-1][1], end)
        else:
            groups.append([start, end])
    return len(ordinary), groups


def evaluate(raw, clock, prices, mode):
    bars = [discovery.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], r['volume']) for r in raw]
    atrs = discovery.author_atr_series(bars)
    native_order = level_structure.profile_priority
    ranked = {}
    def priority(profile, *, comparison_strength=None):
        original = native_order(profile, comparison_strength=comparison_strength)
        if comparison_strength is None:
            return original
        price = profile['price']
        days, groups = own_departures(profile, bars, atrs)
        ranked[price] = dict(score=comparison_strength, ordinary_days=days,
            departures=[[raw[i]['open_time'][:10],raw[k]['open_time'][:10]] for i,k in groups],
            exact=profile['exact_price_contact_count'], mirror=bool(profile.get('precise_mirror')),
            limit_group=bool(profile.get('clean_limit_group')), reinforced_round=bool(profile.get('reinforced_round_origin')))
        if mode == 'score':
            return -comparison_strength, profile['bsu_index'], price
        if mode == 'departures':
            return -len(groups), -days, -comparison_strength, profile['bsu_index'], price
        return original
    with patch.object(level_structure, 'profile_priority', priority):
        snapshot = discover_author_daily_levels(raw, clock)
    assert snapshot['no_teacher_inputs'] and snapshot['as_of_ms'] == clock and snapshot['closed_D1_count'] == len(raw)
    working = []
    details = {}
    for row in snapshot['selection_audit']:
        price = row['price']
        if row['decision'] == 'kept':
            working.append(price)
        if price not in prices:
            continue
        own = row['independent_strength']
        details[str(price)] = dict(origin=row['bsu_time'][:10], decision=row['decision'], reasons=row['reasons'],
            representative=row.get('representative_price'), stronger=row.get('stronger_price'),
            strength=own['score'], ordinary_contacts=own['touch_entry_evidence']['ordinary_contact_count'],
            LP_patterns=own['touch_entry_evidence']['LP_pattern_count'], ranking=ranked.get(price))
    return dict(working=sorted(working), details=details, total_ranked=len(ranked))


def run(job):
    key, mode = job
    market, day = key.split('_')
    clock = stamp(day)
    daily_bars, refs = daily(market)
    raw = [r for r in daily_bars if clock-365*DAY <= r['open_time_ms'] and r['close_time_ms'] <= clock]
    assert raw and raw[-1]['close_time_ms'] == clock
    result = evaluate(raw, clock, EXAMPLES[key], mode)
    dest = HERE / 'comparisons'
    dest.mkdir(exist_ok=True)
    save(dest / (key+'_'+mode+'.json'), dict(clock=day, market=market, mode=mode,
         script_sha256=digest(Path(__file__)), sources=refs, daily_bars=len(raw), **result))
    print(key, mode, result['working'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', nargs='+', choices=['native','score','departures'], default=['native','score','departures'])
    parser.add_argument('--case', nargs='+', choices=EXAMPLES, default=list(EXAMPLES))
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run,[(k,m) for k in args.case for m in args.mode]))
