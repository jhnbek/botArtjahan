"""Engineering checks against frozen whole-corpus preselection and OHLC.

This harness captures effective parameters without rerunning native discovery.
The production-shaped research API itself uses no monkeypatch or saved labels.
Full native reruns and temporal diagnosis are recorded separately by the caller.
"""
from copy import deepcopy
from dataclasses import replace
import importlib
import importlib.util
import sys
from prepare import OUT, ROOT, T, BASE, Q, RAW, read, write, sha

sys.path[:0] = [str(ROOT), str(Q)]
C = OUT/'candidate'
NAME = '_mirror_integration_checks'
spec = importlib.util.spec_from_file_location(NAME, C/'__init__.py', submodule_search_locations=[str(C)])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
d = importlib.import_module(NAME+'.engine.level_discovery')
s = importlib.import_module(NAME+'.engine.level_structure')
h = importlib.import_module(NAME+'.engine.level_history')
o = importlib.import_module(NAME+'.engine.historical_mirror_observation')
r = importlib.import_module(NAME+'.engine.historical_mirror_relation')


def fixture():
    snapshot = read(BASE/'result/snapshot.json')
    full = [d.Bar(x['open_time_ms'], x['open'], x['high'], x['low'], x['close'], 0.)
            for x in read(RAW)['bars'] if x['open_time_ms']+o.DAY <= snapshot['as_of_ms']]
    bars, history = h.daily_level_history(full, interval='1d', as_of_ms=snapshot['as_of_ms'])
    lineage = read(BASE/'result/historical_PN_context.json')
    captured = {}
    class Captured(Exception): pass
    def capture(bars, preferred, params):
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
    context = dict(prehistory=full[:history['start_index']], working_offset=history['start_index'],
                   is_daily=True, requested_as_of_ms=snapshot['as_of_ms'])
    rows = read(BASE/'result/preselection.json')
    return bars, rows, captured['params'], s.atr_series(bars, 14), lineage, context


