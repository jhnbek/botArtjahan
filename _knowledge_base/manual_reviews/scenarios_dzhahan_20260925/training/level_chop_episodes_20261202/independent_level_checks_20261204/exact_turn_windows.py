"""Screen every saved closed D1 window for necessary own-line evidence of the existing turn comparison."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

from monthly_turn_sources import sources
from entry_cases import DAY, HERE, read, save, digest, utc
from daily_turn_search import other_clocks
from interval_neighbor_check import PLAN
from interval_neighbor_fast import one
from transfer_witnesses import source
from candidate.engine import level_discovery as discovery, level_structure as geometry
from candidate.engine.independent_mirror_certificate import own_geometry_params
from candidate.engine.touch_entry_strength import touch_entry_evidence

DEST = HERE/'exact_turn_windows'
PARAMS = discovery.DiscoveryParams()
OWN = own_geometry_params(discovery.structure_params(PARAMS))


def covered_targets():
    prior = defaultdict(set)
    for market in read(PLAN)['markets']:
        for job in market['jobs']:
            prior[job['key']].update((row['origin'],row['price']) for row in job['subjects'])
    for job in read(HERE/'daily_transfer_plan.json')['jobs']:
        prior[job['key']].update((w['origin']['origin'],w['origin']['price']) for w in job['witnesses'])
    return prior


def raw_windows(bars):
    # Necessary bounds from inflection_anchors and confirming_contact. No
    # touch, LP or reversal role is inferred from these raw price envelopes.
    result = defaultdict(list)
    minimum = max(PARAMS.atr_period+1, PARAMS.paranormal_lookback)
    atrs = discovery.author_atr_series(bars)
    for i in range(minimum,len(bars)-PARAMS.pivot_wing):
        previous = bars[i-PARAMS.paranormal_lookback:i]
        for kind in ('H','L'):
            high = kind=='H'
            price = bars[i].high if high else bars[i].low
            if high:
                if price<=max(b.high for b in previous) or bars[i+1].close>bars[i].close:
                    continue
                incoming = abs(price-min(b.close for b in previous))
            else:
                if price>=min(b.low for b in previous) or bars[i+1].close<bars[i].close:
                    continue
                incoming = abs(price-max(b.close for b in previous))
            if not atrs[i] or incoming<PARAMS.inflection_move_atr*atrs[i]:
                continue
            cap = abs(price)*max(OWN.touch_price_fraction,OWN.confirmed_near_price_fraction)
            def fits(b):
                value = b.high if high else b.low
                holds = max(b.open,b.close)<=price if high else min(b.open,b.close)>=price
                return holds and abs(value-price)<=cap
            pre = next((j for j in range(i-1,max(-1,i-365),-1) if fits(bars[j])),None)
            post = next((j for j in range(i+1,min(len(bars),i+365)) if fits(bars[j])),None)
            if pre is None or post is None:
                continue
            last_end = min(len(bars),i+365-minimum,pre+365)
            for end in range(max(post+1,i+PARAMS.pivot_wing+1),last_end+1):
                result[end].append((i,kind))
    return result


def inspect_window(bars,start,end,possible,counts):
    part = bars[start:end]
    raw_anchors = discovery.inflection_anchors(part,PARAMS)
    turns = []
    for global_index,kind in possible:
        i = global_index-start
        proof = raw_anchors.get((i,kind))
        if proof and 'current_leg_reaction' in proof and proof.get('status')=='confirmed':
            turns.append((i,kind,proof))
    if not turns:
        return []
    parents = discovery.inflection_anchors(part,replace(PARAMS,current_leg_inflection=False))
    atrs = discovery.author_atr_series(part)
    proposals = []
    for i,kind,proof in turns:
        parent = parents.get((proof['context']['parent_index'],proof['context']['parent_kind']))
        if not parent or parent['confirmation_index']>=i:
            continue
        counts['turn_parent_origin_clocks'] += 1
        events = geometry.level_events(part,proof['price'],OWN,atrs)
        evidence = touch_entry_evidence(part,{'events': events})
        ordinary = [r['index'] for r in evidence['ordinary_contacts'] if r['kind']==kind]
        known = proof['confirmation_index']
        if i not in ordinary or not any(j<i for j in ordinary) or not any(j>known for j in ordinary):
            continue
        if not any(e['known_index']<i for e in evidence['LP_confirmations']):
            continue
        proposals.append(dict(origin=utc(part[i].open_time)[:10],price=proof['price'],kind=kind))
    counts['qualified_origin_clocks'] += len(proposals)
    return proposals


def bars_for(job):
    raw = source(job['source'],job['source_sha256'])
    bars = [discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.0) for b in raw]
    assert all(b.open_time-a.open_time==DAY for a,b in zip(bars,bars[1:]))
    return bars


def calibrate():
    controls = []
    for key in ('BTCUSDT_2025-10-27','1000PEPEUSDT_2025-03-30','LTCUSDT_2025-10-19'):
        record = read(HERE/'transfer_witnesses'/(key+'.json'))
        job = record['job']
        bars = [b for b in bars_for(job) if b.open_time<job['at']]
        end = len(bars)
        known = raw_windows(bars).get(end,[])
        counts = Counter()
        rows = inspect_window(bars,max(0,end-365),end,known,counts)
        positive = [(x['challenger']['origin'],x['challenger']['price']) for x in record['directed_native_checks'] if x['outcome']]
        assert set(positive)<={(p['origin'],p['price']) for p in rows}
        if key.startswith('BTC'): assert positive==[('2025-08-29',107432.6)]
        controls.append(dict(key=key,candidates=rows,actual_positive=positive))
    return controls


def scan(job):
    paths = {phase: DEST/phase/(job['symbol']+'.json') for phase in ('screen','native')}
    sig = digest(Path(__file__))
    if paths['screen'].exists():
        output = read(paths['screen'])
        assert output['script_sha256']==sig and output['source']==job
        return job['symbol'],output['counts']
    bars = bars_for(job)
    windows = raw_windows(bars)
    covered = other_clocks() | {p.stem for p in (HERE/'transfer_witnesses').glob('*.json')}
    subject_coverage = covered_targets()
    counts = Counter(all_closed_windows=len(bars))
    jobs = []
    for end in range(1,len(bars)+1):
        at = bars[end-1].open_time+DAY
        key = job['symbol']+'_'+utc(at)[:10]
        if key in covered:
            counts['existing_full_clock'] += 1
            continue
        if end not in windows:
            counts['no_possible_wick_group'] += 1
            continue
        possible = []
        for i,kind in windows[end]:
            price = bars[i].high if kind=='H' else bars[i].low
            if (utc(bars[i].open_time)[:10],price) not in subject_coverage.get(key,set()):
                possible.append((i,kind))
        if not possible:
            counts['all_price_groups_already_replayed'] += 1
            continue
        counts['exact_raw_window_checked'] += 1
        targets = inspect_window(bars,max(0,end-365),end,possible,counts)
        if targets:
            jobs.append(dict(key=key,at=at,subjects=targets))
    assert len(bars)==sum(counts[x] for x in ('existing_full_clock','no_possible_wick_group',
                              'all_price_groups_already_replayed','exact_raw_window_checked'))
    save(paths['screen'],dict(source=job,script_sha256=sig,counts=counts,jobs=jobs))
    return job['symbol'],counts


def replay_market(job):
    screen = DEST/'screen'/(job['symbol']+'.json')
    folder = DEST/'native'
    result = folder/(job['symbol']+'.json')
    signature = digest(screen)
    stored = read(result) if result.exists() else dict(screen_sha256=signature,results=[])
    assert stored['screen_sha256']==signature
    seen = {row['key'] for row in stored['results']}
    def persist():
        pending = result.with_suffix('.tmp')
        save(pending,stored)
        pending.replace(result)
    for case in read(screen)['jobs']:
        if case['key'] not in seen:
            stored['results'].append(one(job,case))
            if len(stored['results'])%10==0:
                persist()
    persist()
    return job['symbol'],len(stored['results'])


def report():
    counts = Counter()
    phases = Counter()
    occurrences = set()
    success = []
    items = []
    for market in sources():
        screen = DEST/'screen'/(market['symbol']+'.json')
        planned = read(screen)
        outcome_file = DEST/'native'/(market['symbol']+'.json')
        actual = read(outcome_file)
        assert planned['script_sha256']==digest(Path(__file__))
        assert actual['screen_sha256']==digest(screen)
        assert {j['key'] for j in planned['jobs']}=={r['key'] for r in actual['results']}
        counts.update(planned['counts'])
        occurrences.update((market['symbol'],s['origin'],s['price']) for j in planned['jobs'] for s in j['subjects'])
        for row in actual['results']:
            phases[row['phase']] += 1
            success.extend(dict(key=row['key'],**p) for p in row['target_or_positive_pairs'] if p['verdict'])
        items.append(dict(market=market['symbol'],screen_sha256=digest(screen),native_sha256=digest(outcome_file)))
    save(HERE/'exact_turn_window_results.json',dict(markets=items,counts=counts,actual_native_phases=phases,
        distinct_new_origins=len(occurrences),actual_positive=success,controls=calibrate(),
        scope='All available D1 snapshots in the 28 frozen non-BTC markets, native 365-bar working window, '
              'default discovery parameters and this particular turn-over-mirror comparison. This does not validate '
              'the author trading labels for a historical price or determine performance on other markets.'))
    print(dict(counts),dict(phases),'overrides',len(success))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=('control','scan','native','summary'))
    parser.add_argument('--workers',type=int,default=2)
    args = parser.parse_args()
    if args.mode=='control':
        print(calibrate())
    elif args.mode=='summary':
        report()
    else:
        for folder in ('screen','native'):
            (DEST/folder).mkdir(exist_ok=True,parents=True)
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            method = scan if args.mode=='scan' else replay_market
            for f in as_completed([executor.submit(method,job) for job in sources()]):
                print(*f.result(),flush=True)
