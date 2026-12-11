"""Independent bounded review: artifacts, observer isolation, causal refusals.

No full replay is duplicated. Replay artifacts are compared directly and bound
by SHA; independent guard tests use the original OHLC and frozen native proof.
"""
import ast
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'own_limit_scope_20261016'
C = OUT / 'candidate'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
checks, hashes, guard_results = {}, {}, {}
sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014')]
sys.dont_write_bytecode = True


def sha(path):
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    hashes[path.relative_to(ROOT).as_posix()] = value
    return value


def read(path):
    sha(path)
    return json.loads(path.read_text(encoding='utf-8-sig'))


def check(name, passed):
    checks[name] = bool(passed)


name = '_mirror_independent_bounded_review'
spec = importlib.util.spec_from_file_location(name, C / '__init__.py', submodule_search_locations=[str(C)])
pkg = importlib.util.module_from_spec(spec)
sys.modules[name] = pkg
spec.loader.exec_module(pkg)
d = importlib.import_module(name + '.engine.level_discovery')
s = importlib.import_module(name + '.engine.level_structure')
h = importlib.import_module(name + '.engine.level_history')
m = importlib.import_module(name + '.engine.historical_mirror_relation')
o = importlib.import_module(name + '.engine.historical_mirror_observation')
from knowledge_bot.scenario_author_piercing import classify_level_piercing

bindings = read(OUT / 'source_bindings.json')
check('frozen_source_bindings_current', all(sha(ROOT / path) == expected for path, expected in bindings.items()))
runtime = read(OUT / 'runtime_before.json')
check('all_191_runtime_and_active_model_bindings_unchanged', len(runtime) == 191 and all(sha(ROOT / path) == expected for path, expected in runtime.items()))
lecture = ROOT / 'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md'
check('primary_lecture_source_matches_reviewed_bytes', sha(lecture) == '7a327d9b54b917e895516746e5704e694074cadf4a22f66377306c78c5dda7d9')
later_contact_primary_sources = [
    ROOT / 'knowledge/catalog/lectures/5acffb0221301ca34485e8864a41661db8fda1964de2e242c9d72e5f691b0515/source_unit-0001.md',
    ROOT / 'knowledge/catalog/lectures/59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md',
    ROOT / 'knowledge/catalog/lectures/c61484c519b74cfad7c64cf72cbb222abf04b08471e1d585495271b6ac5af9e1/source_unit-0001.md',
    ROOT / 'knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',
]
for path in later_contact_primary_sources:
    sha(path)
author_positive = read(T / 'author_97963_roles_20261015/author_instruction.json')
foreign_scope = read(T / 'foreign_contact_scope_20261014/author_instruction.json')
check('exact_author_November_positive_and_later_origin_preserved',
      author_positive['confirmation']['global_index'] == 387 and author_positive['origin']['global_index'] == 449
      and 'Nov13 is accepted as confirmation of this reviewed level.' in author_positive['confirmed_meaning'])

changed = []
for path in C.rglob('*.py'):
    prior = BASE / 'candidate' / path.relative_to(C)
    if not prior.exists() or sha(path) != sha(prior):
        changed.append(path.relative_to(C).as_posix())
    sha(path)
check('only_four_observer_integration_files_changed', set(changed) == {
    'snapshot.py', 'engine/level_discovery.py', 'engine/historical_mirror_relation.py',
    'engine/historical_mirror_observation.py'})
check('no_removed_candidate_files', all((C / p.relative_to(BASE / 'candidate')).exists() for p in (BASE / 'candidate').rglob('*.py')))
for relative in ['engine/historical_mirror_relation.py', 'engine/historical_mirror_observation.py']:
    source = (C / relative).read_text(encoding='utf-8-sig')
    tree = ast.parse(source)
    constants = [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant)]
    check(relative + '_no_teacher_price_date_symbol_overrides', not any(value in constants for value in [97963.2, 97931., 98979.9, '2025-11-13', '2026-01-14', '2024-11-25', 'BTCUSDT']))
    check(relative + '_no_author_label_or_filesystem_input', not any(isinstance(value, str) and any(word in value for word in ['role_supervision.json', 'user_level_feedback.jsonl', 'source_preferences', 'training/']) for value in constants))