def main():
    bars, rows, params, atrs, lineage, context = fixture()
    def observe(**changes):
        args = dict(bars=bars, raw_rows=rows, returned_levels=[], params=params, atrs=atrs,
            min_separation_bars=d.DiscoveryParams().paranormal_lookback, working_selection=True,
            historical_PN_context=lineage, observation_context=context, selected_identities=set())
        args.update(changes)
        return o.observe_historical_mirrors(**args)
    result = observe()
    write('engineering/observation_from_frozen_preselection.json', result)
    checks = []
    def check(name, condition):
        checks.append(dict(name=name, passed=bool(condition)))
        if not condition:
            raise AssertionError(name)
    check('all_598_raw_candidates_evaluated', result.get('coverage', {}).get('raw_candidates_evaluated') == 598)
    check('same_five_native_foundation_proofs', result['coverage']['eligible_later_native_origins'] == 5)
    check('only_one_historical_relation', len(result['relations']) == 1)
    target = result['relations'][0]
    old, later, price = target['old_index'], target['origin_index'], target['quoted_price']
    check('expected_identity_assessed_only_after_detection',
          target['old_date_UTC'].startswith('2025-11-13') and target['origin_date_UTC'].startswith('2026-01-14'))
    proof = next(x for x in result['foundation_proofs'] if x['origin_index'] == later)
    priors = [dict(price=x['price'], kind=x['kind'], origin_index=x['origin_index'],
                   known_index=x['known_index']) for x in result['foundation_proofs']]
    def call(**changes):
        args = dict(bars=bars, old_index=old, later_index=later, later_kind='H', foundation=proof,
            atrs=atrs, params=params, foreign_events=params.automatic_origin_events,
            prior_foundations=priors, classify_piercing=o.classify_level_piercing,
            min_separation_bars=d.DiscoveryParams().paranormal_lookback, prehistory=context['prehistory'])
        args.update(changes)
        return r.historical_relation(**args)
    check('ordinary_contact_remains_false', s.confirming_contact(bars, old, price, 'L', params, atrs) is None)
    check('inclusive_003_piercing_unchanged', target['old_geometric_piercing_at_later_quote']['breakout_confirmed'])
    check('current_closed_cutoff_not_constituent_backdating',
          target['known_at_ms'] == bars[-1].open_time+o.DAY
          and target['known_index'] > target['constituent_foundation_known_index'])
    check('working_membership_not_inferred_from_raw', target['raw_candidate_present']
          and target['selected_in_working_snapshot'] is False)
    selected = observe(selected_identities={(later, price)})['relations'][0]
    check('selected_membership_independent_of_nearest_display_window',
          selected['selected_in_working_snapshot'] is True and selected['returned_in_snapshot'] is False)
    check('actual_full_PN_LP1_role_retained', len(target['former_LP1_wick_later_confirmations']) == 1
          and any('full_PN_role_ledger' in x.get('observation_role_provenance', [])
                  for x in target['historical_role_sources_retained']))
    check('all_full_PN_endpoint_roles_considered', result['coverage']['full_PN_role_events_considered'] == len(lineage['full_history_resolution']['events']))
    raw_result = observe(working_selection=False)
    check('raw_mode_selection_is_unknown', raw_result['relations'][0]['selected_in_working_snapshot'] is None)
    check('missing_pre_history_is_unavailable', observe(observation_context={})['status'].startswith('unavailable'))
    projected_only = {key: value for key, value in lineage.items() if key != 'full_history_resolution'}
    check('projected_only_PN_context_is_unavailable', observe(historical_PN_context=projected_only)['status'].startswith('unavailable'))
    check('full_retained_PN_coverage', result['coverage']['full_retained_PN_origins_considered'] ==
          len(lineage['full_history_resolution']['retained_origins']))
    no_events = deepcopy(lineage)
    no_events['full_history_resolution'].pop('events')
    check('missing_full_PN_event_coverage_is_unavailable', observe(historical_PN_context=no_events)['status'].startswith('unavailable'))
    bad_lineage = deepcopy(lineage)
    bad_lineage['full_history_resolution']['retained_origins'][0]['known_index'] = len(bars)+len(context['prehistory'])
    check('future_full_PN_witness_blocks_observation', observe(historical_PN_context=bad_lineage)['status'].startswith('unavailable'))
    early_context = {**context, 'requested_as_of_ms': bars[-1].open_time}
    check('unclosed_last_bar_blocks_observation', observe(observation_context=early_context)['status'].startswith('unavailable'))
    negatives = []
    def reject(name, **changes):
        value = call(**changes)
        negatives.append(dict(name=name, result=value))
        check(name, not value['accepted_relation'])
    reject('circular_foundation_rejected', foundation={**proof, 'independent_of_this_relation': False})
    reject('future_foundation_witness_rejected', foundation={**proof, 'known_index': len(bars)})
    reject('missing_actual_native_candidate_rejected', foundation={})
    reject('truncated_prefix_cannot_reuse_final_availability', bars=bars[:-1], atrs=atrs[:-1])
    reject('nearby_preexisting_foundation_rejected', prior_foundations=[dict(price=price+1, known_index=old-1)])
    source = deepcopy(target['historical_role_sources_retained'][0])
    for role in ('false_breakout', 'false_breakout_two_bar', 'unresolved'):
        reject(role+'_role_rejected', foreign_events=[{**source, 'role': role}])
    reject('future_historical_role_rejected', foreign_events=[{**source, 'known_index': len(bars)}])
    reject('future_parent_role_rejected', foreign_events=[{**source, 'origin_known_index': old+1}])
    reject('same_zone_chop_rejected', foreign_events=[{**source, 'origin_price': price}])
    reject('return_inside_foreign_chop_rejected', foreign_events=[{**source, 'origin_price': bars[old].close-1}])
    reject('orphan_automatic_exclusion_rejected', foreign_events=[])
    reject('manual_old_exclusion_rejected', params=replace(params,
        excluded_contacts=((bars[old].open_time, 'L', price),)))
    reject('manual_later_exclusion_rejected', params=replace(params,
        excluded_contacts=((bars[later].open_time, 'H', price),)))
    full_LP1 = deepcopy(target['former_LP1_wick_later_confirmations'][0]['LP_event'])
    check('proved_former_LP1_wick_can_receive_later_typed_confirmation',
          call(foreign_events=[source, full_LP1])['accepted_relation'])
    reject('LP1_without_full_provenance_rejected', foreign_events=[source,
        {**full_LP1, 'observation_role_provenance': []}])
    reject('LP1_without_retained_parent_rejected', foreign_events=[source,
        {**full_LP1, 'observation_parent_in_full_retained_PN_subset': False}])
    for field, value in [('indices', [old, old+1]), ('participating_indices', [old, old+1]),
                         ('known_index', old+1), ('known_at_ms', bars[old+1].open_time+o.DAY),
                         ('origin_index', later), ('origin_price', price)]:
        reject('LP1_invalid_'+field+'_rejected', foreign_events=[source,
            {**full_LP1, 'full_PN_role_identity': {**full_LP1['full_PN_role_identity'], field: value}}])
    reject('full_PN_LP2_remains_strict', foreign_events=[source, {**full_LP1, 'role': 'false_breakout_two_bar'}])
    prehistory = list(context['prehistory'])
    first = prehistory[0]
    prehistory[0] = d.Bar(first.open_time, first.open, price, first.low, first.close, first.volume)
    reject('prewindow_exact_quote_rejected', prehistory=prehistory)
    # A PN outside the local projection still participates in the nearby-line
    # guard; this synthetic full-history witness deliberately is not projected.
    prehistory[0] = d.Bar(first.open_time, first.open, price+1, first.low, first.close, first.volume)
    full_lineage = deepcopy(lineage)
    full_lineage['full_history_resolution']['retained_origins'].append(dict(index=0, known_index=0,
        known_at_ms=first.open_time+o.DAY, price=price+1, kind='H'))
    guarded = observe(historical_PN_context=full_lineage,
                      observation_context={**context, 'prehistory': prehistory})
    check('prewindow_full_PN_nearby_line_not_lost', guarded['status'] == 'observed'
          and not any(x['origin_index'] == later for x in guarded['relations']))
    orphan = (bars[later].open_time, 'H', price)
    orphan_params = replace(params, automatic_origin_exclusions=(*params.automatic_origin_exclusions, orphan))
    check('orphan_constraints_not_erased_by_closed_projection', orphan in o.closed_params(orphan_params, later+1).automatic_origin_exclusions)
    check('orphan_later_foundation_not_eligible', not any(x['origin_index'] == later for x in observe(params=orphan_params)['foundation_proofs']))
    malformed = {**source, 'known_index': None}
    malformed_params = replace(params, automatic_origin_events=(malformed,))
    malformed_constraint = tuple(malformed['suppressed_contacts'][0][key] for key in ('timestamp', 'kind', 'price'))
    check('malformed_known_role_exclusion_not_lost', malformed_constraint in o.closed_params(malformed_params, later+1).automatic_origin_exclusions)
    frozen = o.capture_native_foundations([d.Level(price=price, bsu_index=later,
        bsu_time='', side='resistance', inflection_check=deepcopy(proof['native_proof']))])
    mutable = d.Level(price=price, bsu_index=later, bsu_time='', side='resistance',
                      inflection_check=deepcopy(proof['native_proof']))
    held = o.capture_native_foundations([mutable])
    mutable.inflection_check['status'] = 'changed_by_selector'
    check('native_proof_capture_not_mutable_selector_reference', held == frozen)
    write('engineering/negative_guards.json', negatives)
    write('engineering/checks.json', dict(checks=checks, all_checks_passed=all(x['passed'] for x in checks),
        full_discovery_rerun=False, frozen_preselection_fixture=True,
        source_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [RAW,
            BASE/'result/preselection.json', BASE/'result/historical_PN_context.json']},
        candidate_sha256={p.relative_to(C).as_posix():sha(p) for p in C.rglob('*.py')}))
    lecture = ROOT/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md'
    write('engineering/integration_scope.json', dict(
        primary_source=dict(path=lecture.relative_to(ROOT).as_posix(), sha256=sha(lecture),
            lines=[77, 99], exact_context='\n'.join(lecture.read_text(encoding='utf-8').splitlines()[76:99]),
            supported_meaning='The earlier mirror endpoint may have been only a wick before the later opposite endpoint.'),
        observation_type='historical_mirror_price_association',
        integration='Frozen thin native rows captured before selection; observer runs after native selection and validation.',
        unchanged=['ordinary_contact', '0.03_percent_inclusive_piercing', 'PN_graph', 'level_geometry',
            'level_strength', 'level_selection', 'old_author_role_evaluator', 'own_limit_addition', 'March_own_role'],
        emitted_location='snapshot.historical_mirror_relations; audit and coverage in snapshot.historical_mirror_observation',
        raw_semantics='All independently discovered raw rows assessed, even if not returned; no typed relation admits a candidate.',
        selected_semantics='selected_in_working_snapshot uses exact native selection before nearest display filter; returned_in_snapshot is separate; selection null for raw=True.',
        causal_semantics='known is the last supplied closed D1; constituent confirmation is separate and is not earliest actual discovery.',
        coverage='Every supplied prewindow OHLC checked for an earlier exact quote; full retained PN subset and all full-PN endpoint-role events are used before projection.',
        former_LP1_scope='An actual full-PN-ledger single-bar LP1 with retained parent outside own zone may be historically associated only after independently admitted later native ordinary confirmation. Original LP role and zero strength remain.',
        scope_limit='Local native proofs plus full retained PN subset do not prove absence of all preexisting level types.',
        numerical_authority='Existing mirror precision, overlap, touch-zone, separation, and ordinary-departure parameters are unchanged engineering heuristics.',
        author_source_inputs_to_detector=False, manual_level_prices_or_dates_in_detector=False,
        full_discovery_and_temporal_replay='Separate root-owned result directories; frozen-fixture checks alone are not full-engine availability proof.'))
    print(f'{len(checks)} engineering checks passed; 598 rows, 5 native proofs, 1 typed relation.', flush=True)


if __name__ == '__main__':
    main()
