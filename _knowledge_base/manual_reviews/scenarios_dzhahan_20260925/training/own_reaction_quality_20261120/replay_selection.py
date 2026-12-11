"""Replay every archived candidate; only reaction availability may change."""
from copy import deepcopy
import time
from common import *


def inputs(modules):
    frame = read(BASE/'selector_input.json')
    assert_bindings(frame['source_hashes'])
    previous = read(BASE/'public_result/snapshot.json')
    rows = [b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY <= previous['as_of_ms']]
    d = modules['engine.level_discovery']
    full = [d.Bar(b['open_time_ms'], *(b[k] for k in ('open','high','low','close')), 0.) for b in rows]
    values = deepcopy(frame['params'])
    for name in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[name] = tuple(tuple(v) if isinstance(v,list) else v for v in values[name])
    for name in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[name] = tuple(values[name])
    return frame, previous, full, d.DiscoveryParams(**values)


def main():
    folder = OUT/'result'
    assert not (folder/'snapshot.json').exists()
    modules = package(OUT/'candidate', '_reaction_clock_selection')
    frame, previous, full, params = inputs(modules)
    d, s, h = [modules['engine.'+x] for x in ('level_discovery','level_selection','level_history')]
    offset = frame['working_offset']
    raw = BASE/'public_result/preselection.json'
    levels = [d.Level(**v) for v in read(raw)]
    audit, attribution = [], {}
    bindings = {rel(p):sha(p) for p in [raw, PREFS, BASE/'selector_input.json',
        BASE/'public_result/snapshot.json', Path(__file__), *(OUT/'candidate').rglob('*.py')]}
    print('Replay starts: all 687 candidates', flush=True)
    started = time.perf_counter()
    s.select_working_levels(full[offset:], levels, params, audit=audit,
        full_bars=full, working_offset=offset, attribution_audit=attribution)
    audit = h.rebase_bar_indices(audit, offset)
    before = {r['price']:r for r in previous['selection_audit']}
    after = {r['price']:r for r in audit}
    kept = [r for r in audit if r['decision']=='kept']
    checks = dict(all_687=len(audit)==len(before)==687,
        decisions_unchanged=all(r['decision']==before[p]['decision'] and r['reasons']==before[p]['reasons'] for p,r in after.items()),
        scores_unchanged=all(r.get('strength_score')==before[p].get('strength_score') for p,r in after.items()),
        own_scores_unchanged=all(r['independent_strength']['score']==before[p]['independent_strength']['score'] for p,r in after.items()),
        source_bindings_preserved=all(sha(ROOT/p)==v for p,v in bindings.items()))
    save(folder/'snapshot.json',dict(schema='reaction_minimum_clock_selection_replay_v1',
        as_of_ms=previous['as_of_ms'], selection_audit=audit, levels=[],
        closed_D1_count=len(full), active_model_connected=False, automatic_orders_allowed=False,
        scope='availability_correction_only_not_author_quality_solution'))
    save(folder/'working_selection.json',dict(selection=kept,selection_count=len(kept),as_of_ms=previous['as_of_ms']))
    save(folder/'verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=bindings,elapsed_seconds=time.perf_counter()-started,
        changed_records=[p for p,r in after.items() if r!=before[p]],
        selected_prices=sorted(r['price'] for r in kept),
        known_unresolved_author_failure=116123.0))
    print('Replay',checks,'kept',len(kept),'seconds',round(time.perf_counter()-started,2),flush=True)
    assert all(checks.values()), checks


if __name__=='__main__':main()
