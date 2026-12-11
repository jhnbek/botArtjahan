"""Evaluate explicit working prices separately from screenshot coordinate estimates and from entry labels."""
from decimal import Decimal
from local_pair import HERE, STUDY, TRAINING, DAY, digest, read, save, utc
from levels import get_frame
from replay import source_cases
from departure_study import jobs

def observed(bars,price):
    if not bars:return dict(count=0,exact=[],nearest=[])
    points=[(abs(Decimal(str(b[k]))-Decimal(str(price))),b,k) for b in bars for k in ('low','high')]
    best=min(p[0] for p in points)
    short=lambda b,k:dict(time=b['open_time'],field=k,price=b[k],known_after=b['close_time'])
    return dict(count=len(bars),start=bars[0]['open_time'],through=bars[-1]['close_time'],exact=[short(b,k) for d,b,k in points if d==0],
        nearest_distance=str(best),nearest=[short(b,k) for d,b,k in points if d==best])

def references():
    prev=STUDY.parent/'author_answers_20261207'
    direct=prev/'chart_price_review.json'
    r=[dict(scenario=v['scenario'],price=p,scope=v['price_scope'],chart=key,tf=v['timeframe'],source=direct,
            chart_sha256=v['image_sha256']) for key,v in read(direct)['charts'].items() for p in v['prices']]
    cfg=STUDY.parent/'dated_level_validation_20261204/author_working_levels.json'
    for asset in ('ADA','PEPE'):
        v=read(cfg)[asset]
        r.append(dict(scenario=v['scenario'],price=v['working_price'],scope='original_chart_line',
            chart='images/1D_'+str(v['scenario'])+'.jpg',tf='1D',source=cfg,author_origin=v['author_origin']['day'] if asset=='ADA' else v['author_origin']))
    cfg=prev/'level_evidence.json'
    v=read(cfg)['LDO']
    r.append(dict(scenario=v['scenario'],price=v['author_working_price'],scope='original_chart_line',chart=v['chart'],tf='1D',source=cfg,
                  chart_sha256=v['chart_sha256'],author_origin='2026-06-02'))
    return r

def main():
    case_map={v['scenario_id']:v for v in source_cases()}
    items=jobs();result=[]
    for row in references():
        sid=row['scenario'];c=case_map[sid];price=row['price'];at=c['signal_d1_open_time_ms'];key=c['market_symbol']+'_'+utc(at)[:10]
        src=row.pop('source');img=TRAINING.parent/row['chart'];chart_sha=digest(img)
        assert chart_sha==row.get('chart_sha256',chart_sha)
        record=dict(**row,chart_digest_verified=chart_sha,source=src.relative_to(TRAINING).as_posix(),source_sha256=digest(src),
             instrument=c['market_symbol'],snapshot=utc(at),scenario_decision=utc(c['decision_time_ms']))
        if row['scope']=='revised_scenario_levels':
            record['evaluation']='Current revised reference; no dated identity linking to original BTC line pixels or historical publication.'
            result.append(record);continue
        frame=get_frame(key,[key] if items[key]['shared'] else [])
        assert frame['job']['at']==at
        sources={}
        market={}
        for kind in ('daily','hourly'):
            p=TRAINING.parent/c['source_'+kind+'_cache'];h=digest(p)
            assert h==c['source_'+kind+'_cache_sha256'];sources[kind]=dict(path=p.relative_to(TRAINING.parent).as_posix(),sha256=h)
            market[kind]=read(p)['bars']
        d1,h1=market['daily'],market['hourly']
        native=frame['variants']['native']
        exact=[dict(origin=v['origin'],decision=v['decision'],reasons=v['reasons'],representative=v['representative'],stronger=v['stronger']) for v in frame['rows'] if v['price']==price]
        nearest=min(native,key=lambda p:abs(p-price)) if native else None
        record.update(public_market=sources,D1_before_signal_day=observed([b for b in d1 if b['close_time_ms']<=at],price),
            D1_at_decision=observed([b for b in d1 if b['close_time_ms']<=c['decision_time_ms']],price),
            H1_before_signal_day_in_saved_window=observed([b for b in h1 if b['close_time_ms']<=at],price),
            H1_after_day_open_through_decision=observed([b for b in h1 if at<=b['open_time_ms'] and b['close_time_ms']<=c['decision_time_ms']],price),
            native_raw_exact=exact,native_exactly_published=price in native,native_nearest=nearest,
            nearest_pct=100*abs(nearest-price)/price if nearest is not None else None)
        result.append(record)
    save(HERE/'authored_prices.json',dict(references=result,
        scope='Specific directly revised or explicitly priced original charts; not an exhaustive list of prices known elsewhere in prior reviews. '
              'Exact high/low equals a market observation, not proof which bar the author used. Previous market days and subsequent hours are separated. '
              'No revised label was inserted into historical selection or into scenario features.'))
    for r in result:print(r['scenario'],r['price'],r.get('native_exactly_published','revised'),r.get('native_nearest'))

if __name__=='__main__':main()