discovery = (C / 'engine/level_discovery.py').read_text(encoding='utf-8-sig')
inner = discovery[discovery.index('def _discover_levels_in_window'):discovery.index('def build_drawn_level_candidate')]
check('native_proof_copy_precedes_selector_and_observer_follows_final_sort',
      inner.index('native_observation_rows = capture_native_foundations(levels)') < inner.index('levels = select_working_levels(')
      < inner.index('levels.sort(') < inner.index('observation_audit.update(observe_historical_mirrors('))
check('selected_identity_capture_precedes_nearest_display_filter',
      inner.index('levels = select_working_levels(') < inner.index('selected_observation_identities =')
      < inner.index('levels = [lv for lv in levels if lv.distance_atr <= p.nearest_window_atr]'))
baseline_tree = ast.parse((BASE / 'candidate/engine/level_discovery.py').read_text(encoding='utf-8-sig'))
candidate_tree = ast.parse(discovery)
before_class = next(node for node in baseline_tree.body if isinstance(node, ast.ClassDef) and node.name == 'Level')
after_class = next(node for node in candidate_tree.body if isinstance(node, ast.ClassDef) and node.name == 'Level')
check('Level_dataclass_schema_unchanged', ast.dump(before_class) == ast.dump(after_class))

old = read(BASE / 'result/snapshot.json')
oldrows = read(BASE / 'result/preselection.json')
raw = read(RAW)
full = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.) for r in raw['bars'] if r['open_time_ms'] + 86400000 <= old['as_of_ms']]
bars, history = h.daily_level_history(full, interval='1d', as_of_ms=old['as_of_ms'])
offset = history['start_index']
closed_cutoff = full[-1].open_time + 86400000
atrs = s.atr_series(bars, s.StructureParams().atr_period)
prior_review = read(BASE / 'november_research/review.json')
proofs = read(BASE / 'november_research/foundation_proofs.json')
prototype_relations = read(BASE / 'november_research/relations.json')
target_old = prior_review['Nov13_facts']['bar']['index']
target_later = prototype_relations[0]['origin_index']
proof = next(row for row in proofs if row['origin_index'] == target_later)
price = proof['price']
event = deepcopy(prior_review['Nov13_facts']['foreign_events'][0])
constraints = tuple((c['timestamp'], c['kind'], c['price']) for c in event['suppressed_contacts'])
params = replace(s.StructureParams(), automatic_origin_events=(event,), automatic_origin_exclusions=constraints)


def call(**changes):
    arguments = dict(foundation=proof, atrs=atrs, params=params, foreign_events=(event,),
        prior_foundations=[], classify_piercing=classify_level_piercing,
        min_separation_bars=d.DiscoveryParams().paranormal_lookback, prehistory=full[:offset])
    supplied = changes.pop('bars', bars)
    old_index = changes.pop('old_index', target_old)
    later_index = changes.pop('later_index', target_later)
    arguments.update(changes)
    return m.historical_relation(supplied, old_index, later_index, 'H', **arguments)


def refused(label, expected, **changes):
    result = call(**changes)
    guard_results[label] = result.get('reason')
    check(label, not result['accepted_relation'] and result.get('reason') == expected)


