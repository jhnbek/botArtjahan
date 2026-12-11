"""Independent bounded code/result review. No selector, PN or candidate mutation."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parents[6]
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
BASE = T / 'foundation_quality_20261027'
checks = {}
bindings = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    bindings[path.relative_to(ROOT).as_posix()] = sha(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8'))


def check(name, value):
    checks[name] = bool(value)


def bindings_current(report):
    return all((ROOT / name).is_file() and sha(ROOT / name) == digest
               for name, digest in report['source_hashes'].items())


verification = read(OUT / 'verification.json')
public = read(STAGE / 'public_report.json')
source = read(STAGE / 'source_review/report.json')
old = read(BASE / 'result/snapshot.json')
new = read(STAGE / 'result/snapshot.json')
old_raw = read(BASE / 'result/preselection.json')
new_raw = read(STAGE / 'result/preselection.json')
working = read(STAGE / 'result/working_selection.json')
evaluation = read(STAGE / 'result/author_evaluation.json')
roles = read(STAGE / 'role_evaluation/report.json')
read(STAGE / 'author_reply.json')
read(STAGE / 'period_confirmation.json')
read(STAGE / 'source_preferences_v36.json')
bind(OUT / 'verify.py')
bind(Path(__file__).resolve())

check('independent_50_controls_pass', verification['all_checks_passed']
      and len(verification['checks']) == 50 and all(verification['checks'].values()))
check('independent_control_bindings_current', bindings_current(verification))
check('source_review_and_bindings_current', source['all_checks_passed'] and bindings_current(source))
check('fresh_public_regressions_pass', public['all_regression_checks_passed'] and all(public['checks'].values()))
check('fresh_public_bindings_current', bindings_current(public))

before_files = {p.relative_to(BASE / 'candidate').as_posix(): p
                for p in (BASE / 'candidate').rglob('*.py')}
after_files = {p.relative_to(STAGE / 'candidate').as_posix(): p
               for p in (STAGE / 'candidate').rglob('*.py')}
changed_files = sorted(name for name in set(before_files) | set(after_files)
                       if name not in before_files or name not in after_files
                       or sha(before_files[name]) != sha(after_files[name]))
expected = ['engine/held_salience_clock.py', 'engine/level_selection.py', 'engine/origin_salience.py']
check('only_three_reviewed_python_files_changed', changed_files == expected)
for name in changed_files:
    bind(after_files[name])
    if name in before_files:
        bind(before_files[name])
old_selector = before_files['engine/level_selection.py'].read_text(encoding='utf-8')
new_selector = after_files['engine/level_selection.py'].read_text(encoding='utf-8')
reverted = new_selector.replace('mirror_salience=mirror_salience,profile=profiles[level.price])',
                                'mirror_salience=mirror_salience)')
check('selector_only_passes_existing_profile_into_existing_guard', new_selector != old_selector
      and reverted == old_selector)
helper = after_files['engine/held_salience_clock.py'].read_text(encoding='utf-8')
constants = [n.value for n in ast.walk(ast.parse(helper)) if isinstance(n, ast.Constant)]
check('helper_no_author_price_date_or_40bar_branch', not any(
    value in constants for value in [63770,71805.2,97963.2,85211.1,65770,62216.4,40,'2026-08-13']))
check('all687_native_profiles_exact_unchanged', len(new_raw) == 687 and old_raw == new_raw)
old_audit = {r['price']: r for r in old['selection_audit']}
new_audit = {r['price']: r for r in new['selection_audit']}
check('all687_audit_identities_unchanged', len(new_audit) == 687
      and {(p,r['bsu_index'],r['bsu_time']) for p,r in old_audit.items()}
      == {(p,r['bsu_index'],r['bsu_time']) for p,r in new_audit.items()})
check('all687_scores_exact_unchanged', all(old_audit[p]['strength_score'] == new_audit[p]['strength_score'] for p in old_audit))
changed_prices = sorted(p for p in old_audit if old_audit[p] != new_audit[p])
check('only63770_audit_changes', changed_prices == [63770.0])
target_before, target_after = old_audit[63770.0], new_audit[63770.0]
target_delta = sorted(k for k in set(target_before) | set(target_after)
                      if target_before.get(k) != target_after.get(k))
check('target_changes_only_working_decision_and_reason_metadata', target_delta
      == ['decision', 'origin_salience_review', 'reasons'])
kept_before = {p for p,r in old_audit.items() if r['decision'] == 'kept'}
kept_after = {p for p,r in new_audit.items() if r['decision'] == 'kept'}
check('20_to19_only63770_removed_no_additions', len(kept_before) == 20 and len(kept_after) == 19
      and kept_before-kept_after == {63770.0} and not kept_after-kept_before)
check('accepted_group_controls_retained', {71805.2,97963.2,85211.1,65770.0,62216.4} <= kept_after)
check('working_export_matches_audit_and_asof', working['selection'] == [r for r in new['selection_audit'] if r['decision']=='kept']
      and working['selection_count'] == 19 and working['as_of_ms'] == new['as_of_ms'] == old['as_of_ms'])
diagnostic = target_after['origin_salience_review']
check('rebased_actual_barrier_and_availability_correct', diagnostic['own_chop_barrier']['indices'] == [659,660]
      and diagnostic['own_chop_barrier']['physical_end_index'] == 660
      and diagnostic['own_chop_barrier']['known_index'] == diagnostic['known_index'] == 660
      and diagnostic['evaluated_at_index'] == 700)
check('both_old_held_exemptions_explicit', {r['source'] for r in diagnostic['stale_held_exemptions']}
      == {'independent_held_limit_basis','ordinary_clean_hold_context'}
      and all(r['indices'] == [489,491] and r['known_index'] == 491 for r in diagnostic['stale_held_exemptions']))
legacy = evaluation['legacy_evaluation']
check('v36_only_known114710_residual_reported', evaluation['passes_all_author_constraints'] is False
      and legacy['failed_scoped_selection_ids'] == ['A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION']
      and not any(legacy[k] for k in ['failed_unary_ids','failed_pair_ids','failed_manual_target_ids'])
      and not evaluation['selection_overrides_evaluation']['failed_selection_override_ids'])
check('all_source_typed_roles_preserved', [k for k,v in roles['checks'].items() if not v]
      == ['existing_author_working_constraints_pass'])

report = dict(
    schema='independent_held_salience_clock_review_v1',
    all_checks_passed=all(checks.values()), checks=checks,
    independent_helper_control_count=len(verification['checks']),
    approved_for_research_candidate=all(checks.values()),
    all_author_constraints_satisfied=False, production_promotion_reviewed=False,
    changed_code_files=changed_files,
    result=dict(raw_count=687,before_working=20,after_working=19,removed=[63770.0],added=[],
                changed_audit_prices=changed_prices,changed63770_fields=target_delta,
                all_scores_and_historical_profiles_unchanged=True,
                remaining_author_failure=legacy['failed_scoped_selection_ids']),
    findings=[
        'The existing salience guard receives its already computed native profile. No priority, geometry, score, ATR or spacing formula changes.',
        'Only the weak own-mirror route with no independent original foundation, confirmed PN, inflection or existing independently reinforced mirror is restricted.',
        'A closed native own-chop run prevents old held contacts and their duplicate clean-hold context from waiving current working quality. The barrier does not expire after the native recent40 window.',
        'New independently validated native holding support after the physical chop end may reopen eligibility. No permanent ban and no mandatory continuous holding is added.',
        'The actual full replay preserves all687 raw profiles and scores, removes only63770 and preserves all five requested accepted-group controls.',
        'The precise temporal conjunction is an engineering interpretation of source-supported current working quality, not a universal rule that every chop invalidates every foundation.'
    ],
    limitations=[
        'Reviewer ran pure helper/salience guards and inspected saved fresh-public outputs; did not rerun full discovery, PN or selector.',
        'Native held-proof producers remain responsible for positive ordinary geometry/provenance. This helper checks freshness; it is not a general validator for externally supplied arbitrary proofs.',
        'Original-foundation, PN, inflection and independent mirror-salience exemptions remain outside this narrow change. No exhaustive proof of quality across all foundation families is claimed.',
        'The unresolved114710 working exclusion remains visible. Approval concerns this bounded research change, not fullv36 compliance, production use or profitability.'
    ],
    source_hashes=bindings)
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
    independent_controls=len(verification['checks']),source_bindings=len(bindings),
    failures=[k for k,v in checks.items() if not v],review_sha256=sha(OUT/'review.json')),ensure_ascii=False))
if not report['all_checks_passed']:
    raise SystemExit(1)
