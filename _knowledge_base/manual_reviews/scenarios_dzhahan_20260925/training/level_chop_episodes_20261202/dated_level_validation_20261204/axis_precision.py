"""Measure drawing-to-market discrepancies on visible, completed wicks without refitting the axes."""
from collections import Counter
from functools import lru_cache
from math import ceil, isclose, log
from statistics import median

from replay import HERE, TRAINING, digest, read, save, source_cases
from apply_chart_answers import indexed_rows
from knowledge_bot.scenario_market_match import price_at_y, time_at_x


@lru_cache(maxsize=6)
def market_rows(relative, expected):
    path=TRAINING.parent/relative
    assert digest(path)==expected
    return {bar['open_time_ms']:bar for bar in read(path)['bars']}


def y_at_price(alignment, price):
    axis=alignment['price_axis_scale']
    assert axis in ('linear','log') and price>0
    coordinate=log(price) if axis=='log' else price
    y=(alignment['price_axis_intercept']-coordinate)/alignment['price_axis_slope']
    assert isclose(price_at_y(alignment,y),price,rel_tol=1e-9)
    return y


def percentile(values, fraction):
    return sorted(values)[max(0,ceil(len(values)*fraction)-1)] if values else None


def run():
    panel=read(HERE/'combined_plan.json')
    cases={c['scenario_id']:c for c in source_cases()}
    charts=[]
    stats={}
    known={}
    for tf,name in [('1D','daily'),('1H','hourly')]:
        alignments=indexed_rows(TRAINING/f'market_{name}_alignment.jsonl')
        residuals=[]
        counts=Counter()
        for a in sorted(panel['assignments'],key=lambda r:r['key']):
            sid=a['scenario']
            case=cases[sid]
            align=alignments[sid]
            if not align['accepted']:
                counts['unpriced']+=1
                continue
            bars=market_rows(align['cache_file'],align['cache_file_sha256'])
            fp=align['fingerprint']
            err=[]
            for stem in fp['bars']:
                stamp=time_at_x(fp,align,stem['x'])
                if stamp+align['interval_ms']>case['signal_d1_open_time_ms']:
                    continue
                bar=bars[stamp]
                for side in ('high','low'):
                    if stem[side] is not None:
                        err.append(abs(y_at_price(align,bar[side])+stem[side]))
            if err:
                counts['with_prior_wicks']+=1
                residuals.extend(err)
            else:
                counts['without_prior_wicks']+=1
            charts.append(dict(scenario=sid,timeframe=tf,prior_wick_ends=len(err),
                               median_px=median(err) if err else None,p90_px=percentile(err,.9)))
        stats[tf]=dict(counts=counts,prior_wick_ends=len(residuals),median_px=median(residuals),
                       p90_px=percentile(residuals,.9),within_one_pixel=sum(r<=1 for r in residuals))
        # Separately documented author level, outside the 203-scenario panel.
        align=alignments[1]
        y=y_at_price(align,81787)
        source_y=min(align['fingerprint']['levels_y'],key=lambda v:abs(v-y))
        known[tf]=dict(author_price=81787,nearest_line_y=source_y,line_price_estimate=price_at_y(align,source_y),
                       distance_pixels=abs(y-source_y),bounds=sorted(price_at_y(align,source_y+d) for d in (-1,1)))
    save(HERE/'axis_precision.json',dict(statistics=stats,charts=charts,known_BTC_scenario_1=known,
         scope='Calibration residuals on recorded high and low endpoints of bars completed by the opening of the signal D1. '
               'The archived full-chart axis is used only in evaluation. These errors are neither independent labels nor a rule for merging levels.'))
    print(stats,known)


if __name__=='__main__':
    run()
