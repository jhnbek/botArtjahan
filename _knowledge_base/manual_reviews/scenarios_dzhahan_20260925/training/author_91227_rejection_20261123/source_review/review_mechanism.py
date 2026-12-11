"""Independent read-only audit of the frozen subtractive current-group consumer."""
from copy import deepcopy
from dataclasses import asdict, replace
import argparse
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys

import evaluate as ev

OUT, T, ROOT = ev.OUT, ev.T, ev.ROOT
PARENT = T / 'group_native_admission_20261120'
HERE = OUT.parent / 'late_transition_review'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def independent_partition(rows, proof, partition):
    if partition is None or partition.get('terminate_old_episode'):
        return None
    event = proof['scope']['event']
    contact = event['index']; second = proof['sequence']['second_cross']
    direction = 1 if event['kind'] == 'L' else -1
    level = proof['scope']['identity']['price']; boundary = proof['second_boundary']['price']
    before = level; checks = []; raw = []; expected_gains = []
    for actual in partition['steps']:
        i = actual['index']; close = rows[i]['close']; step = direction * (close-before)
        old = actual['already_excluded_positive_gain']
        positive = max(0., step)
        proposed = 0. if i < second else min(positive, max(0., direction * (close-boundary))) if i == second else positive
        gain = max(0., proposed-old)
        checks.append(abs(actual['directional_step']-step) < 1e-8 and
            abs(actual['breakout_excluded_positive_gain']-gain) < 1e-8 and
            0 <= old + gain <= positive + 1e-8)
        raw.append((step, old)); expected_gains.append(gain); before = close
    total = sum(x for x, _ in raw); path = sum(abs(x) for x, _ in raw)
    old = sum(x for _, x in raw); gain = sum(expected_gains)
    expected_displacement = max(0., max(0., total-old)-gain)
    expected_path = max(0., max(0., path-old)-gain)
    checks += [abs(partition['breakout_excluded_positive_gain']-gain) < 1e-8,
        abs(partition['adjusted_displacement']-expected_displacement) < 1e-8,
        abs(partition['adjusted_path']-expected_path) < 1e-8,
        abs(partition['adjusted_distance_atr']-expected_displacement/event['atr']) < 1e-8,
        abs(partition['adjusted_efficiency']-(expected_displacement/expected_path if expected_path else 0.)) < 1e-8]
    return {'contact': contact, 'second_cross': second, 'last': partition['steps'][-1]['index'],
            'all_checks_passed': all(checks), 'expected_gain': gain, 'checks': len(checks)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--helper', type=Path, required=True)
    parser.add_argument('--result', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    helper_path, result_path, output = (p.resolve() for p in (args.helper, args.result, args.output))
    if not output.is_relative_to(OUT):
        raise ValueError('Review output must stay in source_review')
    result = ev.read(result_path)
    failed_bindings = ev.valid_hashes(result['source_hashes'])
    if failed_bindings:
        raise RuntimeError('Producer is not frozen: ' + repr(failed_bindings))
    common_path = T / 'native_start_priority_20261120/common.py'
    util_path = T / 'episode_transition_quality_20261120/historical_episode/diagnose.py'
    common = load(common_path, '_independent_current_quality_common')
    util = load(util_path, '_independent_current_quality_params')
    name = '_independent_current_quality_engine'
    modules = common.package(PARENT / 'candidate_validated', name)
    d = modules['engine.level_discovery']
    g = importlib.import_module(name+'.engine.level_structure')
    mirror = importlib.import_module(name+'.engine.independent_mirror_certificate')
    helper = load(helper_path, name+'.engine.retrospective_late_transition_independent_review')
    snapshot = ev.read(PARENT/'public_result/snapshot.json')
    market = [r for r in ev.read(MARKET)['bars'] if r['open_time_ms'] + 86400000 <= snapshot['as_of_ms']]
    bars = [d.Bar(r['open_time_ms'], *(r[k] for k in ('open','high','low','close')), 0.) for r in market]
    proof = result['prepared']['contract']; scope = proof['scope']; event = scope['event']; contact = event['index']
    raw = ev.read(PARENT/'public_result/preselection.json')
    raw_item = next(r for r in raw if r['price'] == scope['identity']['price'])
    offset = snapshot['breakout_attribution']['working_offset']
    historical = importlib.import_module(name+'.engine.historical_second_crossing')
    profile = historical._rebase(raw_item['structure'], offset)
    frame = next(f for f in ev.read(PARENT/'public_result/guarded_frames.json')['frames'] if f['closed_count'] == contact+1)
    discovery_params = util.params_from(d, frame['params'])
    params = d.structure_params(discovery_params)
    atrs = g.atr_series(bars[:contact+1], discovery_params.atr_period)
    owner = SimpleNamespace(full=bars, rows=market, offset=offset)
    fake = SimpleNamespace(owner=owner, guarded_discovery_params={contact+1:discovery_params},
        guarded_prefix=lambda count: (params, atrs) if count == contact+1 else None)
    profile_before = deepcopy(profile); params_before = asdict(params)
    own = helper.own_contact_evidence(fake, event, profile)
    manual = replace(params, excluded_contacts=tuple(params.excluded_contacts) +
        ((bars[contact].open_time, event['kind'], profile['price']),))
    blocked_discovery = replace(discovery_params, excluded_contacts=manual.excluded_contacts)
    blocked_fake = SimpleNamespace(owner=owner, guarded_discovery_params={contact+1:blocked_discovery},
        guarded_prefix=lambda count: (manual, atrs) if count == contact+1 else None)
    blocked = helper.own_contact_evidence(blocked_fake, event, profile)
    changed_fields = [k for k, v in asdict(manual).items() if asdict(mirror.own_geometry_params(manual))[k] != v]
    manual_probe = {'actual_manual_constraint': manual.excluded_contacts[-1],
        'own_evidence_available_before_manual_exclusion': own is not None,
        'own_evidence_absent_after_actual_manual_exclusion': blocked is None,
        'own_geometry_changed_param_fields': changed_fields,
        'manual_constraint_preserved_in_own_params': mirror.own_geometry_params(manual).excluded_contacts == manual.excluded_contacts,
        'profile_unchanged': profile == profile_before, 'params_unchanged': asdict(params) == params_before}
    arithmetic = [independent_partition(market, proof, p) for p in result['direct_partitions'].values()]
    arithmetic = [p for p in arithmetic if p is not None]
    overlap = independent_partition(market, proof, result['LP_overlap'])
    controls = [r for r in result['results'] if r['price'] in [81787., 88560.1, 74900.]]
    current = helper.current_scope(market, event, scope['context'], profile, scope['evaluation_closed_count'])
    changed = deepcopy(event); changed['own_geometry_known_index'] += 1
    future = helper.current_scope(market, changed, scope['context'], profile, scope['evaluation_closed_count'])
    actual_current_foreign = deepcopy(profile.get('historical_foreign_contact_context'))
    explicit_history_clocks = {'geometry': scope['geometry_known_index'], 'contact': contact,
        'first_boundary_comparison': proof['first_priority']['cutoff'],
        'second_boundary_comparison': proof['second_priority']['cutoff'],
        'current_evaluation': scope['evaluation_known_index'],
        'historical_group_admission_established': proof['historical_group_admission_established']}
    all_route_profiles = []
    for row in result['results']:
        for prepared in row['accepted_routes']:
            p = prepared['contract']; s = p['scope']; e = s['event']
            all_route_profiles.append({'price': row['price'], 'origin': s['identity']['origin_index'],
                'formation_known': s['geometry_known_index'], 'contact': e['index'],
                'first': p['sequence']['first_cross'], 'second': p['sequence']['second_cross'],
                'current': s['evaluation_known_index'],
                'proper_order': s['identity']['origin_index'] <= s['geometry_known_index'] <= e['index'] < p['sequence']['first_cross'] < p['sequence']['second_cross'] <= s['evaluation_known_index'],
                'historical_admission_claimed': p['historical_group_admission_established']})
    checks = {
        'frozen_producer_bindings_valid': not failed_bindings,
        'helper_bound_by_producer_result': result['source_hashes'].get(ev.rel(helper_path)) == ev.sha(helper_path),
        'producer_all_bounded_checks_pass': result['all_checks_passed'] is True,
        'actual_manual_exclusion_blocks_own_producer': blocked is None and own is not None,
        'manual_constraints_preserved_by_existing_own_geometry_params': manual_probe['manual_constraint_preserved_in_own_params']
            and set(changed_fields).issubset({'automatic_origin_events','automatic_origin_exclusions','independent_confirmed_PN_origins'}),
        'own_contact_geometry_and_profile_inputs_not_mutated': manual_probe['profile_unchanged'] and manual_probe['params_unchanged'],
        'historical_guarded_foreign_LP_roles_still_explicit': own is not None and own['historical_native_ordinary'] is False
            and any(e.get('entry_context_only') and e.get('role') == 'false_breakout' for e in own['native_guarded_contact_events']),
        'current_foreign_context_not_mutated': profile.get('historical_foreign_contact_context') == actual_current_foreign,
        'current_scope_matches_bound_profile': current == scope,
        'future_event_geometry_clock_refused': future is None,
        'all_routes_closed_geometry_before_crosses': bool(all_route_profiles) and all(r['proper_order'] for r in all_route_profiles),
        'no_route_claims_historical_admission': all(not r['historical_admission_claimed'] for r in all_route_profiles),
        'positive_only_path_independently_recalculated': bool(arithmetic) and all(p['all_checks_passed'] for p in arithmetic),
        'LP_overlap_arithmetic_independently_recalculated': overlap is not None and overlap['all_checks_passed'],
        'accepted81787_and_other_protected_episodes_retained': len(controls)==3 and all(r['before']==r['after'] for r in controls),
        'all_bounded_native_baselines_match_prior_result': all(r['native_baseline_matches'] for r in result['results']),
        'all_bounded_raw_profiles_unchanged': all(r['profile_unchanged'] for r in result['results']),
        'no_missing_guarded_prefixes': not result['missing_frames'],
        'source_files_unchanged_at_end': not ev.valid_hashes(result['source_hashes']),
    }
    hashes = dict(result['source_hashes'])
    for p in [Path(__file__), result_path, helper_path, common_path, util_path, ev.CONTRACT,
              OUT.parent/'author_answer.json', PARENT/'candidate_validated/engine/independent_mirror_certificate.py',
              PARENT/'candidate_validated/engine/breakout_path.py']:
        hashes[ev.rel(p)] = ev.sha(p)
    report = {'schema': 'independent_current_group_negative_quality_review_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks, 'source_hashes': hashes,
        'manual_constraint_actual_producer_probe': manual_probe, 'path_arithmetic': arithmetic,
        'LP_overlap_arithmetic': overlap, 'clocks': explicit_history_clocks, 'all_accepted_routes': all_route_profiles,
        'protected_control_outcomes': [{'price': r['price'], 'before': r['before'], 'after': r['after']} for r in controls],
        'review_conclusion': 'Bounded subtractive current-quality mechanism is causally eligible for an isolated all-candidate trial; '
            'it is not an author-validated universal attribution rule or a completed selection fix.',
        'known_equals_contact_assessment': 'Equality is admissible only because the complete mirror certificate and actual '
            'contact are closed before the later first and second crossings, while current evaluation remains separate. '
            'It must not be reinterpreted as historical guarded/native admission or an earlier entry authorization.',
        'scope_limits': ['Current raw/own strength is not recomputed by this helper; all687 integration must verify exact invariance.',
            'No all687 selector or fresh PN pipeline is run in this independent review.',
            'Old adjustment producer must keep precedence; new helper may only supply a missing adjustment.',
            'The author91227 group gate must cover every selected representative, including an origin placed at the late contact.',
            'Use an adapter only within its bound owner/guarded-parameter run; do not reuse stale proofs across changed market or policies.',
            'Negative reaction partition is an engineering hypothesis; positive geometric existence and all LP/contact records survive.'],
        'runtime_changed': False, 'candidate_changed': False, 'own_strength_recomputed': False,
        'engine_runs': 0, 'PN_runs': 0, 'active_promotion_authorized': False}
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'], 'checks':len(checks),
        'failed':[k for k,v in checks.items() if not v], 'accepted_routes':all_route_profiles}))


if __name__ == '__main__':
    main()
