"""Test whether an already held historical price and a new PN departure survive native selection."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
STUDY = ROOT.parent / 'independent_level_checks_20261204'
sys.path.insert(0, str(STUDY))
from entry_cases import DAY, OLD, TRAINING, digest, read, save
from levels import get_frame
from panels import chart_bands
from frames import PARAMS
from replay import discover_author_daily_levels
from candidate.engine import level_selection, level_structure
from candidate.engine.level_discovery import Bar

FOLDER = ROOT / 'departure_trials'


def jobs():
    items = {}
    for panel, path in [('original', OLD/'combined_plan.json'), ('additional', STUDY/'plan.json')]:
        batch = read(path)
        for j in batch['jobs']:
            k = j['key']
            if k not in items:
                items[k] = dict(job=j, shared=panel=='original' or k in batch.get('shared_keys',[]), labels=[])
            for row in batch['assignments']:
                if row['key']==k and row not in items[k]['labels']:
                    items[k]['labels'].append(row)
    return items


def observations(raw, frame):
    bars = [Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in raw]
    atrs = level_structure.atr_series(bars, PARAMS.atr_period)
    indexes = {b['open_time'][:10]:i for i,b in enumerate(raw)}
    records = []
    for row in frame['rows']:
        price = row['price']
        day = row['origin']
        i = indexes[day]
        atr = atrs[i]
        if i < 2 or not atr:
            continue
        bar = bars[i]
        if bar.high-bar.low < 1.8*atr:
            continue
        if abs(price-bar.open) > min(PARAMS.touch_atr*atr, PARAMS.touch_price_fraction*price):
            continue
        for kind,direction,extreme in [('H',-1,bar.high),('L',1,bar.low)]:
            if extreme != price or direction*(bar.close-price) < PARAMS.strong_reaction_atr*atr:
                continue
            if direction*(bars[i-1].close-price)<0 or not level_selection.previous_wick_passed_level(bars,i,price,kind):
                continue
            # Recompute roles at the origin close. Later chop or return bars cannot retroactively support the candidate.
            events = level_structure.level_events(bars[:i+1],price,PARAMS,atrs[:i+1])
            own = [e for e in events if e['kind']==kind and e.get('confirms_level') and e['known_index']<=i]
            earlier = [e for e in own if e['index']<i-1]
            if earlier and any(e['index']==i for e in own):
                records.append(dict(origin=day,origin_ms=bar.open_time,price=price,kind=kind,
                    prior_days=[raw[e['index']]['open_time'][:10] for e in earlier],
                    range_ATR=(bar.high-bar.low)/atr,departure_ATR=direction*(bar.close-price)/atr,
                    native=row['decision'],native_reasons=row['reasons']))
    return records


def concise(row):
    return dict(price=row['price'],origin=row['bsu_time'][:10],decision=row['decision'],reasons=row['reasons'],
        representative=row.get('representative_price'),stronger=row.get('stronger_price'),
        reactions=len(row['reaction_episodes']),own_basis=[v['basis'] for v in row['stopping_contacts'] if v['index']==row['bsu_index']])


def screen(item):
    j = item['job']
    key = j['key']
    cfg = dict(code=digest(Path(__file__)), source=j['source_sha256'], clock=j['at'], labels=item['labels'])
    out = FOLDER/(key+'.json')
    if out.exists() and read(out)['configuration']==cfg:
        return key, 'cached'
    fr = get_frame(key,[key] if item['shared'] else [])
    src = TRAINING.parent/j['source']
    assert digest(src)==cfg['source']
    raw = [b for b in read(src)['bars'] if b['open_time'][:10]>=fr['history_start'] and b['close_time_ms']<=j['at']]
    assert len(raw)==fr['closed_days'] and raw[-1]['close_time_ms']==j['at']
    proposals = observations(raw,fr)
    allowed={(r['origin_ms'],r['price'],r['kind']) for r in proposals}
    veto = level_selection.previous_wick_passed_level
    seen=set()
    def conditional(bars,i,price,kind):
        found = veto(bars,i,price,kind)
        ident=(bars[i].open_time,price,kind)
        if found and ident in allowed:
            seen.add(ident)
            return False
        return found
    before=set(fr['variants']['native'])
    after=before.copy()
    if proposals:
        with patch.object(level_selection,'previous_wick_passed_level',conditional):
            trial=discover_author_daily_levels(raw,j['at'])
        assert trial['no_teacher_inputs'] and trial['closed_D1_count']==len(raw)
        rows={r['price']:r for r in trial['selection_audit']}
        after={p for p,r in rows.items() if r['decision']=='kept'}
        for r in proposals:
            final=concise(rows[r['price']])
            r.update(intervened=(r['origin_ms'],r['price'],r['kind']) in seen,after=final)
            linked=final['representative'] or final['stronger']
            if linked in rows:
                r['neighbor']=concise(rows[linked])
    matches=[]
    for line in chart_bands(fr,item['labels']):
        lo,hi=line['pixel_band']
        matches.append(dict(scenario=line['scenario'],tf=line['timeframe'],reference=line['matches_reference_entry_level'],
                    before=any(lo<=p<=hi for p in before),after=any(lo<=p<=hi for p in after)))
    save(out,dict(configuration=cfg,market=j['symbol'],proposals=proposals,added=sorted(after-before),
                  removed=sorted(before-after),lines=matches))
    return key,len(proposals),len(seen),len(after-before),len(before-after)


def summary(items):
    stats=Counter()
    arms={}
    origins=set()
    changed=[]
    for key in items:
        r=read(FOLDER/(key+'.json'))
        stats.update(clocks=1,screened_origin_clocks=len(r['proposals']),gates_changed=sum(a['intervened'] for a in r['proposals']),
            added_line_clocks=len(r['added']),removed_line_clocks=len(r['removed']))
        origins.update((r['market'],a['origin'],a['price']) for a in r['proposals'])
        for line in r['lines']:
            c=arms.setdefault(line['tf'],Counter())
            c.update(lines=1,before=line['before'],after=line['after'],lost=line['before'] and not line['after'],gained=line['after'] and not line['before'])
        if r['added'] or r['removed']:changed.append(dict(clock=key,added=r['added'],removed=r['removed']))
    stats['distinct_screened_origins']=len(origins)
    save(ROOT/'departure_summary.json',dict(stats=stats,chart_lines=arms,changed=changed,script_sha256=digest(Path(__file__))))
    print(stats,arms)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=('case','run','summary'));ap.add_argument('--workers',type=int,default=3)
    args=ap.parse_args();items=jobs();FOLDER.mkdir(exist_ok=True)
    if args.mode=='case':print(screen(items['LDOUSDT_2026-06-04']))
    elif args.mode=='summary':summary(items)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures=[pool.submit(screen,i) for i in items.values()]
            for i,f in enumerate(as_completed(futures),1):
                result=f.result()
                if i%25==0 or (len(result)>2 and result[2]):print(i,*result,flush=True)
