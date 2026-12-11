"""Bounded pure-helper controls over saved audits. No selector/PN/discovery."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('_salience_scope_review', HERE / 'review.py')
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)
ROOT, BASE = scope.ROOT, scope.BASE
NEW = HERE.parent
helper_path = NEW / 'candidate/engine/origin_salience.py'
spec = importlib.util.spec_from_file_location('_salience_reviewed_helper', helper_path)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def main():
    snapshot = scope.read(BASE / 'result/snapshot.json')
    rows = {r['price']: r for r in snapshot['selection_audit']}
    raw = {r['price']: r for r in scope.read(BASE / 'result/preselection.json')}
    count = snapshot['closed_D1_count']
    fn = helper.review_origin_salience
    checks = {}
    fixtures = {}
    for price in (88539.9, 83774.3, 104203.9, 107432.6, 97963.2, 117896.7, 90025.0, 114710.0):
        row, source = rows[price], raw[price]
        offset = row['bsu_index'] - source['bsu_index']
        events = deepcopy(source.get('structure', {}).get('events', []))
        for event in events:
            for key in ('index', 'known_index'):
                if type(event.get(key)) is int:
                    event[key] += offset
            if 'indices' in event:
                event['indices'] = [i + offset for i in event['indices']]
        contexts = {(c['index'], c['kind']): deepcopy(c) for c in row['stopping_contacts']}
        fixtures[price] = [deepcopy(row['origin_evidence']), row['confirmed_inflection'],
                           deepcopy(row.get('independent_held_limit_basis')), contexts, events, count]
    before = deepcopy(fixtures)
    for price, args in fixtures.items():
        checks[f'actual_{price}_expected_scope'] = (fn(*args) is not None) == (price in (88539.9, 83774.3))
    checks['non_PN_104203_ordinary_mirror_with_hold_preserved'] = (
        fixtures[104203.9][0]['own_mirror_research_route']
        and not fixtures[104203.9][0]['confirmed_PN_research_route']
        and fn(*fixtures[104203.9]) is None)

    # Synthetic records isolate provenance handling; they are not new OHLC evidence.
    evidence = {'own_mirror_research_route': True, 'original_foundation_valid': False,
                'confirmed_PN_research_route': False, 'own_mirror_witness': {'indices': [2, 4]}}
    events = [{'index': i, 'known_index': i, 'kind': 'L', 'role': 'touch',
               'confirms_level': True, 'entry_context_only': False} for i in (3, 4)]
    contexts = {(3, 'L'): {'basis': 'clean_hold', 'hold_indices': [3, 4], 'known_index': 4}}
    base = [evidence, False, None, contexts, events, 8]
    checks['ordinary_closed_hold_protects'] = fn(*base) is None
    altered = deepcopy(base); altered[3][3, 'L']['known_index'] = 8
    checks['future_hold_context_does_not_protect'] = fn(*altered) is not None
    altered = deepcopy(base); altered[4][1]['known_index'] = 8
    checks['future_contact_event_does_not_protect'] = fn(*altered) is not None
    altered = deepcopy(base); altered[4][1]['known_index'] = 5
    checks['event_known_after_context_does_not_protect'] = fn(*altered) is not None
    for role, entry in (('false_breakout', True), ('false_breakout_two_bar', True), ('chop', False)):
        altered = deepcopy(base)
        altered[4][1].update(role=role, entry_context_only=entry, confirms_level=False)
        checks[f'native_{role}_event_cannot_form_hold'] = fn(*altered) is not None
    altered = deepcopy(base); altered[4][1]['kind'] = 'H'
    checks['opposite_kind_event_cannot_complete_hold'] = fn(*altered) is not None
    altered = deepcopy(base); altered[3][3, 'L']['hold_indices'] = [3, 3]
    checks['duplicate_one_bar_is_not_group'] = fn(*altered) is not None
    altered = deepcopy(base); altered[4] = altered[4][:1]
    checks['absent_ordinary_member_does_not_protect'] = fn(*altered) is not None
    altered = deepcopy(base); altered[3] = {}; altered[2] = {'known_index': 8}
    checks['future_independent_held_basis_does_not_protect'] = fn(*altered) is not None
    altered[2]['known_index'] = 7
    checks['already_closed_independent_held_basis_protects'] = fn(*altered) is None
    reflected = deepcopy(base)
    reflected[3] = {(i, 'H'): c for (i, _), c in reflected[3].items()}
    for event in reflected[4]:
        event['kind'] = 'H'
    checks['H_L_holding_symmetry'] = fn(*reflected) == fn(*base)
    checks['all_real_fixture_inputs_and_mirror_witness_immutable'] = fixtures == before

    # Record the actual trusted-producer boundary, rather than claim malformed-input rejection.
    contradictory = deepcopy(base)
    contradictory[4][1]['role'] = 'chop'
    contradictory_accepted = fn(*contradictory) is None
    native_contradictions = []
    for price, source in raw.items():
        for event in source.get('structure', {}).get('events', []):
            if (event.get('confirms_level') and not event.get('entry_context_only')
                    and event.get('role') not in ('touch', 'near_touch')):
                native_contradictions.append({'price': price, 'event': event})
    checks['saved_native_events_have_no_contradictory_confirming_roles'] = not native_contradictions
    source_paths = [Path(__file__), helper_path, NEW / 'candidate/engine/level_selection.py',
                    BASE / 'result/snapshot.json', BASE / 'result/preselection.json',
                    HERE / 'review.json', NEW / 'verify_candidate.py']
    report = dict(checks=checks, all_checks_passed=all(checks.values()),
        source_hashes={p.relative_to(ROOT).as_posix(): scope.sha(p) for p in source_paths},
        pure_helper_only=True, full_selector_PN_discovery_repeated=False,
        trusted_native_contract={'contradictory_chop_role_with_confirms_true_can_protect': contradictory_accepted,
            'observed_native_contradictions': native_contradictions,
            'interpretation': 'The helper trusts confirms_level/entry_context_only semantics supplied by native level profiles. Native LP/chop flags are rejected. Contradictory external records are outside the checked producer contract.'},
        code_review=['Hook is after own-role classification and only for candidates without preexisting reasons.',
                     'Rejection affects working eligibility before same-area/spacing; raw mirror geometry and score formulas remain unchanged.',
                     'Original foundation/PN/confirmed inflection are already validated native inputs; this helper does not independently reconstruct their clocks.'],
        research_promotion_allowed=False, production_promotion_allowed=False)
    result_path = NEW / 'result/verification.json'
    if result_path.exists():
        result = scope.read(result_path)
        report['root_verification'] = {k: result[k] for k in ('all_checks_passed', 'counts', 'removed', 'added', 'failed_author_constraints')}
        report['source_hashes'][result_path.relative_to(ROOT).as_posix()] = scope.sha(result_path)
        trial_path = NEW / 'result/snapshot.json'
        trial = scope.read(trial_path)
        after = {r['price']: r for r in trial['selection_audit']}
        report['source_hashes'][trial_path.relative_to(ROOT).as_posix()] = scope.sha(trial_path)
        checks['public_result_has_same_598_origin_identities'] = set(after) == set(rows) and all(
            after[p]['bsu_index'] == rows[p]['bsu_index'] for p in rows)
        checks['reported_native_public_equivalence_passes'] = result['checks']['public_OHLC_all598_equals_native']
        checks['107432_97963_90025_104203_entire_audits_unchanged'] = all(
            after[p] == rows[p] for p in (107432.6, 97963.2, 90025.0, 104203.9))
        checks['117896_native_foundation_score_episodes_preserved_despite_spacing_loss'] = all(
            after[117896.7][k] == rows[117896.7][k]
            for k in ('origin_evidence', 'reaction_episodes', 'strength_score'))
        checks['114710_held_proof_preserved_despite_spacing_loss'] = (
            after[114710.0]['independent_held_limit_basis'] == rows[114710.0]['independent_held_limit_basis'])
        checks['root_reports_actual_author_failures'] = bool(result['failed_author_constraints']) and not result['passes_all_author_constraints']
        footprint = []
        old_code, new_code = BASE / 'candidate', NEW / 'candidate'
        for p in new_code.rglob('*.py'):
            rel = p.relative_to(new_code)
            old = old_code / rel
            if not old.exists() or scope.sha(old) != scope.sha(p):
                footprint.append(rel.as_posix())
        checks['candidate_footprint_only_hook_and_helper'] = sorted(footprint) == ['engine/level_selection.py', 'engine/origin_salience.py']
        report['working_selection_regressions'] = {
            '117896': {'stronger_price': after[117896.7].get('stronger_price'),
                       'reasons': after[117896.7]['reasons'],
                       'competitor_score_before': rows[118931.0]['strength_score'],
                       'competitor_score_after': after[118931.0]['strength_score'],
                       'interpretation': 'PN admission survives. Existing channel/neighbor selection changes let118931 displace it; no direct salience refusal of117896.'},
            '114710': {'stronger_price': after[114710.0].get('stronger_price'),
                       'reasons': after[114710.0]['reasons'],
                       'interpretation': 'Independent held proof survives; released115750 wins existing spacing.'},
            '83755.3': {'before_reasons': rows[83755.3]['reasons'],
                        'before_representative': rows[83755.3].get('representative_price'),
                        'after_decision': after[83755.3]['decision'],
                        'interpretation': 'Removing83774 from same-area competition releases explicitly rejected Dec1 LP-tail origin.'},
            'conclusion': 'Candidate is technically reproducible but fails author selection constraints. Do not activate; protection from this guard is not protection from all downstream competition.'}
        report['all_checks_passed'] = all(checks.values())
    (HERE / 'helper_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': len(checks), 'all_checks_passed': report['all_checks_passed'],
                      'failed': [k for k, v in checks.items() if not v],
                      'report_sha256': scope.sha(HERE / 'helper_review.json')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
