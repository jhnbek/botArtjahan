"""Bounded, read-only evidence trace for the already accepted November contact.

This does not alter a detector, thresholds, active state, or author labels.
Cached event provenance and current pure contact predicates are inspected.
"""
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = T.parents[3]
C = T / 'author_reaction_priority_20261016/candidate'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
CURRENT = T / 'author_reaction_priority_20261016/result'
sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014')]
NAME = '_november_historical_contact_review'
spec = importlib.util.spec_from_file_location(NAME, C / '__init__.py', submodule_search_locations=[str(C)])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
d = importlib.import_module(NAME + '.engine.level_discovery')
s = importlib.import_module(NAME + '.engine.level_structure')
h = importlib.import_module(NAME + '.engine.level_history')
scale = importlib.import_module(NAME + '.author_scale')
from chop_context import separated_prebar


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def bind(path):
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def context(path, first, last, meaning):
    lines = path.read_text(encoding='utf-8').splitlines()
    return dict(**bind(path), lines=[first, last], exact_text='\n'.join(lines[first-1:last]), supported_meaning=meaning)


def identity(index, kind):
    b = bars[index]
    return {'local_index': index, 'global_index': index+offset, 'date_UTC': d.bar_time(b),
            'open_time_ms': b.open_time, 'actual_close_time_ms': b.open_time+86_400_000,
            'kind': kind, 'OHLC': {'open':b.open, 'high':b.high, 'low':b.low, 'close':b.close}}


raw = read(RAW)
asof = read(CURRENT / 'snapshot.json')['as_of_ms']
full = [d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in raw['bars']
        if r['open_time_ms']+86_400_000 <= asof]
bars, history = h.daily_level_history(full, interval='1d', as_of_ms=asof)
offset = history['start_index']
origin = next(i for i,b in enumerate(bars) if d.bar_time(b).startswith('2026-01-14'))
old = next(i for i,b in enumerate(bars) if d.bar_time(b).startswith('2025-11-13'))
price = bars[origin].high
atrs = s.atr_series(bars,14)
p = s.StructureParams()
preselection = read(CURRENT / 'preselection.json')
row = next(r for r in preselection if r['price'] == price and r['bsu_index'] == origin)
events = [e for e in row['automatic_origin_exclusions']
          if any(c['timestamp']==bars[old].open_time and c['kind']=='L' for c in e['suppressed_contacts'])]
constraints = tuple((c['timestamp'],c['kind'],c['price']) for e in events for c in e['suppressed_contacts'])
with_foreign = replace(p, automatic_origin_exclusions=constraints, automatic_origin_events=tuple(events))
prefix = bars[:origin]
cases = []
for label, target, params in [
    ('current_quoted_Jan14_price_without_foreign_mask',price,p),
    ('current_quoted_Jan14_price_with_current_foreign_mask',price,with_foreign),
    ('November_own_wick_without_foreign_mask_diagnostic_only',bars[old].low,p),
    ('November_own_wick_with_current_foreign_mask_diagnostic_only',bars[old].low,with_foreign),
]:
    cases.append({'case':label,'price':target,
        'contact':s.confirming_contact(prefix,old,target,'L',params,atrs),
        'foreign_excluded':s.confirmation_contact_is_excluded(prefix,old,target,'L',params,atrs),
        'own_wick_pierces':s.wick_is_piercing(prefix,old,target,'L',atrs[old],params,atrs),
        'prebar_did_not_cross':separated_prebar(prefix,old,target)})
feedback_path=ROOT/'_knowledge_base/user_level_feedback.jsonl'
feedback_lines=feedback_path.read_text(encoding='utf-8').splitlines()
feedback=[]
for line_number in (35,74,82,86,90,110):
    feedback.append({'line':line_number,'record':json.loads(feedback_lines[line_number-1])})
lecture=ROOT/'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md'
primary=[context(lecture,175,209,
    'A historical opposite-side wick can be close rather than exactly equal; current line may be corrected. This passage supplies no numerical mirror exception to the later 0.03% rule.'),
    context(lecture,511,527,
    'Foundation from the left and later confirmations are distinct. This is not permission to backdate a future exact quote.')]
checked_files=[RAW, CURRENT/'snapshot.json',CURRENT/'preselection.json',
    T/'author_97963_roles_20261015/author_instruction.json',
    T/'author_97963_roles_20261015/role_supervision.json',
    T/'remaining_BTC_origins_20261015/Jan14_origin_review.json',
    T/'PN_history_resume_20261016/origin_role_review/own_origin_diagnosis.json',
    C/'engine/level_discovery.py',C/'engine/level_structure.py',C/'author_scale.py',feedback_path,lecture]