target = call()
check('deliberately_incomplete_local_fixture_reproduces_rejected_prototype', target['accepted_relation'])
check('ordinary_contact_remains_false_even_without_foreign_suppression', s.confirming_contact(bars, target_old, price, 'L', s.StructureParams(), atrs) is None)
check('actual_piercing_above_003_percent_remains_breakout', target['old_geometric_piercing_at_later_quote']['breakout_confirmed'] and target['old_geometric_piercing_at_later_quote']['author_breakout_percent'] == 0.03)
check('association_grants_no_contact_strength_selection_or_PN', not target['ordinary_contact_at_quoted_price_granted'] and target['strength_bonus'] == 0 and not target['positive_LP_strength_granted'] and not target['entry_or_selection_changed'] and not target['foundation_or_PN_admission_changed'])
check('availability_uses_full_observed_cutoff_not_native_confirmation', target['known_at_ms'] == closed_cutoff and target['known_index'] == len(bars)-1 and target['constituent_foundation_known_at_ms'] < target['known_at_ms'] and not target['first_actual_full_engine_availability_known'])
for index, kind, label in [(target_old, 'L', 'manual_old_endpoint_exclusion'), (target_later, 'H', 'manual_later_endpoint_exclusion')]:
    refused(label, 'explicit_contact_exclusion_not_overridden', params=replace(params, excluded_contacts=((bars[index].open_time, kind, price),)))
refused('orphan_historical_exclusion', 'orphan_automatic_historical_endpoint_exclusion', foreign_events=())
for role in ['false_breakout', 'false_breakout_two_bar']:
    refused(role + '_old_endpoint_veto', 'historical_endpoint_is_observed_foreign_false_breakout', foreign_events=({**event, 'role': role},))
for field, value in [('known_index', len(bars)), ('known_index', None), ('origin_known_index', target_old), ('origin_index', target_old), ('confirms_level', True)]:
    refused('invalid_event_' + field + '_' + str(value), 'unresolved_or_future_historical_endpoint_role', foreign_events=({**event, field: value},))
refused('unknown_old_endpoint_role', 'unresolved_historical_endpoint_role', foreign_events=({**event, 'role': 'unknown'},))
refused('same_zone_chop_veto', 'historical_endpoint_chops_preexisting_same_zone', foreign_events=({**event, 'origin_price': price},))
refused('foreign_chop_return_inside_veto', 'foreign_chop_returns_inside_foreign_line', foreign_events=({**event, 'origin_price': bars[target_old].close - 1.},))
refused('known_nearby_foundation_veto', 'preexisting_nearby_foundation_requires_causal_role_resolution', prior_foundations=[dict(price=price+1, known_index=target_old-1, origin_index=target_old-2)])
for field, value in [('independent_of_this_relation', False), ('ordinary_departure_validated', False), ('known_index', len(bars)), ('available_in_supplied_snapshot_index', len(bars)), ('known_index', True), ('status', 'pending'), ('price', price+1)]:
    refused('invalid_foundation_' + field + '_' + str(value), 'later_own_foundation_not_independently_proved_in_prefix', foundation={**proof, field: value})
refused('missing_foundation', 'later_own_foundation_not_independently_proved_in_prefix', foundation={})
refused('truncated_prefix_cannot_reuse_later_snapshot_proof', 'later_own_foundation_not_independently_proved_in_prefix', bars=bars[:-1], atrs=atrs[:-1])
changed_bars = deepcopy(bars)
j = target_old - 2
changed_bars[j] = d.Bar(bars[j].open_time, min(bars[j].open, price), price, min(bars[j].low, price), min(bars[j].close, price), 0.)
refused('earlier_exact_quote_veto', 'earlier_exact_quote_requires_causal_role_resolution', bars=changed_bars)
prior = full[0]
refused('prewindow_exact_quote_veto', 'prewindow_exact_quote_requires_causal_role_resolution', prehistory=[d.Bar(prior.open_time, min(prior.open,price), price, min(prior.low,price), min(prior.close,price), 0.)])
refused('overlapping_prehistory_veto', 'prehistory_overlaps_working_prefix', prehistory=[bars[0]])
refused('missing_endpoint_prior_ATR', 'prior_closed_scale_unavailable', atrs=[])

