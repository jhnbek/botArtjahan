"""Check the explicitly priced blue lines at the dated arrows without assigning a wick as the author's origin."""
import math
import numpy as np
from local_pair import HERE,TRAINING,DAY,HOUR,digest,read,save,utc
from panels import chart_inputs

def check(sid,tf,x,at,description):
    charts,align,cases=chart_inputs();case=cases[sid];chart=charts[sid,tf];finger=align[tf][sid]['fingerprint']
    exact=next(r for r in read(HERE/'authored_prices.json')['references'] if r['scenario']==sid)
    assert exact['chart_digest_verified']==finger['source_sha256'] and len(chart['lines'])==1
    field='daily' if tf=='1D' else 'hourly'
    f=TRAINING.parent/case['source_'+field+'_cache'];assert digest(f)==case['source_'+field+'_cache_sha256']
    bars={v['open_time_ms']:v for v in read(f)['bars']}
    price=exact['price'];y=chart['lines'][0]['y'];width=DAY if tf=='1D' else HOUR
    marked=round((x-finger['origin_x'])/finger['pitch'])
    assert abs(x-finger['origin_x']-marked*finger['pitch'])<=.35*finger['pitch']
    obs=[]
    for stem in finger['bars']:
        day=at+(stem['slot']-marked)*width
        if day not in bars:continue
        b=bars[day];body=b['close']-b['open'];same=(body>=0)==(stem['color']=='green');doji=abs(body)<.06*(b['high']-b['low'])
        obs.append(dict(slot=stem['slot'],date=b['open_time'],color_agrees=same,doji=doji,
                 high=b['high'],low=b['low'],pixel_high=stem['high'],pixel_low=stem['low']))
    train=[v for v in obs if v['slot']<=marked];future=[v for v in obs if v['slot']>marked]
    def pairs(rows,mode):
        return [(v['pixel_'+k]+y, math.log(v[k]/price) if mode=='log' else v[k]-price)
                for v in rows for k in ('low','high') if v['pixel_'+k] is not None]
    output={}
    typical=float(np.median([v['pixel_high']-v['pixel_low'] for v in train if None not in (v['pixel_high'],v['pixel_low'])]))
    for mode in ('linear','log'):
        xy=pairs(train,mode);coef=sum(dx*val for dx,val in xy)/sum(dx*dx for dx,val in xy)
        if coef<=0:
            output[mode]={'valid':False};continue
        def score(group):
            err=[abs(val/coef-dx)/typical for dx,val in pairs(group,mode)]
            return dict(stems=len(group),color_fraction=sum(v['color_agrees'] or v['doji'] for v in group)/len(group) if group else None,
                        median_bar_range_error=float(np.median(err)) if err else None,p90_bar_range_error=float(np.quantile(err,.9)) if err else None)
        output[mode]=dict(coefficient=coef,through_marker=score(train),after_marker=score(future))
    return dict(scenario=sid,tf=tf,price=price,description=description,bar_x=x,mark_slot=marked,assumed_mark_open=utc(at),
                source_hash=digest(f),screenshot_sha256=finger['source_sha256'],original_alignment=align[tf][sid]['reason'],
                fitted_fixed_price_at_blue_line=output,observed_stems=obs)

if __name__=='__main__':
    _,_,cases=chart_inputs()
    rows=[check(sid,'1D',x,cases[sid]['signal_d1_open_time_ms'],'Day named above the marked daily bar') for sid,x in ((96,365),(99,264))]
    cutoff=cases[251]['signal_d1_open_time_ms']+DAY
    for d,h in [('H1 ending at annotated UTC midnight',cutoff-HOUR),('H1 beginning at annotated UTC midnight',cutoff)]:
        rows.append(check(251,'1H',346,h,d))
    save(HERE/'marked_chart_geometry.json',dict(rows=rows,scope='Declared price fixes one chart coordinate. '
         'Fit the price-axis scale only through the marked bar and report the subsequent visible stems separately. '
         'This evaluates dated geometry. A matching time or price alone does not identify the author-selected origin or venue.'))
    for r in rows:
        print(r['scenario'],r['description'],r['fitted_fixed_price_at_blue_line']['linear'].get('through_marker'))
