"""Count the scope of the single remaining rejection after the ADA mirror/group forms."""
from collections import Counter, defaultdict
from replay import HERE, frame, read, save


def groups(r):
    if set(r['reasons'])!={'no_fast_strong_reaction'} or r['decision']=='kept':return []
    out=['reaction_only']
    roles=set(r['native_types'])
    if not {'limit_level','mirror_level','paranormal_bar'}<=roles:return out
    out.append('PN_limit_mirror')
    sides={kind for day,kind,role in r['touches'] if day>r['origin'] and role in ('touch','near_touch')}
    if sides=={'H','L'}:out.append('PN_limit_mirror_later_both_sides')
    return out


def run():
    archive=read(HERE.parent/'level_checks_100plus/author_cases.json')['cases']
    negative={(x['origin'],x['price']):[r['id'] for r in x['records']] for x in archive if x['kind']=='negative_robot_origin'}
    plan=read(HERE/'combined_plan.json')
    by_key=defaultdict(list)
    for r in read(HERE/'chart_lines.json'):
        if r['timeframe']=='1D' or r['matches_reference_entry_level']:
            by_key[f"{r['instrument']}_{r['date']}"].append(r)
    stats=defaultdict(Counter)
    unique=defaultdict(set)
    contradictions=[]
    for j in plan['jobs']:
        selected=defaultdict(set)
        for r in frame(j['key'])['rows']:
            for group in groups(r):
                unique[group].add((j['symbol'],r['origin'],r['price']))
                selected[group].add(r['price'])
                if j['symbol']=='BTCUSDT' and (r['origin'],r['price']) in negative:
                    contradictions.append(dict(clock=j['key'],group=group,origin=r['origin'],price=r['price'],
                                               archive_ids=negative[r['origin'],r['price']]))
        for group,prices in selected.items():
            c=stats[group];c['snapshots']+=1;c['candidate_occurrences']+=len(prices)
            for r in by_key[j['key']]:
                if r['choices']['native']['matches']:continue
                lo,hi=r['pixel_band']
                if any(lo<=v<=hi for v in prices):
                    c['unmatched_D1_bands_with_candidate' if r['timeframe']=='1D' else 'unmatched_H1_bands_with_candidate']+=1
    for group,v in unique.items():stats[group]['distinct_symbol_origin_prices']=len(v)
    follow=read(HERE/'author_working_levels.json')['ADA']['later_checks']
    dates=[dict(clock=r['clock'],recognised_author_dates=r['author_days_counted_as_ordinary'],
                gate_groups=groups(r['exact_price_row'])) for r in follow]
    assert len(dates)==6 and not dates[0]['gate_groups'] and 'PN_limit_mirror_later_both_sides' in dates[-1]['gate_groups']
    save(HERE/'group_reaction_gate.json',dict(stats=stats,ADA=dates,archived_negative_robot_origins=contradictions,
         scope='Candidates before spacing or rank. A coincident blue band is possible additional coverage and does not imply a newly published level. '
               'No new threshold or exception enabled. Historical deletion records require checking for subsequent revisions.'))
    print({k:dict(v) for k,v in stats.items()},len(contradictions))


if __name__=='__main__':run()
