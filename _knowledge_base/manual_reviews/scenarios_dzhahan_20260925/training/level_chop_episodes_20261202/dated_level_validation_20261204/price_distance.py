"""Compare the nearest published price before/after a substitution, including changes smaller than chart resolution."""
from collections import Counter, defaultdict
from functools import lru_cache
from statistics import median

from axis_precision import y_at_price
from chart_evaluation import METHODS
from replay import HERE, TRAINING, frame, read, save
from apply_chart_answers import indexed_rows


@lru_cache(maxsize=3)
def price_sets(key):
    return frame(key)['variants']


def nearest(prices, alignment, pixel):
    options=[(abs(y_at_price(alignment,p)-pixel),p) for p in prices]
    return min(options) if options else (None,None)


def run():
    charts={tf:indexed_rows(TRAINING/f'market_{source}_alignment.jsonl') for tf,source in [('1D','daily'),('1H','hourly')]}
    cases=sorted(read(HERE/'chart_lines.json'),key=lambda r:(r['instrument'],r['date']))
    changes=[]
    totals=defaultdict(lambda:defaultdict(Counter))
    distances=defaultdict(list)
    for r in cases:
        if r['timeframe']=='1D':scope='D1'
        elif r['matches_reference_entry_level']:scope='H1_trading'
        else:continue
        align=charts[r['timeframe']][r['scenario']]
        variants=price_sets(f"{r['instrument']}_{r['date']}")
        y=r['pixel_y']
        before,old=nearest(variants['native'],align,y)
        for m in METHODS[1:]:
            equal=variants['native']==variants[m]
            after,new=(before,old) if equal else nearest(variants[m],align,y)
            groups=[(scope,'all'),(scope,r['case_split'])]
            for g in groups:totals[g][m]['line_occurrences']+=1
            if old==new:continue
            delta=before-after
            direction='closer' if delta>0 else 'farther' if delta<0 else 'tied'
            for g in groups:
                counts=totals[g][m]
                counts[direction]+=1
                if abs(delta)>1:counts[direction+'_by_over_one_pixel']+=1
                if before>1 and after<=1:counts['entered_one_pixel']+=1
                if before<=1 and after>1:counts['left_one_pixel']+=1
                distances[g+(m,)].append(delta)
            changes.append(dict(scenario=r['scenario'],split=r['case_split'],market=r['instrument'],day=r['date'],
                scope=scope,center=r['center'],rule=m,native=old,alternative=new,
                distance_before_px=before,distance_after_px=after,improvement_px=delta))
    summary={}
    study=read(HERE/'chart_results.json')
    for (scope,split),observations in totals.items():
        summary.setdefault(scope,{})[split]={}
        tally=study['group_counts']['1D' if scope=='D1' else scope]
        if split!='all':tally=tally['by_split'][split]
        for m,counts in observations.items():
            assert counts['entered_one_pixel']==tally['gained_vs_native'][m]
            assert counts['left_one_pixel']==tally['lost_vs_native'][m]
            assert counts['line_occurrences']==tally['lines']
            values=distances[scope,split,m]
            summary[scope][split][m]=dict(counts,median_improvement_px_when_changed=median(values) if values else None,
                                          nearest_price_changed=len(values))
    save(HERE/'price_distance.json',dict(summary=summary,changes=changes,
         scope='Positive change means the nearest published line moved toward the original blue line on its fitted axis. '
               'An improvement smaller than a pixel can be a rounding artifact. No chart prices were used in prediction.'))
    print({k:v['all'] for k,v in summary.items()})


if __name__=='__main__':
    run()