# Capture must survive a selector that overwrites a proof in-place.
level = SimpleNamespace(bsu_index=target_later, price=price, inflection_check=deepcopy(proof['native_proof']))
capture = o.capture_native_foundations([level])
level.inflection_check['status'] = 'selector_rewritten'
check('native_capture_is_deep_copy_before_role_mutation', capture[0]['inflection_check'] == proof['native_proof'])
check('closed_params_preserves_unproven_orphan_exclusion', o.closed_params(replace(params, automatic_origin_events=()), target_later+1).automatic_origin_exclusions == constraints)
malformed_event = {**event, 'known_index': None}
check('closed_params_preserves_malformed_provenance_exclusion', o.closed_params(replace(params, automatic_origin_events=(malformed_event,)), target_later+1).automatic_origin_exclusions == constraints)

# Context refusals are independent of any positive fixture or teacher identity.
lineage = read(BASE / 'result/historical_PN_context.json')
context = dict(prehistory=full[:offset], working_offset=offset, is_daily=True, requested_as_of_ms=old['as_of_ms'])


def observe(context_value=context, lineage_value=lineage, supplied=bars):
    return o.observe_historical_mirrors(supplied, [], [], params, atrs,
        min_separation_bars=d.DiscoveryParams().paranormal_lookback,
        working_selection=True, historical_PN_context=lineage_value,
        observation_context=context_value)


check('complete_empty_fixture_is_observed_not_invalid', observe()['status'] == 'observed')
check('missing_full_history_lineage_is_unavailable', observe(lineage_value={})['status'] == 'unavailable_incomplete_history_context')
check('partial_prehistory_is_unavailable', observe(context_value={**context, 'prehistory': full[1:offset]})['status'] == 'unavailable_incomplete_history_context')
check('future_closed_bar_is_unavailable', observe(context_value={**context, 'requested_as_of_ms': closed_cutoff-1})['status'] == 'unavailable_invalid_closed_history_context')
bad_lineage = deepcopy(lineage)
bad_lineage['full_history_resolution']['retained_origins'][0]['known_at_ms'] += 1
check('PN_identity_mismatch_is_unavailable', observe(lineage_value=bad_lineage)['status'] == 'unavailable_invalid_full_retained_PN_identity')
bad_lineage = deepcopy(lineage)
bad_lineage['full_history_resolution']['blocked_external_late_reclassification'] = True
check('unresolved_full_history_reclassification_is_unavailable', observe(lineage_value=bad_lineage)['status'] == 'unavailable_invalid_closed_history_context')

# Rebuild effective structural parameters up to the first discovery call only.
# Native discovery, PN resolution and the selector are not duplicated here.
captured_params = {}
class ParametersCaptured(Exception):
    pass


def stop_before_discovery(supplied_bars, preferred, effective_params):
    captured_params['params'] = effective_params
    raise ParametersCaptured()


saved_discovery = d.discover_strong_levels
d.discover_strong_levels = stop_before_discovery
try:
    d._discover_levels_in_window(bars, d.DiscoveryParams(), historical_PN_context=lineage)
except ParametersCaptured:
    pass
finally:
    d.discover_strong_levels = saved_discovery
effective_params = captured_params['params']
before_rows, before_params, before_lineage = deepcopy(oldrows), deepcopy(effective_params), deepcopy(lineage)
fresh = o.observe_historical_mirrors(bars, oldrows, [], effective_params, atrs,
    min_separation_bars=d.DiscoveryParams().paranormal_lookback, working_selection=True,
    historical_PN_context=lineage, observation_context=context)
check('independent_readonly_all598_adapter_has_five_native_origins_one_typed_relation',
      fresh['coverage']['raw_candidates_evaluated'] == 598 and fresh['coverage']['eligible_later_native_origins'] == 5 and len(fresh['relations']) == 1)
check('all598_observer_does_not_mutate_native_rows_params_or_PN', oldrows == before_rows and effective_params == before_params and lineage == before_lineage)
full_lp_sources = [e for e in lineage['full_history_resolution']['events']
    if e.get('role') in ('false_breakout', 'false_breakout_two_bar')
    and any(c['index'] == target_old+offset and c['kind'] == 'L' for c in e.get('suppressed_contacts', []))]
