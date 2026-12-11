"""Check both sides of the XAUT comparison on closed D1 data at each entry-permission clock."""
from datetime import datetime, timezone
from collections import defaultdict
from pathlib import Path
from candidate_validation import HERE, market_input, read, digest
from combined_daily_validation import algorithm
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry

def main():
    source=HERE/'XAUT275_successful_entries.json'
    fixed=read(source)
    proposal=HERE/'XAUT275_neighbor_question.json'
    band=read(proposal)['actual_plot']['original_bands'][0]
    tested=set(fixed['all_prices'])
    prices_at=defaultdict(set)
    references={}
    for file in sorted((HERE/'XAUT275_entry_cycles').glob('*.json')):
        item=read(file)
        if item['level'] not in tested or not item['first_signal']:
            continue
        signal=item['first_signal']
        prices_at[item['permission']].add((item['level'],signal['utc'],signal['direction']))
        references[file.name]=digest(file)
    expected={(r['price'],s['signal']['utc'],s['signal']['direction']) for r in fixed['completed_prices'] for s in r['signals']}
    assert set.union(*prices_at.values())==expected
    full,_,_,refs=market_input('XAUTUSDT_2025-07-30')
    fn,version,_=algorithm('confirmed_returns')
    folder=HERE/'XAUT275_D1_permissions'
    folder.mkdir(exist_ok=True)
    daily={}
    start=int(datetime.fromisoformat(fixed['utc_start']).timestamp()*1000)
    end=int(datetime.fromisoformat(fixed['cutoff']).timestamp()*1000)
    for clock in range(start, end+1, 86_400_000):
        signals=prices_at.get(clock, set())
        day=datetime.fromtimestamp(clock/1000,timezone.utc).date().isoformat()
        bars=[b for b in full if b['close_time_ms']<=clock][-365:]
        assert bars[-1]['close_time_ms']==clock and 0<len(bars)<=365
        file=folder/(day+'.json')
        cfg=dict(method=digest(Path(__file__)), algorithm=version, earlier_source=refs, daily_count=len(bars), first_D1=bars[0]['open_time'],
                 at=clock, lower=3344.29, upper_band=band)
        if file.exists() and read(file)['configuration']==cfg:
            record=read(file)
        else:
            with cached_geometry(fn):
                snap=fn(bars,clock)
            assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars) and snap['as_of_ms']==clock
            levels={r['price'] for r in snap['levels']}
            selected={r['price'] for r in snap['selection_audit'] if r['decision']=='kept'}
            assert levels<=selected
            matches=[]
            for row in snap['selection_audit']:
                q=row['price']
                if q==3344.29 or band[0]<=q<=band[1]:
                    matches.append(dict(price=q,origin=row['bsu_time'],working=q in selected,displayed=q in levels,
                        reasons=row['reasons'],compared_to=row.get('representative_price') or row.get('stronger_price')))
            record=dict(configuration=cfg,candidates=matches)
            publish_record(file,record)
        known={r['price']:r for r in record['candidates']}
        control=HERE/'confirmed_returns_panel'/('XAUTUSDT_'+day+'.json')
        if control.exists():
            stock=read(control)
            assert stock['configuration']['algorithm']==version and stock['configuration']['clock']==clock
            for field,native in [('working','working'),('displayed','public')]:
                assert {r['price'] for r in known.values() if r[field]}=={q for q in stock[native] if q==3344.29 or band[0]<=q<=band[1]}
        daily[day]=dict(receipt=digest(file),candidates=record['candidates'],signals=[
            dict(price=q,utc=s,direction=d,exact_working=known.get(q,{}).get('working',False),
                 exact_displayed=known.get(q,{}).get('displayed',False)) for q,s,d in sorted(signals)])
        print(day,record['candidates'],flush=True)
    publish_record(HERE/'XAUT275_level_availability.json',dict(permissions={k:v for k,v in daily.items() if v['signals']},
        first_visible_within_window={line: next((day for day,rec in daily.items() if any(
            row['displayed'] and ((row['price']==3344.29) if line=='lower' else band[0]<=row['price']<=band[1])
            for row in rec['candidates'])),None) for line in ['lower','upper']},
        daily_timeline=daily,study=digest(Path(__file__)),
        cycle_files=references,comparison_sha256=digest(source),upper_band_sha256=digest(proposal),
        scope='All available original closed D1 observations, up to 365, at the signal permission. Working and chart display require matching the exact test quote.'))
if __name__=='__main__':
    main()
