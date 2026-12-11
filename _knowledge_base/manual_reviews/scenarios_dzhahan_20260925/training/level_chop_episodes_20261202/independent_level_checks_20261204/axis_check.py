"""Measure chart-axis uncertainty using only completed visible wick endpoints and independent later bars."""
from collections import defaultdict
from math import exp, log
from statistics import median
from levels import HERE, OLD, TRAINING, indexed_rows, read, save, source_cases
from axis_precision import market_rows, percentile
from knowledge_bot.scenario_market_match import time_at_x

NAMED = {1:81787.,198:.2681,218:.003952}
METHODS=('original','offset','refit')


def model(points,alignment):
    # Fit the axis in its original (linear or log-price) coordinates. A single
    # wick has two possibly cropped endpoints; a midpoint uses a complete pair.
    a,b=alignment['price_axis_intercept'],alignment['price_axis_slope']
    assert b>0
    points_all=[p for bar in points for p in bar]
    if not points_all:
        return {'original':(a,b)}
    delta=median(y-(a-v)/b for y,v in points_all)
    models={'original':(a,b),'offset':(a+delta*b,b)}
    mids=[(sum(y for y,v in bar)/2,sum(v for y,v in bar)/2) for bar in points if len(bar)==2]
    slopes=[(v2-v1)/(y1-y2) for i,(y1,v1) in enumerate(mids) for y2,v2 in mids[:i] if y1!=y2]
    if slopes and (slope:=median(slopes))>0:
        models['refit']=(median(v+slope*y for y,v in points_all),slope)
    return models


def wick_points(case,alignment):
    bars=market_rows(alignment['cache_file'],alignment['cache_file_sha256'])
    log_price=alignment['price_axis_scale']=='log'
    stems=alignment['fingerprint']['bars']
    points=[]
    for stem in stems:
        timestamp=time_at_x(alignment['fingerprint'],alignment,stem['x'])
        if timestamp+alignment['interval_ms']>case['signal_d1_open_time_ms']:
            continue
        assert bars[timestamp]['close_time_ms']<=case['signal_d1_open_time_ms']
        values=[]
        for side in ('low','high'):
            if stem[side] is not None:
                price=bars[timestamp][side]
                values.append((-stem[side],log(price) if log_price else price))
        if values:points.append((timestamp, values))
    points.sort()
    assert len(points)==len({t for t,_ in points})
    return [v for t,v in points]


def metrics(values):
    return dict(n=len(values),median_px=median(values) if values else None,p90_px=percentile(values,.9),
                within_one_pixel=sum(e<=1 for e in values))


def run():
    original={a['scenario'] for a in read(OLD/'combined_plan.json')['assignments']}
    corpus={c['scenario_id']:c for c in source_cases()}
    charts={(r['scenario'],r['timeframe']):r for r in read(HERE.parent/'level_checks_100plus/blue_working_levels.json')['charts']}
    records,controls,calibrations=[],[],[]
    results=defaultdict(lambda:defaultdict(list))
    compare=defaultdict(lambda:defaultdict(list))
    for tf,name in [('1D','daily'),('1H','hourly')]:
        alignments=indexed_rows(TRAINING/f'market_{name}_alignment.jsonl')
        for sid,case in sorted(corpus.items()):
            align=alignments[sid]
            if not align['accepted']:continue
            groups=wick_points(case,align)
            mid=len(groups)//2
            fitted=model(groups[:mid],align)
            test=groups[mid:]
            panel='original_203' if sid in original else 'additional_201'
            key=panel+'_'+tf
            scores={}
            if mid and test:
                for method,(a,b) in fitted.items():
                    errors=[abs(y-(a-v)/b) for bar in test for y,v in bar]
                    scores[method]=metrics(errors)
                    results[key][method].extend(errors)
                    # Compare each method on the exact same eligible endpoints.
                    if method!='original':
                        a0,b0=fitted['original']
                        compare[key][method].extend(abs(y-(a0-v)/b0) for bar in test for y,v in bar)
            records.append(dict(scenario=sid,panel=panel,tf=tf,prior_bars=len(groups),fit_bars=mid,
                                test_bars=len(test) if mid else 0,scores=scores))
            full=model(groups,align)
            for method,(a,b) in full.items():
                if sid in NAMED:
                    initial=full['original']; value=NAMED[sid]
                    coordinate=log(value) if align['price_axis_scale']=='log' else value
                    y=min((line['y'] for line in charts[sid,tf]['lines']),key=lambda y:abs(y-(initial[0]-coordinate)/initial[1]))
                    estimated=a-b*y
                    price=exp(estimated) if align['price_axis_scale']=='log' else estimated
                    controls.append(dict(scenario=sid,tf=tf,method=method,known_price=value,line_y=y,
                                         estimated=price,axis_error_px=abs(y-(a-coordinate)/b),prior_bars=len(groups)))
            calibrations.append(dict(scenario=sid,tf=tf,scale=align['price_axis_scale'],models=full,prior_bars=len(groups)))
    summary={}
    for key,methods in results.items():
        summary[key]={}
        for method,values in methods.items():
            row=dict(observed=metrics(values))
            if method!='original':row['original_same_endpoints']=metrics(compare[key][method])
            summary[key][method]=row
    save(HERE/'axis_check.json',dict(summary=summary,known_author_prices=controls,charts=records,calibrations=calibrations,
        scope='Split completed visible bars at the temporal midpoint. Fit on the earlier half, compare on later wick endpoints. '
              'The original chart alignment may already use those endpoints; this is an evaluation of measurement error. '
              'Full-prior axes are used only to interpret the historical chart annotations. No learned detector receives these chart prices.'))
    print(summary,flush=True)


if __name__=='__main__':run()