fresh_target = fresh['relations'][0]
verified_LP = next(e for e in fresh_target['historical_role_sources_retained'] if e['role'] == 'false_breakout')
full_target_event = next(e for e in full_lp_sources if e['origin_index'] == 34 and e['origin_price'] == 98979.9)
check('real_full_history_LP_source_preserved_exactly_in_typed_observation',
      h.rebase_bar_indices(verified_LP['full_PN_role_identity'], offset) == full_target_event)
check('new_LP1_scope_has_full_retained_parent_and_explicit_later_confirmation',
      verified_LP['observation_parent_in_full_retained_PN_subset']
      and 'full_PN_role_ledger' in verified_LP['observation_role_provenance']
      and len(fresh_target['former_LP1_wick_later_confirmations']) == 1
      and fresh_target['former_LP1_wick_later_confirmations'][0]['old_LP_role_preserved'])
check('all_full_PN_role_events_assessed', fresh['coverage']['full_PN_endpoint_role_coverage_used']
      and fresh['coverage']['full_PN_role_events_considered'] == len(lineage['full_history_resolution']['events']))
refused('unverified_actual_LP_cannot_claim_exception', 'historical_endpoint_is_observed_foreign_false_breakout',
        foreign_events=(event, h.rebase_bar_indices(full_target_event, -offset)))
check('verified_actual_LP1_later_contact_is_typed_only', call(foreign_events=(event, verified_LP))['accepted_relation']
      and fresh_target['ordinary_contact_at_quoted_price_granted'] is False and fresh_target['strength_bonus'] == 0)
for field, value in [('observation_parent_in_full_retained_PN_subset', False), ('observation_role_provenance', []), ('full_PN_role_identity', {})]:
    refused('LP1_requires_' + field, 'historical_endpoint_is_observed_foreign_false_breakout', foreign_events=(event, {**verified_LP, field: value}))
for field, value in [('participating_indices', [target_old,target_old+1]), ('event_indices', [target_old,target_old+1]), ('known_at_ms', bars[target_old].open_time), ('positive_strength_contribution', True)]:
    bad = deepcopy(verified_LP)
    bad['full_PN_role_identity'][field] = value
    refused('LP1_source_guard_' + field, 'historical_endpoint_is_observed_foreign_false_breakout', foreign_events=(event, bad))
for label, key, value in [('LP2', 'role', 'false_breakout_two_bar'), ('same_zone', 'origin_price', price), ('not_returned_inside', 'origin_price', bars[target_old].close+1000), ('known_after_old_bar', 'known_index', target_old+1)]:
    bad = deepcopy(verified_LP)
    bad[key] = bad['full_PN_role_identity'][key] = value
    refused('LP1_exception_does_not_cover_' + label, 'historical_endpoint_is_observed_foreign_false_breakout', foreign_events=(event, bad))
check('original_five_native_identities_preserved', {(p['origin_index'], p['kind'], p['price']) for p in fresh['foundation_proofs']} == {(p['origin_index'], p['kind'], p['price']) for p in proofs})
check('orphan_manual_exclusion_blocks_native_later_eligibility', not o.observe_historical_mirrors(
    bars, oldrows, [], replace(effective_params, excluded_contacts=((bars[target_later].open_time, 'H', price),)), atrs,
    min_separation_bars=d.DiscoveryParams().paranormal_lookback, working_selection=True,
    historical_PN_context=lineage, observation_context=context)['relations'])
engineering = read(OUT / 'engineering/checks.json')
check('all_engineering_checks_pass', engineering['all_checks_passed'] and all(item['passed'] for item in engineering['checks']))
check('engineering_frozen_candidate_hashes_current', all(sha(C / key) == value for key,value in engineering['candidate_sha256'].items()))
for relative in ['check_integration.py', 'engineering/observation_from_frozen_preselection.json', 'engineering/negative_guards.json']:
    sha(OUT / relative)

