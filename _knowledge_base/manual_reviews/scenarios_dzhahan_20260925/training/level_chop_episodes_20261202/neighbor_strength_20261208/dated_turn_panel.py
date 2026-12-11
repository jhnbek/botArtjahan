"""Prioritize December ranking replays with the exact source identities from the earlier daily panel."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from candidate_validation import HERE, digest, get_frame, jobs, market_input, read
from combined_daily_validation import algorithm, evaluate
from current_BTC_pair_choices import verified_quiet_panel
from dated_turn_transfer import check, FOLDER, sources
from december_selection import publish_record
from final_peer_replay import raw_identity

MARKED_BTC = {'BTCUSDT_'+s for s in ('2025-11-28','2025-12-04','2025-10-22','2025-10-27','2026-05-03','2026-05-08','2026-05-11')}


def prepare():
    source = HERE/'dated_turn_transfer_plan.json'
    scanned = read(source)
    assert scanned['source'] == sources()
    labels = jobs()
    panel = verified_quiet_panel()
    rows = {}
    counts = Counter()
    for key, chart in scanned['dates'].items():
        outcome = 'no_geometric_witness'
        quotations = []
        verified = None
        base = HERE/'december_panel'/'trial'/(key+'.json')
        native = HERE/'confirmed_returns_panel'/(key+'.json')
        if chart['candidates']:
            old = read(base)
            if native.exists():
                details = read(native)
                assert details['configuration']['algorithm'] == scanned['algorithm']
                assert details['configuration']['clock'] == chart['clock']
                raw_sum = details['raw_sha256']
            else:
                assert key in panel
                mirror = read(HERE/'mirror_visits_panel'/(key+'.json'))
                assert mirror['same_original_raw_identities'] and mirror['configuration']['clock'] == chart['clock']
                raw_sum = old['complete_raw_identities_sha256']
            frame = get_frame(key, [key] if labels[key]['shared'] else [])
            bars, _, _, refs = market_input(key)
            assert refs == chart['sources']
            day_index = {b['open_time'][:10]: i for i,b in enumerate(bars[-365:])}
            raw = [dict(bsu_index=day_index[r['origin']], bsu_time=r['origin']+'T00:00:00+00:00',
                        price=r['price']) for r in frame['rows']]
            verified = raw_identity(raw) == raw_sum
            actual = {(r['origin'],r['price']) for r in frame['rows']}
            for r in chart['candidates']:
                date = datetime.fromtimestamp(r['origin']/1000, timezone.utc).date().isoformat()
                if (date, r['price']) in actual:
                    quotations.append([date,r['price']])
            outcome = ('native_check' if quotations or not verified else 'no_matching_origin_in_verified_audit')
        rows[key] = dict(status=outcome, matching_archived_origins=quotations, raw_register_verified=verified,
                         heldout=any(s['split']=='test' for s in labels[key]['labels']))
        counts[outcome] += 1
    assert len(rows)==len(labels)
    value = dict(study=digest(Path(__file__)), plan=digest(source), counts=counts, dates=rows)
    publish_record(HERE/'dated_turn_panel_queue.json', value)
    return rows


def summary(rows):
    counts=Counter()
    changed=[]
    chart_changes=[]
    pending=[]
    native=[]
    all_pairs=read(HERE/'BTC_pair_origin_decisions.json')['rows']
    scored=Counter()
    for key,reason in rows.items():
        path=FOLDER/(key+'.json')
        if not path.exists():
            if reason['status']=='native_check':
                pending.append(key)
            continue
        r=read(path)
        assert r['configuration']['methods']==sources()
        native.append(key)
        if reason['status']!='native_check':
            assert not any(r['changes'].values())
        counts['native_dates']+=1
        if any(r['changes'].values()):
            changed.append(dict(key=key, **r['changes']))
        chart_changes.extend(dict(key=key,**line) for line in r['chart_changes'])
        if key.startswith('BTCUSDT_'):
            for pair in all_pairs:
                if pair['key']!=key:
                    continue
                left,right=pair['prices']
                now=('both' if right in r['working'] else 'preferred_only') if left in r['working'] else ('other_only' if right in r['working'] else 'neither')
                scored[pair['outcome']+' -> '+now]+=1
    result=dict(total=len(rows), pending_candidate_dates=len(pending), pending=pending, verified_native=native,
                native_changes=changed, chart_changes=chart_changes, compared_BTC_pair_dates=scored)
    publish_record(HERE/'dated_turn_panel_results.json', result)
    return result


def run(rows, count):
    version={arm:algorithm(arm)[1] for arm in ('trial','remaining','visits','confirmed_returns')}
    ready=[key for key, val in rows.items() if val['status']=='native_check' and not (FOLDER/(key+'.json')).exists()]
    seen=Counter()
    done=0
    while ready and (count is None or done<count):
        def order(k):
            has_base=(HERE/'confirmed_returns_panel'/(k+'.json')).is_file() or (HERE/'BTC_pair_origins'/(k+'.json')).is_file()
            return k in MARKED_BTC, seen[k.partition('_')[0]], not rows[k]['heldout'], not has_base, k
        key=min(ready,key=order)
        ready.remove(key)
        if (FOLDER/(key+'.json')).exists():
            continue
        if not (HERE/'confirmed_returns_panel'/(key+'.json')).exists() and not (HERE/'BTC_pair_origins'/(key+'.json')).exists():
            # Materialize the native control before comparing the candidate.
            evaluate(key, 'panel', version, 'confirmed_returns')
        observed=check(key)
        print(key, observed['changes'], flush=True)
        seen[key.partition('_')[0]]+=1
        done+=1
        summary(rows)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--count',type=int)
    args=parser.parse_args()
    items=prepare()
    print(Counter(r['status'] for r in items.values()),flush=True)
    summary(items)
    if args.run:
        run(items,args.count)
