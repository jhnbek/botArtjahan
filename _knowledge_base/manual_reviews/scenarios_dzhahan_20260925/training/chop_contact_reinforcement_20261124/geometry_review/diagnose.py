"""Small closed-OHLC diagnostic; no discovery, selection, scores or labels change."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in T.parents if (p / 'knowledge_bot').is_dir())
ACTIVE = T / 'same_area_evidence_20261124'
CANDIDATE = ACTIVE / 'candidate'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
ANSWER = T / 'author_88560_group_20261124/author_reply.json'
PARAMS = T / 'author_88560_group_20261124/prefixes/current/selection_params.json'
DAY = 86400000
HASHES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    HASHES[path.relative_to(ROOT).as_posix()] = sha(path)
    return json.loads(path.read_text(encoding='utf-8-sig'))


def iso(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat()


def event_view(event, bars):
    keys = ('index', 'time', 'kind', 'price', 'role', 'indices', 'known_index',
            'known_time', 'confirms_level', 'entry_context_only', 'contact_rule',
            'gap_atr', 'atr', 'reaction_atr', 'reaction_confirmed_index')
    result = {k:event.get(k) for k in keys}
    result['available_after_close_ms'] = bars[event['known_index']].open_time + DAY
    result['available_after_close_utc'] = iso(result['available_after_close_ms'])
    return result


def body_and_wick(bar, price, kind, atr, params, piercing):
    """Generic measurement only; existing parameters, no author label inference."""
    sign = 1 if kind == 'H' else -1
    wick = bar.high if kind == 'H' else bar.low
    distance = abs(wick-price)
    body_held = sign*(bar.open-price) <= 0 and sign*(bar.close-price) <= 0
    within_atr = distance <= params.touch_atr*atr
    within_fraction = distance <= abs(price)*params.touch_price_fraction
    penetration = piercing(price, wick, 'long' if kind == 'H' else 'short')
    return dict(kind=kind,wick_price=wick,absolute_gap=distance,gap_atr=distance/atr,
        gap_fraction=distance/price,open_minus_level=bar.open-price,
        close_minus_level=bar.close-price,body_holds_nonpenetrated_side=body_held,
        existing_touch_atr_bound=params.touch_atr*atr,
        existing_touch_price_bound=abs(price)*params.touch_price_fraction,
        within_existing_touch_atr_bound=within_atr,
        within_existing_touch_price_bound=within_fraction,
        within_existing_distance_bounds=within_atr and within_fraction,
        held_body_and_close_wick_geometry=body_held and within_atr and within_fraction,
        author_piercing_status=penetration['status'],
        penetration_distance=penetration['signed_distance'],
        penetration_percent=penetration['penetration_percent'],
        author_piercing_boundary_fraction=penetration['author_breakout_fraction'],
        author_piercing_boundary_distance=price*penetration['author_breakout_fraction'])


def main():
    code_before = {p:sha(p) for p in CANDIDATE.rglob('*.py')}
    market = read(MARKET)['bars']
    answer = read(ANSWER)
    price = answer['price']
    config = read(PARAMS)
    current = read(ACTIVE / 'replays/current/selection_audit.json')
    selected = read(ACTIVE / 'replays/current/selected_levels.json')
    audit = next(r for r in current if r['price'] == price)
    native = next(r['structure'] for r in selected if r['price'] == price)
    own = audit['independent_strength']['profile']
    indices = [i for i,b in enumerate(market) if '2026-01-19' <= b['open_time'][:10] <= '2026-01-26']
    named = {r['index'] for r in answer['observations'] if r['index'] in indices}

    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
    name = '_chop_contact_geometry_review'
    spec = importlib.util.spec_from_file_location(name,CANDIDATE/'__init__.py',submodule_search_locations=[str(CANDIDATE)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    d = importlib.import_module(name+'.engine.level_discovery')
    g = importlib.import_module(name+'.engine.level_structure')
    m = importlib.import_module(name+'.engine.independent_mirror_certificate')
    from knowledge_bot.scenario_author_piercing import classify_level_piercing, AUTHOR_BREAKOUT_FRACTION
    from chop_context import spans_level, separated_prebar, continues_crossing, qualifying_two_bar_return
    params = m.own_geometry_params(d.structure_params(d.DiscoveryParams(**config['params'])))
    assert not params.excluded_contacts, 'This diagnostic expects the saved no-manual-mask input'
    bars = [d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market]
    before_bars, before_params = deepcopy(bars), deepcopy(params)
    atrs = g.atr_series(bars,params.atr_period)
    rows, prefixes = [], []
    for index in indices:
        prefix = bars[:index+1]
        prefix_atrs = g.atr_series(prefix,params.atr_period)
        assert prefix_atrs == atrs[:index+1]
        events = g.level_events(prefix,price,params,prefix_atrs)
        visible = [e for e in events if any(j in indices for j in e['indices'])]
        assert all(e['known_index'] <= index for e in visible)
        prefixes.append(dict(closed_through=market[index]['open_time'][:10],closed_count=index+1,
            as_of_ms=bars[index].open_time+DAY,events=[event_view(e,bars) for e in visible],
            chopping_runs=[r for r in g.chopping_runs(prefix,price,params,prefix_atrs)
                           if any(j in indices for j in r['indices'])]))
        geometry=[]
        for kind in ('L','H'):
            item=body_and_wick(bars[index],price,kind,atrs[index],params,classify_level_piercing)
            item['confirming_contact_without_chop_gate']=g.confirming_contact(prefix,index,price,kind,params,prefix_atrs)
            item['returning_bar_of_existing_LP2']=qualifying_two_bar_return(prefix,index-1,price,kind=='H',index+1)
            item['manual_or_foreign_contact_excluded']=g.confirmation_contact_is_excluded(prefix,index,price,kind,params,prefix_atrs)
            geometry.append(item)
        own_events=[e for e in own['events'] if index in e.get('indices',[e['index']])]
        native_events=[e for e in native['events'] if index in e.get('indices',[e['index']])]
        for event in own_events+native_events:
            assert market[event['index']]['open_time'][:10] == event['time'][:10]
        rows.append(dict(index=index,date=market[index]['open_time'][:10],
            OHLC={k:market[index][k] for k in ('open','high','low','close')},
            available_after_close_ms=bars[index].open_time+DAY,
            available_after_close_utc=iso(bars[index].open_time+DAY),prior_closed_author_ATR=atrs[index],
            exact_author_named_confirmation=index in named,
            whole_range_above=bars[index].low>price,whole_range_below=bars[index].high<price,
            previous_author_spans_level=spans_level(bars[index-1],price),
            current_author_spans_level=spans_level(bars[index],price),
            separated_prebar=separated_prebar(bars,index,price),
            continues_crossing=continues_crossing(bars,index,price),geometry_by_side=geometry,
            saved_current_own_events=[event_view(e,bars) for e in own_events],
            saved_current_native_events=[event_view(e,bars) for e in native_events]))
    matches=[(r['index'],x['kind']) for r in rows for x in r['geometry_by_side'] if x['held_body_and_close_wick_geometry']]
    named_rows=[r for r in rows if r['index'] in named]
    repeated_pair_first_prefix=next(p for p in prefixes if any(r['indices']==sorted(named)
        and r.get('role')=='repeated_wick_sweeps' for r in p['chopping_runs']))
    checks=dict(named_exact_OHLC_verified=all(r['OHLC']==next(a['OHLC'] for a in answer['observations'] if a['index']==r['index']) for r in named_rows),
        distance_and_body_pattern_distinguishes_named_pair=matches==[(457,'L'),(458,'L')],
        ordinary_contact_still_rejected_for_named_pair=all(r['geometry_by_side'][0]['confirming_contact_without_chop_gate'] is None for r in named_rows),
        named_pair_exceeds_author_piercing_boundary=all(r['geometry_by_side'][0]['author_piercing_status']=='breakout' for r in named_rows),
        saved_own_and_native_events_identical=all(r['saved_current_own_events']==r['saved_current_native_events'] for r in rows),
        closed_prefix_named_roles_match_saved_own=all(any(e['index']==r['index'] and e['kind']=='L' and e['role']=='chop' and e['known_index']==r['index'] for p in prefixes if p['closed_count']==r['index']+1 for e in p['events']) for r in named_rows),
        repeated_pair_not_backdated=repeated_pair_first_prefix['closed_count']==max(named)+1,
        Jan20_LP2_unavailable_before_return_close=not any(e['role']=='false_breakout_two_bar' and e['index']==455 for p in prefixes if p['closed_count']==456 for e in p['events']),
        all_prefix_clocks_closed=all(e['available_after_close_ms']<=p['as_of_ms'] for p in prefixes for e in p['events']),
        inputs_unchanged=bars==before_bars and params==before_params,
        active_candidate_python_unchanged=code_before=={p:sha(p) for p in CANDIDATE.rglob('*.py')})
    assert all(checks.values()), checks
    for path in (Path(__file__),CANDIDATE/'engine/level_structure.py',CANDIDATE/'engine/level_discovery.py',
                 CANDIDATE/'engine/independent_mirror_certificate.py',CANDIDATE/'author_scale.py',
                 ROOT/'knowledge_bot/scenario_author_atr.py',ROOT/'knowledge_bot/scenario_author_piercing.py',
                 T/'level_chop_context_20261014/chop_context.py'):
        HASHES[path.relative_to(ROOT).as_posix()]=sha(path)
    result=dict(schema='closed_own_chop_near_wick_geometry_review_v1',price=price,
        scope='Real Jan19-26 OHLC; own closed-prefix event calculations and saved current native events only.',
        rows=rows,closed_prefixes=prefixes,checks=checks,all_checks_passed=all(checks.values()),
        repeated_wick_pair_clock=dict(indices=sorted(named),first_proved_closed_count=repeated_pair_first_prefix['closed_count'],
            known_index=repeated_pair_first_prefix['closed_count']-1,
            available_after_close_ms=repeated_pair_first_prefix['as_of_ms'],
            available_after_close_utc=iso(repeated_pair_first_prefix['as_of_ms'])),
        existing_parameters=dict(touch_atr=params.touch_atr,touch_price_fraction=params.touch_price_fraction,
            piercing_fraction=AUTHOR_BREAKOUT_FRACTION,numerical_parameters_changed=False),
        conclusions=[
            'Jan22/23 have held upper bodies and lower wicks inside both existing proximity bounds; other dates in this local window do not satisfy both properties.',
            'Their penetrations exceed the author 0.03% boundary. The complete ordinary confirming_contact gate rejects them even without a chop check.',
            'Jan22 continuation chop is known after Jan22 close; Jan23 after Jan23 close. The two-member repeated-wick run is only complete after Jan23 close.',
            'The saved author reinforcement is distinct from an ordinary touch, new LP, foundation, reaction, working admission or entry permission.',
            'The proximity/body contrast is a bounded engineering candidate for a separate evidence annotation, not a newly learned universal author definition.'
        ],limitations=[
            'No fresh PN, discovery or full native selection replay. Saved current native roles are retrospective references; own prefix checks do not claim earliest full-native admission.',
            'No scores, weights, current selection, source labels or author thresholds were changed.',
            'Known_time denotes the bar opening timestamp; availability is its close (open+DAY). The market cache close_time_ms field is not used for this clock.',
            'Distance-band acceptance is not ordinary-contact acceptance; future implementation must retain same-line piercing, chop, LP and foreign-context roles.'
        ],source_hashes=HASHES)
    (OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=checks,matched_geometry=matches,rows=len(rows),prefixes=len(prefixes)),ensure_ascii=False))


if __name__=='__main__':
    main()