# Integrated replay evidence is mandatory for promotion; missing artifacts fail.
newpath = OUT / 'result/snapshot.json'
check('full_replay_snapshot_present', newpath.exists())
observed_result = {}
if newpath.exists():
    new = read(newpath)
    full_summary = read(OUT / 'result/summary.json')
    newrows = read(OUT / 'result/preselection.json')
    check('full_snapshot_identical_except_two_observer_keys', {k:v for k,v in new.items() if k not in ('historical_mirror_relations','historical_mirror_observation')} == old)
    check('all_598_raw_native_records_identical', len(newrows) == len(oldrows) == 598 and newrows == oldrows)
    check('historical_PN_context_bytes_identical', sha(OUT/'result/historical_PN_context.json') == sha(BASE/'result/historical_PN_context.json'))
    relations = new['historical_mirror_relations']
    metadata = new['historical_mirror_observation']
    check('all_598_evaluated_only_five_native_eligible', metadata['coverage']['raw_candidates_evaluated'] == 598 and metadata['coverage']['eligible_later_native_origins'] == 5)
    check('one_typed_relation_with_full_historical_LP1_preserved', len(relations) == 1
          and relations[0]['old_index'] == target_old+offset and relations[0]['origin_index'] == target_later+offset
          and len(relations[0]['former_LP1_wick_later_confirmations']) == 1)
    check('observer_reports_bounded_origin_coverage', metadata['coverage']['full_retained_PN_coverage_used'] and not metadata['coverage']['all_preexisting_level_types_covered'])
    check('snapshot_allows_no_orders_or_active_model', not new['automatic_orders_allowed'] and not new['active_model_connected'])
    check('observer_metadata_has_global_coordinates_and_current_closed_cutoff', metadata['index_coordinates'] == 'original_supplied_bar_sequence' and metadata['observed_closed_cutoff_ms'] == closed_cutoff)
    kept_identities = {(r['bsu_index'],r['price']) for r in new['selection_audit'] if r['decision']=='kept'}
    returned_identities = {(r['bsu_index'],r['price']) for r in new['levels']}
    check('all598_selected_and_returned_memberships_match_exact_identities', all(
        row['selected_in_working_snapshot'] == ((row['index'],row['price']) in kept_identities)
        and row['returned_in_snapshot'] == ((row['index'],row['price']) in returned_identities)
        for row in metadata['eligibility']))
    membership_controls = [next(r for r in metadata['eligibility'] if r['price']==p) for p in [58042.6,97963.2]]
    check('two_selected_far_origins_not_mistaken_for_display_rejections', all(
        row['selected_in_working_snapshot'] and not row['returned_in_snapshot'] for row in membership_controls))
    check('full_target_relation_selected_but_not_displayed', relations[0]['selected_in_working_snapshot'] and not relations[0]['returned_in_snapshot'])
    check('full_replay_final_summary_agrees', full_summary['snapshot_without_observations_unchanged']
          and full_summary['current_candidates']==598 and full_summary['selected_current']==25
          and full_summary['historical_relation_count']==1 and full_summary['source_typed_roles_match'])
    rolepath = OUT / 'result/author_roles.json'
    check('legacy_role_assessment_present', rolepath.exists())
    if rolepath.exists():
        role_old, role_new = read(BASE/'result/author_roles.json'), read(rolepath)
        check('ordinary_contact_role_result_unchanged', {k:v for k,v in role_old.items() if k != 'input_bindings'} == {k:v for k,v in role_new.items() if k != 'input_bindings'})
        check('ordinary_role_still_explicitly_unresolved', not role_new['matches_all_reviewed_roles'] and any(not x['observed_confirms_level'] for x in role_new['confirmations']))
    typed = read(OUT / 'result/typed_author_roles.json')
    separate = read(OUT / 'result/independent_typed_confirmation.json')
    check('typed_role_pass_retains_old_ordinary_failure', typed['matches_source_typed_roles']
          and not typed['legacy_ordinary_assessment_pass'] and not typed['author_labels_modified']
          and not typed['score_or_selection_changed'] and not typed['earliest_actual_availability_claimed'])
    check('separate_evaluator_confirms_only_typed_role', separate['historical_mirror_confirmation_observed']
          and not separate['ordinary_contact_assessment_replaced']
          and not separate['all_origin_type_and_ordinary_contact_requirements_assessed']
          and not separate['selection_strength_entry_or_profitability_claimed'])
    check('both_typed_evaluator_input_bindings_current',
          all(sha(ROOT/key)==value for key,value in typed['checked_bindings'].items())
          and all(sha(ROOT/key)==value for key,value in separate['input_bindings'].items()))
    pairpath = OUT / 'result/author_pairs.json'
    check('author_pair_assessment_present', pairpath.exists())
    if pairpath.exists():
        pairs = read(pairpath)
        check('all_10_exact_constraints_still_pass_7_pairs_represented', len(pairs['comparisons']) == 10 and pairs['passes_author_selection_constraints'] and sum(x['preferred']['candidate_present'] and x['disfavored']['candidate_present'] for x in pairs['comparisons']) == 7)
    observed_result = dict(raw_candidates=len(newrows), working_lines=sum(x['decision']=='kept' for x in new['selection_audit']), returned_nearby_levels=len(new['levels']), typed_relations=len(relations), eligible_native_foundations=metadata['coverage']['eligible_later_native_origins'], ordinary_contact_granted=False, selection_behavior_changed=False)

