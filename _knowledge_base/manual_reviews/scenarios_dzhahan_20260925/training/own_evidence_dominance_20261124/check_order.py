"""Real collision, mixed evidence, causal and deterministic-order controls."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from itertools import permutations
import importlib.util, json
OUT=Path(__file__).resolve().parent;T=OUT.parent;BASE=T/'author_88560_group_20261124'
spec=importlib.util.spec_from_file_location('_order_common',BASE/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
m=c.package(OUT/'candidate','_order_controls')
import importlib
o=importlib.import_module('_order_controls.engine.own_evidence_order')
d=m['engine.level_discovery']
checks={}
jan=c.read(T/'author_chop_end_20261124/replays/2026-01-14/selection_audit.json')
cur=c.read(T/'author_chop_end_20261124/replays/current/selection_audit.json')
def own(rows,p):return next(r['independent_strength'] for r in rows if r['price']==p)
a=own(jan,88560.1);b=own(jan,88740.)
cutoff=a['as_of_ms'];va=o.evidence_vector(a,cutoff);vb=o.evidence_vector(b,cutoff)
checks['real_January_88560_dominates_88740']=o.dominates(va,vb)
checks['reverse_does_not_dominate']=not o.dominates(vb,va)
checks['equal_does_not_dominate']=not o.dominates(va,va)
for price in (65580.,65596.):
 x=own(cur,price);y=own(cur,65769.3)
 checks[f'mixed_current_{price}_cannot_override']=not o.dominates(o.evidence_vector(x,x['as_of_ms']),o.evidence_vector(y,y['as_of_ms']))
bad=deepcopy(a);bad['score']=float('nan')
checks['nonfinite_declines']=o.evidence_vector(bad,cutoff) is None
bad=deepcopy(a);bad['touch_entry_evidence']['ordinary_contacts'][0]['known_at_ms']=cutoff+1
checks['future_touch_declines']=o.evidence_vector(bad,cutoff) is None
bad=deepcopy(a);bad['foreign_reaction_attribution_used']=True
checks['foreign_score_declines']=o.evidence_vector(bad,cutoff) is None
checks['different_prefix_declines']=o.evidence_vector(a,cutoff+86400000) is None
checks['missing_evidence_declines']=o.evidence_vector({},cutoff) is None
checks['fewer_reactions_cannot_compensate_by_bigger_best']=not o.dominates(
 {'families':{**va['families'],'score':va['families']['score']+1},'reaction_qualities':[100.]},va)
p=d.structure_params(d.DiscoveryParams())
rows=[r for r in jan if r['price'] in (88560.1,88740.)]
profiles={r['price']:r['independent_strength']['profile'] for r in rows}
records={r['price']:deepcopy(r) for r in rows}
levels=[SimpleNamespace(price=r['price']) for r in rows]
before=deepcopy(records)
ordered=o.ordered_eligible(levels,profiles,records,p,cutoff)
checks['real_order_correct']=[v.price for v in ordered]==[88560.1,88740.]
checks['evidence_unmodified']=all(records[k]['independent_strength']==v['independent_strength'] for k,v in before.items())
# Three same-zone/same-class synthetic identities with strict strength chain.
# Chronology is intentionally reverse to the dominance chain.
synthetic={};sp={};sl=[]
for i,price in enumerate((100.,100.01,100.02)):
 s=deepcopy(a);s['price']=price;s['score']=30.-i
 profile=deepcopy(a['profile']);profile.update(price=price,atr_at_bsu=10.)
 profile['precise_mirror']['known_index']=3-i
 s['profile']=profile
 synthetic[price]={'independent_strength':s,'strength_score':s['score']}
 sp[price]=profile;sl.append(SimpleNamespace(price=price))
orders=[[x.price for x in o.ordered_eligible(list(order),sp,deepcopy(synthetic),p,cutoff)] for order in permutations(sl)]
checks['three_way_deterministic_acyclic']=all(x==[100.,100.01,100.02] for x in orders)
# Exact-price evidence class still has priority even if the numeric score is lower.
sp2=deepcopy(sp);sp2[100.02]['exact_price_contact_count']+=1
ordered=o.ordered_eligible(sl,sp2,deepcopy(synthetic),p,cutoff)
checks['exact_price_class_preserved']=ordered[0].price==100.02
checks['discovery_priority_code_unchanged']=c.sha(OUT/'candidate/engine/level_structure.py')==c.sha(T/'author_chop_end_20261124/candidate/engine/level_structure.py')
c.save(OUT/'order_checks.json',dict(checks=checks,all_checks_passed=all(checks.values()),
 source_hashes={c.rel(p):c.sha(p) for p in [Path(__file__),OUT/'candidate/engine/own_evidence_order.py',T/'author_chop_end_20261124/replays/2026-01-14/selection_audit.json',T/'author_chop_end_20261124/replays/current/selection_audit.json']}))
print(json.dumps(checks));assert all(checks.values())
