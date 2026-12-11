"""Research a typed historical mirror relation across all saved raw candidates.

The accepted candidate is imported without edits. Outputs are observations only;
the old role evaluator, levels, scores, selector, PN graph, and trading model are
not modified. The target author record is consulted only after generic detection.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from historical_relation import historical_relation

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=T.parents[3]
C=T/'own_limit_scope_20261016/candidate'
RESULT=T/'own_limit_scope_20261016/result'
RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
Q=T/'level_chop_context_20261014'
sys.path[:0]=[str(ROOT),str(Q)]
NAME='_november_relation_readonly_engine'
spec=importlib.util.spec_from_file_location(NAME,C/'__init__.py',submodule_search_locations=[str(C)])
package=importlib.util.module_from_spec(spec)
sys.modules[NAME]=package
spec.loader.exec_module(package)
d=importlib.import_module(NAME+'.engine.level_discovery')
s=importlib.import_module(NAME+'.engine.level_structure')
h=importlib.import_module(NAME+'.engine.level_history')
from knowledge_bot.scenario_author_piercing import classify_level_piercing


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def binding(path):
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def source(path,start,end,meaning):
    lines=path.read_text(encoding='utf-8').splitlines()
    return dict(**binding(path),lines=[start,end],exact_context='\n'.join(lines[start-1:end]),supported_meaning=meaning)


def closed_params(params,end):
    events=tuple(e for e in params.automatic_origin_events if e['known_index']<end)
    constraints=tuple(sorted({(c['timestamp'],c['kind'],c['price']) for e in events for c in e['suppressed_contacts']}))
    pn=tuple(a for a in params.independent_confirmed_PN_origins if a['known_index']<end)
    return replace(params,automatic_origin_events=events,automatic_origin_exclusions=constraints,
                   independent_confirmed_PN_origins=pn)


def index(day):
    return next(i for i,b in enumerate(bars) if d.bar_time(b).startswith(day))


def bar_record(i):
    b=bars[i]
    return {'index':i,'global_index':i+offset,'date_UTC':d.bar_time(b),
            'OHLC':{'open':b.open,'high':b.high,'low':b.low,'close':b.close},
            'actual_close_ms':b.open_time+86_400_000,'prior_author_ATR':atrs[i]}


before={p.relative_to(C).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in C.rglob('*.py')}
raw=read(RAW)
snapshot=read(RESULT/'snapshot.json')
full=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in raw['bars']
      if r['open_time_ms']+86_400_000<=snapshot['as_of_ms']]
bars,history=h.daily_level_history(full,interval='1d',as_of_ms=snapshot['as_of_ms'])
offset=history['start_index']
lineage=read(RESULT/'historical_PN_context.json')
rows=read(RESULT/'preselection.json')
cap={}


class Captured(Exception):
    pass


def capture(b,preferred,params):
    cap['params']=params
    raise Captured()


original=d.discover_strong_levels
d.discover_strong_levels=capture
try:
    d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
except Captured:
    pass
finally:
    d.discover_strong_levels=original
p=cap['params']
atrs=s.atr_series(bars,p.atr_period)
proofs={}
eligibility=[]
for row in rows:
    i,price=row['bsu_index'],row['price']
    kind='H' if s.exact_price(bars[i].high,price) else 'L'
    proof=row.get('inflection_check') or {}
    known=proof.get('confirmation_index')
    admissible=(proof.get('status')=='confirmed' and type(known) is int and i<=known<len(bars)
                and s.exact_price(proof.get('price',-1),price))
    departure=None
    if admissible:
        cp=closed_params(p,known+1)
        contact=s.confirming_contact(bars[:known+1],i,price,kind,cp,atrs[:known+1])
        departure=s.ordinary_held_departure(bars[:known+1],i,price,kind,cp,atrs[:known+1])
        admissible=contact is not None and departure is not None and departure['known_index']<=known
    key=(i,kind,price)
    if admissible:
        proofs[key]={'origin_index':i,'kind':kind,'price':price,'status':'confirmed',
                     'known_index':known,'independent_of_this_relation':True,
                     'available_in_supplied_snapshot_index':len(bars)-1,
                     'availability_policy':'current_closed_asof_no_earliest_claim',
                     'ordinary_departure_validated':True,'ordinary_departure':departure,
                     'source':'unchanged_preexisting_native_own_inflection_proof',
                     'native_proof':proof}
    eligibility.append({'index':i,'kind':kind,'price':price,'date_UTC':d.bar_time(bars[i]),
                        'eligible_later_foundation':admissible,
                        'scope':'native_own_inflection_with_ordinary_departure_only',
                        'reason':None if admissible else 'no_independent_native_own_inflection_and_departure_in_this_route'})
prior_foundations=[{'price':x['price'],'kind':x['kind'],'origin_index':x['origin_index'],
                   'known_index':x['known_index'],'source':x['source']} for x in proofs.values()]
prior_foundations += [{'price':x['price'],'kind':x['kind'],'origin_index':x['index']-offset,
                      'known_index':x['known_index']-offset,'source':'saved_full_history_retained_PN_subset'}
                     for x in lineage['full_history_resolution']['retained_origins']]
observations=[]
refusal_counts={}
for (i,kind,price),proof in proofs.items():
    for old in range(i):
        result=historical_relation(bars,old,i,kind,foundation=proof,atrs=atrs,params=p,
            foreign_events=p.automatic_origin_events,prior_foundations=prior_foundations,
            classify_piercing=classify_level_piercing,min_separation_bars=d.DiscoveryParams().paranormal_lookback,
            prehistory=full[:offset])
        if result['accepted_relation']:
            result['old_date_UTC']=d.bar_time(bars[old])
            result['origin_date_UTC']=d.bar_time(bars[i])
            result['known_UTC']=datetime.fromtimestamp(result['known_at_ms']/1000,timezone.utc).isoformat()
            result['ordinary_contact_at_later_quote']=s.confirming_contact(bars[:proof['known_index']+1],old,price,
                'L' if kind=='H' else 'H',closed_params(p,proof['known_index']+1),atrs[:proof['known_index']+1])
            result['author_status']='unassessed_observation_not_new_author_label'
            observations.append(result)
        else:
            refusal_counts[result['reason']]=refusal_counts.get(result['reason'],0)+1
write('eligibility_all_candidates.json',eligibility)
write('relations.json',observations)
write('foundation_proofs.json',list(proofs.values()))
old=index('2025-11-13'); later=index('2026-01-14'); price=bars[later].high
proof=proofs[(later,'H',price)]


def target_call(end=None,events=None,foundations=None,foundation=None,used_bars=None,prehistory=None):
    end=len(bars) if end is None else end
    return historical_relation((bars if used_bars is None else used_bars)[:end],old,later,'H',
        foundation=proof if foundation is None else foundation,atrs=atrs[:end],params=p,
        foreign_events=p.automatic_origin_events if events is None else events,
        prior_foundations=prior_foundations if foundations is None else foundations,
        classify_piercing=classify_level_piercing,min_separation_bars=d.DiscoveryParams().paranormal_lookback,
        prehistory=full[:offset] if prehistory is None else prehistory)


target=target_call()
prefixes=[{'closed_count':n,'result':target_call(end=n)} for n in
          [later,later+1,proof['known_index'],proof['known_index']+1,len(bars)-1,len(bars)]]
source_events=[e for e in p.automatic_origin_events if any(c['index']==old and c['kind']=='L' for c in e['suppressed_contacts'])]
negative=[]
foreign_lp=deepcopy(source_events[0]);foreign_lp['role']='false_breakout'
negative.append({'name':'actual_foreign_LP_cannot_gain_relation','result':target_call(events=[foreign_lp])})
near_chop=deepcopy(source_events[0]);near_chop['origin_price']=price
negative.append({'name':'same_quote_chop_stays_excluded','result':target_call(events=[near_chop])})
returning_chop=deepcopy(source_events[0]);returning_chop['origin_price']=bars[old].close-1
negative.append({'name':'far_chop_returning_inside_not_rehabilitated','result':target_call(events=[returning_chop])})
negative.append({'name':'known_nearby_foundation_requires_role_resolution','result':target_call(foundations=[
    {'price':price+1,'kind':'H','origin_index':old-10,'known_index':old-5,'source':'synthetic_guard_case'}])})
changed=deepcopy(bars)
prior_bar=changed[old-20]
changed[old-20]=d.Bar(prior_bar.open_time,min(prior_bar.open,price),price,
                    min(prior_bar.low,price),min(prior_bar.close,price),prior_bar.volume)
negative.append({'name':'prior_exact_quote_is_not_assumed_absent','result':target_call(used_bars=changed)})
prebar=full[0]
old_exact=d.Bar(prebar.open_time,min(prebar.open,price),price,min(prebar.low,price),min(prebar.close,price),prebar.volume)
negative.append({'name':'prewindow_exact_quote_stays_guarded','result':target_call(prehistory=[old_exact])})
badproof={**proof,'independent_of_this_relation':False}
negative.append({'name':'circular_foundation_proof_rejected','result':target_call(foundation=badproof)})
june=index('2025-06-16'); september=index('2025-09-27')
naive_gap=abs(bars[june].high-bars[september].low)
counterexample={'first':bar_record(june),'second':bar_record(september),
    'gap':naive_gap,'existing_precision_limit':p.mirror_pair_precision_atr*min(atrs[june],atrs[september]),
    'raw_price_alignment_passes':naive_gap<=p.mirror_pair_precision_atr*min(atrs[june],atrs[september]),
    'later_independent_native_own_foundation_present':any(key[0]==september and key[1]=='L' for key in proofs),
    'relation_was_emitted':any(x['old_index']==june and x['origin_index']==september for x in observations),
    'source_author_rejection':'user_level_feedback.jsonl:50 June16 inflection/channel scope; line200 Sep27 weak local/channel scope. Latest author June16 vsAug29 comparison retained separately.',
    'reason_for_control':'Two close opposite wicks do not by themselves supply the independently proved later origin required by this narrow research route.'}
native_before=d.inflection_anchors(full[:offset+old+1],d.DiscoveryParams())
near_native=[{'index':i,'kind':kind,**v} for (i,kind),v in native_before.items()
             if abs(v['price']-price)<=s.StructureParams().touch_price_fraction*price]
near_PN=[x for x in lineage['retained_origins'] if x['known_index']<old and abs(x['price']-price)<=p.touch_price_fraction*price]
nov_own=s.ordinary_held_departure(bars,old,bars[old].low,'L',s.StructureParams(),atrs)
reviewed=read(T/'author_97963_roles_20261015/role_supervision.json')
actual_prefix_dir=T/'own_limit_scope_20261016/prefix_mirror_foundation'
actual_prefix_snapshot=read(actual_prefix_dir/'snapshot.json')
actual_prefix_rows=read(actual_prefix_dir/'preselection.json')
actual_full=[b for b in full if b.open_time+86_400_000<=actual_prefix_snapshot['as_of_ms']]
actual_bars,actual_history=h.daily_level_history(actual_full,interval='1d',as_of_ms=actual_prefix_snapshot['as_of_ms'])
actual_old=next(i for i,b in enumerate(actual_bars) if b.open_time==bars[old].open_time)
actual_later=next(i for i,b in enumerate(actual_bars) if b.open_time==bars[later].open_time)
actual_matching=[r for r in actual_prefix_rows if s.exact_price(r['price'],price)]
if actual_matching:
    raise AssertionError('Actual prefix changed: reevaluate rather than retain old absence finding')
actual_refusal=historical_relation(actual_bars,actual_old,actual_later,'H',foundation={},
    atrs=s.atr_series(actual_bars,14),params=s.StructureParams(),foreign_events=(),prior_foundations=(),
    classify_piercing=classify_level_piercing,min_separation_bars=d.DiscoveryParams().paranormal_lookback,
    prehistory=actual_full[:actual_history['start_index']])
actual_check={'as_of_ms':actual_prefix_snapshot['as_of_ms'],'closed_count':len(actual_full),
    'raw_candidate_count':len(actual_prefix_rows),'matching_origin_count':len(actual_matching),
    'relation_result':actual_refusal,
    'full_engine_prefix_recomputed_by_root':True,
    'absence_is_not_geometric_rejection':'No later independently admitted foundation was supplied, so the pure guard rejects before it can use any contact/role parameters.',
    'constituent_native_confirmation_is_not_actual_candidate_availability':True,
    'source_bindings':[binding(actual_prefix_dir/n) for n in ['snapshot.json','preselection.json','historical_PN_context.json','summary.json']]}
write('actual_prefix_check.json',actual_check)
checks=[
    {'name':'all_raw_candidates_assessed_for_later_eligibility','passed':len(eligibility)==len(rows)==598},
    {'name':'Nov13_not_manufactured_as_PN','passed':not d.is_paranormal(bars,old,atrs[old],d.DiscoveryParams())},
    {'name':'Nov13_not_manufactured_as_independent_held_departure','passed':nov_own is None},
    {'name':'target_relation_detected_without_author_input','passed':target['accepted_relation']},
    {'name':'target_quoted_price_piercing_flag_preserved','passed':target.get('old_geometric_piercing_at_later_quote',{}).get('breakout_confirmed') is True},
    {'name':'target_ordinary_confirmation_still_false','passed':s.confirming_contact(bars,old,price,'L',p,atrs) is None},
    {'name':'no_backdated_relation_before_actual_supplied_snapshot_availability','passed':not any(x['result']['accepted_relation'] for x in prefixes[:-1])},
    {'name':'current_observed_prefix_matches_final_relation','passed':prefixes[-1]['result']==target},
    {'name':'actual_Jan20_candidate_absence_blocks_relation','passed':not actual_matching and not actual_refusal['accepted_relation']},
    {'name':'negative_guard_cases_rejected','passed':not any(x['result']['accepted_relation'] for x in negative)},
    {'name':'rejected_close_wick_pair_not_silently_promoted','passed':not counterexample['relation_was_emitted']},
    {'name':'all_relations_observation_only','passed':all(x['strength_bonus']==0 and not x['entry_or_selection_changed'] and not x['foundation_or_PN_admission_changed'] for x in observations)},
    {'name':'candidate_source_unchanged','passed':before=={x.relative_to(C).as_posix():hashlib.sha256(x.read_bytes()).hexdigest() for x in C.rglob('*.py')}},
]
lecture=ROOT/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md'
report={
    'schema':'historical_mirror_relation_prototype_v1','recorded_UTC':datetime.now(timezone.utc).isoformat(),
    'scope':'Independent observation-only module; no candidate integration, no ordinary-confirmation or score replacement.',
    'primary_KB':[source(lecture,39,57,'Two opposing historical contacts can form a mirror with a small price difference.'),
                  source(lecture,75,99,'The earlier bar may initially be just a wick; it need not already be a standalone strong origin. The mirror appears only with the opposite later contact.'),
                  source(lecture,117,133,'Closer prices strengthen mirror evidence; the quoted example is not a universal numerical tolerance.')],
    'latest_author_limits':['The later author rule prohibits positive LP strength; older surrounding lecture statements that LP strengthens a line are not reinstated.',
        'The price-piercing threshold remains 0.03%. Relation precision is an existing separate engineering heuristic, not a replacement threshold.'],
    'Nov13_facts':{'bar':bar_record(old),'next_bar':bar_record(old+1),
        'range_ATR':(bars[old].high-bars[old].low)/atrs[old],
        'body_ATR':abs(bars[old].open-bars[old].close)/atrs[old],
        'PN':d.is_paranormal(bars,old,atrs[old],d.DiscoveryParams()),
        'own_ordinary_departure_at_own_wick_without_foreign_mask':nov_own,
        'next_close_below_own_wick':bars[old+1].close<bars[old].low,
        'own_next_day_high_rebound_ATR':(bars[old+1].high-bars[old].low)/atrs[old],
        'nearby_native_anchors_recomputed_through_Nov13':near_native,
        'nearby_current_retained_PN_known_by_Nov13':near_PN,
        'historical_origin_coverage':'Bounded native + currently retained PN subset, not proof that no other old level existed. Nearby unresolved origins must block any future positive-strength route.',
        'foreign_events':source_events},
    'target_relation':target,'target_later_independent_proof':proof,
    'target_author_supervision':reviewed,
    'typed_assessment':{'author_historical_mirror_association_detected':target['accepted_relation'],
        'ordinary_contact_at_Jan14_quote':False,'old_author_roles_evaluator_changed':False,
        'all_previous_role_tests_now_pass':False,
        'interpretation':'New relation preserves a historical price association without representing Nov13 as an ordinary same-price contact or giving it strength. It cannot be substituted into the old ordinary-contact test.'},
    'coverage':{'raw_candidates':len(rows),'eligible_later_native_origins':len(proofs),
                'relations_emitted':len(observations),'distinct_later_origins':len({x['origin_index'] for x in observations}),
                'refusal_counts':refusal_counts,
                'unreviewed_relations_remain_unknown':True},
    'prefix_checks':prefixes,
    'prefix_checks_scope':'Pure relation checks conservatively gated by current full-snapshot availability. Separately, a real earlier complete-engine prefix found the quoted origin absent and rejected its relation.',
    'constituent_foundation_confirmation_UTC':datetime.fromtimestamp(target['constituent_foundation_known_at_ms']/1000,timezone.utc).isoformat() if target['accepted_relation'] else None,
    'observed_at_closed_asof_UTC':datetime.fromtimestamp(target['known_at_ms']/1000,timezone.utc).isoformat() if target['accepted_relation'] else None,
    'actual_full_engine_first_availability_known':False,
    'actual_prefix_check':actual_check,
    'negative_guards':negative,'close_wick_counterexample':counterexample,
    'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),
    'recommendation':{'safe_now':'Publish the typed historical association as an auditable observation alongside unchanged ordinary-contact false and geometric piercing true. Do not award strength, PN admission, or entry permission.',
        'not_yet_safe':'Replacing all historical contacts by this relation, broadening to unproved later origins, or connecting it to selection/scoring without independent validation.',
        'why_first_foundation_route_rejected':'Nov13 has neither PN status nor own held departure. Primary lesson explicitly permits the earlier mirror endpoint to have been merely a wick, so requiring independent strength at both endpoints would contradict that source.',
        'causal_limit':'The saved constituent confirmation is Jan20 00 UTC, but the actual complete-engine prefix then has no 97963.2 candidate. Therefore the exported relation uses the current closed-asof availability only. Its actual first appearance is unknown; it is not backdated to January or November.',
        'scope_limit':'Current prototype is restricted to native later own-inflection proof. Other valid level types are outside this bounded route, not labelled invalid.'},
    'source_bindings':[binding(x) for x in [RAW,RESULT/'preselection.json',RESULT/'snapshot.json',RESULT/'historical_PN_context.json',
        T/'author_97963_roles_20261015/role_supervision.json',T/'remaining_roles_resume_20261016/november_review/review.json',
        ROOT/'_knowledge_base/user_level_feedback.jsonl',lecture,C/'engine/level_discovery.py',C/'engine/level_structure.py',
        OUT/'historical_relation.py',OUT/'research.py']],
    'earlier_version_archive':{'directory':'before_causal_availability_correction',
        'status':'superseded_observation_availability_not_for_runtime_or_backtest',
        'reason':'Pure checks reused a final-snapshot constituent confirmation date as if it were whole-candidate availability. The real Jan20 prefix disproved that inference.'},
    'candidate_edited':False,'runtime_edited':False,'full_discovery_rerun':False}
write('review.json',report)
print(json.dumps({'checks':checks,'coverage':report['coverage'],'target_relation':target['accepted_relation'],
                  'nov_PN':report['Nov13_facts']['PN'],'ordinary_contact':False,
                  'all_checks_passed':report['all_checks_passed']},ensure_ascii=False,indent=2))