checks=[
    {'name':'identities_exactly_match_author_supervision','passed':offset+old==387 and offset+origin==449 and price==97963.2 and bars[old].low==97931.0},
    {'name':'author_already_accepted_Nov13_and_both_Jan14_types','passed':read(T/'author_97963_roles_20261015/role_supervision.json')['confirmations'][0]['confirms_level'] is True},
    {'name':'removing_foreign_mask_alone_does_not_restore_contact','passed':cases[0]['contact'] is None},
    {'name':'geometry_threshold_not_silently_changed','passed':cases[0]['own_wick_pierces'] is True},
    {'name':'foreign_source_is_other_price_Oct10_101045_9','passed':len(events)==1 and events[0]['origin_price']==101045.9 and events[0]['role']=='chop'},
    {'name':'self_wick_probe_is_distinct_from_confirmation_of_requested_price','passed':cases[2]['contact'] is not None and cases[3]['contact'] is None},
    {'name':'historical_relation_not_known_before_Jan14_exact_quote','passed':bars[old].open_time < bars[origin].open_time},
]
report={
    'schema':'historical_mirror_contact_distinction_review_v1','recorded_UTC':datetime.now(timezone.utc).isoformat(),
    'scope':'Bounded read-only probes of current candidate and preserved primary author evidence; no full discovery rerun.',
    'origin':identity(origin,'H'),'historical_bar':identity(old,'L'), 'preceding_bar':identity(old-1,'L'),
    'quoted_level_price':price,'price_difference':price-bars[old].low,
    'geometric_penetration_percent':(price-bars[old].low)/price*100,
    'historical_bar_prior_author_ATR':atrs[old], 'current_contact_probes':cases,
    'foreign_source_events':events,
    'author_evidence':{'source':bind(feedback_path),'records':feedback,
        'latest_explicit_instruction':read(T/'author_97963_roles_20261015/author_instruction.json'),
        'interpretation':'Positive author annotation is settled. It remains an assessment target, not an automatic runtime exception.'},
    'primary_KB':primary,
    'causality_distinction':{
        'future_exact_quote':'Jan14 High 97963.2 did not exist as that exact observed foundation on Nov13. Comparing old extrema to it is retrospective relation discovery, not evidence that the Jan14 foundation was already tradable on Nov13.',
        'not_enough_to_accept':'A later quote alone does not justify discarding all older-event roles: other earlier levels did exist, and an old extreme can be an LP/chop wick relative to them. Actual Oct10 101045.9 foreign context must be independently reviewed.',
        'current_function':'confirming_contact combines ordinary same-price trading-event validity with historical price association. It excludes Nov13 even without foreign context because its own geometry crosses the later exact quote by >=0.03%.',
        'timing':'Any separate historical mirror relation is available no earlier than the later endpoint/its required confirmation, never on Nov13 solely from Jan14 evidence.'},
    'proposal':{
        'status':'separate_historical_relation_is_supported_as_a_concept_but_no_sufficient_general_acceptance_rule_is_proved',
        'safe_shape':['Preserve exact author mirror relation as positive supervision.',
            'Keep geometric piercing flag and trade-event classifier independent from any historical association.',
            'A future relational detector must identify independently valid endpoint roles and causally available pairing; its result must not automatically grant LP strength or origin status.',
            'Do not infer a universal mirror threshold from this one accepted contact; existing mirror ATR settings are engineering heuristics, not author instructions.',
            'Audit propagation of foreign chop to another price independently, without assuming old boundaries expire at every crossing; fixing it alone cannot complete Nov13.'],
        'not_implemented':['No 97931/97963.2 whitelist.','No threshold inflation or rounding to 0.03%.',
            'No restoration of unused legacy ATR penetration_limit function.','No future Jan14 price backdated to November.',
            'No whole-bar foreign role exemption.','No repeated question whether Nov13 is accepted.'],
        'next_engineering_task':'Define and validate historical mirror price association separately from ordinary touch strength; preserve preexisting LP guards and measured false positives across reviewed author relations before changing the detector.'},
    'checks':checks,'all_checks_passed':all(c['passed'] for c in checks),
    'automatic_Nov13_requirement_completed':False,'runtime_changed':False,'candidate_changed':False,
    'source_bindings':[bind(path) for path in checked_files]
}
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'checks':checks,'all_checks_passed':report['all_checks_passed'],
                  'geometry_percent':report['geometric_penetration_percent'],
                  'completed_detector_requirement':False},ensure_ascii=False,indent=2))
