"""Independent bounded integration review; no repeat discovery or PN graph run."""
import ast
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import importlib
import importlib.util
import inspect
import json
from math import isclose
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'weak_68839_continuation_20261020'
OLD = T / 'sept20_breakout_attribution_20261021'
DAY = 86400000
HASHES, CHECKS = {}, {}


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path): HASHES[path.relative_to(ROOT).as_posix()] = sha(path); return path
def read(path): return json.loads(bind(path).read_text(encoding='utf-8-sig'))
def check(name, value): CHECKS[name] = bool(value)
def module(path, name, package=False):
    spec = importlib.util.spec_from_file_location(name, bind(path),
        submodule_search_locations=[str(path.parent)] if package else None)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


def main():
    bind(Path(__file__))
    verification = read(STAGE / 'result/verification.json')
    for path, expected in verification['source_hashes'].items():
        assert sha(ROOT / path) == expected, path
    HASHES.update(verification['source_hashes'])
    check('frozen_verification_and_sources_pass', verification['all_checks_passed']
          and all(verification['checks'].values()))
    previous = read(OLD / 'shadow/audit_global.json')
    before = read(BASE / 'result/snapshot.json')
    after = read(STAGE / 'result/snapshot.json')
    audit = read(STAGE / 'result/audit_global.json')
    native = read(STAGE / 'result/native_attribution.json')
    working = read(STAGE / 'result/working_selection.json')
    evaluation = read(STAGE / 'result/author_evaluation.json')
    prefix_review = read(STAGE / 'prefix_PN/report.json')
    for path, expected in prefix_review['source_hashes'].items():
        assert sha(ROOT / path) == expected, path
    HASHES.update(prefix_review['source_hashes'])
    check('actual_three_prefix_PN_source_evidence_valid', prefix_review['all_checks_passed']
          and len(prefix_review['prefixes']) == 3)
    old = {r['price']: r for r in before['selection_audit']}
    new = {r['price']: r for r in audit}
    check('native_public_shadow_all598_exact', len(old) == len(new) == 598
          and audit == previous == after['selection_audit'])
    check('raw_export_byte_identical', sha(bind(STAGE / 'result/preselection.json'))
          == sha(bind(BASE / 'result/preselection.json')))
    changed = [p for p in old if old[p] != new[p]]
    kept = {p for p, r in new.items() if r['decision'] == 'kept'}
    oldkept = {p for p, r in old.items() if r['decision'] == 'kept'}
    check('sole80092_removal_and_other597_unchanged', changed == [80092.3]
          and oldkept - kept == {80092.3} and not kept - oldkept and len(kept) == 22)
    check('raw_identities_and_origin_times_preserved',
          {(p, r['bsu_index'], r['bsu_time']) for p, r in old.items()}
          == {(p, r['bsu_index'], r['bsu_time']) for p, r in new.items()})
    protected = (81787., 97963.2, 107432.6, 117896.7, 125849.7, 90025.,
                 85211.1, 100688., 104203.9, 120321., 119844.9, 68839., 95700.1)
    check('protected_complete_audits_unchanged', all(old[p] == new[p] for p in protected))
    check('working_export_exact', working['selection_count'] == 22 and working['selection']
          == sorted([r for r in audit if r['decision'] == 'kept'], key=lambda r: r['price']))
    check('public_closed701_and_full_context_match', after['closed_D1_count'] == 701
          and after['breakout_attribution'] == native and native['working_offset'] == 152)
    check('remaining_Apr6_failure_reported', verification['failed_author_constraints']
          == ['A20261019_APR6_EXISTS_WEAK_LOCAL'] and new[83774.3] == old[83774.3]
          and not evaluation['passes_all_author_constraints'])
    check('author_evaluation_integrity', all(evaluation['legacy_evaluation']['integrity'].values())
          and all(evaluation['selection_overrides_evaluation']['integrity'].values()))

    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                   str(T / 'level_causal_lineage_20261014')]
    name = '_independent_native_breakout'
    module(STAGE / 'candidate/__init__.py', name, True)
    d = importlib.import_module(name + '.engine.level_discovery')
    selection = importlib.import_module(name + '.engine.level_selection')
    strength = importlib.import_module(name + '.engine.level_evidence_strength')
    attr = importlib.import_module(name + '.engine.breakout_attribution')
    chain = importlib.import_module(name + '.engine.breakout_chain')
    context_module = importlib.import_module(name + '.engine.historical_PN_context')
    snapshot_module = importlib.import_module(name + '.snapshot')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars = [d.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.)
            for b in market['bars'] if b['open_time_ms'] + DAY <= after['as_of_ms']]
    native_input = deepcopy(bars)
    params = d.DiscoveryParams()
    # Exact prefix caches are test fixtures only. Production calls the native
    # producer afresh; independently computed source artifacts bind its OHLC.
    actual_builder = context_module.build_historical_PN_context
    prefix_calls = []
    contexts = {n: read(STAGE / f'prefix_PN/prefix_{n}/historical_PN_context.json')
                for n in (182, 261, 696)}
    def verified_fixture(full, local, history, p):
        n = len(full)
        assert n in contexts and full == local == bars[:n] and history == {'start_index': 0}
        assert not p.current_leg_inflection
        for field in ('own_current_leg_evidence', 'excluded_level_prices', 'excluded_contacts',
                      'automatic_origin_events', 'automatic_origin_exclusions', 'research_PN_lineage_origins'):
            assert not getattr(p, field), field
        prefix_calls.append(n)
        return deepcopy(contexts[n])
    context_module.build_historical_PN_context = verified_fixture
    certificates = {}
    try:
        for n in (182, 261, 696):
            certificates[n], diagnostic = attr.boundary_certificates(bars[:n], params)
            prior = prefix_review['independent_boundaries_by_prefix'][str(n)]
            identity = lambda b: (b['origin_index'], b['kind'], b['price'], b['known_index'], b['proof_indices'])
            check(f'prefix{n}_native_certificates_equal_independent_fresh_PN',
                  diagnostic['status'] == 'verified' and list(map(identity, certificates[n])) == list(map(identity, prior)))
        # The native boundary consumer still recomputes inflections; only the
        # already proven PN producer is replaced to avoid repeating its graph.
        level = d.Level.__new__(d.Level)
        level.bsu_index, level.price = 698 - 152, 80092.3
        engine = attr.BreakoutAttribution(bars[152:], [level], params,
                                          full_bars=bars, working_offset=152)
    finally:
        context_module.build_historical_PN_context = actual_builder
    check('same_prefix_only_clean_params_passed', prefix_calls == [182, 261, 696, 696])
    check('actual_history_and_params_immutable', bars == native_input and params == d.DiscoveryParams())
    check('one_native_chain_exact_frozen_public_observation', engine.report['observations'] == native['observations']
          and len(engine.lookup) == 1)
    clean_fields = ('current_leg_inflection', 'own_current_leg_evidence', 'excluded_level_prices',
                    'excluded_contacts', 'automatic_origin_events', 'automatic_origin_exclusions', 'research_PN_lineage_origins')
    dirty = replace(params, current_leg_inflection=True, own_current_leg_evidence=({'future': 9999},),
        excluded_level_prices=(80092.3,), excluded_contacts=((1, 'L', 2.),),
        automatic_origin_events=({'future': 9999},), automatic_origin_exclusions=((2, 'H', 3.),),
        research_PN_lineage_origins=({'future': 9999},))
    cleaned = attr.clean_history_params(dirty)
    check('all_current_dynamic_manual_fields_cleared_only',
          all(not getattr(cleaned, f) for f in clean_fields) and all(getattr(cleaned, f) == getattr(dirty, f)
              for f in asdict(params) if f not in clean_fields) and dirty.current_leg_inflection)

    source_event = deepcopy((contexts[696]['external_origin_events']
                             + contexts[696]['full_history_resolution']['events'])[0])
    valid, constraints, errors = attr.closed_guard([source_event], bars[:696])
    check('closed_source_valid_and_no_mutation', valid == [source_event] and constraints and not errors)
    changes = [dict(known_index=696), dict(origin_known_index=696), dict(origin_price=0.),
               dict(known_at_ms=0), dict(confirms_level=True), dict(suppressed_contacts=[])]
    for ordinal, change in enumerate(changes):
        bad = deepcopy(source_event); bad.update(change)
        accepted, restrictions, invalid = attr.closed_guard([bad], bars[:696])
        check(f'invalid_source_guard_{ordinal}', not accepted and not restrictions and bool(invalid))
    def blocked(*args, **kwargs):
        raise RuntimeError('historical_PN_graph_unresolved_do_not_use_proposed_retained')
    context_module.build_historical_PN_context = blocked
    try:
        rejected, status = attr.boundary_certificates(bars[:696], params)
    finally:
        context_module.build_historical_PN_context = actual_builder
    check('unresolved_full_graph_fails_closed_no_proposed_parents', not rejected
          and status['status'] == 'unresolved_historical_PN' and status['no_proposed_retained_used'])
    for label, full, offset in [('mismatched_window', bars[:-1], 152), ('negative_offset', bars, -1)]:
        refused = False
        try: attr.BreakoutAttribution(bars[152:], [], params, full_bars=full, working_offset=offset)
        except ValueError: refused = True
        check(label + '_refused', refused)

    shadow_paths = read(OLD / 'shadow/applied_paths.json')
    event = deepcopy(shadow_paths[0]['native_origin_event'])
    stopping = deepcopy(shadow_paths[0]['native_stopping_context'])
    event_before, stopping_before = deepcopy(event), deepcopy(stopping)
    first = engine.adjust(event, stopping, 80092.3, 699 - 152, event['atr'], {})
    second = engine.adjust(event, stopping, 80092.3, 700 - 152, event['atr'], {})
    check('two_native_paths_exact_shadow', first == shadow_paths[0]['partition']
          and second == shadow_paths[1]['partition'])
    check('same_bar_and_to_boundary_gain_kept_negative_step_kept',
          isclose(first['adjusted_displacement'], 1694.7, abs_tol=1e-8)
          and isclose(first['breakout_excluded_positive_gain'], 4792.8, abs_tol=1e-8)
          and isclose(second['adjusted_displacement'], 1283., abs_tol=1e-8)
          and first['steps'][0]['breakout_excluded_positive_gain'] == 0.)
    for basis in ('clean_hold', 'incoming_stop', 'confirmed_inflection', None):
        alternative = dict(stopping, basis=basis)
        check('protected_context_' + str(basis), engine.adjust(event, alternative, 80092.3,
              699 - 152, event['atr'], {}) is None)
    for label, changes in [('foreign_or_own_LP', dict(confirms_level=False, entry_context_only=True)),
                           ('future_ordinary', dict(known_index=event['index'] + 1)),
                           ('opposite_endpoint', dict(kind='H')),
                           ('later_contact_not_origin', dict(index=event['index'] + 1))]:
        altered = dict(event, **changes)
        check(label + '_cannot_deduct', engine.adjust(altered, stopping, 80092.3,
              699 - 152, event['atr'], {}) is None)
    check('future_stopping_context_cannot_deduct', engine.adjust(event,
          dict(stopping, known_index=event['index'] + 1), 80092.3,
          699 - 152, event['atr'], {}) is None)
    check('no_next_closed_bar_no_deduction', engine.adjust(event, stopping, 80092.3,
          event['index'], event['atr'], {}) is None)
    row = deepcopy(engine.report['observations'][0])
    future = deepcopy(row); future['boundary']['verification_known_index'] = 696
    check('boundary_verified_at_PN_is_too_late', not chain.observe_chain(bars, 698, 80092.3, 'L', [future['boundary']]))
    check('prefix_without_following_close_no_chain', not chain.observe_chain(bars[:699], 698, 80092.3, 'L', [row['boundary']]))
    future_row = deepcopy(row); future_row['observation_known_index'] = 701
    engine.lookup = {(698, 80092.3, 'L'): [future_row]}
    check('future_chain_cannot_deduct', engine.adjust(event, stopping, 80092.3,
          699 - 152, event['atr'], {}) is None)
    engine.lookup = {(698, 80092.3, 'L'): [row]}
    all_contexts = {(event['index'], event['kind']): stopping}
    standard = selection.ordinary_departures(bars[152:], 80092.3, [event], params, contexts=all_contexts)
    adjusted = selection.ordinary_departures(bars[152:], 80092.3, [event], params,
                                            contexts=all_contexts, attribution=engine)
    check('native_one_origin_recount_matches_shadow', bool(standard) and not adjusted)
    check('inputs_event_and_stopping_context_not_mutated', event == event_before and stopping == stopping_before)

    # Geometric H/L reflection of the same actual OHLC. PN is NOT recomputed
    # under reflected data; this checks the typed chain and path consumer only.
    axis = 300000.
    mirrored = [d.Bar(b.open_time, axis-b.open, axis-b.low, axis-b.high, axis-b.close, b.volume) for b in bars]
    boundary = deepcopy(row['boundary']); boundary['price'] = axis-boundary['price']; boundary['kind'] = 'L'
    reflected = chain.observe_chain(mirrored, 698, axis-80092.3, 'H', [boundary])
    mirror_engine = attr.BreakoutAttribution.__new__(attr.BreakoutAttribution)
    mirror_engine.offset = 152
    mirror_engine.rows = [dict(open_time_ms=b.open_time, open=b.open, high=b.high, low=b.low, close=b.close) for b in mirrored]
    mirror_engine.lookup = {(698, axis-80092.3, 'H'): reflected}
    mirror_engine.applied = {}
    reflected_event = dict(event, kind='H', price=axis-80092.3)
    reflected_partition = mirror_engine.adjust(reflected_event, stopping, axis-80092.3, 699-152, event['atr'], {})
    check('H_L_reflected_chain_and_path_symmetric', len(reflected) == 1 and reflected_partition is not None
          and all(isclose(reflected_partition[f], first[f], abs_tol=1e-8) for f in
              ('adjusted_displacement', 'adjusted_path', 'breakout_excluded_positive_gain')))
    deduction = first['breakout_excluded_positive_gain']
    dedup = engine.adjust(event, stopping, 80092.3, 699-152, event['atr'], {699-152: deduction})
    check('existing_LP_deduction_never_counted_twice', isclose(dedup['adjusted_displacement'], first['adjusted_displacement'])
          and dedup['breakout_excluded_positive_gain'] == 0.)

    # Public-wrapper seam: its closed-bar contract is independently checked
    # with future malformed OHLC; production graph run is root's saved report.
    original_discovery = d.discover_levels
    calls = []
    def capture(observed, p, **kwargs):
        calls.append((deepcopy(observed), p, kwargs)); return []
    d.discover_levels = capture
    poisoned = deepcopy(market['bars'])
    for b in poisoned:
        if b['open_time_ms'] + DAY > after['as_of_ms']:
            for field in ('open', 'high', 'low', 'close'): b[field] = -1.
    try:
        snapshot_module.discover_author_daily_levels(poisoned, after['as_of_ms'])
        snapshot_module.discover_author_daily_levels(poisoned, after['as_of_ms'], raw=True)
    finally: d.discover_levels = original_discovery
    check('snapshot_filters_future_before_validation_and_forwards_full_closed_history',
          len(calls) == 2 and all(x[0] == bars and x[2]['interval'] == '1d'
              and 'breakout_attribution_audit' in x[2] for x in calls))
    check('raw_public_mode_disables_working_selector', calls[0][1].working_selection
          and not calls[1][1].working_selection)
    selection_source = inspect.getsource(selection.select_working_levels)
    strength_tree = ast.parse(inspect.getsource(strength.origin_evidence))
    own_calls = [n for n in ast.walk(strength_tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == 'ordinary_departures']
    selector_tree = ast.parse(selection_source)
    evidence_calls = [n for n in ast.walk(selector_tree) if isinstance(n, ast.Call)
                      and isinstance(n.func, ast.Name) and n.func.id == 'origin_evidence']
    forwarded = lambda call: any(k.arg == 'attribution' and isinstance(k.value, ast.Name)
                                and k.value.id == 'attribution' for k in call.keywords)
    check('both_origin_evidence_routes_and_own_reaction_receive_same_attribution', len(own_calls) == 1
          and len(evidence_calls) == 2 and all(map(forwarded, own_calls + evidence_calls)))
    module_tree = ast.parse(inspect.getsource(attr))
    check('native_attribution_no_file_or_saved_ledger_reads', not any(isinstance(n, ast.Call)
          and ((isinstance(n.func, ast.Name) and n.func.id in ('open', 'Path', 'eval', 'exec'))
               or (isinstance(n.func, ast.Attribute) and n.func.attr in ('read_text', 'read_bytes', 'load', 'loads')))
          for n in ast.walk(module_tree)))
    baseline_files = {p.relative_to(BASE / 'candidate').as_posix(): p for p in (BASE / 'candidate').rglob('*.py')}
    candidate_files = {p.relative_to(STAGE / 'candidate').as_posix(): p for p in (STAGE / 'candidate').rglob('*.py')}
    changed_files = sorted(k for k in baseline_files if sha(baseline_files[k]) != sha(candidate_files[k]))
    added_files = sorted(set(candidate_files) - set(baseline_files))
    check('bounded_code_footprint_only_expected_hooks_and_modules', changed_files == [
        'engine/level_discovery.py', 'engine/level_evidence_strength.py', 'engine/level_selection.py', 'snapshot.py']
          and added_files == ['engine/breakout_attribution.py', 'engine/breakout_chain.py', 'engine/breakout_path.py'])
    for mod in list(sys.modules.values()):
        path = getattr(mod, '__file__', None)
        if path:
            path = Path(path).resolve()
            if path.is_file() and path.suffix == '.py' and path.is_relative_to(ROOT): bind(path)
    check('all_bound_sources_unchanged', all(sha(ROOT / p) == h for p, h in HASHES.items()))
    result = dict(schema='independent_native_breakout_integration_review_v1',
        all_checks_passed=all(CHECKS.values()), checks=CHECKS, source_hashes=HASHES,
        verification_scope='Saved complete public598/shadow equality; independent actual3-prefix PN evidence; native boundary consumer rerun using exact verified PN fixtures, one-origin accounting/causal controls, H/L reflection, snapshot seam. No repeated full graph or598 selector run.',
        corrected_during_review=['Optional attribution was missing from origin_evidence own reaction recount. Corrected with root authorization before native/public verification; both selector call sites now forward it.'],
        changed_code_files=changed_files, added_code_files=added_files,
        counts=verification['counts'], selected_removed=verification['selected_removed'], selected_added=verification['selected_added'],
        remaining_author_failures=verification['failed_author_constraints'],
        findings=[
            'Full-prefix PN is rebuilt from closed OHLC with current dynamic/manual tuples removed. Saved/current-retained PN subsets are not production inputs.',
            '81787 is independently structurally confirmed before the Sep18 PN; proof verifies structural availability, not earliest historical working selection.',
            'Only the exact fresh-origin ordinary rejection_tail route changes. Existing own held/incoming/inflection and LP roles are preserved.',
            'The consumer retains same-bar and below-boundary gain and negative steps. Only further breakout gain is partitioned; existing LP deductions cannot duplicate it.',
            'The two other screened origins have no matching proven boundary and remain unlabelled.',
            'All597 other audits, protected origins, old10 comparisons and selection overrides remain unchanged; Apr6 remains an explicit error.',
            'The adjacent PN/LP/held-close sequence is a bounded engineering hypothesis, not a universal author rule or a numerical pullback definition.'],
        limitations=[
            'Only BTC D1 current701-bar fixture has complete public-discovery equivalence; no cross-market performance or profitability claim.',
            'Reflected controls verify chain geometry/path arithmetic, not a new full PN graph over mirrored history.',
            'Certificate proof fields later than its native first confirmation can conservatively refuse partition; no earliest-working availability is inferred.',
            'Raw export is preserved byte-for-byte from baseline; full fresh discovery equality is separately established through all598 native audit identities and content.'],
        diagnostic_publication_allowed=all(CHECKS.values()),
        bounded_research_candidate_promotion_allowed=all(CHECKS.values()),
        production_promotion_allowed=False, all_author_constraints_solved=False)
    (OUT / 'review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(dict(all_checks_passed=all(CHECKS.values()), checks=len(CHECKS),
        failed=[k for k, v in CHECKS.items() if not v], source_bindings=len(HASHES))))
    assert all(CHECKS.values())


if __name__ == '__main__': main()
