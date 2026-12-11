"""Exercise chronology versus own strength, preserving formation priorities."""
from pathlib import Path
from copy import deepcopy
import importlib.util,importlib,json,math
OUT=Path(__file__).resolve().parent;T=OUT.parent
sp=importlib.util.spec_from_file_location('_priority_common',T/'author_88560_group_20261124/common.py')
c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
m=c.package(OUT/'candidate','_priority_check')
g=importlib.import_module('_priority_check.engine.level_structure')
checks={}
def check(name,value):checks[name]=bool(value)
def profile(price,score,known):
    return dict(price=price,bsu_index=1,strength_score=score,exact_price_contact_count=1,
                reinforced_round_origin=None,clean_limit_group=None,
                precise_mirror=dict(known_index=known))
old=profile(100,4,5);new=profile(101,10,20)
order=lambda p:g.profile_priority(p,comparison_strength=p['strength_score'])
check('later_stronger_mirror_wins',order(new)<order(old))
check('old_discovery_order_preserved',g.profile_priority(old)<g.profile_priority(new))
tie=deepcopy(new);tie['strength_score']=4
check('equal_strength_retains_chronology',order(old)<order(tie))
nonmirror=deepcopy(new);nonmirror['precise_mirror']=None
check('mirror_type_priority_retained',order(old)<order(nonmirror))
exact=deepcopy(old);exact['exact_price_contact_count']=2
check('exact_support_priority_retained',order(exact)<order(new))
round_=deepcopy(old);round_['reinforced_round_origin']={'proved':True}
check('reinforced_round_priority_retained',order(round_)<order(new))
held=deepcopy(old);held['clean_limit_group']={'indices':[1,3,6]}
check('held_group_priority_retained',order(held)<order(new))
bad=deepcopy(old);bad['strength_score']=math.nan
try:order(bad);failed=False
except ValueError:failed=True
check('nonfinite_strength_rejected',failed)
snapshot=c.read(T/'author_chop_end_20261124/replays/2026-01-14/snapshot.json')
rows={x['price']:x for x in snapshot['selection_audit']}
a=rows[88560.1];b=rows[88740.0]
check('real_88560_strength_beats_earlier_88740',g.profile_priority(a['independent_strength']['profile'],comparison_strength=a['strength_score'])<g.profile_priority(b['independent_strength']['profile'],comparison_strength=b['strength_score']))
def legacy(p):
    group=p.get('clean_limit_group');mirror=p.get('precise_mirror')
    return (-p['exact_price_contact_count'],not bool(p.get('reinforced_round_origin')),not bool(group),
            -len(group['indices']) if group else 0,group['indices'][0] if group else float('inf'),
            not bool(mirror),mirror['known_index'] if mirror else float('inf'),-p['strength_score'],p['bsu_index'],p['price'])
for date in ['2026-01-14','current']:
    rows=c.read(T/'author_chop_end_20261124/replays'/date/'selection_audit.json')
    check(date+'_all_discovery_priorities_identical',all(g.profile_priority(x['independent_strength']['profile'])==legacy(x['independent_strength']['profile']) for x in rows))
report=dict(checks=checks,passed=sum(checks.values()),all_checks_passed=all(checks.values()),
    source_hashes={c.rel(p):c.sha(p) for p in [Path(__file__),OUT/'candidate/engine/level_structure.py',T/'author_chop_end_20261124/replays/2026-01-14/selection_audit.json',T/'author_chop_end_20261124/replays/current/selection_audit.json']})
c.save(OUT/'priority_checks.json',report)
print(json.dumps(checks));assert report['all_checks_passed']
