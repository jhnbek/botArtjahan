"""Diagnostic isolation of one foreign chop association, not a new rule.

The candidate is loaded without edits. Current structural parameters are
captured just before strong-level enumeration; the normal PN context is cached.
Only this folder receives output. Author facts are for assessment, not inference.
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

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=T.parents[3]
C=T/'author_reaction_priority_20261016/candidate'
CURRENT=T/'author_reaction_priority_20261016/result'
RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
Q=T/'level_chop_context_20261014'
sys.path[:0]=[str(ROOT),str(Q)]
NAME='_june_independent_foundation_review'
spec=importlib.util.spec_from_file_location(NAME,C/'__init__.py',submodule_search_locations=[str(C)])
module=importlib.util.module_from_spec(spec)
sys.modules[NAME]=module
spec.loader.exec_module(module)
d=importlib.import_module(NAME+'.engine.level_discovery')
s=importlib.import_module(NAME+'.engine.level_structure')
h=importlib.import_module(NAME+'.engine.level_history')
from knowledge_bot.scenario_author_piercing import classify_level_piercing
from chop_context import continues_crossing


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def bind(path):
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def ix(day):
    return next(i for i,b in enumerate(bars) if d.bar_time(b).startswith(day))


def identity(i,kind):
    b=bars[i]
    return {'index':i,'global_index':i+offset,'date_UTC':d.bar_time(b),
            'open_time_ms':b.open_time,'actual_close_time_ms':b.open_time+86_400_000,
            'kind':kind,'OHLC':{'open':b.open,'high':b.high,'low':b.low,'close':b.close}}


def known_params(params,end):
    events=tuple(e for e in params.automatic_origin_events if e['known_index']<end)
    constraints=tuple(sorted({(c['timestamp'],c['kind'],c['price']) for e in events for c in e['suppressed_contacts']}))
    # No author exclusions are removed; their timestamp scoping remains native.
    pn=tuple(x for x in params.independent_confirmed_PN_origins if x['known_index']<end)
    return replace(params,automatic_origin_events=events,automatic_origin_exclusions=constraints,
                   independent_confirmed_PN_origins=pn)


raw=read(RAW)
asof=read(CURRENT/'snapshot.json')['as_of_ms']
full=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.)
      for r in raw['bars'] if r['open_time_ms']+86_400_000<=asof]
bars,history=h.daily_level_history(full,interval='1d',as_of_ms=asof)
offset=history['start_index']
lineage=read(CURRENT/'historical_PN_context.json')
captured={}


class Captured(Exception):
    pass


def capture(b,preferred,params):
    captured['params']=params
    captured['preferred']=preferred
    raise Captured()


original=d.discover_strong_levels
d.discover_strong_levels=capture
try:
    d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
except Captured:
    pass
finally:
    d.discover_strong_levels=original
p=captured['params']
atrs=s.atr_series(bars,p.atr_period)
seed=ix('2026-06-05')
confirm=ix('2026-06-24')
price=bars[seed].low
target=(bars[seed].open_time,'L',price)
sources=[e for e in p.automatic_origin_events
         if any((c['timestamp'],c['kind'],c['price'])==target for c in e['suppressed_contacts'])]
target_sources=[e for e in sources if e['role']=='chop' and e['origin_price']==63833.0]
if len(target_sources)!=1 or len(sources)!=1:
    raise AssertionError('Scope changed: expected exactly one June5 foreign chop association')
source=target_sources[0]
variant_events=[]
for event in p.automatic_origin_events:
    if event is source:
        event=deepcopy(event)
        event['suppressed_contacts']=[c for c in event['suppressed_contacts']
                                      if (c['timestamp'],c['kind'],c['price'])!=target]
        if not event['suppressed_contacts']:
            continue
    variant_events.append(event)
q=replace(p,automatic_origin_events=tuple(variant_events),
          automatic_origin_exclusions=tuple(c for c in p.automatic_origin_exclusions if c!=target))
confirmation_target=(bars[confirm].open_time,'L',bars[confirm].low)
confirmation_sources=[e for e in q.automatic_origin_events
    if any((c['timestamp'],c['kind'],c['price'])==confirmation_target for c in e['suppressed_contacts'])]
if len(confirmation_sources)!=1 or confirmation_sources[0]['role']!='chop' or confirmation_sources[0]['origin_price']!=62250.0:
    raise AssertionError('Scope changed: expected the separate June24 foreign chop association')
confirmation_source=confirmation_sources[0]
both_events=tuple(e for e in q.automatic_origin_events if e is not confirmation_source)
both=replace(q,automatic_origin_events=both_events,
             automatic_origin_exclusions=tuple(c for c in q.automatic_origin_exclusions if c!=confirmation_target))
profiles={}
contacts={}
prefix_trace=[]
for label,params in [('current',p),('one_association_removed_diagnostic',q),
                     ('two_associations_removed_diagnostic',both)]:
    profiles[label]=s.level_profile(bars,price,seed,'L',params,atrs)
    contacts[label]={d.bar_time(bars[i]):s.confirming_contact(bars,i,price,'L',params,atrs)
                     for i in [seed,confirm,ix('2026-06-25'),ix('2026-06-30')]}
    for end in range(seed+1,ix('2026-07-02')+2):
        cp=known_params(params,end)
        profile=s.level_profile(bars[:end],price,seed,'L',cp,atrs[:end])
        dep=s.ordinary_held_departure(bars[:end],seed,price,'L',cp,atrs[:end])
        prefix_trace.append({'variant':label,'closed_count':end,
            'last_closed_date':d.bar_time(bars[end-1]),'known_at_ms':bars[end-1].open_time+86_400_000,
            'origin_contact':s.confirming_contact(bars[:end],seed,price,'L',cp,atrs[:end]),
            'ordinary_departure':dep,'contact_count':profile['contact_count'],
            'strong':profile['strong'],'basis_tags':profile['basis_tags'],
            'qualified_index':profile['qualified_index'],'qualified_time':profile['qualified_time'],
            'rejection_reasons':profile['rejection_reasons'],
            'confirming_events':[{'index':e['index'],'kind':e['kind'],'price':e['price'],'role':e['role'],
                'known_index':e['known_index'],'reaction_confirmed_index':e['reaction_confirmed_index']}
                for e in profile['events'] if e['confirms_level']]})
write('profiles.json',profiles)
write('prefix_trace.json',prefix_trace)
controls=[]
for day,target_price,kind in [('2026-06-24',price,'L'),('2026-06-30',price,'L'),
                            ('2026-07-01',price,'L'),('2026-06-25',58042.6,'L'),
                            ('2025-11-13',97963.2,'L')]:
    i=ix(day)
    left=s.confirming_contact(bars,i,target_price,kind,p,atrs)
    right=s.confirming_contact(bars,i,target_price,kind,q,atrs)
    third=s.confirming_contact(bars,i,target_price,kind,both,atrs)
    controls.append({'date':day,'price':target_price,'kind':kind,
                     'current':left,'diagnostic':right,'unchanged':left==right,
                     'two_associations_diagnostic':third,'two_associations_unchanged':left==third})
before=profiles['current']; after=profiles['one_association_removed_diagnostic']
first=lambda variant,key:next((x for x in prefix_trace if x['variant']==variant and x[key]),None)
author_path=ROOT/'_knowledge_base/manual_reviews/channel_review_20260922/review.json'
author=read(author_path)['cases'][2]
structured_path=ROOT/'_knowledge_base/manual_reviews/user_corrections_20260924/review.json'
structured=next(x for x in read(structured_path)['levels'] if x['price_approx']==59081)
kbpath=ROOT/'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md'
kblines=kbpath.read_text(encoding='utf-8').splitlines()
checks=[
    {'name':'exact_author_seed_and_confirmation','passed':price==59081.4 and bars[confirm].low==59065.8},
    {'name':'removed_exactly_one_constraint','passed':set(p.automatic_origin_exclusions)-set(q.automatic_origin_exclusions)=={target}},
    {'name':'all_other_events_unchanged','passed':len(p.automatic_origin_events)-len(q.automatic_origin_events)==1 and all(e in p.automatic_origin_events for e in q.automatic_origin_events)},
    {'name':'manual_exclusions_unchanged','passed':p.excluded_contacts==q.excluded_contacts},
    {'name':'other_contact_controls_unchanged','passed':all(x['unchanged'] for x in controls)},
    {'name':'foreign_boundary_not_retired','passed':source['origin_price']==63833.0 and any(e['origin_price']==63833.0 for e in q.automatic_origin_events)},
    {'name':'June24_same_price_geometry_is_luft','passed':classify_level_piercing(price,bars[confirm].low,'short')['luft_confirmed']},
    {'name':'June30_July1_chop_not_recast_as_LP2','passed':all(continues_crossing(bars,ix(day),price) for day in ['2026-06-30','2026-07-01'])},
    {'name':'second_diagnostic_removes_only_confirmation_association','passed':set(p.automatic_origin_exclusions)-set(both.automatic_origin_exclusions)=={target,confirmation_target}},
    {'name':'second_diagnostic_changes_only_target_confirmation_in_controls','passed':all(x['two_associations_unchanged'] for x in controls if x['date']!='2026-06-24')},
    {'name':'separate_foreign_chop_parents_remain_present','passed':all(any(e['origin_price']==price for e in both.automatic_origin_events) for price in [63833.0,62250.0])},
]
report={
    'schema':'independent_limit_foundation_foreign_chop_diagnostic_v1',
    'recorded_UTC':datetime.now(timezone.utc).isoformat(),
    'scope':'Single association ablation, followed by a separate two-association diagnostic after discovering a second foreign chop on the author confirmation. Pure structure probes; no scanner, lineage, candidate, selection, runtime, or state edits. Not a universal chop exemption.',
    'seed':identity(seed,'L'),'confirmation':identity(confirm,'L'),
    'foreign_source_event':source,'foreign_gap_percent':(source['origin_price']-price)/source['origin_price']*100,
    'separate_confirmation_foreign_event':confirmation_source,
    'author_fact':{'binding':bind(author_path),'json_pointer':'/cases/2','record':author},
    'additional_preserved_summary':{'binding':bind(structured_path),'record':structured},
    'primary_context':{'binding':bind(kbpath),'lines':[511,527],'text':'\n'.join(kblines[510:527]),
        'meaning':'Keep the original foundation distinct from later confirmation; this does not grant a new generic foreign-chop exemption.'},
    'current_vs_diagnostic':{label:{k:value[k] for k in ['contact_count','precise_contact_count','exact_price_indices','basis_tags','strong','rejection_reasons','qualified_index','qualified_time','strong_reaction_count','strength_score','chopping_runs']}
                             for label,value in profiles.items()},
    'contact_probes':contacts,'first_current_strong_prefix':first('current','strong'),
    'first_diagnostic_strong_prefix':first('one_association_removed_diagnostic','strong'),
    'first_diagnostic_ordinary_departure':first('one_association_removed_diagnostic','ordinary_departure'),
    'first_both_diagnostic_strong_prefix':first('two_associations_removed_diagnostic','strong'),
    'own_origin_observations':{
        'prior_author_ATR':atrs[seed],
        'range_ATR':(bars[seed].high-bars[seed].low)/atrs[seed],
        'PN_by_current_rule':d.is_paranormal(bars,seed,atrs[seed],d.DiscoveryParams()),
        'strong_move_into_by_current_heuristic':d.strong_move_into(bars,seed,'L',atrs[seed],d.DiscoveryParams()),
        'new_origin_closes_beyond_foreign_parent':bars[seed].close < source['origin_price'],
        'confirmation_closes_beyond_its_foreign_parent':bars[confirm].close < confirmation_source['origin_price'],
        'origin_close_above_own_level':bars[seed].close > price,
        'confirmation_close_above_own_level':bars[confirm].close > price},
    'negative_controls':controls,'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),
    'source_bindings':[bind(x) for x in [RAW,CURRENT/'historical_PN_context.json',CURRENT/'snapshot.json',
        C/'engine/level_discovery.py',C/'engine/level_structure.py',Q/'historical_protection.py',author_path,structured_path,kbpath]],
    'candidate_changed':False,'production_promoted':False,'full_discovery_run':False,
    'conclusion':{
        'automatic_requirement_completed':False,
        'result':'Independent 59081.4 limit structure exists in the diagnostic: own origin June5, ordinary departure after June7 close, own-side ordinary confirmation June24. It is hidden by two distinct foreign chop associations. Removing only the first cannot restore the limit level.',
        'earliest_diagnostic_limit_known_UTC':'2026-06-25T00:00:00Z',
        'role_limit':'This supports the preserved weaker limit role. It does not prove final inflection, final selection, or preference over 58042.6.',
        'safe_general_shape':['Retain historical boundary 63833 and its chop event. Do not retire the boundary after crossing.',
            'Separate the role at the foreign price from a later-established independent foundation at the actual wick.',
            'Require ordinary evidence specific to the proposed own price and its availability time, including an independently held departure and later valid same-side confirmation under unchanged own-piercing rules.',
            'Keep foreign LP1/LP2 origin and strength exclusions; this diagnostic isolates chop observations whose bars closed through their foreign lines.',
            'Keep the new foundation date separate from the later confirmation date; do not backdate the confirmed limit to June5.',
            'Apply any future override only within independently justified own-role evaluation, never remove the two foreign events globally or turn all their participants into level contacts.'],
        'forbidden_shortcuts':['No exact price/date whitelist from this probe.',
            'No new universal 5% or 7% foreign-distance threshold.',
            'No universal chop exemption or automatic final-inflection label.',
            'No credit for June30/July1 as a two-bar false breakout; it remains chop.',
            'No assumption that a passing own level_profile guarantees selection against stronger nearby levels.'],
        'remaining_validation':'A generic own-foundation consumer needs full candidate/selection replay and negative examples of real LP tails and internal channel bars. The scoped diagnostic is evidence for designing that consumer, not an accepted detector patch.'},
    'limitations':['Daily prefixes reuse the saved final PN graph filtered by each event known_index. They are not independent reruns of the complete temporal PN solver.',
        'The existing reaction and profile thresholds are engineering heuristics; none was changed or promoted to an author numerical rule.',
        'The two removed associations are explicit diagnostic interventions scoped to the assessed price, not learned general behavior.',
        'No full level discovery or final neighbor selection was rerun.']}
write('review.json',report)
print(json.dumps({k:report[k] for k in ['current_vs_diagnostic','first_diagnostic_strong_prefix','first_diagnostic_ordinary_departure','first_both_diagnostic_strong_prefix','checks','all_checks_passed']},ensure_ascii=False,indent=2))