prefix_details = {}
for label, prior_dir, present, relation_count in [
    ('observer_jan20', BASE / 'prefix_mirror_foundation', False, 0),
    ('observer_before_window', OUT / 'availability/prefix_before_window', False, 0),
    ('observer_after_window', OUT / 'availability/prefix_after_window', True, 1),
]:
    snap = read(OUT / label / 'snapshot.json')
    prior = read(prior_dir / 'snapshot.json')
    summary = read(OUT / label / 'summary.json')
    prior_summary = read(prior_dir / 'summary.json')
    rows = read(OUT / label / 'preselection.json')
    check(label + '_native_snapshot_and_records_equal_actual_prefix',
          {k:v for k,v in snap.items() if k not in ('historical_mirror_relations','historical_mirror_observation')} == prior
          and rows == read(prior_dir / 'preselection.json'))
    cache = summary['closed_prefix_context_cache']
    check(label + '_uses_verified_actual_prefix_PN_context', prior_summary['full_historical_graph_recomputed']
          and sha(ROOT / cache['path']) == cache['sha256']
          and sha(OUT / label / 'historical_PN_context.json') == sha(prior_dir / 'historical_PN_context.json'))
    check(label + '_actual_candidate_and_relation_presence', any(row['price']==price for row in rows) == present
          and len(snap['historical_mirror_relations']) == relation_count)
    if present:
        relation = snap['historical_mirror_relations'][0]
        audit = next(row for row in snap['selection_audit'] if row['price']==price)
        check('July14_raw_present_is_not_selected', relation['raw_candidate_present']
              and relation['selected_in_working_snapshot'] is False
              and audit['decision']=='rejected' and audit['reasons']==['same_area_qualified_origin']
              and audit['representative_price']==98089.1)
        check('July14_relation_available_only_at_actual_prefix_cutoff', relation['known_at_ms']==snap['as_of_ms']
              and relation['known_index']==snap['closed_D1_count']-1
              and not relation['first_actual_full_engine_availability_known'])
    prefix_details[label] = dict(as_of_ms=snap['as_of_ms'], raw_candidate_present=present,
        typed_relations=relation_count, candidate_selected=False)

raw_summary = read(OUT / 'raw_api_result/summary.json')
raw_snapshot = read(OUT / 'raw_api_result/snapshot.json')
raw_records = read(OUT / 'raw_api_result/preselection.json')
check('raw_API_real_discovery_all12_checks_pass', raw_summary['full_native_discovery_executed']
      and raw_summary['all_checks_passed'] and len(raw_summary['checks'])==12 and all(raw_summary['checks'].values()))
