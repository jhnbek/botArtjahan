"""Trace a missing exact neighboring origin using saved closed-prefix inputs.

Only two fixed-price level_profile calls and the pure saved PN projection are
replayed. Discovery, PN resolution/scanning and population selection never run.
"""
from copy import deepcopy
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'author_90422_rejection_20261123'
CANDIDATE = BASE / 'candidate'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86_400_000
PRICE, ORIGIN, STAMP = 88560.1, 162, 1743552000000
OWNER_PRICE, OWNER_INDEX = 85007.7, 131
HASHES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = sha(path)


def read(path):
    bind(path)
    return json.loads(path.read_text('utf-8-sig'))


def compact(record):
    keys = ('price', 'bsu_index', 'bsu_time', 'kind', 'index', 'time', 'role',
            'indices', 'known_index', 'known_time', 'known_at_ms', 'origin_index',
            'origin_kind', 'origin_price', 'origin_time', 'origin_known_index',
            'origin_known_at_ms', 'context_source', 'entry_context_only',
            'confirms_level', 'decision', 'reasons', 'native_admission_strength_score')
    return {k: deepcopy(record[k]) for k in keys if k in record}


def suppresses_subject(event):
    return any(c.get('timestamp') == STAMP and c.get('kind') == 'H'
               and c.get('price') == PRICE for c in event.get('suppressed_contacts', []))


def catalog_price_records(catalog):
    found = []
    def walk(value, path=''):
        if isinstance(value, dict):
            if value.get('price') == PRICE:
                found.append({'path': path, 'record': deepcopy(value)})
            for key, child in value.items():
                walk(child, path + '/' + key)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, path + '/' + str(index))
    walk(catalog)
    return found


