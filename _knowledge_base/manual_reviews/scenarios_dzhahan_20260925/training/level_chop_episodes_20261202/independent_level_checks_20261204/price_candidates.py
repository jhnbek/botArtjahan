"""Test two prespecified ways to choose the quoted price of an existing research level."""
import argparse
from collections import Counter, defaultdict
from levels import HERE, OLD, TRAINING, date_of, digest, read, save, source_cases
from own_rebound_price import choices as rebound_choices, history
from price_check import compare, contact_keys
from frames import load_frames, PARAMS, same_price_zone
from coverage_check import choose
from panels import panels

METHODS=('native','common_count','own_rebound','combined','qualified_combined')
NAMED={'WLD':[2.145,2.46], 'final_current':[65770.], 'BTC_august':[111968.]}
# Common-contact winners must belong to an already published representative in
# the guarded variant. A separate rejected raw origin does not grant admission.
LINK_REASONS={'same_area_qualified_origin','mirror_alignment_without_salient_own_foundation'}


def evaluate_prices(rows, winners, prices):
    by_price={r['price']:r for r in rows}
    working={p for p,r in by_price.items() if r['decision']=='kept'}
    common,linked,fallback=defaultdict(set),defaultdict(set),defaultdict(set)
    for pair in winners:
        old,new=pair['native'],pair['candidate']
        a,b=by_price[old],by_price[new]
        if len(contact_keys(b))>=len(contact_keys(a)):
            common[old].add(new)
            if b['representative']==old and set(b['reasons'])<=LINK_REASONS:
                linked[old].add(new)
    _,only_own,compared=rebound_choices(rows,prices)
    for pair in compared:
        if pair['smaller_candidate_gap']:
            fallback[pair['native']].add(pair['candidate'])
    assert only_own==choose(fallback)
    maps=dict(native={},common_count=choose(common),own_rebound=only_own)
    for name,preferred in [('combined',common),('qualified_combined',linked)]:
        # Conflicting common evidence stays ambiguous. Fallback is used solely
        # when there is no preferred common-contact candidate for this slot.
        alternatives={k:preferred.get(k) or fallback[k] for k in set(preferred)|set(fallback)}
        maps[name]=choose(alternatives)
    selected={}
    for method,moves in maps.items():
        result=(working-moves.keys())|set(moves.values())
        assert not (working & set(moves.values())) and len(result)==len(working)
        selected[method]=result
    return selected,maps


def historical_controls():
    out=[]
    cases=source_cases()
    for f in load_frames():
        if f['tag'] not in NAMED:continue
        symbol='WLDUSDT' if f['tag']=='WLD' else 'BTCUSDT'
        source=next(c['source_daily_cache'] for c in cases if c['market_symbol']==symbol)
        prices=history(source)
        native=[r for r in f['rows'] if r['decision']=='kept']
        candidates=[r for r in f['rows'] if r['decision']!='kept']
        winners=[]
        for a in native:
            for b in candidates:
                if same_price_zone(b['zone'],a['zone'],PARAMS) and compare(b,a,prices)['preferred']==b['price']:
                    winners.append(dict(native=a['price'],candidate=b['price']))
        sel,_=evaluate_prices(f['rows'],winners,prices)
        for authored in NAMED[f['tag']]:
            out.append(dict(clock=date_of(f['cutoff']),market=symbol,author_price=authored,
                            exact={method:authored in levels for method,levels in sel.items()}))
    return out


def run(panel):
    measures=defaultdict(lambda:defaultdict(Counter))
    moves_unique=defaultdict(set)
    active_negatives=defaultdict(set)
    changes=[]
    exact_controls=[]
    eligible_scopes=[]
    rejected={(r['origin'],r['price']) for r in read(HERE.parent/'level_checks_100plus/author_cases.json')['cases']
              if r['kind']=='negative_robot_origin'}
    for job,frame,lines in panels(panel):
        symbol=job['symbol']
        by_price={r['price']:r for r in frame['rows']}
        selected,maps=evaluate_prices(frame['rows'],frame['winners'],history(job['source']))
        assert selected['native']==set(frame['variants']['native']) and selected['common_count']==set(frame['variants']['count'])
        for method,mapping in maps.items():
            for a,b in mapping.items():
                moves_unique[method].add((symbol,by_price[a]['origin'],a,by_price[b]['origin'],b))
            if symbol=='BTCUSDT':
                for p in selected[method]:
                    if (by_price[p]['origin'],p) in rejected:
                        active_negatives[method].add((by_price[p]['origin'],p))
        if job['key'] in ('1000PEPEUSDT_2026-05-14','ADAUSDT_2026-02-19'):
            price=.003952 if symbol=='1000PEPEUSDT' else .2681
            exact_controls.append(dict(clock=job['key'],price=price,exact={m:price in picked for m,picked in selected.items()}))
        if any(maps[m] for m in ('combined','qualified_combined')):
            eligible_scopes.append(dict(clock=job['key'],moves={m:sorted(v.items()) for m,v in maps.items() if v}))
        for line in lines:
            lo,hi=line['pixel_band']
            hit={m:any(lo<=v<=hi for v in selected[m]) for m in METHODS}
            native=hit['native']
            scopes=[line['timeframe']]
            if line['matches_reference_entry_level']:scopes.append('H1_trading')
            for scope in scopes:
                for label in (scope,scope+'_'+line['case_split']):
                    for method,result in hit.items():
                        c=measures[label][method]
                        c['lines']+=1;c['hit']+=result;c['gains']+=result and not native;c['losses']+=native and not result
            if any(v!=native for v in hit.values()):
                changes.append(dict(clock=job['key'],**line, hits=hit))
    for scope,methods in measures.items():
        for k,stats in methods.items():
            assert stats['hit']-methods['native']['hit']==stats['gains']-stats['losses']
    out=dict(panel=panel,measure=measures,named_controls=exact_controls,known_development_controls=historical_controls(),
             price_changes=eligible_scopes,distinct_price_moves={m:len(v) for m,v in moves_unique.items()},
             historical_BTC_rejected_origins_published={m:sorted(active_negatives[m]) for m in METHODS},changed_chart_bands=changes,
             methodology='Both methods retain ambiguous incumbents. Compare common independently classified contacts, '
               'requiring at least as many ordinary contacts at the challenger. Otherwise use the smaller distance at '
               'the nearest later independently confirmed rebound between two qualified same-area mirror origins. '
               'The qualified variant additionally requires the native representative link for a common-contact move. '
               'Prespecified using the earlier panel, before inspecting results on the supplemental 201 cases. '
               'A chart match validates a quoted working price only within the price interval represented by one pixel.')
    save(HERE/('prices_'+panel+'.json'),out)
    print(panel,{s:{m:c['hit'] for m,c in methods.items()} for s,methods in measures.items() if s in ('1D','H1_trading')},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('panel',choices=('original_203','additional_201'))
    run(p.parse_args().panel)
