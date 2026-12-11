"""Replay selection with a hash-bound archived PN graph, not a fresh full discovery."""
import argparse
from copy import deepcopy
from dataclasses import asdict
import importlib
import importlib.util
import sys
import time
from common import *


def package(path, name):
    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'),
                   str(T/'level_causal_lineage_20261014')]
    spec = importlib.util.spec_from_file_location(name, path/'__init__.py',
        submodule_search_locations=[str(path)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return {k:importlib.import_module(name+'.'+k) for k in
        ('snapshot','engine.level_discovery','engine.level_selection','engine.level_history')}


def source_inputs():
    snap = read(BASE/'result/snapshot.json')
    rows = [b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY <= snap['as_of_ms']]
    return snap, rows


def capture():
    output = OUT/'selector_input.json'
    assert not output.exists(), 'Captured inputs already exist'
    m = package(BASE/'candidate', '_independent_strength_native_capture')
    d, s, h = [m['engine.'+name] for name in ('level_discovery','level_selection','level_history')]
    snap, rows = source_inputs()
    full = [d.Bar(b['open_time_ms'], *(b[k] for k in ('open','high','low','close')), 0.) for b in rows]
    bars, history = h.daily_level_history(full, interval='1d', as_of_ms=snap['as_of_ms'])
    offset = history['start_index']
    captured = {}
    class Captured(Exception):
        pass
    def intercept(observed, levels, params, audit=None, **kwargs):
        captured.update(params=asdict(params), preselection=[asdict(v) for v in levels],
                        local_count=len(observed), working_offset=offset)
        raise Captured()
    original = s.select_working_levels
    s.select_working_levels = intercept
    started = time.perf_counter()
    try:
        d._discover_levels_in_window(bars, d.DiscoveryParams(),
            historical_PN_context=deepcopy(read(BASE/'result/historical_PN_context.json')),
            attribution_context=dict(full_bars=full, working_offset=offset))
    except Captured:
        pass
    finally:
        s.select_working_levels = original
    assert captured['preselection'] == read(BASE/'result/preselection.json'), 'Native preselection changed'
    bindings = {rel(p):sha(p) for p in [MARKET, BASE/'result/snapshot.json',
        BASE/'result/preselection.json', BASE/'result/historical_PN_context.json',
        *(BASE/'candidate').rglob('*.py')]}
    save(output, dict(schema='hash_bound_archived_selector_input_v1',
        params=captured['params'], working_offset=offset, local_count=len(bars),
        full_closed_count=len(full), as_of_ms=snap['as_of_ms'],
        native_preselection_reproduced_exact=True, PN_graph_reused_not_recomputed=True,
        source_hashes=bindings, elapsed_seconds=time.perf_counter()-started))
    print('Exact selector inputs captured:', len(captured['preselection']), 'profiles;',
          round(time.perf_counter()-started,2), 'seconds', flush=True)


def select(which):
    frame = read(OUT/'selector_input.json')
    assert_bindings(frame['source_hashes'])
    path = BASE/'candidate' if which=='native' else OUT/'candidate'
    m = package(path, '_independent_strength_selector_'+which)
    d, s, h = [m['engine.'+name] for name in ('level_discovery','level_selection','level_history')]
    snap, rows = source_inputs()
    full = [d.Bar(b['open_time_ms'], *(b[k] for k in ('open','high','low','close')), 0.) for b in rows]
    offset = frame['working_offset']
    bars = full[offset:]
    values = deepcopy(frame['params'])
    # Dataclass tuple-valued inputs must keep their producer's container types.
    for name in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[name] = tuple(tuple(v) if isinstance(v,list) else v for v in values[name])
    for name in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[name] = tuple(values[name])
    params = d.DiscoveryParams(**values)
    raw_path = BASE/'result/preselection.json'
    raw_digest = sha(raw_path)
    levels = [d.Level(**v) for v in read(raw_path)]
    audit, attribution = [], {}
    bindings = {rel(p):sha(p) for p in [OUT/'selector_input.json', *path.rglob('*.py')]}
    print(which+': selector replay started; archived PN graph, all687 profiles', flush=True)
    started = time.perf_counter()
    selected = s.select_working_levels(bars, levels, params, audit=audit,
        full_bars=full, working_offset=offset, attribution_audit=attribution)
    rebased = h.rebase_bar_indices(audit, offset)
    checks = dict(all_profiles_evaluated=len(audit)==687,
        raw_inputs_unchanged=sha(raw_path)==raw_digest,
        no_future_bars=all(b.open_time+DAY<=frame['as_of_ms'] for b in bars),
        source_bindings_preserved=all(sha(ROOT/p)==v for p,v in bindings.items()))
    if which=='native':
        checks['native_audit_reproduced_exact'] = rebased == snap['selection_audit']
    else:
        checks['all_profiles_have_independent_strength'] = all('independent_strength' in r for r in rebased)
    folder = OUT/('native_selector_replay' if which=='native' else 'result')
    result = dict(schema='archived_PN_full_selection_replay_v1', as_of_ms=frame['as_of_ms'],
        selection_audit=rebased, levels=[],
        level_payload_scope='selection_only_no_new_entry_or_catalog_payload',
        active_model_connected=False, automatic_orders_allowed=False,
        closed_D1_count=len(full), full_PN_recomputed=False,
        raw_candidate_prices_recomputed=False, author_labels_supplied_to_algorithm=False)
    save(folder/'snapshot.json',result)
    kept = [r for r in rebased if r['decision']=='kept']
    save(folder/'working_selection.json',dict(as_of_ms=frame['as_of_ms'], selection=kept,
        selection_count=len(kept)))
    save(folder/'breakout_admission_attribution.json',attribution)
    before = {r['price'] for r in snap['selection_audit'] if r['decision']=='kept'}
    after = {r['price'] for r in kept}
    save(folder/'verification.json',dict(checks=checks, all_checks_passed=all(checks.values()),
        source_hashes=bindings, elapsed_seconds=time.perf_counter()-started,
        selected_prices=sorted(after), added=sorted(after-before), removed=sorted(before-after),
        full_PN_recomputed=False, full_selection_replayed=True))
    print(which, 'PASS' if all(checks.values()) else 'FAIL', 'kept',len(kept),
          'added',sorted(after-before),'removed',sorted(before-after),
          'seconds',round(time.perf_counter()-started,2),flush=True)
    assert all(checks.values()), [k for k,v in checks.items() if not v]


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['capture','native','candidate'],required=True)
    args=parser.parse_args()
    capture() if args.mode=='capture' else select(args.mode)
