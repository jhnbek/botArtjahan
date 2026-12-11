"""Actual-bar witness and veto checks; cached PN graph is diagnostic only."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import importlib
import importlib.util
import hashlib
import json
import sys

OUT = Path(__file__).resolve().parent
NEW = OUT.parent
T = NEW.parent
ROOT = T.parents[3]
BASE = T/'remaining_roles_resume_20261016'
sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014')]
NAME = '_own_limit_focused'
spec = importlib.util.spec_from_file_location(NAME, NEW/'candidate/__init__.py',
    submodule_search_locations=[str(NEW/'candidate')])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
d = importlib.import_module(NAME+'.engine.level_discovery')
s = importlib.import_module(NAME+'.engine.level_structure')
h = importlib.import_module(NAME+'.engine.level_history')
f = importlib.import_module(NAME+'.engine.independent_limit_foundation')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    raw = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    asof = read(BASE/'march_result/snapshot.json')['as_of_ms']
    full = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0)
            for r in raw if r['open_time_ms']+f.DAY <= asof]
    bars, history = h.daily_level_history(full, interval='1d', as_of_ms=asof)
    lineage = read(BASE/'march_result/historical_PN_context.json')
    captured = {}
    class Captured(Exception):
        pass
    def capture(b, preferred, params):
        captured['params'] = params
        raise Captured()
    original = d.discover_strong_levels
    d.discover_strong_levels = capture
    try:
        d._discover_levels_in_window(bars, d.DiscoveryParams(), historical_PN_context=lineage)
    except Captured:
        pass
    finally:
        d.discover_strong_levels = original
    params = captured['params']
    before = deepcopy(params)
    atrs = s.atr_series(bars, params.atr_period)
    existing = [r['price'] for r in read(BASE/'march_result/preselection.json')]
    dp = d.DiscoveryParams()
    def recover(observed=bars, p=params, collision=existing, move=True):
        return f.discover_independent_limits(observed, p, atrs[:len(observed)],
            existing_prices=collision,
            strong_move=lambda i, k, a: move and d.strong_move_into(observed, i, k, a, dp))
    def ix(day):
        return next(i for i, b in enumerate(bars) if d.bar_time(b).startswith(day))
    origin, confirmation = ix('2026-06-05'), ix('2026-06-24')
    price = bars[origin].low
    profiles = recover()
    target = next((p for p in profiles if p['price'] == price), None)
    checks = {}
    def check(name, value):
        checks[name] = bool(value)
    check('own_limit_recovered', target is not None)
    if target is None:
        result = {'checks': checks, 'recovered_prices': [p['price'] for p in profiles]}
        (OUT/'focused_checks.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
        raise AssertionError(result)
    proof = target['independent_limit_foundation']
    scoped = f.params_for_profile(params, target, bars)
    check('own_origin_and_confirmation_preserved', target['bsu_index'] == origin and proof['confirmation_index'] == confirmation)
    check('all_witnesses_ready_before_role', proof['departure']['known_index'] < confirmation and
          proof['known_at_ms'] == bars[confirmation].open_time+f.DAY and target['qualified_index'] == confirmation)
    check('limit_does_not_claim_final_inflection', target['basis_tags'] == ['limit_level'] and not proof['proves_inflection'])
    check('foreign_events_and_constraints_unchanged_globally', params == before)
    check('both_foreign_chops_retained_in_audit', len(proof['foreign_events_retained']) == 2 and
          all(e in params.automatic_origin_events for e in proof['foreign_events_retained']))
    check('all_foreign_PN_origins_unchanged', scoped.independent_confirmed_PN_origins == params.independent_confirmed_PN_origins)
    check('June6_distant_wick_is_not_confirmation', s.confirming_contact(bars, ix('2026-06-06'), price, 'L', scoped, atrs) is None)
    own_bad = [e for e in target['events'] if e['index'] in [ix('2026-06-30'), ix('2026-07-01')]]
    check('June30_July1_own_chop_not_promoted', own_bad and all(not e['confirms_level'] and e['role'] == 'chop' for e in own_bad))
    check('June24_own_luft_retained', not s.wick_is_piercing(bars, confirmation, price, 'L', atrs[confirmation], scoped, atrs))
    check('no_recovery_before_retest', not any(p['price'] == price for p in recover(bars[:confirmation], f.closed_params(params, confirmation))))
    check('recovery_at_retest_close', any(p['price'] == price for p in recover(bars[:confirmation+1], f.closed_params(params, confirmation+1))))
    check('existing_origin_is_never_overwritten', not recover(collision=existing+[p['price'] for p in profiles]))
    check('strong_incoming_context_required', not recover(move=False))
    excluded = replace(params, excluded_contacts=(*params.excluded_contacts, (bars[origin].open_time, 'L', price)))
    check('explicit_author_origin_veto_preserved', not any(p['price'] == price for p in recover(p=excluded)))
    excluded_retest = replace(params, excluded_contacts=(*params.excluded_contacts,
        (bars[confirmation].open_time, 'L', price)))
    check('explicit_author_confirmation_veto_preserved', not any(p['price'] == price for p in recover(p=excluded_retest)))
    orphan = (bars[origin].open_time, 'L', price + params.merge_atr*atrs[origin]/2)
    unknown = replace(params, automatic_origin_exclusions=(*params.automatic_origin_exclusions, orphan))
    check('orphan_constraint_keeps_veto', f.foreign_crossing_sources(bars, origin, price, 'L', unknown, atrs) is None)
    source = proof['foreign_events_retained'][0]
    for role in ['false_breakout', 'false_breakout_two_bar']:
        lp = {**source, 'role': role}
        protected = replace(params, automatic_origin_events=(*params.automatic_origin_events, lp))
        check(role+'_mixed_source_keeps_veto', f.foreign_crossing_sources(bars, origin, price, 'L', protected, atrs) is None)
    own_source = {**source, 'origin_price': price}
    own_chop = replace(params, automatic_origin_events=tuple(own_source if e == source else e for e in params.automatic_origin_events))
    check('same_price_chop_keeps_veto', f.foreign_crossing_sources(bars, origin, price, 'L', own_chop, atrs) is None)
    feb = ix('2026-02-06')
    check('Feb6_LP_tail_not_recovered', not any(p['bsu_index'] == feb and p['kind'] == 'L' for p in profiles))
    # Perturb the later actual wick across the unchanged 0.03% boundary. The
    # own-level gate must reject it even while foreign crossing remains scoped.
    pierced = list(bars)
    b = pierced[confirmation]
    pierced[confirmation] = replace(b, low=price*(1-0.00031))
    check('own_piercing_boundary_remains_veto', s.confirming_contact(pierced, confirmation, price, 'L', scoped, atrs) is None)
    result = {'schema': 'own_limit_focused_witness_guards_v1', 'checks': checks,
        'all_checks_passed': all(checks.values()), 'as_of_ms': asof,
        'history_offset': history['start_index'], 'recovered': profiles,
        'source_bindings': [{'path': p.relative_to(ROOT).as_posix(),
                             'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
                            for p in [Path(__file__).resolve(),
                                      *sorted((NEW/'candidate').rglob('*.py')),
                                      BASE/'march_result/historical_PN_context.json',
                                      BASE/'march_result/preselection.json',
                                      T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json']],
        'limitation': 'Cached accepted final PN graph filtered by known_index for focused prefixes; independent full solver replay required.'}
    (OUT/'focused_checks.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'checks': checks, 'recovered_prices': [p['price'] for p in profiles]}, indent=2), flush=True)
    assert all(checks.values())


if __name__ == '__main__':
    main()
