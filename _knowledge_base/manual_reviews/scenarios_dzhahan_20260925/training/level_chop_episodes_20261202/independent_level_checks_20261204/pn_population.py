"""Evaluate the isolated PN admission at all observed opportunities, with unchanged clocks kept in the denominator."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from levels import HERE, OLD, digest, read, save
from panels import panels, chart_inputs
from knowledge_bot.scenario_market_match import price_at_y
from pn_admission_trial import FOLDER, plan as median_plan, run


def get_plan(panel):
    original=panel=='original_203'
    cfg=read((OLD/'combined_plan.json') if original else (HERE/'plan.json'))
    screen=read(HERE/('pn_anchor_screen_'+panel+'.json'))
    positive={v['clock'] for v in screen['opportunities'] if any(c['departure'] for c in v['candidates'])}
    assert len(positive)==screen['counts']['own_departure']['cutoffs_with_candidates']
    prior={r['job']['key']:r for r in median_plan()}
    by_key=defaultdict(list)
    for a in cfg['assignments']:by_key[a['key']].append(a)
    jobs=[]
    for j in cfg['jobs']:
        k=j['key']
        if k not in positive:continue
        item=prior.get(k) or dict(job=j,panel=panel,shared=original or k in cfg.get('shared_keys',[]),
                                   assignments=by_key[k],selection='all_eligible_without_chart_input')
        jobs.append(item)
    assert len(jobs)==len(positive)
    return dict(panel=panel,total_clocks=len(cfg['jobs']),runs=jobs,screen_sha256=digest(HERE/('pn_anchor_screen_'+panel+'.json')))


def summarize(panel, plan):
    runs={r['job']['key']:r for r in plan['runs']}
    counts=Counter();lines=defaultdict(Counter)
    origin_publish=set();known_negatives=[];changed_lines=[];edits=[]
    cfg=read(OLD/'combined_plan.json') if panel=='original_203' else read(HERE/'plan.json')
    assigned=defaultdict(list)
    for a in cfg['assignments']:assigned[a['key']].append(a['scenario'])
    _,align,_=chart_inputs()
    visible=defaultdict(Counter);unmarked=[]
    cases=read(HERE.parent/'level_checks_100plus/author_cases.json')['cases']
    neg={(v['origin'],v['price']):v['kind'] for v in cases if v['kind']=='negative_robot_origin'}
    assert neg, 'Negative robot-origin controls are missing'
    for j,frame,chart in panels(panel):
        key=j['key'];native=set(frame['variants']['native'])
        if key in runs:
            f=read(FOLDER/(key+'.json'));assert f['configuration']['item']==runs[key]
            assert native==set(f['original'])
            final=set(f['selected'])
            for c in f['candidates']:
                if c['price'] in final:
                    origin_publish.add((j['symbol'],c['origin'],c['price']))
                    if j['symbol']=='BTCUSDT' and (c['origin'],c['price']) in neg:
                        known_negatives.append(dict(clock=key,origin=c['origin'],price=c['price'],label=neg[c['origin'],c['price']]))
        else:
            final=native
        counts.update(cutoffs=1,cutoffs_with_eligible_origin=int(key in runs),
                      changed_cutoffs=int(native!=final),added_line_days=len(final-native),lost_line_days=len(native-final),
                      total_native_line_days=len(native),total_selected_line_days=len(final))
        if final!=native:edits.append(dict(clock=key,added=sorted(final-native),removed=sorted(native-final)))
        for sid in assigned[key]:
            for tf in ('1D','1H'):
                axis=align[tf][sid]
                if not axis['accepted']:continue
                lo,hi=sorted(price_at_y(axis,y) for y in (0,axis['fingerprint']['height']-1))
                bands=[x['pixel_band'] for x in chart if x['scenario']==sid and x['timeframe']==tf]
                total=visible[tf]
                total['priced_charts']+=1;total['charts_with_blue']+=bool(bands)
                for label,pool in [('native',native),('trial',final),('added',final-native),('removed',native-final)]:
                    inside=sorted(p for p in pool if lo<=p<=hi)
                    hits=[p for p in inside if any(l<=p<=h for l,h in bands)]
                    total[label+'_inside_chart']+=len(inside)
                    total[label+'_on_blue']+=len(hits)
                    if label=='added' and bands and set(inside)-set(hits):
                        unmarked.append(dict(clock=key,scenario=sid,timeframe=tf,viewport=[lo,hi],
                            extra_prices=sorted(set(inside)-set(hits)),blue_lines=len(bands)))
        for v in chart:
            lo,hi=v['pixel_band']
            before,after=[any(lo<=p<=hi for p in a) for a in (native,final)]
            c=lines[v['timeframe']];c.update(lines=1,native=int(before),trial=int(after),
                                             gained=int(after and not before),lost=int(before and not after))
            if v['matches_reference_entry_level']:
                c.update(reference_lines=1,reference_native=int(before),reference_trial=int(after))
            if before!=after:
                changed_lines.append(dict(clock=key,**v,native=before,trial=after,
                    matching_prices=sorted(p for p in (final if after else native) if lo<=p<=hi)))
    counts['distinct_eligible_origins_published']=len(origin_publish)
    save(HERE/('pn_population_results_'+panel+'.json'),dict(counts=counts,chart=lines,viewport=visible,extra_visible_without_mark=unmarked,
         historical_exact_negative_origins_added=known_negatives,changed_chart_lines=changed_lines,changes=edits,
         scope='All frozen cutoffs in this panel. Non-eligible cutoffs use the verified unchanged native working set; '
               'all eligible cutoffs rerun native selector with admission only for the predeclared own-PN departure. '
               'Matching a labelled line does not label all other lines negative, and repeated dates may share one origin.'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=('original_203','additional_201'))
    p.add_argument('mode',choices=('plan','run','summary'));p.add_argument('--workers',type=int,default=1)
    a=p.parse_args();cfg=get_plan(a.panel)
    fn=HERE/('pn_population_plan_'+a.panel+'.json')
    if a.mode=='plan':
        save(fn,cfg);print('opportunities',len(cfg['runs']),'out of',cfg['total_clocks'])
    else:
        assert read(fn)==cfg
        if a.mode=='summary':summarize(a.panel,cfg)
        else:
            FOLDER.mkdir(exist_ok=True)
            with ProcessPoolExecutor(max_workers=a.workers) as pool:
                for f in as_completed([pool.submit(run,j) for j in cfg['runs']]):print(*f.result(),flush=True)
