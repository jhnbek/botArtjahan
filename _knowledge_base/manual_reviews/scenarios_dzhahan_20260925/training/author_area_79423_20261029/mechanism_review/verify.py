"""Bounded closed-prefix/group proof controls; no discovery/selector/PN replay."""
from pathlib import Path
import copy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
REPO = next(p for p in T.parents if (p/'AGENTS.md').exists())
BASE = T/'own_group_representative_20261029'
CANDIDATE = STAGE/'candidate'
sys.path[:0] = [str(REPO), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


name = '_delayed_limit_group_review'
spec = importlib.util.spec_from_file_location(name, CANDIDATE/'__init__.py', submodule_search_locations=[str(CANDIDATE)])
package = importlib.util.module_from_spec(spec)
sys.modules[name] = package
spec.loader.exec_module(package)
discovery = importlib.import_module(name+'.engine.level_discovery')
geometry = importlib.import_module(name+'.engine.level_structure')
helper = importlib.import_module(name+'.engine.delayed_limit_group')
inputs_path = T/'author_71805_mirror_20261023/mirror_experiment/inputs.json'
inputs = read(inputs_path)
bars = [discovery.Bar(**v) for v in inputs['bars']]
atrs = inputs['atrs']
dp = discovery.DiscoveryParams()
initial = discovery.structure_params(dp)
started = time.perf_counter()
anchors = discovery.inflection_anchors(bars, replace(dp, current_leg_inflection=False))
origins = discovery.pending_reversal_origins(bars, dp, initial,
    lambda i,k,a: discovery.inflection_context(bars,i,k,a,dp),
    lambda i,k,a: discovery.historical_mirror_confirmation(bars,i,k,a,dp), anchors, atrs)
constraints, events = discovery.prior_origin_false_breakouts(bars, origins, initial, atrs)
pn = read(BASE/'result/historical_PN_context.json')
native_dp = replace(dp, automatic_origin_exclusions=tuple(sorted(set(constraints)|set(map(tuple,pn['constraints'])))),
                    automatic_origin_events=tuple([*events,*pn['events']]), research_PN_lineage_origins=tuple(pn['retained_origins']))
params = discovery.structure_params(native_dp)
frozen_params = copy.deepcopy(params)
certificate, profile, diagnostic = helper.certificate_for_seed(bars, 395, 'H', params, atrs, dp)
write('initial_diagnostic.json', dict(certificate=certificate, diagnostic=diagnostic,
    native_owner_events=[e for e in events if e['origin_index']==390 and e['index'] in [395,396]],
    seconds=round(time.perf_counter()-started,3)))
print(json.dumps(dict(certificate=certificate is not None,
    known_index=certificate['known_index'] if certificate else None, diagnostic=diagnostic,
    params_unchanged=params==frozen_params, seconds=round(time.perf_counter()-started,3)), ensure_ascii=False))

checks = {}
refusal_observations = {}


def check(name, condition):
    checks[name] = bool(condition)


def probe(pp=params, bb=bars, aa=atrs, index=395, kind='H', **kw):
    return helper.certificate_for_seed(bb, index, kind, pp, aa, dp, **kw)


check('actual_target_certificate_exists', certificate is not None)
if certificate is None:
    write('report.json', dict(all_checks_passed=False, checks=checks, diagnostic=diagnostic,
                             source_hashes={str((CANDIDATE/'engine/delayed_limit_group.py').relative_to(REPO)):sha(CANDIDATE/'engine/delayed_limit_group.py')}))
    raise SystemExit(1)

source = certificate['foreign_context_evidence'][0]
check('only_actual_delayed_prior_owner_validated', len(certificate['foreign_context_evidence']) == 1
      and source['context_source'] == 'prior_origin' and source['origin_index'] == 390
      and source['role'] == 'chop' and source['index'] == 395 and source['known_index'] == 396)
check('native_producer_closed_prefix397_reproduced', certificate['prefix_checks']['authoritative_owner_closed_counts'] == [397])
check('native_group_contains_seed_plus_existing_other_stops', certificate['formation_group']['indices'] == [315,316,395,406])
check('first_proved_seed_group_May3_close', certificate['known_index'] == 406
      and certificate['known_at_ms'] == bars[406].open_time+helper.DAY)
check('foreign_role_clock_is_Apr23_close_not_Apr22', certificate['foreign_known_index'] == 396)
check('group_clocks_not_backdated', certificate['group_known_index'] == 406
      and certificate['known_index'] >= certificate['foreign_known_index'])
check('current_state_not_early_historical_selection', certificate['current_evaluated_at_index'] == 548
      and not certificate['earliest_full_engine_availability_claimed']
      and not certificate['working_selection_authorized'])
check('nonPN_seed_supported_without_new_PN_condition', (bars[395].high-bars[395].low)/atrs[395] < 1.8
      and not certificate['PN_required'])
check('no_numeric_bonus_or_all_level_group_requirement', not certificate['strength_change_authorized']
      and not certificate['single_strong_origin_required'] and not certificate['continuous_holding_required'])
check('input_params_events_immutable', params == frozen_params)
check('native_own_origin_stays_ordinary_after_foreignchop', any(e['index']==395 and e.get('confirms_level')
      and e['role']=='touch' for e in profile['events']))
check('all_group_contexts_native_closed', all(c['basis'] in ('rejection_tail','clean_hold')
      and c['known_index'] <= certificate['known_index'] for c in certificate['stopping_contexts']))
scoped = helper._scoped_params(params, certificate['foreign_context_evidence'])
check('exactly_one_source_scoped_other_all_owners_retained',
      len(params.automatic_origin_events)-len(scoped.automatic_origin_events) == 1
      and tuple(e for e in params.automatic_origin_events if e != source) == scoped.automatic_origin_events)
removed = set(params.automatic_origin_exclusions)-set(scoped.automatic_origin_exclusions)
check('only_exact_Apr22_H_constraint_scoped', removed == {(bars[395].open_time,'H',79423.5)})
check('manual_exclusions_unchanged', params.excluded_contacts == scoped.excluded_contacts)
check('independent_PN_parents_unchanged', params.independent_confirmed_PN_origins == scoped.independent_confirmed_PN_origins)
before_profile = geometry.level_profile(bars, 79423.5, 395, 'H', params, atrs)
check('all_non_scoped_native_events_exact', [e for e in before_profile['events'] if e['index'] != 395]
      == [e for e in profile['events'] if e['index'] != 395])


def deny(name, pp=params, **kw):
    c, _, diag = probe(pp, **kw)
    check(name, c is None)
    refusal_observations[name] = diag


def modified_source(**updates):
    changed = copy.deepcopy(source)
    changed.update(updates)
    return replace(params, automatic_origin_events=tuple(changed if e == source else e for e in params.automatic_origin_events))


deny('manual_seed_constraint_blocks', replace(params, excluded_contacts=(*params.excluded_contacts,(bars[395].open_time,'H',79423.5))))
deny('manual_other_group_contact_blocks_proposed_group', replace(params, excluded_contacts=(*params.excluded_contacts,(bars[406].open_time,'H',79421.0))))
deny('orphan_constraint_never_waived', replace(params, automatic_origin_events=tuple(e for e in params.automatic_origin_events if e != source)))
deny('foreign_future_known_refused', modified_source(known_index=len(bars)))
deny('foreign_known_before_contact_refused', modified_source(known_index=394))
deny('foreign_boolean_known_refused', modified_source(known_index=True))
deny('foreign_time_malformed_refused', modified_source(time='not-a-market-timestamp'))
deny('foreign_known_timestamp_malformed_refused', modified_source(known_at_ms='tomorrow'))
deny('foreign_known_timestamp_disagrees_refused', modified_source(known_at_ms=bars[395].open_time+helper.DAY))
deny('foreign_parent_timestamp_disagrees_refused', modified_source(origin_known_at_ms=bars[390].open_time))
deny('foreign_price_malformed_refused', modified_source(origin_price=None))
deny('foreign_price_identity_forgery_refused', modified_source(origin_price=78333.6))
deny('foreign_parent_kind_mismatch_refused', modified_source(origin_kind='L'))
deny('foreign_owner_future_known_refused', modified_source(origin_known_index=395))
deny('foreign_pending_not_upgraded_to_confirmed', modified_source(origin_status='confirmed'))
deny('foreign_LP1_not_supported_by_new_route', modified_source(role='false_breakout'))
deny('foreign_LP2_not_supported_by_new_route', modified_source(role='false_breakout_two_bar',indices=[395,396]))
deny('foreign_retained_PN_not_silently_treated_as_prior', modified_source(context_source='research_causally_retained_PN_subset'))
deny('foreign_participation_cannot_expand', modified_source(participating_indices=[395,396]))
deny('foreign_event_indices_cannot_expand', modified_source(event_indices=[395,396]))
extra = copy.deepcopy(source)
extra['origin_price'] = 123.45
deny('current_additional_owner_not_ignored', replace(params, automatic_origin_events=(*params.automatic_origin_events,extra)))
extra_future = copy.deepcopy(source)
extra_future['known_index'] = len(bars)
deny('current_additional_future_owner_not_ignored', replace(params, automatic_origin_events=(*params.automatic_origin_events,extra_future)))
deny('no_foreign_guard_no_new_admission_route', replace(params, automatic_origin_events=(),automatic_origin_exclusions=()))
deny('future_bar_not_closed_by_requested_asof', as_of_ms=bars[-1].open_time)
deny('noncontiguous_bar_sequence_refused', bb=[*bars[:396],replace(bars[396],open_time=bars[396].open_time+1),*bars[397:]])
deny('unavailable_seed_ATR_refused', aa=[*atrs[:395],None,*atrs[396:]])
deny('not_enough_group_at_Apr23_close', bb=bars[:397], aa=atrs[:397])
prefix_cert, _, prefix_diag = probe(bb=bars[:407], aa=atrs[:407])
check('actual_May3_closed_prefix_reproduces_same_group', prefix_cert is not None
      and prefix_cert['formation_group'] == certificate['formation_group']
      and prefix_cert['known_index'] == certificate['known_index'])

# A true own LP/chop must still fail even if the external owner is the same:
# two consecutive subsequent bars crossing the target convert its own origin
# context/ordinary group. This remains an OHLC perturbation, not a label veto.
changed_bars = list(bars)
changed_bars[396] = replace(bars[396], high=79600.0, low=78000.0, close=79500.0)
changed_bars[397] = replace(bars[397], open=79500.0, high=79650.0, low=78000.0, close=78100.0)
deny('own_crossing_sequence_not_forged_into_ordinary_group', bb=changed_bars)

# Reflect the observed market path about the target price. This supplies an
# executable L-side fixture with the same ranges, distances and date clocks;
# its prior-origin owners are freshly produced, never manually labelled.
axis = 2*bars[395].high
reflected = [replace(b, open=axis-b.open, high=axis-b.low,
                     low=axis-b.high, close=axis-b.close) for b in bars[:407]]
reflected_atrs = atrs[:407]
reflected_anchors = discovery.inflection_anchors(reflected, replace(dp,current_leg_inflection=False))
reflected_origins = discovery.pending_reversal_origins(reflected, dp, initial,
    lambda i,k,a: discovery.inflection_context(reflected,i,k,a,dp),
    lambda i,k,a: discovery.historical_mirror_confirmation(reflected,i,k,a,dp),
    reflected_anchors, reflected_atrs)
reflected_constraints, reflected_events = discovery.prior_origin_false_breakouts(
    reflected,reflected_origins,initial,reflected_atrs)
reflected_params = replace(initial, automatic_origin_exclusions=reflected_constraints,
                           automatic_origin_events=tuple(reflected_events))
lower_certificate, _, lower_diagnostic = helper.certificate_for_seed(
    reflected,395,'L',reflected_params,reflected_atrs,dp)
check('H_L_reflection_uses_native_L_owner_and_group', lower_certificate is not None
      and lower_certificate['formation_group']['kind']=='L'
      and lower_certificate['formation_group']['indices']==[315,316,395,406]
      and lower_certificate['known_index']==406)

write('evidence.json', dict(certificate=certificate, diagnostic=diagnostic,
    scoped_profile=profile, refused_controls=refusal_observations,
    synthetic_reflected_L_certificate=lower_certificate, synthetic_reflected_L_diagnostic=lower_diagnostic,
    original_seed_foreign_role=source,
    note='Scoped profile is diagnostic; no score, raw candidate insertion or working selection is authorized.'))
source_paths = [Path(__file__).resolve(), CANDIDATE/'engine/delayed_limit_group.py',
    CANDIDATE/'engine/level_origin_context.py', CANDIDATE/'engine/level_structure.py',
    CANDIDATE/'engine/level_evidence_strength.py', CANDIDATE/'engine/level_selection.py',
    CANDIDATE/'engine/level_discovery.py', CANDIDATE/'engine/independent_mirror_certificate.py',
    CANDIDATE/'engine/independent_limit_foundation.py', inputs_path,
    BASE/'result/preselection.json', BASE/'result/historical_PN_context.json',
    T/'mirror_native_integration_20261023/author_independent_foundations.json',
    T/'separated_holding_rule_20261022/author_reply.json', OUT/'evidence.json']
base_hashes = {str(p.relative_to(BASE/'candidate')):sha(p) for p in (BASE/'candidate').rglob('*.py')}
current_hashes = {str(p.relative_to(CANDIDATE)):sha(p) for p in CANDIDATE.rglob('*.py')}
changed_code = [p for p in set(base_hashes)|set(current_hashes) if base_hashes.get(p)!=current_hashes.get(p)]
check('only_proof_module_added_no_native_wiring', changed_code == ['engine\\delayed_limit_group.py'])
report = dict(schema='bounded_delayed_foreign_chop_limit_proof_review_v1',
    all_checks_passed=all(checks.values()), checks=checks,
    source_hashes={p.relative_to(REPO).as_posix():sha(p) for p in source_paths},
    prototype_only=True, active_candidate_changed=False, wired=False,
    selector_replayed=False, PN_recomputed=False, labels_changed=False,
    actual=dict(price=79423.5, technical_origin_index=395, global_origin_ordinal=547,
        technical_origin_date='2026-04-22', author_fixed_BSU_claimed=False,
        owner_price=78332.6, owner_role='pending_prior_origin', foreign_chop_known_index=396,
        group_indices=certificate['formation_group']['indices'], group_known_index=406,
        proof_known_at_ms=certificate['known_at_ms'], normalized_global_known_ordinal=558),
    findings=[
        'Native pending-origin producer reproduces the foreign event on its own closed prefix397. Pending status is retained, not treated as invalid by itself.',
        'Apr22 exact own ordinary seed has no selected native group containing it on Apr23; the existing same-kind group includes it only at May3 close.',
        'Only the exact Apr22H exclusion is scoped. Every other automatic source, contact constraint, manual exclusion and independent PN parent remains exact.',
        'Group is reproduced with scoped native geometry on its proof prefix and under current remaining masks. Completely unmasked geometry is proposal-only and is not the returned native evidence.',
        'The source area has no fixed author BSU; the exact technical quote here is a diagnostic endpoint, not an author-assigned origin.'
    ], limitations=[
        'This prototype handles only singleton prior-origin chop with an exact native closed-prefix reproduction; foreign LP1/LP2 and retained-PN-only owners remain unsupported.',
        'No current unresolved_chop working filter is bypassed; raw recovery and working quality are separate unresolved integration steps.',
        'Ordinary contact recovery can change native strength and channel inputs. This module grants no numerical bonus or selection authorization; root must evaluate any proposed integration separately.',
        'No full historical earliest-engine availability, all-foundation coverage or full market replay is claimed.',
        'A current additional owner is checked conservatively even if its clock is later than a proposed old group; unknown or unsupported owner keeps its guard.'
    ], next_step='Review the proof independently, then evaluate exact-scoped candidate admission separately from current chop quality. Do not remove all foreign constraints or relax current selection.',
    future_integration_contract={
        'not_implemented':'All items below are future work, not present hooks or activation authorization.',
        'discovery':'level_discovery.py after native discover_strong_levels/its channel population is fixed, beside existing independent-limit/mirror append routes. Generic seeds come from delayed prior-origin chop exclusions; never a price list. Do not silently enlarge the original channel scoring population.',
        'profile_params':'Any later normalize_origin_classification/select_working_levels profile-specific adapter must revalidate the certificate against current bars/identity/manual constraints/every current owner before returning exact scoped parameters. Stored marker alone is insufficient.',
        'formation_clock':'Formation availability is max(native group known, each scoped foreign role known, each required ordinary/context proof known). Preserve contact index and geometric known separately; here raw admission cannot be claimed before May3 close.',
        'reaction_clock':'Do not backdate positive strength to an older physical reaction end or simply overwrite its end index with formation time. If an older reaction is reused, separate physical reaction_end from available_known=max(physical end, context readiness, complete group/foreign proof), following independent_limit_clock provenance guards. New certificate schema is not currently accepted by that consumer.',
        'attribution':'Retain matched-origin attribution applicability guard: a delayed context cannot silently enable an unadjusted foreign-displacement episode when native attribution cannot apply.',
        'selection':'Keep unresolved_chop, salience, neighboring-level and channel filters unchanged during admission evaluation. This certificate proves a bounded formation route, not working quality.',
        'required_validation':'Only after a separately reviewed integration: full current source coverage and typed roles; original raw profiles/PN owners; changed exact endpoints only; all previous accepted/rejected controls; scoped channels and both H/L clocks.'
    },
    seconds=round(time.perf_counter()-started,3))
write('report.json',report)
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
                     failed=[k for k,v in checks.items() if not v],seconds=report['seconds']),ensure_ascii=False))
raise SystemExit(0 if report['all_checks_passed'] else 1)
