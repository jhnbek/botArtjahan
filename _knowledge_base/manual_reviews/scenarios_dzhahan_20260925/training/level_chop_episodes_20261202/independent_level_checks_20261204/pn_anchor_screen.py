"""Causal screening of isolated PN origins and a later interaction; never insert them into working levels."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from levels import HERE, TRAINING, date_of, digest, read, save
from panels import panels
from frames import PARAMS
from candidate.engine.level_discovery import Bar, author_atr_at
from candidate.engine.level_structure import ordinary_held_departure
from entry_cases import DAY

REASONS={'no_confirmed_structural_basis','no_fast_strong_reaction','weak_price_origin','insufficient_clean_confirmations'}
ARMS=('isolated_PN','own_departure','own_departure_and_later_LP')


@lru_cache(maxsize=8)
def source(file, sha):
    path=TRAINING.parent/file
    assert digest(path)==sha
    return read(path)['bars']


def screen(frame, history):
    raw=[b for b in history if frame['history_start']<=b['open_time'][:10] and b['close_time_ms']<=frame['job']['at']]
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in raw]
    assert len(bars)==frame['closed_days'] and bars[-1].open_time+DAY==frame['job']['at']
    days={b['open_time'][:10]:i for i,b in enumerate(raw)}
    atrs=[author_atr_at(bars,i) for i in range(len(bars))]
    records=[]
    for r in frame['rows']:
        if (r['decision']=='kept' or set(r['native_types'])!={'paranormal_bar'} or not set(r['reasons'])<=REASONS
                or len(r['touches'])!=1 or len(r['exact'])!=1 or r['rebounds']):
            continue
        day,k=r['exact'][0]
        if day!=r['origin'] or r['touches'][0][:2]!=[day,k]:
            continue
        i=days[day]
        atr=atrs[i]
        if not atr or (bars[i].high-bars[i].low)<1.8*atr:
            continue
        price=r['price']
        assert price==(bars[i].low if k=='L' else bars[i].high)
        # Check the departure only using data that were closed before the next visit.
        # A next-day price crossing is identifiable from its own High/Low regardless of its later label.
        limit=min(len(bars),i+PARAMS.reaction_bars+1)
        for j in range(i+1,limit):
            if bars[j].low<=price<=bars[j].high or any(e[0]==raw[j]['open_time'][:10] for e in r['events']):
                limit=j
                break
        departure=None
        if limit>i:
            for end in range(i+1,limit+1):
                observed=ordinary_held_departure(bars[:end],i,price,k,PARAMS,atrs[:end])
                if observed:
                    assert i<=observed['known_index']<end
                    departure=dict(known=raw[observed['known_index']]['open_time'][:10],
                                   distance_ATR=observed['ordinary_reaction_atr'],
                                   LP_gain_excluded=observed['LP_positive_gain_excluded'])
                    break
        lps=[e for e in r['events'] if e[2] in ('false_breakout','false_breakout_two_bar') and
             departure and e[0]>departure['known']]
        records.append(dict(origin=day,price=price,wick=k,origin_range_ATR=(bars[i].high-bars[i].low)/atr,
                            native_reasons=r['reasons'],departure=departure,later_LP=lps))
    return records


def main(panel):
    counts={a:Counter() for a in ARMS}
    matches={a:defaultdict(Counter) for a in ARMS}
    records,distinct,blue=[],{a:set() for a in ARMS},[]
    for job,frame,lines in panels(panel):
        proposed=screen(frame,source(job['source'],job['source_sha256']))
        before=set(frame['variants']['native'])
        for arm in ARMS:
            pool=[r for r in proposed if arm==ARMS[0] or r['departure'] and (arm==ARMS[1] or r['later_LP'])]
            candidates={r['price'] for r in pool}
            assert not before & candidates and len(pool)==len(candidates)
            counts[arm].update(cutoffs=1,cutoffs_with_candidates=bool(pool),extra_line_days=len(pool))
            distinct[arm].update((job['symbol'],r['origin'],r['price']) for r in pool)
            for line in lines:
                lo,hi=line['pixel_band']
                native=any(lo<=p<=hi for p in before)
                support=sorted(p for p in candidates if lo<=p<=hi)
                tf=line['timeframe']
                matches[arm][tf].update(lines=1,native_matches=int(native),
                     extra_matches=int(not native and bool(support)))
                if line['matches_reference_entry_level']:
                    matches[arm][tf].update(reference_lines=1,native_reference=int(native),
                                            extra_reference=int(not native and bool(support)))
                if support and not native:
                    blue.append(dict(arm=arm,clock=job['key'],scenario=line['scenario'],timeframe=tf,
                                     reference=line['matches_reference_entry_level'],support=support,pixel_band=[lo,hi]))
        if proposed:
            records.append(dict(clock=job['key'],market=job['symbol'],candidates=proposed))
    for arm in ARMS:counts[arm]['distinct_extra_origins']=len(distinct[arm])
    save(HERE/('pn_anchor_screen_'+panel+'.json'),dict(panel=panel,counts=counts,matches=matches,extra_matched_lines=blue,
         opportunities=records,definition='First screen only rejected solitary exact PN origins with no other native type, '
         'no certified fast reaction and no conflicting rejection beyond missing foundation/fast reaction/precision/contacts. '
         'Require origin High-Low to exceed or equal 1.8 prior closed author ATR. Second screen adds a native 1.5 ATR ordinary '
         'departure complete before any other known or traversing visit. Third adds a later known D1 LP. The candidate pool '
         'adds lines without applying final ranking or spacing. Compare coverage and extra candidates separately: this is not '
         'a working selector. Archived chart lines are for evaluation only; omitted lines are not labelled negative.'))
    print(panel,counts)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=('original_203','additional_201'));main(p.parse_args().panel)
