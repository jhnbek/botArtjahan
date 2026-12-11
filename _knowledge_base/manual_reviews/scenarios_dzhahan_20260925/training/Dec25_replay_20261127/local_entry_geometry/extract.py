"""Dated level-confirmation geometry only. No entry, scoring, discovery or PN calls."""
import copy
import csv
import hashlib
import importlib.util
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_author_piercing import classify_level_piercing

T=Path('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training')
ACTIVE=T/'author_Aug29_neighbor_20261127'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
SNAPSHOT=ACTIVE/'validation_plan/gates_final/current/snapshot.json'
RAW=T/'author_88560_group_20261124/prefixes/current/preselection.json'
DAY=86400000
HASHES={}
CHECKS={}


def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()


def read(p):
    HASHES[p.as_posix()]=sha(p)
    return json.loads((ROOT/p).read_text(encoding='utf-8'))


def save(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def check(name,result):CHECKS[name]=bool(result)


def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()


def candle(b,index):
    return dict(full_index=index,date_UTC=b['open_time'][:10],open_time_ms=b['open_time_ms'],
        available_after_close_ms=b['open_time_ms']+DAY,
        **{k:b[k] for k in ('open','high','low','close')})


def prior_atr(bars,index):
    rows=[dict(b,close_time_ms=b['open_time_ms']+DAY) for b in bars[index-10:index]]
    return closed_author_atr(rows,bars[index]['open_time_ms'],interval_ms=DAY)


def geometry(bars,price,indices,kind,known_index,cutoff,prebar_fn):
    """Caller owns classifications. Future pattern values/reaction are withheld."""
    known_at=bars[known_index]['open_time_ms']+DAY
    if known_at>cutoff:return dict(status='pattern_not_yet_closed',available=False,known_at_ms=known_at)
    first,last=indices[0],indices[-1]
    atr=prior_atr(bars,first)
    candles=[bars[i] for i in indices]
    upper=kind=='H'
    extreme=max(b['high'] for b in candles) if upper else min(b['low'] for b in candles)
    penetration=extreme-price if upper else price-extreme
    return_margin=price-candles[-1]['close'] if upper else candles[-1]['close']-price
    direction='long' if upper else 'short'
    piercing=classify_level_piercing(price,extreme,direction)
    g=dict(status='closed_geometry_observed',available=True,
        pattern_bars=[candle(bars[i],i) for i in indices],prebar=candle(bars[first-1],first-1),
        prebar_does_not_cross_existing_rule=prebar_fn(bars,first,price),
        kind=kind,full_pattern_extreme=extreme,
        signed_penetration_points=penetration,penetration_points=max(0.,penetration),
        penetration_percent=max(0.,penetration)/price*100,
        penetration_ATR_at_first_bar=max(0.,penetration)/atr['value'],
        existing_piercing_status=piercing['status'],existing_piercing_boundary_percent=piercing['author_breakout_percent'],
        return_close=candles[-1]['close'],return_close_margin_points=return_margin,
        return_close_margin_ATR_at_first_bar=return_margin/atr['value'],
        close_on_expected_return_side=(return_margin>0),
        close_margin_is_only_distance_when_no_existing_LP=True,
        per_bar_positions=[dict(index=i,ordinal=n+1,open_minus_level=bars[i]['open']-price,
            close_minus_level=bars[i]['close']-price,
            piercing_points=max(0.,bars[i]['high']-price if upper else price-bars[i]['low']),
            available_after_close_ms=bars[i]['open_time_ms']+DAY) for n,i in enumerate(indices)],
        author_ATR_at_first_bar=atr,ATR_subject_bar_excluded=True,
        known_index=known_index,known_at_ms=known_at,known_at_UTC=utc(known_at),
        nearest_following_bar=None,nearest_following_bar_status='not_yet_closed_or_absent')
    if last+1<len(bars) and bars[last+1]['open_time_ms']+DAY<=cutoff:
        nxt=bars[last+1]
        # A descriptive next-bar close displacement, not a reaction threshold/window or a trade return.
        sign=-1 if upper else 1
        delta=sign*(nxt['close']-candles[-1]['close'])
        g['nearest_following_bar']=dict(**candle(nxt,last+1),
            close_change_from_pattern_close=nxt['close']-candles[-1]['close'],
            close_displacement_along_geometric_return_direction=delta,
            close_displacement_ATR_at_first_pattern_bar=delta/atr['value'],
            observational_direction_reference='down' if upper else 'up',
            direction_is_pattern_return_not_trade_order=True,
            evaluation_known_at_ms=nxt['open_time_ms']+DAY,
            strong_reaction_label=None,trade_entry_exit_or_profit=None,intrabar_path_order_unknown=True)
        g['nearest_following_bar_status']='closed_next_bar_observation'
    return g


def main():
    market=read(MARKET);bars=market['bars'];snapshot=read(SNAPSHOT);raw=read(RAW)
    manifest=read(ACTIVE/'validation_plan/gates_final/current/manifest.json')
    stage_manifest=read(ACTIVE/'manifest.json')
    for p in (SNAPSHOT,RAW):check('bound:'+p.name,manifest[p.as_posix()]==HASHES[p.as_posix()])
    check('market_hash',HASHES[MARKET.as_posix()]=='93a3205ca33754c421b1a9913f1fff542b9b8d204d46a863d2375334554d6a45')
    helper=T/'level_chop_context_20261014/chop_context.py'
    spec=importlib.util.spec_from_file_location('read_only_prebar',ROOT/helper);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    for p in [helper,Path('knowledge_bot/scenario_author_atr.py'),Path('knowledge_bot/scenario_author_piercing.py'),
              ACTIVE/'candidate/author_scale.py',T/'context_and_signal_resume_20261008/author_ATR_Tradingview.txt']:
        HASHES[p.as_posix()]=sha(p)
    check('active_author_scale_immutable',stage_manifest[(ACTIVE/'candidate/author_scale.py').as_posix()]==HASHES[(ACTIVE/'candidate/author_scale.py').as_posix()])
    check('author_Pine_bound',HASHES[(T/'context_and_signal_resume_20261008/author_ATR_Tradingview.txt').as_posix()]=='ffad76a1d327e0d4e19f44f4b304f05cac88ff844cde1e9eef8e479da4d01512')
    audit={x['price']:x for x in snapshot['selection_audit']};raw_by={x['price']:x for x in raw}
    specs=[(114710.,[343],'H','main_comparison'),(116123.,[343],'H','main_comparison'),
           (114710.,[370],'H','main_comparison'),(116123.,[370],'H','main_comparison'),
           (114061.7,[342,343],'H','LP2_comparison_context'),(114061.7,[369,370],'H','LP2_comparison_context')]
    records=[]
    before=hashlib.sha256(json.dumps((snapshot,raw),sort_keys=True).encode()).hexdigest()
    for price,ids,kind,scope in specs:
        own=audit[price]['independent_strength'];events=own['profile']['events']
        matched=[e for e in events if e['indices']==ids and e['kind']==kind]
        event=next((e for e in matched if e['role'] in ('false_breakout','false_breakout_two_bar')),None)
        own_role=event['role'] if event else (matched[0]['role'] if matched else 'no_event')
        known=event['known_index'] if event else max(ids)
        g=geometry(bars,price,ids,kind,known,snapshot['as_of_ms'],module.separated_prebar)
        native=[dict(index=e['index']+152,indices=[i+152 for i in e['indices']],kind=e['kind'],role=e['role'],
                     known_index=e['known_index']+152,source_event=copy.deepcopy(e))
                for e in raw_by[price]['structure']['events'] if set(i+152 for i in e['indices'])&set(ids)]
        key=f'{price}:{ids}'
        if event:
            check(key+':ATR_matches_frozen_own_event',math.isclose(g['author_ATR_at_first_bar']['value'],event['atr'],rel_tol=0,abs_tol=1e-9))
            check(key+':complete_existing_LP_has_prebar_break_and_return',g['prebar_does_not_cross_existing_rule'] and
                  g['existing_piercing_status']=='breakout' and g['close_on_expected_return_side'])
        record=dict(price=price,scope=scope,origin=dict(index=audit[price]['bsu_index'],date=audit[price]['bsu_time'],kind=own['profile']['kind']),
            inspected_indices=ids,own_role=own_role,existing_own_LP=event is not None,
            raw_native_events=native,own_source_event=copy.deepcopy(event),
            geometry_is_diagnostic_only_when_not_existing_LP=event is None,geometry=g,
            source_refs=dict(audit=SNAPSHOT.as_posix(),raw_native=RAW.as_posix(),raw_to_full_offset=152),
            local_entry_or_working_permission_from_geometry=False,quality_class=None,ranking_weight=None)
        records.append(record)
        close=bars[known]['open_time_ms']+DAY
        check(key+':before_close_hides_pattern',not geometry(bars,price,ids,kind,known,close-1,module.separated_prebar)['available'])
        at_close=geometry(bars,price,ids,kind,known,close,module.separated_prebar)
        check(key+':at_close_no_next_bar_leak',at_close['available'] and at_close['nearest_following_bar'] is None)
        poisoned=copy.deepcopy(bars)
        for i in range(max(ids)+1,len(poisoned)):
            for k in ('open','high','low','close'):poisoned[i][k]=None
        check(key+':future_OHLC_cannot_change_pattern',at_close==geometry(poisoned,price,ids,kind,known,close,module.separated_prebar))
        check(key+':ATR_all_inputs_before_pattern',max(g['author_ATR_at_first_bar']['source_history_open_times_ms'])<bars[ids[0]]['open_time_ms'])
        if len(ids)==2:
            check(key+':LP2_first_close_not_completed',not geometry(bars,price,ids,kind,known,bars[ids[0]]['open_time_ms']+DAY,module.separated_prebar)['available'])
            check(key+':LP2_extreme_uses_second_bar',g['full_pattern_extreme']==max(bars[i]['high'] for i in ids) and g['full_pattern_extreme']>bars[ids[0]]['high'])
    check('inputs_not_mutated',before==hashlib.sha256(json.dumps((snapshot,raw),sort_keys=True).encode()).hexdigest())
    sep116=next(r for r in records if r['price']==116123 and r['inspected_indices']==[343])
    oct114=next(r for r in records if r['price']==114710 and r['inspected_indices']==[370])
    oct116=next(r for r in records if r['price']==116123 and r['inspected_indices']==[370])
    check('Sep30_116123_no_LP_invented',not sep116['existing_own_LP'] and sep116['geometry']['existing_piercing_status']=='no_piercing')
    check('Oct27_114710_prebar_cross_and_chop_preserved',oct114['own_role']=='chop' and not oct114['geometry']['prebar_does_not_cross_existing_rule'])
    check('Oct27_116123_ownLP_native_chop_separate',oct116['existing_own_LP'] and any(e['role']=='chop' and e['index']==370 for e in oct116['raw_native_events']))
    excerpts=[]
    for p,field in [(T/'author_116123_rejection_20261120/author_instruction.json','verbatim'),
                    (T/'author_116123_rejection_20261120/local_status_reply.json','verbatim'),
                    (T/'author_touch_entry_quality_20261120/lp_entry_confirmation.json','verbatim'),
                    (T/'level_chop_context_20261014/author_instruction.json','verbatim')]:
        obj=read(p);excerpts.append(dict(path=p.as_posix(),pointer='/'+field,quote=obj[field]))
    p=T/'author_touch_entry_quality_20261120/author_answers.json';obj=read(p)
    excerpts.append(dict(path=p.as_posix(),pointer='/answers/1/verbatim',quote=obj['answers'][1]['verbatim']))
    p=T/'level_chop_context_20261014/author_followup.json';obj=read(p)
    excerpts.append(dict(path=p.as_posix(),pointer='/scope',structured_scope=obj['scope'],caveat='Saved verbatim is corrupted; not quoted as direct text.'))
    lecture=Path('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md')
    HASHES[lecture.as_posix()]=sha(lecture);lines=(ROOT/lecture).read_text(encoding='utf-8').splitlines()
    for start,end in [(557,579),(605,617)]:excerpts.append(dict(path=lecture.as_posix(),lines=[start,end],quote='\n'.join(lines[start-1:end])))
    save('patterns.json',dict(schema='closed_own_LP_geometry_with_separate_native_context_v1',market_scope=market['scope'],
        records=records,definitions=dict(ATR='Author Pine five ranges with50–150% filter, evaluated on last closed bar before first pattern bar; same frozen helper.',
            nearest_reaction='Immediately next complete D1 bar. No fixed lookahead quality rule; later movement is separate from same-bar return.',
            D1_intrabar_order='Unknown; bar extrema and closes do not establish fills or trade path.')))
    save('primary_excerpts.json',excerpts)
    fields=['scope','price','dates','own_role','native_roles','prebar_separated','penetration_points','penetration_percent','ATR_start',
            'return_margin_points','known_at_UTC','next_bar_date','next_close_displacement_along_return','LP_quality_label']
    with (HERE/'patterns.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=fields);writer.writeheader()
        for r in records:
            g=r['geometry'];n=g['nearest_following_bar'];writer.writerow(dict(scope=r['scope'],price=r['price'],
                dates='/'.join(b['date_UTC'] for b in g['pattern_bars']),own_role=r['own_role'],
                native_roles=';'.join(f"{e['index']}:{e['kind']}:{e['role']}" for e in r['raw_native_events']),
                prebar_separated=g['prebar_does_not_cross_existing_rule'],penetration_points=g['penetration_points'],
                penetration_percent=g['penetration_percent'],ATR_start=g['author_ATR_at_first_bar']['value'],
                return_margin_points=g['return_close_margin_points'],known_at_UTC=g['known_at_UTC'],
                next_bar_date=n['date_UTC'] if n else None,next_close_displacement_along_return=n['close_displacement_along_geometric_return_direction'] if n else None,
                LP_quality_label='not_assigned'))
    HASHES[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__).relative_to(ROOT))
    check('source_hashes_unchanged',all(sha(Path(p))==h for p,h in HASHES.items()))
    report=dict(schema='local_level_LP_comparative_geometry_review_v1',all_checks_passed=all(CHECKS.values()),check_count=len(CHECKS),checks=CHECKS,
        main_comparison=[114710.0,116123.0],secondary_context='114061.7 is included only to verify fullLP2 geometry on the same two closes.',
        findings=[
            'Sep30:114710 own/native LP-H pierces115.7(about0.10086%),returns696.2;116123 has no crossing/LP on that bar. Completion is Oct1 00UTC.',
            'The immediate Oct1 bar closes4541.6 above the Sep30 close, opposite the downward LP return. A clear return is not evidence of a profitable or sustained subsequent response.',
            'Oct27:116123 ownLP-H pierces250.3(about0.21555%),returns2061.7;raw native labels the same H endpoint chop. Preserve this difference.114710 is own/native chop because Oct26 already crossed its line.',
            'The immediate Oct28 close is1225.3 lower than the Oct27 close. This is an observed following close, not a strong-reaction threshold, entry or result.',
            '114061.7 LP2 Sep29–30 reaches its full maximum on the second bar:764.0 penetration and47.9 return. Oct26–27 also peaks on the second bar:2311.6 penetration and0.4 return. The first event wick alone understates both complete patterns.',
        ],
        remaining_without_question=['No numeric definition of excellent entry, universal shallowLP threshold or combination weight is supplied by these sources.',
            'Native versus own role difference needs preserved context; this extractor does not decide causal ownership or native admission.',
            'Pattern geometry does not establish that the level had already been discovered/admitted before that pattern; independent formation clocks remain a separate prerequisite.',
            'No automatic level-quality label, preference reversal or future-profit inference follows from either two-date contrast.'],
        scope=dict(data_only=True,new_thresholds=0,selector_calls=0,discovery_calls=0,PN_calls=0,
                   candidate_edits=0,source_triage_edits=0,author_questions=0,entry_rule_changes=0,trade_or_profit_claims=0),
        source_hashes=HASHES,artifact_hashes={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
            for name in ('patterns.json','patterns.csv','primary_excerpts.json')})
    save('report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(CHECKS),failed=[k for k,v in CHECKS.items() if not v])))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
