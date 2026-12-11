"""Real closed prefixes and counterfactual clock/geometry controls."""
from pathlib import Path
from dataclasses import fields, replace
from copy import deepcopy
import importlib, importlib.util, json

OUT = Path(__file__).resolve().parent
T = OUT.parent
BASE = T / 'author_88560_group_20261124'
spec = importlib.util.spec_from_file_location('_reinforcement_common', BASE / 'common.py')
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
m = c.package(OUT / 'candidate', '_reinforcement_controls')
g = importlib.import_module('_reinforcement_controls.engine.level_structure')
r = importlib.import_module('_reinforcement_controls.engine.chop_reinforcement')
mirror = importlib.import_module('_reinforcement_controls.engine.independent_mirror_certificate')
preference = importlib.import_module('_reinforcement_controls.engine.own_evidence_preference')
d, independent = m['engine.level_discovery'], m['engine.independent_strength']
config = c.read(BASE / 'prefixes/2026-01-14/selection_params.json')
params = d.DiscoveryParams(**config['params'])
p = mirror.own_geometry_params(d.structure_params(params))
market = c.read(c.MARKET)['bars']
bars = [d.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.) for b in market]
raw = next(x for x in c.read(BASE / 'prefixes/2026-01-14/preselection.json') if x['price'] == 88560.1)
level = d.Level(**raw)
checks, prefixes = {}, []
all_before = deepcopy((bars, params, level))
for count in (449, 455, 457, 458, 459, 460, 462):
    view = bars[:count]
    atrs = g.atr_series(view, params.atr_period)
    profile = g.level_profile(view, level.price, level.bsu_index, level.structure['kind'], p, atrs)
    before = deepcopy(profile)
    evidence = r.chop_reinforcement_evidence(view, profile, p, atrs)
    named = [f for f in evidence['facts'] if f['index'] in (457, 458)]
    prefixes.append(dict(closed_count=count, named=named, evidence=evidence))
    checks[f'profile_unchanged_{count}'] = profile == before
    checks[f'closed_facts_{count}'] = all(f['known_index'] < count
        and f['known_at_ms'] == bars[f['known_index']].open_time + c.DAY
        and f['source_basis']['known_index'] < f['index']
        and f['source_basis']['known_at_ms'] <= bars[f['index']].open_time
        for f in evidence['facts'])
    checks[f'Jan_pair_availability_{count}'] = [f['index'] for f in named] == [i for i in (457, 458) if i < count]
    checks[f'roles_unchanged_{count}'] = all(f['role'] == 'chop' and not any(f[k]
        for k in ('ordinary_contact','LP_pattern','reaction_credit','entry_authorized','ends_chop'))
        for f in evidence['facts'])
checks['inputs_unchanged'] = (bars, params, level) == all_before
by_count = {row['closed_count']: row for row in prefixes}
checks['later_bars_preserve_named_facts'] = by_count[459]['named'] == by_count[462]['named']

# Actual own comparison gets the field but every pre-existing family is stable.
new = independent.IndependentStrengthComparator().calculate(bars[:459], level, params,
    as_of_ms=bars[458].open_time + c.DAY)
old_m = c.package(T / 'same_area_evidence_20261124/candidate', '_prior_reinforcement_controls')
old_d = old_m['engine.level_discovery']
old_level = old_d.Level(**deepcopy(raw))
old_params = old_d.DiscoveryParams(**deepcopy(config['params']))
old = old_m['engine.independent_strength'].IndependentStrengthComparator().calculate(
    bars[:459], old_level, old_params, as_of_ms=bars[458].open_time + c.DAY)
checks['all_previous_own_fields_unchanged'] = {k:v for k,v in new.items() if k != 'chop_reinforcement_evidence'} == old
checks['real_consumer_boolean_true'] = preference.evidence_vector(new, new['as_of_ms'])['families']['closed_close_wick_reinforcement'] == 1
checks['legacy_evidence_remains_supported'] = preference.evidence_vector(old, old['as_of_ms'])['families']['closed_close_wick_reinforcement'] == 0
for mutation in ('future_fact', 'future_basis', 'ordinary', 'LP', 'entry', 'false_boolean'):
    bad = deepcopy(new)
    proof = bad['chop_reinforcement_evidence']; fact = proof['facts'][0]
    if mutation == 'future_fact': fact['known_at_ms'] = new['as_of_ms'] + 1
    elif mutation == 'future_basis': fact['source_basis']['known_index'] = fact['index']
    elif mutation == 'ordinary': fact['ordinary_contact'] = True
    elif mutation == 'LP': fact['LP_pattern'] = True
    elif mutation == 'entry': fact['entry_authorized'] = True
    else: proof['has_closed_close_wick_reinforcement'] = False
    checks[mutation + '_declined'] = preference.evidence_vector(bad, new['as_of_ms']) is None

view = bars[:459]; atrs = g.atr_series(view, params.atr_period)
profile = g.level_profile(view, level.price, level.bsu_index, level.structure['kind'], p, atrs)
checks['LP_and_body_cross_not_relabelled'] = all(f['index'] not in (455,456)
    for f in r.chop_reinforcement_evidence(view, profile, p, atrs)['facts'])
fresh = deepcopy(profile); fresh['bsu_index'] = 457
checks['new_origin_cannot_get_prior_group_reinforcement'] = not any(f['index'] == 457
    for f in r.chop_reinforcement_evidence(view, fresh, p, atrs)['facts'])
future = deepcopy(profile)
for event in future['events']:
    if event['index'] in (457,458): event['known_index'] = 459
checks['producer_future_known_not_backdated'] = not any(f['index'] in (457,458)
    for f in r.chop_reinforcement_evidence(view, future, p, atrs)['facts'])
# Reflect prices around this same level; ATR and absolute distance are identical.
# Scale-independent geometry is checked against the symmetrical H route.
reflected = [d.Bar(b.open_time, 2*level.price-b.open, 2*level.price-b.low,
    2*level.price-b.high, 2*level.price-b.close, 0.) for b in view]
ref_profile = g.level_profile(reflected, level.price, level.bsu_index, 'L', p, atrs)
ref_evidence = r.chop_reinforcement_evidence(reflected, ref_profile, p, atrs)
ref_named = [f for f in ref_evidence['facts'] if f['index'] in (457,458)]
checks['mirrored_H_route_same_closed_pair'] = [(f['index'],f['kind'],f['known_index']) for f in ref_named] == [(457,'H',457),(458,'H',458)]
checks['no_numeric_weight_or_admission'] = new['chop_reinforcement_evidence']['numeric_ranking_weight'] is None and not new['working_admission_authorized'] and not new['entry_permission']
source_paths = [Path(__file__), c.MARKET, BASE/'prefixes/2026-01-14/selection_params.json',
    BASE/'prefixes/2026-01-14/preselection.json', *sorted((OUT/'candidate').rglob('*.py'))]
c.save(OUT/'reinforcement_checks.json', dict(checks=checks, all_checks_passed=all(checks.values()),
    prefixes=prefixes, comparison_evidence=new['chop_reinforcement_evidence'],
    source_hashes={c.rel(path):c.sha(path) for path in source_paths}))
print(json.dumps(dict(passed=sum(checks.values()), total=len(checks), failed=[k for k,v in checks.items() if not v])))
assert all(checks.values())
