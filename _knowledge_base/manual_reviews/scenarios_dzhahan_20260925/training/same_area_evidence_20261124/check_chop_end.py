"""Closed-prefix controls for working eligibility, not entry permission."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import importlib.util, json

OUT=Path(__file__).resolve().parent
T=OUT.parent;BASE=T/'author_88560_group_20261124'
spec=importlib.util.spec_from_file_location('_chop_common',BASE/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
m=c.package(OUT/'candidate','_chop_check');s=m['engine.level_selection'];d=m['engine.level_discovery']
checks={}
def check(name, value):
    checks[name]=bool(value)
def bar(low,high):return SimpleNamespace(low=low,high=high)
def profile(runs):return dict(price=100.,currently_chopped=True,events=[],chopping_runs=[dict(indices=x) for x in runs])
p=profile([[0,1]]);original=deepcopy(p)
bs=[bar(99,101),bar(99,101)]
check('crossing_prefix_still_blocked',s.unresolved_chopping(p,0,bs))
check('no_future_departure',s.chop_end_index(p,0,bs) is None)
check('whole_bar_above_ends_chop_without_contact',not s.unresolved_chopping(p,0,bs+[bar(101,102)]))
check('whole_bar_below_ends_chop_without_contact',not s.unresolved_chopping(p,0,bs+[bar(98,99)]))
check('body_side_alone_not_enough',s.unresolved_chopping(p,0,bs+[bar(99.9,102)]))
check('later_crossing_missing_from_run_does_not_end_chop',s.unresolved_chopping(p,0,bs+[bar(99,101),bar(99,101)]))
check('exact_touch_not_claimed_as_whole_bar_departure',s.unresolved_chopping(p,0,bs+[bar(100,102)]))
check('first_closed_departure_clock',s.chop_end_index(p,0,bs+[bar(99,101),bar(101,102)])==3)
renewed=profile([[0,1],[3,4]])
check('new_confirmed_chop_resets_departure',s.unresolved_chopping(renewed,0,bs+[bar(101,102),bar(99,101),bar(99,101)]))
check('new_chop_can_end_again',s.chop_end_index(renewed,0,bs+[bar(101,102),bar(99,101),bar(99,101),bar(98,99)])==5)
lp=deepcopy(p);lp['events']=[dict(role='false_breakout_two_bar',indices=[0,1])]
check('LP2_alone_not_chop',not s.unresolved_chopping(lp,0,bs))
check('expired_run_preserves_existing_window_policy',not s.unresolved_chopping(p,2,bs))
check('source_roles_not_mutated',p==original)
raw=c.read(BASE/'prefixes/2026-01-14/preselection.json')
real=next(x['structure'] for x in raw if x['price']==88560.1)
market=c.read(c.MARKET)
bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in market['bars']]
# A frozen profile is used only to expose the pre-existing run; the helper
# cannot resolve it using any bar outside the supplied closed prefix.
check('BTC_Jan2_still_blocked',s.unresolved_chopping(real,398,bars[:438]))
check('BTC_Jan3_close_resolves',s.chop_end_index(real,399,bars[:439])==438)
check('BTC_Jan14_stays_resolved',not s.unresolved_chopping(real,409,bars[:449]))
report=dict(checks=checks,passed=sum(checks.values()),all_checks_passed=all(checks.values()),
    failed=[k for k,v in checks.items() if not v],
    source_hashes={c.rel(p):c.sha(p) for p in [Path(__file__),OUT/'candidate/engine/level_selection.py',c.MARKET,BASE/'prefixes/2026-01-14/preselection.json']})
c.save(OUT/'chop_end_checks.json',report)
print(json.dumps({k:v for k,v in report.items() if k!='source_hashes'}))
assert report['all_checks_passed']
