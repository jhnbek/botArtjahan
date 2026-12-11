"""Classify retest context of an already emitted entry using the project's detector on closed bars."""
from collections import Counter, defaultdict
from review_data import HERE, STUDY, read, save, daily, HOUR, DAY
from entry_comparison import hours
from exact_turn_windows import discovery
from knowledge_bot.detector_prototype import detect_retest
from knowledge_bot.scenario_hourly_atr import closed_hourly_atr

def context(data,level,tick,atr,tf,m):
    candles=[dict(time=b['open_time'],**{k:b[k] for k in ('open','high','low','close')}) for b in data]
    result=detect_retest(dict(timeframe=tf,level_price=level,tick_size=tick,atr=atr,candles=candles),m)
    detail=result['retest_features'];clusters=detail.get('contact_clusters',[])
    active=bool(clusters and clusters[-1]['end']==len(data)-1)
    role=result['classification'] if active and result['required_passed'] else 'no_active_qualified_retest'
    return dict(role=role,through=data[-1]['close_time'],last_contact=detail.get('last_contact_time'),
                current_contact=detail.get('current_contact_time'),gap=detail.get('bars_since_contact'),status=result['status'],
                converted_far_to_near=bool(active and detail.get('far_to_near_retest_exception')))

def main():
    report=read(HERE/'entry_results.json');stats=defaultdict(lambda:defaultdict(lambda:defaultdict(Counter)));rows=[]
    for r in report['signals']:
        s=r['signal'];m=s['market'];lv=s['level'];at=s['observed_at_ms']
        tick=float(report['tick_sources'][m]['tick'])
        d=[b for b in daily(m)[0] if b['close_time_ms']<=at][-365:]
        h=[b for b in hours(m)[0] if b['close_time_ms']<=at][-360:]
        daily_bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in d]
        datr=discovery.author_atr_series(daily_bars)[-1]
        hatr=closed_hourly_atr(h,h[-1]['close_time_ms'])['value']
        ctx=dict(D1=context(d,lv,tick,datr,'1d',m),H1_entry=context(h,lv,tick,hatr,'1h',m))
        rows.append(dict(market=m,level=lv,at=s['utc'],setup=s['setup'],context=ctx))
        for tf,record in ctx.items():
            role=record['role']
            for v,exit in r['exits'].items():
                stats[m+' '+str(lv)][tf][role][v+' '+exit['result']]+=1
    save(HERE/'entry_retests.json',dict(rows=rows,summary=stats,scope='Descriptive contexts at existing signals. Each timeframe must touch in the last closed bar. Not additional trades. H1 never selects or validates the D1 line.'))

if __name__=='__main__':main()
