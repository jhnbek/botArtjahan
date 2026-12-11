"""Read-only own-contact/LP audit of three archived levels; no discovery/selector."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from collections import Counter
from datetime import datetime, timezone
import importlib, importlib.util, json, sys, hashlib, math

OUT = Path(__file__).resolve().parent
T = OUT.parents[1]
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'own_reaction_quality_20261120'
INPUT = T/'own_strength_selection_20261120'
DAY = 86400000
PRICES = (114710., 114061.7, 116123.)  # Diagnostic subjects, never runtime rules.

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def utc(ms): return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat()
def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    assert not (OUT/'evidence.json').exists(), 'Do not overwrite a completed evidence artifact'
    sys.path.insert(0, str(INPUT))
    spec = importlib.util.spec_from_file_location('_touch_review_loader', INPUT/'replay_selection.py')
    loader = importlib.util.module_from_spec(spec); spec.loader.exec_module(loader)
    m = loader.package(BASE/'candidate', '_touch_review_current')
    d, s, h = (m['engine.'+x] for x in ('level_discovery','level_selection','level_history'))
    g = importlib.import_module('_touch_review_current.engine.level_structure')
    own = importlib.import_module('_touch_review_current.engine.independent_strength')
    mirror = importlib.import_module('_touch_review_current.engine.independent_mirror_certificate')
    cc = importlib.import_module('chop_context')
    snapshot = read(BASE/'public_result/snapshot.json')
    frame = read(INPUT/'selector_input.json'); offset = frame['working_offset']
    market = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows = [x for x in read(market)['bars'] if x['open_time_ms']+DAY <= snapshot['as_of_ms']]
    full = [d.Bar(x['open_time_ms'], *(x[k] for k in ('open','high','low','close')), 0.) for x in rows]
    bars = full[offset:]
    values = deepcopy(frame['params'])
    for name in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[name] = tuple(tuple(v) if isinstance(v,list) else v for v in values[name])
    for name in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[name] = tuple(values[name])
    params = d.DiscoveryParams(**values)
    geometry = mirror.own_geometry_params(d.structure_params(params))
    atrs = g.atr_series(bars, params.atr_period)
    full_atrs = g.atr_series(full, params.atr_period)
    raw = read(BASE/'public_result/preselection.json')
    checks = {'701_closed_bars': len(full)==701,
              'contiguous_daily_history': all(b.open_time-a.open_time==DAY for a,b in zip(full,full[1:])),
              'all_closed_at_requested_asof': all(b.open_time+DAY<=snapshot['as_of_ms'] for b in full)}
    result = {}

    def ohlc(i):
        return dict(index=i, date=rows[i]['open_time'][:10], open_time_ms=full[i].open_time,
                    close_time_ms=full[i].open_time+DAY,
                    **{k:getattr(full[i],k) for k in ('open','high','low','close')})

    for price in PRICES:
        level = d.Level(**next(x for x in raw if x['price']==price))
        row = next(x for x in snapshot['selection_audit'] if x['price']==price)
        v = row['independent_strength']; profile = v['profile']; origin = row['bsu_index']
        comparator = own.IndependentStrengthComparator()
        replay = comparator.calculate(bars,level,params,as_of_ms=snapshot['as_of_ms'],atrs=atrs)
        global_replay = h.rebase_bar_indices(replay,offset)
        checks[f'{price}_own_score_exact'] = replay['score']==v['score']
        checks[f'{price}_own_profile_exact'] = global_replay['profile']==profile
        checks[f'{price}_own_episodes_exact'] = global_replay['reaction_episodes']==v['reaction_episodes']
        full_events = g.level_events(full,price,geometry,full_atrs)
        checks[f'{price}_full701_roles_exact_to_saved_window'] = full_events==profile['events']
        checks[f'{price}_no_omitted_prewindow_role'] = not any(e['index']<offset for e in full_events)
        contexts = {(e['index'],e['kind']):e for e in v['stopping_contexts']}
        contacts = [e for e in full_events if e.get('confirms_level')]
        precise = [e for e in contacts if e['gap_atr']<=geometry.precision_atr]
        LP = [e for e in full_events if e['role'].startswith('false_breakout')]
        checks[f'{price}_LP_has_no_ordinary_vote'] = all(not e['confirms_level'] and e['entry_context_only'] for e in LP)
        checks[f'{price}_LP_prebar_separated'] = all(cc.separated_prebar(full,e['index'],price) for e in LP)
        checks[f'{price}_LP2_return_verified'] = all(cc.qualifying_two_bar_return(full,e['index'],price,e['kind']=='H') for e in LP if e['role']=='false_breakout_two_bar')
        checks[f'{price}_event_clocks_closed'] = all(e['index']<=e['known_index']<len(full) and full[e['known_index']].open_time+DAY<=snapshot['as_of_ms'] for e in full_events)
        event_records=[]
        for e in full_events:
            i, known = e['index'],e['known_index']
            context = contexts.get((i,e['kind']))
            body = next((x for x in v['origin_strength_evidence']['body_strength_evidence'] if x['index']==i),None)
            episodes = [x for x in v['reaction_episodes'] if x['best']['index']==i]
            event_records.append(dict(event=e, before_quoted_origin=i<origin,
                known_after_close_UTC=utc(full[known].open_time+DAY),
                previous_bar=ohlc(i-1) if i else None, event_bars=[ohlc(j) for j in e['indices']],
                prebar_raw_spans=(full[i-1].low<price<full[i-1].high) if i else None,
                prebar_pierces_author_band=cc.spans_level(full[i-1],price) if i else None,
                separated_prebar=cc.separated_prebar(full,i,price),
                ordinary_precision_member=e in precise,
                direct_precision_bucket_points=(.35 if e in precise and precise.index(e)<4 else 0.),
                precision_bucket_accounting_not_causal_marginal=True,
                working_stopping_context=context, working_best_episodes=episodes,
                body_strength_evidence=body,
                in_mirror_pair=i in (profile.get('mirror_pair') or []),
                in_clean_limit_group=i in ((profile.get('clean_limit_group') or {}).get('indices',[])),
                LP_positive_ordinary_strength_credit=False if e in LP else None))
        crossings=[]
        for i,b in enumerate(full):
            if not b.low <= price <= b.high: continue
            associated=[dict(event_index=e['index'],kind=e['kind'],role=e['role'],known_index=e['known_index'],
                             first_or_return='first' if i==e['index'] else 'return') for e in full_events if i in e['indices']]
            crossings.append(dict(**ohlc(i),before_quoted_origin=i<origin,
                raw_body_straddles=min(b.open,b.close)<price<max(b.open,b.close),
                author_piercing_from_open_side=cc.spans_level(b,price),
                recognized_roles=associated,
                no_recognized_LP_is_not_ordinary_contact=not any(x['role'].startswith('false_breakout') for x in associated)))
        quality=sorted((e['best']['quality'] for e in v['reaction_episodes']),reverse=True)
        ev=v['origin_strength_evidence']; conf=v['type_confluence']
        components=dict(reaction_quality_top2=sum(quality[:2]), reaction_count_cap4=.4*min(len(quality),4),
            ordinary_precision_cap4=.35*min(profile['precise_contact_count'],4),
            mirror_flag=1. if profile.get('mirror_pair') else 0.,
            clean_limit_flag=1. if profile.get('clean_limit_group') else 0.,
            reinforced_round=1. if profile.get('reinforced_round_origin') else 0.,
            inflection=4. if v['confirmed_inflection'] else 0.,
            round_price=.5 if profile.get('round_price_context') else 0.,
            higher_timeframe=1. if level.higher_timeframe_confirmed else 0.,
            arrival_top2=ev['arrival_strength_score'],dense_group=ev['density_score'],
            body_top2=ev['body_strength_score'],type_confluence=conf['strength_bonus'],
            own_interaction_chop_penalty=-params.working_interaction_chop_penalty*v['interaction_chopping']['fraction'])
        checks[f'{price}_score_components_exact'] = math.isclose(sum(components.values()),v['score'],abs_tol=1e-12)
        after_origin_LP=[e for e in LP if e['index']>=origin]
        # These controls isolate the numerical consumer only; they do not invent a new bar/contact.
        numerical_base=own.strength_score(quality,v['reaction_episodes'],profile,v['confirmed_inflection'],level,ev,conf)
        added_count=deepcopy(profile);added_count['contact_count']+=1
        checks[f'{price}_total_contact_count_unused_by_working_score']=own.strength_score(quality,v['reaction_episodes'],added_count,v['confirmed_inflection'],level,ev,conf)==numerical_base
        p4=deepcopy(profile);p4['precise_contact_count']=4;p5=deepcopy(p4);p5['precise_contact_count']=5
        checks[f'{price}_fifth_precision_vote_saturates']=own.strength_score(quality,v['reaction_episodes'],p4,v['confirmed_inflection'],level,ev,conf)==own.strength_score(quality,v['reaction_episodes'],p5,v['confirmed_inflection'],level,ev,conf)
        prefix_deltas=[]
        for e in contacts:
            known=e['known_index'];local_known=known-offset
            if known<origin:continue
            if local_known<=level.bsu_index:continue
            before=comparator.calculate(bars[:local_known],level,params,as_of_ms=bars[local_known-1].open_time+DAY,atrs=atrs[:local_known])
            after=comparator.calculate(bars[:local_known+1],level,params,as_of_ms=bars[local_known].open_time+DAY,atrs=atrs[:local_known+1])
            prefix_deltas.append(dict(contact_index=e['index'],contact_date=rows[e['index']]['open_time'][:10],known_index=known,
                previous_closed_score=before['score'],score_after_known_close=after['score'],net_delta=after['score']-before['score'],
                before_counts=dict(ordinary=before['profile']['contact_count'],precise=before['profile']['precise_contact_count'],episodes=len(before['reaction_episodes'])),
                after_counts=dict(ordinary=after['profile']['contact_count'],precise=after['profile']['precise_contact_count'],episodes=len(after['reaction_episodes'])),
                not_isolated_touch_causal_effect=True))
        result[str(price)] = dict(origin_index=origin,origin_date=rows[origin]['open_time'][:10],native_decision=row['decision'],native_reasons=row['reasons'],
            native_admission_score=row['native_admission_strength_score'],independent_score=v['score'],score_components=components,
            role_counts_all_observed=dict(Counter(e['role'] for e in full_events)),
            role_counts_at_or_after_origin=dict(Counter(e['role'] for e in full_events if e['index']>=origin)),
            counts=dict(ordinary=len(contacts),ordinary_precise=len(precise),ordinary_nonprecise=len(contacts)-len(precise),
                raw_range_spans=len(crossings),raw_range_spans_at_or_after_origin=sum(not e['before_quoted_origin'] for e in crossings),
                recognized_LP_patterns=len(LP),recognized_LP_patterns_at_or_after_origin=len(after_origin_LP)),
            ordinary_events=[e for e in event_records if e['event']['confirms_level']],
            recognized_LP=[e for e in event_records if e['event']['role'].startswith('false_breakout')],
            all_role_events=event_records,raw_crossings=crossings,own_chopping_runs=profile['chopping_runs'],
            interaction_chopping=v['interaction_chopping'],current_profile=profile,
            reaction_episodes=v['reaction_episodes'],origin_strength_evidence=ev,
            contacts_with_no_direct_precision_points=[e['index'] for e in contacts if e not in precise],
            body_evidence_excluded_by_top2=[e for e in ev['body_strength_evidence'] if not e['contributes_to_score']],
            chronological_contact_close_deltas=prefix_deltas)
    paths=[BASE/'public_result/snapshot.json',BASE/'public_result/preselection.json',INPUT/'selector_input.json',market,Path(__file__),
           BASE/'candidate/engine/independent_strength.py',BASE/'candidate/engine/level_structure.py',BASE/'candidate/engine/level_evidence_strength.py',
           BASE/'candidate/engine/level_selection.py',BASE/'candidate/author_scale.py',Path(cc.__file__),
           ROOT/'knowledge_bot/scenario_author_piercing.py',T/'level_chop_context_20261014/author_instruction.json',
           T/'author_71805_mirror_20261023/author_reply.json']
    out=dict(schema='three_level_own_contact_and_scoring_audit_v1',all_checks_passed=all(checks.values()),checks=checks,
        requested_as_of_ms=snapshot['as_of_ms'],requested_as_of_UTC=utc(snapshot['as_of_ms']),
        observed_closed_at_ms=full[-1].open_time+DAY,observed_closed_at_UTC=utc(full[-1].open_time+DAY),
        full_closed_bars=len(full),native_window_offset=offset,
        scope='Full701 own role geometry reproduced exactly to saved549-window roles; three own score replays and bounded contact-close prefixes. No PN/discovery/population selector.',
        limitations=['Event time names the bar open; availability is after known_index bar close.',
          'Raw range crossings, author-band piercings, native role events and interaction-chop counts are distinct measurements.',
          'Pre-origin events are explicitly separated; recognizing a role at a historical price does not establish level availability on that early date.',
          'LP/LP2 means native geometric recognition only; no entry, stop, target, execution or trade success is inferred.',
          'Prefix score deltas include every changed closed-bar feature and are not a pure marginal attribution to one touch.',
          'Numerical count sensitivity controls modify copies only; they are not new market observations or algorithm changes.'],
        levels=result,source_hashes={rel(p):sha(p) for p in paths})
    save('evidence.json',out)
    print(json.dumps(dict(all_checks_passed=out['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],
        summaries={k:dict(counts=v['counts'],roles=v['role_counts_at_or_after_origin'],score=v['independent_score'])for k,v in result.items()}),ensure_ascii=False))
    assert out['all_checks_passed']

if __name__=='__main__':main()
