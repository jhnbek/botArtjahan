"""Check whether dated published lines even lie inside the price range of each original chart."""
from collections import Counter,defaultdict

from chart_evaluation import METHODS
from replay import HERE, TRAINING, frame, read, save
from apply_chart_answers import indexed_rows
from knowledge_bot.scenario_market_match import price_at_y


def run():
    plan=read(HERE/'combined_plan.json')
    charts=read(HERE.parent/'level_checks_100plus/blue_working_levels.json')['charts']
    by_case={(r['scenario'],r['timeframe']):r for r in charts}
    aligns={tf:indexed_rows(TRAINING/f'market_{s}_alignment.jsonl') for tf,s in [('1D','daily'),('1H','hourly')]}
    scopes=defaultdict(lambda:defaultdict(Counter))
    records=[]
    for a in plan['assignments']:
        snap=frame(a['key'])
        for tf,lookup in aligns.items():
            sid=a['scenario']
            align=lookup[sid]
            if not align['accepted']:continue
            source=by_case[sid,tf]
            lower,upper=sorted([price_at_y(align,0),price_at_y(align,align['fingerprint']['height']-1)])
            bands=[sorted(price_at_y(align,line['y']+d) for d in (-1,1)) for line in source['lines']]
            measures={}
            for method in METHODS:
                vals=snap['variants'][method]
                visible=[v for v in vals if lower<=v<=upper]
                hits=[v for v in visible if any(lo<=v<=hi for lo,hi in bands)]
                measures[method]=dict(published=len(vals),inside_chart=len(visible),published_prices_on_blue=hits)
                c=scopes[tf][method]
                c['priced_charts']+=1
                c['charts_with_blue']+=bool(bands)
                c['blue_charts_with_zero_visible_working_prices']+=bool(bands and not visible)
                c['blue_charts_with_some_visible_working_prices']+=bool(bands and visible)
                c['charts_with_at_least_one_visible_blue_match']+=bool(hits)
                c['published_occurrences']+=len(vals)
                c['in_view_occurrences']+=len(visible)
                c['blue_matched_published_occurrences']+=len(hits)
            records.append(dict(scenario=sid,key=a['key'],timeframe=tf,chart_range=[lower,upper],blue_bands=len(bands),
                                results=measures))
    save(HERE/'viewport.json',dict(scopes=scopes,charts=records,
        scope='Original full-image price axes. A working line outside the captured frame could not have been compared. '
              'An unmarked price inside the frame is not presumed to be a rejected author level.'))
    print({tf:dict(methods['native']) for tf,methods in scopes.items()})


if __name__=='__main__':run()