check('raw_API_598_native_records_identical', raw_records == oldrows and len(raw_records)==598)
rawmeta = raw_snapshot['historical_mirror_observation']
check('raw_API_selected_membership_is_unknown_not_rejected', not rawmeta['working_selection_evaluated']
      and all(row['selected_in_working_snapshot'] is None for row in rawmeta['eligibility'])
      and all(row['selected_in_working_snapshot'] is None for row in raw_snapshot['historical_mirror_relations']))
check('raw_API_candidate_and_input_hashes_current',
      all(sha(C/key)==value for key,value in raw_summary['candidate_sha256'].items())
      and all(sha(ROOT/key)==value for key,value in raw_summary['source_bindings'].items()))

availability = read(OUT / 'availability/availability_trace.json')
source_resolution = read(OUT / 'source_resolution/source_resolution.json')
for label, report in [('actual_availability', availability), ('primary_source_scope_resolution', source_resolution)]:
    check(label + '_all_checks_pass', report['all_checks_passed'] and all(row['passed'] for row in report['checks']))
    check(label + '_input_bindings_current', all(sha(ROOT/row['path'])==row['sha256'] for row in report['source_bindings']))
check('availability_does_not_claim_global_earliest_or_monotonicity', not availability['adjacent_boundary']['earliest_ever_established']
      and not availability['adjacent_boundary']['daily_complete_availability_scan_performed']
      and not availability['adjacent_boundary']['monotonic_availability_assumed'])
check('source_resolution_preserves_exact_author_positive_and_numeric_scope', source_resolution['author_positive_preserved']
      and not source_resolution['new_numeric_author_rule'] and not source_resolution['production_promoted'])
for relative in ['publish.py', 'README.md', 'run_research.py', 'evaluate_typed_roles.py', 'evaluate_typed_confirmation.py',
                 'engineering/former_LP1_source_scope.json', 'availability/summary.json', 'source_resolution/summary.json']:
    sha(OUT / relative)

sha(Path(__file__))
report = dict(schema='historical_mirror_independent_integration_review_v1',
    recorded_UTC=datetime.now(timezone.utc).isoformat(), checks=checks,
    all_checks_passed=all(checks.values()), diagnostic_publication_allowed=all(checks.values()),
    observation_integration_allowed=all(checks.values()), research_candidate_update_allowed=all(checks.values()),
    research_selection_promotion_allowed=False, selection_behavior_change_allowed=False,
    production_promotion_allowed=False, checked_hashes=hashes,
    code_changes=changed, independent_guard_results=guard_results, observed_result=observed_result, prefix_details=prefix_details,
    promotion_blockers=[] if all(checks.values()) else [key for key,value in checks.items() if not value],
    limits=[
        'Typed observation only; unchanged native foundation, contact, PN, score and working selection behavior.',
        'Ordinary November contact remains false. The source-scoped later-contact exception permits a typed association while preserving the full historical LP1 event; the exact author-positive supervision remains unchanged.',
        'Current closed-cutoff availability is conservative; native January confirmation is not actual engine availability and no earliest-time claim is made.',
        'Coverage is the supplied prewindow OHLC, native eligible proofs and full retained PN subset with its events; absence of every other historical level is not established.',
        'Primary lessons explicitly permit a former LP wick after a future additional contact, including ordinary short wicks. This observer applies narrower LP1 provenance, independent later native foundation and opposite-side departure requirements, not a universal LP-strength exemption.',
        'Existing 0.02 ATR mirror precision and 0.025 range cap are engineering parameters, not new author law; the global 0.03% piercing boundary remains intact.',
        'Independent review compares replay artifacts and tests guards without duplicating a full engine replay; this is not blind profitability evidence.'
    ])
(OUT / 'independent_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(check_count=len(checks), all_checks_passed=report['all_checks_passed'], failed=[key for key,value in checks.items() if not value]), ensure_ascii=False))
if not report['all_checks_passed']:
    raise SystemExit(1)
