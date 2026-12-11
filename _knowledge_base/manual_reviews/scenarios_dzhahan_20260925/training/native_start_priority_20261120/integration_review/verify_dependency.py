"""Independent bounded dependency guards; no PN or selector execution."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import ast
import argparse
import hashlib
import importlib
import importlib.util
import json

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
DAY = 86400000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scope', action='store_true')
    scope = parser.parse_args().scope
    variant = 'candidate_scope' if scope else 'candidate_dependency'
    result_name = 'scope_result' if scope else 'dependency_result'
    spec = importlib.util.spec_from_file_location('_initial_dependency_loader', HERE / 'verify_initial.py')
    loader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loader)
    loader.package(OUT / variant, '_independent_dependency')
    w = importlib.import_module('_independent_dependency.engine.witness_dependency')
    adapter_module = importlib.import_module('_independent_dependency.engine.late_contact_attribution')
    bars = [SimpleNamespace(open_time=i * DAY, open=95., close=105.) for i in range(12)]
    checks = {}
    subject = dict(origin_index=0, kind='H', price=100.)
    certificate = dict(price=100., origin_index=0, origin_kind='H', known_index=1,
        known_at_ms=2 * DAY, proof_indices=[0, 1])
    evidence = dict(kind='native_ordinary_departure', indices=[3], contact_kind='L',
        reaction_end_index=5, known_index=7, known_at_ms=8 * DAY)
    boundary = dict(price=90., origin_index=1, origin_kind='L', source_closed_count=9,
        known_index=7, known_at_ms=8 * DAY, proof_indices=[1, 3, 7],
        native_mirror_witness=dict(known_index=2, indices=[1, 2], ordinary_close_cross={'index': 2}))
    comparisons = []
    late = SimpleNamespace(owner=SimpleNamespace(full=bars), dependencies={},
        guarded_discovery_params={3: object()},
        priority=SimpleNamespace(compare=lambda candidate, proof, **kw:
            (comparisons.append((candidate, proof, kw['cutoff'])) or {'supported': True})))
    real_prestart = w.pre_start_subject_certificates
    w.pre_start_subject_certificates = lambda *args: [deepcopy(certificate)]
    original_input = deepcopy((subject, boundary, evidence))
    long = w.reaction_dependency(late, subject, boundary, evidence)
    checks['long_first_body_cross_with_prior_proof_is_dependent'] = long['dependent'] is True
    checks['reverse_comparison_uses_physical_start_not_later_known'] = comparisons[-1][2] == 3
    short_bars = deepcopy(bars)
    short_bars[3] = SimpleNamespace(open_time=3 * DAY, open=105., close=95.)
    short_late = SimpleNamespace(**{**vars(late), 'owner': SimpleNamespace(full=short_bars)})
    short = w.reaction_dependency(short_late, subject, dict(boundary, price=110., origin_kind='H'),
        dict(evidence, contact_kind='H'))
    checks['short_is_exact_directional_mirror'] = short['dependent'] is True
    no_cross = w.reaction_dependency(late, subject, dict(boundary, price=110.), evidence)
    checks['no_first_body_cross_does_not_claim_independent_ownership'] = (
        no_cross['dependent'] is False and no_cross['exhaustive_path_ownership_proved'] is False)
    late.priority = SimpleNamespace(compare=lambda *args, **kw: {'supported': False})
    checks['weaker_reverse_priority_not_dependency'] = not w.reaction_dependency(late, subject, boundary, evidence)['dependent']
    w.pre_start_subject_certificates = lambda *args: []
    checks['no_native_prior_formation_no_dependency'] = not w.reaction_dependency(late, subject, boundary, evidence)['dependent']
    w.pre_start_subject_certificates = real_prestart
    forbidden_prefix = SimpleNamespace(guarded_prefix=lambda *args: (_ for _ in ()).throw(AssertionError('future origin requested prefix')))
    checks['same_bar_origin_is_not_pre_start'] = real_prestart(forbidden_prefix, dict(subject, origin_index=3), 3) == []
    checks['future_origin_is_not_pre_start'] = real_prestart(forbidden_prefix, dict(subject, origin_index=4), 3) == []
    checks['source_arguments_unchanged'] = original_input == (subject, boundary, evidence)

    # The token consumer is tested separately from deciding real market ownership.
    original_dependency = w.reaction_dependency
    calls = []
    def typed_probe(unused_late, unused_subject, unused_boundary, proof):
        calls.append((proof['contact_kind'], proof.get('reaction_end_index'), proof['indices'][0]))
        return dict(dependent=proof['contact_kind'] == 'L', own_strength_changed=False)
    w.reaction_dependency = typed_probe
    group = dict(kind='separated_stopping_group', indices=[2, 6], contact_kind='L',
        known_index=8, known_at_ms=9 * DAY)
    independent = dict(evidence, indices=[4], contact_kind='H', reaction_end_index=6)
    boundary['native_boundary_qualification'] = dict(evidence=[deepcopy(evidence), independent, group],
        known_index=7, known_at_ms=8 * DAY)
    pristine = deepcopy(boundary)
    late.dependencies = {}
    filtered, observed = w.filter_dependent_qualification(late, subject, boundary)
    retained = filtered['native_boundary_qualification']['evidence']
    checks['all_reactions_checked_not_only_first'] = len(calls) == 2 and len(observed) == 2
    checks['independent_reaction_survives'] = independent in retained and evidence not in retained
    checks['group_survives_without_new_reaction_condition'] = group in retained
    checks['no_source_boundary_mutation'] = boundary == pristine
    only_group = deepcopy(boundary)
    only_group['native_boundary_qualification']['evidence'] = [deepcopy(evidence), group]
    late.dependencies = {}
    updated, _ = w.filter_dependent_qualification(late, subject, only_group)
    checks['remaining_group_availability_not_old_removed_reaction_clock'] = (
        updated['known_index'] == 8 and updated['known_at_ms'] == 9 * DAY
        and updated['native_boundary_qualification']['known_index'] == 8)

    # Distinct reaction tokens may share an admission clock. Cache identities
    # must not collapse their direction or physical endpoint.
    collision = deepcopy(boundary)
    collision['native_boundary_qualification']['evidence'] = [deepcopy(evidence),
        dict(evidence, contact_kind='H', reaction_end_index=6)]
    calls.clear(); late.dependencies = {}
    collision_result, _ = w.filter_dependent_qualification(late, subject, collision)
    checks['cache_distinguishes_reaction_direction_and_physical_end'] = (
        len(calls) == 2 and collision_result is not None
        and len(collision_result['native_boundary_qualification']['evidence']) == 1)
    def endpoint_probe(unused_late, unused_subject, unused_boundary, proof):
        calls.append(proof['reaction_end_index'])
        return {'dependent': proof['reaction_end_index'] == 5}
    w.reaction_dependency = endpoint_probe
    collision['native_boundary_qualification']['evidence'] = [deepcopy(evidence), dict(evidence, reaction_end_index=6)]
    calls.clear(); late.dependencies = {}
    collision_result, _ = w.filter_dependent_qualification(late, subject, collision)
    checks['cache_distinguishes_same_direction_different_physical_end'] = len(calls) == 2 and collision_result is not None
    w.reaction_dependency = original_dependency

    # Static recursion fence: pre-start proof uses the native certificate
    # producer; that producer never calls dependency filtering or prepare.
    tree = ast.parse((OUT / variant / 'engine/late_contact_attribution.py').read_text(encoding='utf-8'))
    cert_method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'certificates')
    names = [n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id
        for n in ast.walk(cert_method) if isinstance(n, ast.Call) and isinstance(n.func, (ast.Attribute, ast.Name))]
    checks['native_certificate_generation_does_not_recurse_into_allocation'] = not set(names) & {
        'filter_dependent_qualification', 'reaction_dependency', 'prepare', 'adjust', 'select_working_levels'}
    checks['own_comparison_module_still_identical_to_active'] = (
        (OUT / variant / 'engine/independent_strength.py').read_bytes()
        == (OUT.parent / 'author_touch_entry_quality_20261120/candidate_confirmations/engine/independent_strength.py').read_bytes())

    if scope:
        d = importlib.import_module('_independent_dependency.engine.level_discovery')
        raw = [(105.,110.,103.,105.), (105.,109.,104.,105.), (105.,109.,104.,105.),
               (112.,113.,99.,109.), (109.,112.,108.,111.)]
        def screen_case(reflect=False, contact_open=None):
            values = deepcopy(raw)
            if contact_open is not None:
                values[3] = (contact_open, *values[3][1:])
            if reflect:
                values = [(200-o, 200-l, 200-h, 200-c) for o,h,l,c in values]
            frame = [d.Bar(i*DAY, *row, 0.) for i,row in enumerate(values)]
            seeded = {(3,i,kind,getattr(b, 'high' if kind=='H' else 'low')):True
                for i,b in enumerate(frame[:3]) for kind in ('H','L')}
            obj = SimpleNamespace(owner=SimpleNamespace(full=frame), params=d.DiscoveryParams(),
                proposals=seeded, return_crossings={}, stats={'candidate_seed_count':0,'native_mirror_proposal_count':0})
            found = adapter_module.LateContactAttribution.screen(obj,3,'H' if reflect else 'L',100.,10.)
            return found, list(obj.return_crossings.values())
        long_found, long_refused = screen_case()
        short_found, short_refused = screen_case(True)
        checks['long_body_loss_then_return_not_exclusive_breakout'] = not long_found and bool(long_refused)
        checks['short_body_loss_then_return_is_mirrored'] = not short_found and bool(short_refused)
        checks['return_observation_clock_is_next_closed_bar'] = all(
            x['known_index']==4 and x['known_at_ms']==5*DAY for x in long_refused+short_refused)
        clean_found, _ = screen_case(contact_open=108.)
        checks['ordinary_forward_cross_scope_retained'] = (0,'H',110.) in clean_found
        equal_found, _ = screen_case(contact_open=110.)
        checks['equal_open_is_not_strict_prior_side_loss'] = (0,'H',110.) in equal_found

    result_path = OUT / result_name / 'report.json'
    result = json.loads(result_path.read_text(encoding='utf-8'))
    checks['all_six_native_input_profiles_unchanged'] = all(result['checks'][str(p) + '_profile_unchanged'] for p in (83774.3, 67307.3, 71805.2, 74900.0, 90025.0, 117896.7))
    checks['all_six_own_scores_and_evidence_unchanged'] = all(x['equal'] for x in result['own_comparisons'])
    applied = result['attribution']['applied_paths']
    checks['all_applied_allocation_clocks_include_closed_comparison'] = bool(applied) and all(
        x['boundary']['known_index'] == x['contact_index'] - 1
        and x['boundary']['known_at_ms'] >= x['boundary']['formation_known_at_ms']
        and x['boundary']['formation_known_index'] <= x['boundary']['known_index']
        and x['boundary']['known_index'] in x['boundary']['proof_indices'] for x in applied)
    checks['Apr20_target_and_Sep18_control_reproduced'] = all(result['checks'][k] for k in (
        'Apr20_native_departure_removed', 'Apr20_derived_native_body_removed', 'Sep18_native_reaction_preserved'))
    if scope:
        checks['Apr29_and_known_positive_collaterals_preserved'] = result['checks']['Apr29_74900_native_reaction_preserved'] is True and all(
            next(x for x in result['summary'] if x['price']==p)['unchanged'] for p in (67307.3,71805.2,74900.,117896.7))
    else:
        checks['Apr29_failure_explicit_not_quality_PASS'] = result['checks']['Apr29_74900_native_reaction_preserved'] is False and result['all_checks_passed'] is False
    checks['no_full_selector_or_701_claim'] = result['full701_or_selector_replayed'] is False and result['selected_levels_recomputed'] is False
    paths = [Path(__file__), HERE / 'verify_initial.py', result_path, OUT / ('run_scope.py' if scope else 'run_dependency.py'),
        OUT / 'controls_review/report.json', OUT / result_name / 'guarded_frames.json']
    for name in ('witness_dependency.py', 'late_contact_attribution.py', 'boundary_qualification.py',
                 'level_selection.py', 'level_evidence_strength.py', 'independent_strength.py'):
        paths.append(OUT / variant / 'engine' / name)
    report = dict(schema='native_start_priority_dependency_integration_review_v1',
        all_checks_passed=all(checks.values()), checks=checks,
        reviewed_variant=variant, promote_candidate=False, author_quality_acceptance_passed=False,
        bounded_six_control_acceptance_passed=result['all_checks_passed'],
        PN_or_selector_executed_by_reviewer=False, provider_implementation_audited=False,
        source_bound_six_consumer_summary=result['summary'],
        findings=[
            dict(severity='resolved_in_scope' if scope else 'bounded_acceptance_failure', case='74900 Apr29',
                detail=('Scope retains the native Apr29 reaction by declining an exclusive claim for a body-loss followed by return. This is a bounded engineering refusal, not a universal attribution rule.' if scope else 'Its native reaction is still removed. Candidate quality witness 511 to 516 does not body-cross 74900 at its first body, so dependency=false only establishes failure of this narrow detector, not independent ownership.')),
            dict(severity='cache_identity_guard', current_failed=not checks['cache_distinguishes_reaction_direction_and_physical_end'] or not checks['cache_distinguishes_same_direction_different_physical_end'],
                detail='Distinct reaction tokens need contact_kind and physical reaction_end_index in the dependency cache key. Reproduced on synthetic delayed-availability tokens; no claim that current six fixtures contain this collision.'),
        ],
        limitations=['Known proofs and score priorities are necessary evidence in this bounded hypothesis, not exclusive causal ownership.',
            'Groups are deliberately retained; separated holding does not require continuous bars.',
            'Synthetic provider stubs test integration, not native score implementation.',
            'Physical dependency observation end is not a new earliest full-engine or tradable-level claim.',
            'No complete all687 selection, v41 evaluation or fresh701 public verification in this bounded review.'],
        source_hashes={str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in paths})
    target = HERE / ('scope_review.json' if scope else 'dependency_review.json')
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': len(checks), 'all_checks_passed': report['all_checks_passed'],
        'failed': [k for k, v in checks.items() if not v], 'report_sha256': sha(target)}))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
