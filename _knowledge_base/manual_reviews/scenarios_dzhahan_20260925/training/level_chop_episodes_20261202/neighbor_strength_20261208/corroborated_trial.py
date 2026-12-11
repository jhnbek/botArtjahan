"""Closed-D1 research experiment for a previously held price and a fresh large departure."""
from contextlib import ExitStack
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from functools import lru_cache
from math import isclose
from pathlib import Path
import sys
from unittest.mock import patch
from prior_reactions import HERE, PREVIOUS, jobs, get_frame, market_source, digest, read, save, DAY, discovery, geometry, OWN

from departure_study import discover_author_daily_levels
from candidate.engine import level_selection, own_evidence_preference
from panels import chart_bands


def trial(raw, clock):
    candles = tuple(discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw)
    indices = {b.open_time:i for i,b in enumerate(candles)}
    atrs = discovery.author_atr_series(candles)
    original_veto = level_selection.previous_wick_passed_level
    original_preference = own_evidence_preference.prefer_own_evidence
    original_spacing = level_selection.prune_nearby_selected_levels
    admitted = {}
    moves = []
    @lru_cache(maxsize=None)
    def corroboration(i,price,kind):
        atr,bar = atrs[i],candles[i]
        sign = 1 if kind=='L' else -1
        extreme = bar.low if kind=='L' else bar.high
        if not atr or i<2 or extreme!=price or sign*(candles[i-1].close-price)<0:
            return None
        if (not geometry.paranormal_bar(candles,i,atr) or sign*(bar.close-price)<OWN.strong_reaction_atr*atr
            or abs(price-bar.open)>min(OWN.touch_atr*atr,OWN.touch_price_fraction*price)):
            return None
        prefix=candles[:i+1]
        scales=atrs[:i+1]
        contacts=geometry.level_events(prefix,price,OWN,scales)
        if not any(e['kind']==kind and e['index']==i and e['known_index']==i and e.get('confirms_level') for e in contacts):
            return None
        prior=candles[:i-1]
        prior_scales=atrs[:i-1]
        for e in geometry.level_events(prior,price,OWN,prior_scales):
            if e['kind']!=kind or not e.get('confirms_level'):
                continue
            departure=geometry.ordinary_held_departure(prior,e['index'],price,kind,OWN,prior_scales)
            if departure:
                return dict(origin=raw[i]['open_time'][:10],prior=raw[e['index']]['open_time'][:10],
                    prior_departure_known=raw[departure['known_index']]['close_time'],origin_known=raw[i]['close_time'])
        return None

    def veto(series,i,price,kind):
        if not original_veto(series,i,price,kind):
            return False
        proof=corroboration(indices[series[i].open_time],price,kind)
        if proof:
            admitted[price]=proof
        return not proof

    @lru_cache(maxsize=None)
    def departed(price):
        groups=[]
        events=geometry.level_events(candles,price,OWN,atrs)
        for e in sorted(events,key=lambda e:e['index']):
            if not e.get('confirms_level'):
                continue
            i=e['index']
            dep=geometry.ordinary_held_departure(candles,i,price,e['kind'],OWN,atrs)
            if not dep:
                continue
            k=dep['known_index']
            if groups and i<=groups[-1][1]:
                groups[-1][1]=max(k,groups[-1][1])
            else:
                groups.append([i,k])
        return [[raw[i]['open_time'][:10],raw[k]['close_time']] for i,k in groups]

    def prefer(candidate,incumbent,profiles,records,params,cutoff):
        assert cutoff==clock
        if candidate.price in admitted and len(departed(candidate.price))>len(departed(incumbent.price)):
            proof=dict(stage='same_area',preferred=candidate.price,other=incumbent.price,
                       preferred_reactions=departed(candidate.price),other_reactions=departed(incumbent.price))
            moves.append(proof)
            return proof
        return original_preference(candidate,incumbent,profiles,records,params,cutoff)

    def spacing(series,selected,records,current_atr):
        eligible=[v for v in selected if v.price in admitted]
        if not eligible or not current_atr:
            return original_spacing(series,selected,records,current_atr)
        original_records={v.price:copy(records[v.price]) for v in selected}
        baseline=original_spacing(series,selected,records,current_atr)
        baseline_prices={v.price for v in baseline}
        swaps=[]
        for lv in eligible:
            if lv.price in baseline_prices:
                continue
            neighbors=[v.price for v in baseline if abs(v.price-lv.price)<current_atr and not isclose(abs(v.price-lv.price),current_atr,rel_tol=1e-12)]
            if len(neighbors)==1 and len(departed(lv.price))>len(departed(neighbors[0])):
                swaps.append((lv.price,neighbors[0]))
        if len(swaps)!=1:
            return baseline
        winner,old=swaps[0]
        record=dict(stage='final_ATR_spacing',preferred=winner,other=old,
            preferred_reactions=departed(winner),other_reactions=departed(old),atr=current_atr)
        moves.append(record)
        records[winner].clear()
        records[winner].update(original_records[winner],independent_departure_preference=record)
        records[old].update(decision='rejected',reasons=['nearby_more_independent_departures'],
                            stronger_price=winner,independent_departure_preference=record)
        keep=(baseline_prices-{old})|{winner}
        return [v for v in selected if v.price in keep]

    with ExitStack() as context:
        context.enter_context(patch.object(level_selection,'previous_wick_passed_level',veto))
        context.enter_context(patch.object(own_evidence_preference,'prefer_own_evidence',prefer))
        context.enter_context(patch.object(level_selection,'prune_nearby_selected_levels',spacing))
        snap=discover_author_daily_levels(raw,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    picked={r['price'] for r in snap['selection_audit'] if r['decision']=='kept'}
    public={r['price']:r['kb_status'] for r in snap['levels']}
    assert set(public)<=picked
    params=discovery.DiscoveryParams()
    assert set(public)=={p for p in picked if abs(p-candles[-1].close)/atrs[-1]<=params.nearest_window_atr}
    return picked,public,admitted,moves,snap['selection_audit']


def run(key):
    item=jobs()[key]
    job=item['job']
    raw=[b for b in market_source(job['source'],job['source_sha256']) if job['at']-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=job['at']]
    frame=get_frame(key,[key] if item['shared'] else [])
    native=set(frame['variants']['native'])
    assert frame['closed_days']==len(raw)
    levels,public,admitted,moves,rows=trial(raw,job['at'])
    test=[dict(price=r['price'],origin=r['bsu_time'][:10],decision=r['decision'],reasons=r['reasons'],
               representative=r.get('representative_price'),stronger=r.get('stronger_price')) for r in rows if r['price'] in admitted]
    lines=[]
    for band in chart_bands(frame,item['labels']):
        lo,hi=band['pixel_band']
        lines.append(dict(**band,before=any(lo<=x<=hi for x in native),after=any(lo<=x<=hi for x in levels)))
    dest=HERE/'PN_trials'
    dest.mkdir(exist_ok=True)
    save(dest/(key+'.json'),dict(key=key,source=job['source_sha256'],code=digest(Path(__file__)),
        public_levels=public,proof=admitted,moves=moves,decisions=test,added=sorted(levels-native),removed=sorted(native-levels),lines=lines))
    print(key,sorted(levels-native),sorted(native-levels),test,flush=True)

if __name__=='__main__':
    dates=sys.argv[1:] or [k for k,rows in read(HERE/'prior_reactions.json')['by_date'].items() if any(r['matched_prior'] for r in rows)]
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(run,dates))
