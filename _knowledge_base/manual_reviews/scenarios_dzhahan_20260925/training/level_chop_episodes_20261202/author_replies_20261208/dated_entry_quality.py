"""Compare counts of targets already closed at archived price-selection dates; no new ranking weight."""
from collections import Counter
import sys
from review_data import HERE, PREVIOUS, MARKETS, stamp, read, save, utc
sys.path.insert(0,str(PREVIOUS))
from departure_study import jobs
from levels import get_frame

def main():
    all_jobs=jobs();assert len(all_jobs)==403
    trades=read(HERE/'entry_results.json')['signals'];rows=[];counts={}
    for key,item in sorted(all_jobs.items()):
        job=item['job'];m=job['symbol'];at=job['at']
        if m not in MARKETS or at<stamp(MARKETS[m][0]):continue
        frame=get_frame(key,[key] if item['shared'] else [])
        raw={r['price'] for r in frame['rows']};selected=set(frame['variants']['native'])
        for challenger in MARKETS[m][1][1:]:
            preferred=MARKETS[m][1][0]
            comparison={}
            for variant in ('last_level_interaction','confirmation_or_last_H1'):
                arms={}
                for lv in (preferred,challenger):
                    c=Counter()
                    for r in trades:
                        s=r['signal'];ex=r['exits'][variant]
                        if s['market']!=m or s['level']!=lv or s['observed_at_ms']>=at:continue
                        if ex['result']=='no_causal_stop':c['no_causal_stop']+=1
                        elif stamp(ex['known_utc'])<=at:c[ex['result']]+=1
                        else:c['open_at_cutoff']+=1
                    arms[str(lv)]=dict(c)
                difference=arms[str(preferred)].get('target',0)-arms[str(challenger)].get('target',0)
                relative='more_at_author_price' if difference>0 else 'more_at_neighbor' if difference<0 else 'equal'
                comparison[variant]=dict(arms=arms,relation=relative)
                counts.setdefault((m,str(challenger),variant),Counter())[relative]+=1
            rows.append(dict(key=key,date=utc(at),preferred=preferred,neighbor=challenger,both_prices_in_native_raw=
                preferred in raw and challenger in raw,native_kept=[lv for lv in (preferred,challenger) if lv in selected],comparison=comparison))
    save(HERE/'dated_entry_quality.json',dict(original_market_dates=403,comparable_market_dates=len({r['key'] for r in rows}),
        pair_date_comparisons=len(rows),summary=[dict(market=k[0],neighbor=k[1],stop=k[2],counts=v) for k,v in counts.items()],
        rows=rows,scope='Retrospective pair references supplied by the author. All outcomes used for the descriptive tally were available by the selector cutoff. Repeated dates may count the same completed trades. No portfolio, candidate promotion or score weighting.'))
if __name__=='__main__':main()
