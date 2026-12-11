"""Independent narrow relation controls; no native selector or PN recomputation."""
from pathlib import Path
from types import SimpleNamespace as NS
import copy
import hashlib
import importlib.util
import json

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=OUT.parents[5]
BASE=T/'author_neighbor_chop_20261029'
checks={};bindings={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8'))
def mod(name,p):
    spec=importlib.util.spec_from_file_location(name,bind(p));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def ck(k,v):checks[k]=bool(v)
helper=mod('independent_enclosed_helper',STAGE/'candidate/engine/enclosed_local_selection.py')
history=mod('independent_enclosed_history',STAGE/'candidate/engine/level_history.py')

def fixture():
    bars=[NS(open=21.,high=26.,low=19.,close=22.,open_time=i*86400000) for i in range(14)]
    bars[3]=NS(open=9.,high=30.,low=8.,close=25.,open_time=3*86400000)
    for i in [5,6]:bars[i]=NS(open=31.,high=32.,low=20.,close=25.,open_time=i*86400000)
    def event(i,k,p,role='touch',known=None):
        return dict(index=i,kind=k,price=p,role=role,known_index=i if known is None else known,
                    indices=[i],confirms_level=role=='touch',entry_context_only=False)
    other=NS(price=10.,bsu_index=0,structure={'kind':'H','events':[event(2,'H',10.),event(8,'L',10.)]},
             higher_timeframe_confirmed=False,inflection_check={'status':'confirmed','confirmation_index':1})
    parent=NS(price=30.,bsu_index=3,structure={'kind':'H','events':[event(5,'L',20.,'chop'),event(6,'H',32.,'chop')]},
              higher_timeframe_confirmed=False,inflection_check={})
    child=NS(price=20.,bsu_index=5,structure={'kind':'L','events':[]},higher_timeframe_confirmed=False,inflection_check={})
    records={p:dict(decision='kept',reasons=[],origin_evidence={'valid':True},confirmed_inflection=False) for p in [10.,20.,30.]}
    records[10.]['confirmed_inflection']=True
    records[30.]['origin_evidence'].update(confirmed_PN_research_route=True,PN_route_known_index=7)
    records[20.].update(reaction_episodes=[dict(index=5,end_index=6,best={'known_index':6})],
                       independent_held_limit_basis={'indices':[5,10,11],'known_index':11})
    return dict(bars=bars,child=child,lower=other,upper=parent,records=records)

def run(f):return helper.enclosed_local_relation(**f)
f=fixture();before=copy.deepcopy(f);positive=run(f)
ck('complete_structural_fixture_matches',positive is not None)
ck('input_immutable',f==before)
ck('current_availability_not_backdated',positive['known_index']==13 and positive['geometry_known_index']==11
   and positive['historical_selection_at_geometry_time_claimed'] is False)

mutations=[
 ('one_side_missing_working',lambda f:f['records'][10.].update(decision='rejected')),
 ('one_side_not_older',lambda f:setattr(f['lower'],'bsu_index',4)),
 ('second_boundary_without_strong_proof',lambda f:f['records'][10.].update(confirmed_inflection=False)),
 ('second_boundary_proof_at_PN_not_before',lambda f:f['lower'].inflection_check.update(confirmation_index=3)),
 ('PN_not_confirmed',lambda f:f['records'][30.]['origin_evidence'].update(confirmed_PN_research_route=False)),
 ('future_PN_proof',lambda f:f['records'][30.]['origin_evidence'].update(PN_route_known_index=14)),
 ('PN_proof_before_origin',lambda f:f['records'][30.]['origin_evidence'].update(PN_route_known_index=2)),
 ('PN_wick_cross_without_body_cross',lambda f:setattr(f['bars'][3],'open',11.)),
 ('PN_wrong_extreme_identity',lambda f:setattr(f['bars'][3],'high',31.)),
 ('missing_prior_contact',lambda f:f['lower'].structure['events'].pop(0)),
 ('prior_contact_is_LP',lambda f:f['lower'].structure['events'][0].update(role='false_breakout',entry_context_only=True)),
 ('prior_contact_future_at_transition',lambda f:f['lower'].structure['events'][0].update(known_index=3)),
 ('prior_contact_foreign',lambda f:f['lower'].structure['events'][0].update(context_source='foreign')),
 ('missing_opposite_contact',lambda f:f['lower'].structure['events'].pop(1)),
 ('later_contact_same_kind',lambda f:f['lower'].structure['events'][1].update(kind='H')),
 ('later_contact_not_after_child',lambda f:f['lower'].structure['events'][1].update(index=5)),
 ('later_contact_future',lambda f:f['lower'].structure['events'][1].update(known_index=14)),
 ('later_contact_foreign',lambda f:f['lower'].structure['events'][1].update(context_source='foreign')),
 ('later_contact_entry_only',lambda f:f['lower'].structure['events'][1].update(entry_context_only=True)),
 ('same_bar_wrong_wick_not_exact_child',lambda f:f['upper'].structure['events'][0].update(kind='H')),
 ('same_bar_wrong_price_not_exact_child',lambda f:f['upper'].structure['events'][0].update(price=20.1)),
 ('origin_role_is_LP',lambda f:f['upper'].structure['events'][0].update(role='false_breakout',entry_context_only=True)),
 ('origin_chop_is_foreign',lambda f:f['upper'].structure['events'][0].update(context_source='foreign')),
 ('one_physical_reaction_bar_without_own_chop',lambda f:f['upper'].structure['events'].pop(1)),
 ('one_physical_chop_bar_has_future_clock',lambda f:f['upper'].structure['events'][1].update(known_index=14)),
 ('one_physical_chop_bar_is_foreign',lambda f:f['upper'].structure['events'][1].update(context_source='foreign')),
 ('one_physical_bar_does_not_straddle_parent',lambda f:setattr(f['bars'][6],'high',29.)),
 ('future_reaction_proof',lambda f:f['records'][20.]['reaction_episodes'][0]['best'].update(known_index=14)),
 ('actual_reaction_end_after_known',lambda f:f['records'][20.]['reaction_episodes'][0]['best'].update(known_index=5)),
 ('no_reactions_not_vacuous_proof',lambda f:f['records'][20.].update(reaction_episodes=[])),
 ('later_independent_departure_reopens',lambda f:f['records'][20.]['reaction_episodes'].append(dict(index=10,end_index=11,best={'known_index':11}))),
 ('late_held_contact_outside_enclosure',lambda f:setattr(f['bars'][11],'high',31.)),
 ('future_held_proof',lambda f:f['records'][20.]['independent_held_limit_basis'].update(known_index=14)),
 ('missing_held_proof',lambda f:f['records'][20.].pop('independent_held_limit_basis')),
 ('independent_child_inflection',lambda f:f['records'][20.].update(confirmed_inflection=True)),
 ('independent_child_PN',lambda f:f['records'][20.]['origin_evidence'].update(confirmed_PN_research_route=True)),
 ('child_HTF',lambda f:setattr(f['child'],'higher_timeframe_confirmed',True)),
 ('child_independent_mirror_group',lambda f:f['child'].structure.update(independent_mirror_formation={'valid':True})),
 ('child_independent_limit_foundation',lambda f:f['child'].structure.update(independent_limit_foundation={'valid':True})),
 ('child_own_channel_boundary',lambda f:f['child'].structure.update(channels=[{'lower':20.,'upper':25.}])),
 ('child_reinforced_round_origin',lambda f:f['child'].structure.update(reinforced_round_origin={'valid':True})),
]
for name,edit in mutations:
    test=fixture();edit(test);ck(name,run(test) is None)
late=fixture();late['records'][20.]['reaction_episodes'][0]['best']['known_index']=12
q=run(late)
ck('delayed_known_not_used_as_physical_reaction_end',q is not None and q['contained_reaction_spans'][0]['indices']==[5,6]
   and q['geometry_known_index']==12)

# Reflect the fixture about price20; the structural test must mirror long/short.
mir=fixture()
for b in mir['bars']:b.open,b.close,b.high,b.low=40-b.open,40-b.close,40-b.low,40-b.high
for level in [mir['child'],mir['lower'],mir['upper']]:
    level.price=40-level.price;level.structure['kind']='H' if level.structure['kind']=='L' else 'L'
    for e in level.structure['events']:
        e['price']=40-e['price'];e['kind']='H' if e['kind']=='L' else 'L'
mir['lower'],mir['upper']=mir['upper'],mir['lower'];mir['records']={40-p:r for p,r in mir['records'].items()}
reflected=run(mir)
ck('mirrored_short_same_certificate',reflected is not None and reflected['transition']['direction']=='short'
   and reflected['contained_reaction_spans']==positive['contained_reaction_spans'])

raw=read(BASE/'result/preselection.json');snap=read(BASE/'result/snapshot.json')
market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
offset=152
bars=[NS(open=x['open'],high=x['high'],low=x['low'],close=x['close'],open_time=x['open_time_ms']) for x in market['bars'][offset:701]]
records={r['price']:history.rebase_bar_indices(r,-offset) for r in snap['selection_audit']}
levels={r['price']:NS(**copy.deepcopy(r)) for r in raw}
actual_input=dict(bars=bars,child=levels[114710.],lower=levels[111968.],upper=levels[117896.7],records=records)
unchanged=copy.deepcopy(actual_input);actual=run(actual_input)
ck('actual114710_structural_witness',actual is not None)
ck('actual_inputs_not_mutated',actual_input==unchanged)
ck('actual_geometry_known_global330_not_Jul25',actual['geometry_known_index']+offset==330 and actual['known_index']+offset==700)
ck('actual_boundary_contacts_global260_284',actual['prior_ordinary_contact']['index']+offset==260
   and actual['opposite_ordinary_confirmation']['index']+offset==284)
ck('actual_reaction_entire_span276_278',actual['contained_reaction_spans'][0]['indices']==[124,125,126])
selected=[levels[r['price']] for r in snap['selection_audit'] if r['decision']=='kept']
all_orders=[]
for seq in [selected,list(reversed(selected)),sorted(selected,key=lambda v:v.bsu_index)]:
    rec=copy.deepcopy(records);out=helper.prune_enclosed_local_levels(bars,seq,rec)
    all_orders.append({l.price for l in out})
ck('actual19_monotone_only114710_removed',len(selected)==19 and all_orders[0]=={l.price for l in selected}-{114710.})
ck('input_order_independent_no_cascade',all(s==all_orders[0] for s in all_orders))
ck('accepted_local_and_group_controls_preserved',{100688.,94000.,71805.2,97963.2,85211.1,65770.,62216.4}<=all_orders[0])
ck('no_rejected_neighbors_resurrected',all_orders[0]<={l.price for l in selected})
bind(Path(__file__).resolve())
report=dict(all_checks_passed=all(checks.values()),checks=checks,synthetic_positive=positive,
    actual_global=history.rebase_bar_indices(actual,offset),
    actual_before_count=19,actual_after_count=len(all_orders[0]),removed=[114710.],added=[],
    scope='Pure postfilter and native saved records only; no selector/PN recomputation. Detector scores and labels are not inputs to this testing rule.',
    source_hashes=bindings)
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failures=[k for k,v in checks.items() if not v]),ensure_ascii=False))
if not report['all_checks_passed']:raise SystemExit(1)
