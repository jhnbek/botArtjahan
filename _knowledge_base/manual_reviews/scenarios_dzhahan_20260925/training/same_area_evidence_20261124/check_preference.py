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
o=importlib.import_module('_order_controls.engine.own_evidence_preference')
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
new,old=SimpleNamespace(price=88560.1),SimpleNamespace(price=88740.)
before=deepcopy(records)
proof=o.prefer_own_evidence(new,old,profiles,records,p,cutoff)
checks['real_direct_preference']=proof is not None
checks['records_untouched_by_comparison']=records==before
checks['entry_not_authorized']=proof['entry_authorized'] is False
checks['reverse_does_not_replace']=o.prefer_own_evidence(old,new,profiles,records,p,cutoff) is None
protected=deepcopy(profiles);protected[88740.]['exact_price_contact_count']+=1
checks['exact_price_class_protected']=o.prefer_own_evidence(new,old,protected,records,p,cutoff) is None
far=deepcopy(profiles);far[88560.1]['price']=50000.
checks['existing_zone_required']=o.prefer_own_evidence(new,old,far,records,p,cutoff) is None
checks['discovery_priority_unchanged']=c.sha(OUT/'candidate/engine/level_structure.py')==c.sha(T/'author_chop_end_20261124/candidate/engine/level_structure.py')
source=(OUT/'candidate/engine/level_selection.py').read_text(encoding='utf8')
checks['legacy_traversal_preserved']="for level in sorted(eligible, key=lambda v: profile_priority(" in source
checks['no_topological_reordering']='ordered_eligible' not in source
c.save(OUT/'preference_checks.json',dict(checks=checks,all_checks_passed=all(checks.values()),
 source_hashes={c.rel(p):c.sha(p) for p in [Path(__file__),OUT/'candidate/engine/own_evidence_preference.py',T/'author_chop_end_20261124/replays/2026-01-14/selection_audit.json',T/'author_chop_end_20261124/replays/current/selection_audit.json']}))
print(json.dumps(checks));assert all(checks.values())
