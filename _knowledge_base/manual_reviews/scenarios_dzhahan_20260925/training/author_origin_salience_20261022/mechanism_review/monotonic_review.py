"""Independent saved-result and pure postfilter review; no native replay."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEW = HERE.parent
T = NEW.parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'native_breakout_attribution_20261021'
CANDIDATE = NEW / 'candidate_monotonic'
RESULT = NEW / 'result_monotonic'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    if not (RESULT / 'verification.json').exists():
        raise SystemExit('Public result not frozen yet; no report written.')
    checks = {}
    baseline_path = BASE / 'candidate/engine/level_selection.py'
    selector_path = CANDIDATE / 'engine/level_selection.py'
    helper_path = CANDIDATE / 'engine/origin_salience.py'
    original = ast.parse(baseline_path.read_text(encoding='utf-8'))
    modified = ast.parse(selector_path.read_text(encoding='utf-8'))
    select = next(n for n in modified.body if isinstance(n, ast.FunctionDef) and n.name == 'select_working_levels')
    start = next(i for i, n in enumerate(select.body)
                 if isinstance(n, ast.ImportFrom) and n.module == 'origin_salience')
    finish = next(i for i in range(start, len(select.body))
                  if isinstance(select.body[i], ast.Assign)
                  and ast.unparse(select.body[i]) == 'selected = retained')
    block = deepcopy(select.body[start + 1:finish + 1])
    preceding = select.body[start - 1]
    checks['hook_after_last_existing_neighbor_prune'] = (
        isinstance(preceding, ast.Assign) and isinstance(preceding.value, ast.Call)
        and isinstance(preceding.value.func, ast.Name)
        and preceding.value.func.id == 'prune_nearby_selected_levels')
    del select.body[start:finish + 1]
    checks['entire_selector_AST_otherwise_identical_to_BASE'] = ast.dump(modified) == ast.dump(original)
    checks['helper_byte_identical_to_pure_reviewed_version'] = sha(helper_path) == sha(NEW / 'candidate/engine/origin_salience.py')
    helper_tree = ast.parse(helper_path.read_text(encoding='utf-8'))
    numeric_literals = [n.value for n in ast.walk(helper_tree) if isinstance(n, ast.Constant)
                        and type(n.value) in (int, float)]
    checks['helper_no_numeric_price_thresholds_only_existing_group_validation'] = set(numeric_literals) <= {0, 2}
    checks['new_helper_has_no_external_teacher_or_artifact_inputs'] = not any(
        isinstance(n, (ast.Import, ast.ImportFrom))
        or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('open', 'eval', 'exec'))
        for n in ast.walk(helper_tree))
    prior_review = read(HERE / 'helper_review.json')
    checks['previous_pure_controls_are_bound_to_this_helper'] = (
        prior_review['all_checks_passed'] and prior_review['source_hashes'][
            (NEW / 'candidate/engine/origin_salience.py').relative_to(ROOT).as_posix()] == sha(helper_path))
    spec = importlib.util.spec_from_file_location('_salience_monotonic_review', helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    code = compile(ast.fix_missing_locations(ast.Module(body=block, type_ignores=[])), '<actual_monotonic_block>', 'exec')

    # Execute only the exact new block. Prices are anonymous fixture identifiers.
    records = {p: {'origin_evidence': {'own_mirror_research_route': mirror,
                                     'original_foundation_valid': not mirror},
                   'confirmed_inflection': False, 'stopping_contacts': [],
                   'decision': 'kept' if p != 3 else 'rejected',
                   'reasons': [] if p != 3 else ['too_close_to_stronger_level'],
                   'strength_score': 10.0}
               for p, mirror in ((1, True), (2, False), (3, False))}
    before = deepcopy(records)
    levels = [SimpleNamespace(price=p) for p in (1, 2)]
    env = dict(selected=levels, records=records, profiles={p: {'events': []} for p in records},
               bars=[None] * 8, review_origin_salience=helper.review_origin_salience)
    exec(code, env)
    checks['actual_block_only_subsets_selected_never_revives_rejected'] = [x.price for x in env['selected']] == [2] and records[3] == before[3]
    checks['actual_block_preserves_retained_audit_and_all_scores'] = records[2] == before[2] and all(records[p]['strength_score'] == before[p]['strength_score'] for p in records)
    once = deepcopy(records)
    exec(code, env)
    checks['actual_block_is_idempotent_on_retained_set'] = records == once and [x.price for x in env['selected']] == [2]

    baseline = read(BASE / 'result/snapshot.json')
    snapshot = read(RESULT / 'snapshot.json')
    before = {r['price']: r for r in baseline['selection_audit']}
    after = {r['price']: r for r in snapshot['selection_audit']}
    verification = read(RESULT / 'verification.json')
    evaluation = read(RESULT / 'author_evaluation.json')
    expected_removed = {64137.1, 67307.3, 83774.3, 88539.9}
    old_selected = {p for p, r in before.items() if r['decision'] == 'kept'}
    new_selected = {p for p, r in after.items() if r['decision'] == 'kept'}
    changed = {p for p in before if before[p] != after[p]}
    checks['all_598_raw_prices_and_origins_preserved'] = (set(before) == set(after) and len(after) == 598
        and all(before[p]['bsu_index'] == after[p]['bsu_index'] and before[p]['bsu_time'] == after[p]['bsu_time'] for p in before))
    checks['working_set_22_to18_exact_subtraction_no_additions'] = len(old_selected) == 22 and len(new_selected) == 18 and new_selected == old_selected - expected_removed
    checks['exactly_four_whole_audits_changed_other594_equal'] = changed == expected_removed
    changed_fields = {p: sorted(k for k in set(before[p]) | set(after[p]) if before[p].get(k) != after[p].get(k)) for p in changed}
    checks['four_changes_only_decision_reasons_and_salience_metadata'] = all(fields == ['decision', 'origin_salience_review', 'reasons'] for fields in changed_fields.values())
    checks['all598_numeric_strengths_equal'] = all(before[p]['strength_score'] == after[p]['strength_score'] for p in before)
    checks['all_required_control_audits_exactly_preserved'] = all(before[p] == after[p]
        for p in (107432.6, 97963.2, 117896.7, 90025.0, 104203.9, 114710.0, 80092.3, 100688.0))
    checks['prior_rejected_Dec1_and_other_neighbors_not_revived'] = all(
        after[p]['decision'] != 'kept' for p, r in before.items() if r['decision'] != 'kept')
    checks['raw_preselection_bytes_unchanged'] = sha(RESULT / 'preselection.json') == sha(BASE / 'result/preselection.json')
    checks['fullPN_context_bytes_unchanged'] = sha(RESULT / 'historical_PN_context.json') == sha(BASE / 'result/historical_PN_context.json')
    checks['public_all598_exact_native_audit'] = snapshot['selection_audit'] == read(RESULT / 'audit_global.json')
    checks['root_control_and_public_verification_pass'] = verification['all_checks_passed'] and all(verification['checks'].values())
    checks['all_registered_v29_constraints_pass'] = evaluation['passes_all_author_constraints'] and verification['passes_all_author_constraints'] and not verification['failed_author_constraints']
    checks['no_active_runtime_mutation_reported'] = verification['checks']['active_and_runtime191_unchanged']
    files = [Path(__file__), selector_path, helper_path, baseline_path, HERE / 'helper_review.json',
             NEW / 'verify_monotonic.py', NEW / 'source_preferences_v29.json', NEW / 'author_reply.json',
             BASE / 'result/snapshot.json'] + [RESULT / n for n in (
                 'verification.json', 'snapshot.json', 'audit_global.json', 'author_evaluation.json',
                 'working_selection.json', 'preselection.json', 'historical_PN_context.json')]
    report = {
        'schema': 'monotonic_origin_salience_independent_review_v1', 'checks': checks,
        'all_checks_passed': all(checks.values()),
        'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in files},
        'counts': {'raw': len(after), 'working_before': len(old_selected), 'working_after': len(new_selected),
                   'changed_audits': len(changed), 'unchanged_audits': len(before) - len(changed)},
        'removed': sorted(old_selected - new_selected), 'added': sorted(new_selected - old_selected),
        'changed_fields': changed_fields, 'failed_author_constraints': verification['failed_author_constraints'],
        'interpretation': [
            'The actual new block is a final subset filter. Existing admission, channel scoring, same-area choice, and neighbor pruning run unchanged first.',
            'The first admission-stage candidate remains rejected. Its neighbor resurrection and PN displacement are absent here.',
            '64137.1 and67307.3 are removed by the engineering hypothesis, not by new author-negative labels. Their exact author quality remains unassessed.',
            'The author supplied nonexclusive examples of salient origins. This is not a PN-only rule, a ban on ordinary mirror confirmations, or a new body/ATR threshold.',
            'All registered working constraints passing on this saved BTC history does not prove full methodology, streaming performance, or profitability.',
            'The helper retains its native producer contract reviewed earlier; contradictory external role records are not accepted as new provenance.',
        ],
        'heavy_replay_performed_by_this_review': False,
        'review_used_saved_public_results_and_exact_pure_postfilter_block': True,
        'bounded_research_update_allowed': all(checks.values()),
        'research_activation_performed': False, 'production_promotion_allowed': False,
        'full_methodology_solved': False,
    }
    (HERE / 'monotonic_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'check_count': len(checks),
                      'failed_checks': [k for k, v in checks.items() if not v], 'counts': report['counts'],
                      'report_sha256': sha(HERE / 'monotonic_review.json')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