def main():
    market = read(MARKET)['bars']
    current = read(BASE / 'public_result/snapshot.json')
    current_raw = read(BASE / 'public_result/preselection.json')
    current_PN = read(BASE / 'public_result/historical_PN_context.json')
    current_target = next(r for r in current_raw if r['price'] == PRICE)
    current_audit = next(r for r in current['selection_audit'] if r['price'] == PRICE)
    offset = current['formation_catalog']['local_window_offset']
    # Exact prices below come from actual dated confirming wicks in the current
    # saved profile. This is an audit lookup, not a proximity/grouping threshold.
    physical_contact_prices = {e['price'] for e in current_target['structure']['events'] if e.get('confirms_level')}
    code_roots = [CANDIDATE, ROOT / 'knowledge_bot', T / 'level_chop_context_20261014',
                  T / 'level_causal_lineage_20261014']
    code_before = {p.resolve(): sha(p) for folder in code_roots for p in folder.rglob('*.py')}
    for path in CANDIDATE.rglob('*.py'):
        bind(path)
    bind(Path(__file__))
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'), str(T / 'level_causal_lineage_20261014')]
    name = '_J0234_neighbor_availability_readonly'
    spec = importlib.util.spec_from_file_location(name, CANDIDATE / '__init__.py',
                                                  submodule_search_locations=[str(CANDIDATE)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    d = importlib.import_module(name + '.engine.level_discovery')
    g = importlib.import_module(name + '.engine.level_structure')
    projection = importlib.import_module(name + '.engine.historical_PN_context')

    def bars_before(cutoff):
        return [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
                for r in market if r['open_time_ms'] + DAY <= cutoff]

    rows = []
    for date in ('2026-01-06', '2026-01-14'):
        folder = OUT.parent / 'prefixes' / date
        snapshot = read(folder / 'snapshot.json')
        raw = read(folder / 'preselection.json')
        config = read(folder / 'selection_params.json')
        verification = read(folder / 'verification.json')
        config_before = deepcopy(config)
        params = d.DiscoveryParams(**config['params'])
        structure_params = d.structure_params(params)
        bars = bars_before(snapshot['as_of_ms'])
        bars_copy = deepcopy(bars)
        atrs = g.atr_series(bars, params.atr_period)
        profile = g.level_profile(bars, PRICE, ORIGIN, 'H', structure_params, atrs)
        exclusions = list(map(tuple, config['params']['automatic_origin_exclusions']))
        owner_events = [e for e in config['params']['automatic_origin_events'] if suppresses_subject(e)]
        exact_contacts = [compact(e) for e in profile['events']
                          if e['confirms_level'] and g.exact_price(e['price'], PRICE)]
        owner = next(o for o in config['params']['research_PN_lineage_origins']
                     if o['price'] == OWNER_PRICE and o['index'] == OWNER_INDEX)
        relevant_audit = [compact(r) for r in snapshot['selection_audit'] if r['price'] in physical_contact_prices]
        rows.append({
            'date': date, 'as_of_ms': snapshot['as_of_ms'], 'closed_count': len(bars),
            'working_offset': config['working_offset'],
            'raw_exact_origin_present': any(r['price'] == PRICE for r in raw),
            'selection_audit_exact_origin_present': any(r['price'] == PRICE for r in snapshot['selection_audit']),
            'catalog_records_for_price': catalog_price_records(snapshot['formation_catalog']),
            'catalog_is_partial': snapshot['formation_catalog']['partial_coverage'],
            'explicit_manual_constraints': config['params']['excluded_contacts'],
            'matching_automatic_constraint': (STAMP, 'H', PRICE) in exclusions,
            'existing_contact_exclusion_API': g.contact_is_excluded(bars[ORIGIN], PRICE, 'H', atrs[ORIGIN], structure_params),
            'owner_origin': owner,
            'owner_events': [dict(compact(e), suppressed_contacts=deepcopy(e['suppressed_contacts'])) for e in owner_events],
            'fixed_native_profile': {
                'strong': profile['strong'], 'qualified_index': profile['qualified_index'],
                'qualified_time': profile['qualified_time'],
                'exact_confirming_contacts': exact_contacts,
                'origin_participating_events': [compact(e) for e in profile['events'] if ORIGIN in e.get('indices', [e['index']])],
                'warning': 'A strong fixed-price profile is insufficient for discovery when no permitted exact seed exists.',
            },
            'other_dated_contact_price_candidates': relevant_audit,
            'other_dated_contacts_are_not_asserted_identical_groups': True,
            'current_owner_and_LP_clocks_already_closed': all(
                e['origin_known_index'] < e['index'] <= e['known_index'] < len(bars)
                and e['known_at_ms'] <= snapshot['as_of_ms'] for e in owner_events),
            'saved_producer_verification': verification,
            'inputs_unchanged': config == config_before and bars == bars_copy,
        })
    full_bars = bars_before(current['as_of_ms'])
    resolution = current_PN['full_history_resolution']
    full_owner = next(o for o in resolution['retained_origins'] if o['price'] == OWNER_PRICE and o['index'] == OWNER_INDEX)
    current_full_events = [e for e in resolution['events'] if suppresses_subject(e)]
    resolution_before = deepcopy(resolution)
    projected = projection.project_retained_origins(resolution['retained_origins'],
        offset=offset, full_bars=full_bars, local_bars=full_bars[offset:], cutoff_ms=current['as_of_ms'])
    target_native_origin = next(e for e in current_target['structure']['events'] if e['index'] == ORIGIN - offset and e['kind'] == 'H')
    current_summary = {
        'as_of_ms': current['as_of_ms'], 'closed_count': len(full_bars),
        'working_offset': offset, 'working_start_open_time_ms': full_bars[offset].open_time,
        'exact_origin_raw_present': True, 'selection': compact(current_audit),
        'native_origin_event_local_coordinates': compact(target_native_origin),
        'native_profile_qualified_index_local': current_target['structure']['qualified_index'],
        'native_profile_qualified_time': current_target['structure']['qualified_time'],
        'native_profile_qualified_not_historical_admission_proof': True,
        'historical_owner_still_retained_in_full_resolution': compact(full_owner),
        'historical_full_resolution_LP_events': [compact(e) for e in current_full_events],
        'owner_in_current_projected_origins': any(o['price'] == OWNER_PRICE for o in current_PN['retained_origins']),
        'target_constraint_in_current_projected_PN': (STAMP, 'H', PRICE) in list(map(tuple, current_PN['constraints'])),
        'target_events_in_current_projected_PN': [compact(e) for e in current_PN['events'] if suppresses_subject(e)],
        'pure_projection_reproduces_saved_projected_origins': projected == current_PN['retained_origins'],
        'projection_inputs_unchanged': resolution == resolution_before,
        'PN_projection_diagnostics': current_PN['diagnostics'],
    }
    imported = []
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename:
            path = Path(filename).resolve()
            if path in code_before:
                imported.append(path)
                bind(path)
    checks = {
        'exact_neighbor_identity_matches_real_April2_high': market[ORIGIN]['open_time_ms'] == STAMP and market[ORIGIN]['high'] == PRICE,
        'both_January_saved_raw_and_audit_absent': all(not r['raw_exact_origin_present'] and not r['selection_audit_exact_origin_present'] for r in rows),
        'January_absence_before_representative_and_spacing': all(r['matching_automatic_constraint'] and r['existing_contact_exclusion_API'] for r in rows),
        'bounded_profile_has_no_permitted_exact_seed': all(r['fixed_native_profile']['exact_confirming_contacts'] == [] for r in rows),
        'not_a_missing_structural_strong_profile': all(r['fixed_native_profile']['strong'] for r in rows),
        'same_dated_PN_LP_source_in_both_prefixes': all(any(e['origin_index'] == 131 and e['origin_price'] == OWNER_PRICE
            and e['indices'] == [161, 162] and e['role'] == 'false_breakout_two_bar' for e in r['owner_events']) for r in rows),
        'January_dependency_clocks_are_closed': all(r['current_owner_and_LP_clocks_already_closed'] for r in rows),
        'no_manual_contact_override_in_January': all(r['explicit_manual_constraints'] == [] for r in rows),
        'historical_owner_and_LP_not_erased_from_current_full_resolution': full_owner['known_index'] == 132 and bool(current_full_events),
        'current_window_excludes_owner_but_retains_subject_bar': OWNER_INDEX < offset <= ORIGIN,
        'current_projection_omits_old_owner_and_its_local_mask': not current_summary['owner_in_current_projected_origins']
            and not current_summary['target_constraint_in_current_projected_PN'] and not current_summary['target_events_in_current_projected_PN'],
        'saved_projection_reproduced_without_PN_or_discovery': current_summary['pure_projection_reproduces_saved_projected_origins'],
        'current_subject_is_kept_ordinary_exact_origin': current_audit['decision'] == 'kept'
            and target_native_origin['role'] == 'touch' and target_native_origin['confirms_level'],
        'all_inputs_unchanged': all(r['inputs_unchanged'] for r in rows) and current_summary['projection_inputs_unchanged'],
        'imported_sources_unchanged': all(sha(p) == code_before[p] for p in imported),
        'all_bound_sources_unchanged': all(sha(ROOT / p) == value for p, value in HASHES.items()),
    }
    report = {
        'schema': 'J0234_neighbor_exact_origin_availability_trace_v1',
        'subject': {'price': PRICE, 'global_index': ORIGIN, 'open_time_ms': STAMP, 'kind': 'H'},
        'January': rows, 'current': current_summary,
        'code_chain': [
            {'file': 'candidate/engine/level_discovery.py', 'lines': [1003, 1018], 'effect': 'Union automatic prior-origin and retained-PN constraints/events before profiles, pivots and working selection.'},
            {'file': 'candidate/engine/level_structure.py', 'lines': [137, 146], 'effect': 'contact_is_excluded includes automatic dated wick constraints.'},
            {'file': 'candidate/engine/level_structure.py', 'lines': [677, 683], 'effect': 'discover_strong_levels requires at least one confirming exact price contact; the January fixed profile has none.'},
            {'file': 'candidate/engine/level_discovery.py', 'lines': [1074, 1082], 'effect': 'The pivot/anchor route also skips the excluded exact April2 high.'},
            {'file': 'candidate/engine/historical_PN_context.py', 'lines': [17, 44], 'effect': 'project_retained_origins only includes origins inside the current working window. Global131 is outside current offset152 but inside January offset0.'},
            {'file': 'candidate/engine/historical_PN_context.py', 'lines': [70, 80], 'effect': 'Local scanner masks come from projected origins, while full historical resolution remains stored separately.'},
        ],
        'conclusion': 'The exact April2 high is unavailable to January raw discovery because a causally known foreign PN LP2 masks its wick. It was not defeated by a nearby representative or spacing. The same full historical PN fact still exists currently, but its origin is outside the working window and intentionally not projected as a local veto. The current ordinary April2 profile and its spacing effect on89198.9 are therefore not evidence of January availability.',
        'native_presence_window_dependency_unresolved': True,
        'next_step': 'Review the boundary between the foreign-LP2 origin guard and the independently author-accepted April2/88560.1 foundation. Preserve full historical provenance and the explicit current positive author assessment. Do not restore all foreign masks, delete88560.1, or label85007.7 weak/invalid from this diagnosis. No new algorithm or repeated author question is authorized by these observations.',
        'limitations': [
            'Reads saved January and current producer outputs; only two fixed native profiles and pure retained-origin projection are replayed.',
            'No full discovery, PN resolver/scanner, selector, portfolio calculation, or automatic-order path is invoked.',
            'Catalog coverage is partial; absence there is recorded, not treated as a universal no-level proof.',
            'Nearby raw candidates are listed by actual dated physical-contact prices, not merged into one group by numerical proximity.',
            'The projection policy is diagnosed, not changed or declared a new defect. This audit does not decide whether January88560.1 should have been admitted under an alternative policy.',
            'No hindsight insertion of the current selected neighbor, no manual author-price override, and no new author question or requirement.',
        ],
        'checks': checks, 'all_checks_passed': all(checks.values()),
        'native_discovery_runs': 0, 'PN_resolver_runs': 0, 'PN_scanner_runs': 0, 'population_selector_runs': 0,
        'fixed_profile_calls': 2, 'pure_projection_calls': 1,
        'source_hashes': dict(sorted(HASHES.items())),
    }
    destination = OUT / 'neighbor_availability.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    print(json.dumps({'report': str(destination), 'checks': checks}, ensure_ascii=False))
    if not report['all_checks_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
