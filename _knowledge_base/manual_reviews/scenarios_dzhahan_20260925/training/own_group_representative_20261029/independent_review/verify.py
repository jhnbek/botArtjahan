"""Independent bounded guard/rebase review; never runs market discovery or PN.

Native saved profiles/audit are used at the SAME current as-of. Resetting the
final decision to eligible recreates the already-passed pre-merge seam; it is
not new admission or a claim that final aggregates were known historically.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
REPO = next(p for p in T.parents if (p / 'AGENTS.md').exists())
BASE = T / 'neighbor_structure_20261029'
CANDIDATE = STAGE / 'candidate'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


package = '_independent_own_group_review'
spec = importlib.util.spec_from_file_location(package, CANDIDATE / '__init__.py',
                                            submodule_search_locations=[str(CANDIDATE)])
module = importlib.util.module_from_spec(spec)
sys.modules[package] = module
spec.loader.exec_module(module)
helper = importlib.import_module(package + '.engine.own_group_representative')
rebase = importlib.import_module(package + '.engine.level_history').rebase_bar_indices

before_raw = read(BASE / 'result/preselection.json')
after_raw = read(STAGE / 'result/preselection.json')
before = read(BASE / 'result/snapshot.json')
after = read(STAGE / 'result/snapshot.json')
raw = {r['price']: r for r in before_raw}
audit = {r['price']: r for r in before['selection_audit']}
new_audit = {r['price']: r for r in after['selection_audit']}
offsets = {audit[p]['bsu_index'] - r['bsu_index'] for p, r in raw.items()}
assert offsets == {152}, offsets
offset = offsets.pop()
profiles = {p: rebase(r['structure'], offset) for p, r in raw.items()}
count = before['closed_D1_count']
checks = {}


def check(name, predicate):
    checks[name] = bool(predicate)


def fixture(candidate=88560.1, incumbent=88539.9):
    ps = {p: copy.deepcopy(profiles[p]) for p in (candidate, incumbent)}
    rs = {p: copy.deepcopy(audit[p]) for p in (candidate, incumbent)}
    for r in rs.values():
        r.update(decision='eligible', reasons=[])
    levels = [SimpleNamespace(price=p, bsu_index=audit[p]['bsu_index'],
                              bsu_time=audit[p]['bsu_time']) for p in (candidate, incumbent)]
    return levels, ps, rs


def call(f, closed=count):
    levels, ps, rs = f
    return helper.prefer_own_stopping_group(*levels, ps, rs, closed)


def event(f, index=162):
    return next(e for e in f[1][f[0][0].price]['events']
                if e['index'] == index and e.get('confirms_level'))


def context(f, index=162):
    return next(e for e in f[2][f[0][0].price]['stopping_contacts'] if e['index'] == index)


def group(f):
    return f[2][f[0][0].price]['origin_evidence']['separated_stopping_group']


def denied(name, change):
    f = fixture()
    change(f)
    check(name, call(f) is None)


good = fixture()
frozen = copy.deepcopy((good[1], good[2]))
proof = call(good)
check('native88560_own_origin_group_replaces88539', proof is not None)
check('native_group_is162_429_and_origin162', proof['group']['indices'] == [162, 429]
      and proof['origin_index'] == 162 and proof['group_known_index'] == 429)
check('helper_pure_no_profile_record_mutation', frozen == (good[1], good[2]))
check('proof_explicit_current_asof_not_group_time_selection', proof['evaluated_at_index'] == 700
      and 'current_same_area_collision_only' in proof['scope'] and 'known_index' not in proof)
check('native83755_single_reaction_no_group_cannot_replace', call(fixture(83755.3, 83774.3)) is None)
check('native88571_other_origin_cannot_borrow162_429_group', call(fixture(88571.6, 88539.9)) is None)
denied('no_original_independent_foundation', lambda f: f[2][88560.1]['origin_evidence'].update(original_foundation_valid=False))
denied('no_group_despite_own_reaction', lambda f: f[2][88560.1]['origin_evidence'].update(separated_stopping_group=None, dense_group=None))
denied('origin_not_participant', lambda f: setattr(f[0][0], 'bsu_index', 181))
denied('duplicate_contact_is_not_second_confirmation', lambda f: group(f).update(indices=[162, 162]))
denied('opposite_kind_group_not_own', lambda f: group(f).update(kind='L'))
denied('future_group_known', lambda f: group(f).update(known_index=count))
denied('negative_group_known', lambda f: group(f).update(known_index=-1))
denied('boolean_group_known_not_integer_clock', lambda f: group(f).update(known_index=True))
denied('group_participant_after_group_known', lambda f: group(f).update(known_index=428))
denied('future_group_participant', lambda f: group(f).update(indices=[162, count]))
denied('candidate_already_rejected', lambda f: f[2][88560.1].update(decision='rejected'))
denied('incumbent_already_rejected_not_restored', lambda f: f[2][88539.9].update(decision='rejected'))
denied('contact_not_ordinary', lambda f: event(f).update(confirms_level=False))
denied('contact_role_not_touch', lambda f: event(f).update(role='long_tail_rejection'))
denied('contact_other_kind', lambda f: event(f).update(kind='L'))
denied('entry_only_contact_not_positive_support', lambda f: event(f).update(entry_context_only=True))
denied('event_future_known', lambda f: event(f).update(known_index=count))
denied('event_known_after_group', lambda f: event(f).update(known_index=430))
denied('event_known_before_own_bar', lambda f: event(f).update(known_index=161))
denied('event_missing_known', lambda f: event(f).pop('known_index'))
denied('context_no_stopping_basis', lambda f: context(f).update(basis=None))
denied('context_own_formation_chop', lambda f: context(f).update(formation_chop=[161, 162]))
denied('context_continuation', lambda f: context(f).update(continuation_context={'known_index': 162}))
denied('context_future_known', lambda f: context(f).update(known_index=count))
denied('context_known_after_group', lambda f: context(f).update(known_index=430))
denied('context_known_before_bar', lambda f: context(f).update(known_index=161))
denied('context_missing_known', lambda f: context(f).pop('known_index'))
for role in ['chop', 'false_breakout', 'false_breakout_two_bar']:
    denied('duplicate_conflicting_' + role + '_forbids_support',
           lambda f, role=role: f[1][88560.1]['events'].append(
               dict(index=161, indices=[161, 162], known_index=162, kind='H', role=role)))
for field in ['original_foundation_valid', 'confirmed_PN_research_route']:
    denied('independent_incumbent_' + field + '_not_displaced',
           lambda f, field=field: f[2][88539.9]['origin_evidence'].update({field: True}))
denied('confirmed_inflection_incumbent_not_displaced', lambda f: f[2][88539.9].update(confirmed_inflection=True))
check('native_reinforced_mirror67307_remains_salient',
      helper.salience_review(profiles[67307.3], audit[67307.3], count) is None
      and bool(audit[67307.3].get('confirmed_own_mirror_salience')))
check('native_reinforced_mirror_not_displaced', call(fixture(88560.1, 67307.3)) is None)
check('native_independent_mirror_group71805_not_displaced', call(fixture(88560.1, 71805.2)) is None)
check('native_inflection97963_not_displaced', call(fixture(88560.1, 97963.2)) is None)
check('historical_held_chop_reason_is_not_generic_fallback', call(fixture(88560.1, 63770)) is None)
check('group_not_available_at_known_bar_open', call(fixture(), 429) is None)
f = fixture()
f[2][88560.1]['origin_evidence']['dense_group'] = group(f)
f[2][88560.1]['origin_evidence']['separated_stopping_group'] = None
check('already_native_dense_group_can_qualify', call(f) is not None)
f = fixture()
f[2][88560.1]['origin_evidence']['own_reactions'] = []
check('multiple_valid_contacts_do_not_require_single_strong_origin_reaction', call(f) is not None)
check('no_continuous_holding_requirement', not proof['group']['continuous_holding_required'])

collateral = []
for candidate, incumbent in [(88560.1, 88539.9), (76053.9, 76200.9), (89262.0, 89255.1)]:
    f = fixture(candidate, incumbent)
    observed = call(f)
    current = new_audit[candidate]
    check(f'actual_collision_{candidate}_reproduces_public_proof',
          observed == current['own_group_representative_comparison'])
    # Real snapshot finalization must rebase the new proof once, not twice.
    local = fixture(candidate, incumbent)
    local = ([SimpleNamespace(price=v.price, bsu_index=v.bsu_index-offset, bsu_time=v.bsu_time)
              for v in local[0]], {p: rebase(v, -offset) for p, v in local[1].items()},
             {p: rebase(v, -offset) for p, v in local[2].items()})
    check(f'local_global_proof_rebase_exact_{candidate}',
          rebase(call(local, count-offset), offset) == observed)
    collateral.append(dict(price=candidate, displaced=incumbent, origin_index=current['bsu_index'],
        origin_time=current['bsu_time'], group=observed['group'],
        evaluated_at_index=observed['evaluated_at_index'], final_decision=current['decision'],
        final_reasons=current['reasons'], stronger_price=current.get('stronger_price'),
        neighbor_ATR_postfilter=current.get('neighbor_ATR_postfilter')))
check('both_H_and_L_actual_group_contracts_pass', {p['group']['kind'] for p in collateral} == {'H', 'L'})
check('collateral76053_spacing_not_bypassed', new_audit[76053.9]['reasons'] == ['nearby_stronger_level_within_snapshot_author_ATR'])
check('collateral89262_old_spacing_not_bypassed', new_audit[89262.0]['reasons'] == ['too_close_to_stronger_level'])
check('only_three_new_comparison_proofs', {p for p, a in new_audit.items() if a.get('own_group_representative_comparison')}
      == {88560.1, 76053.9, 89262.0})

# Execute the ACTUAL selector's same-area loop via AST, with only its prior
# eligibility inputs supplied. It cannot invoke discovery, PN, or full selector.
selector_text = (CANDIDATE / 'engine/level_selection.py').read_text(encoding='utf-8')
selector_tree = ast.parse(selector_text)
loop = next(n for n in ast.walk(selector_tree) if isinstance(n, ast.For)
            and 'sorted(eligible' in ast.unparse(n.iter))
structure_tree = ast.parse((CANDIDATE / 'engine/level_structure.py').read_text(encoding='utf-8'))
seam_ns = {'__package__': package + '.engine'}
exec(compile(ast.Module(body=[n for n in structure_tree.body if isinstance(n, ast.FunctionDef)
                             and n.name in ('profile_priority', 'same_price_zone')], type_ignores=[]),
             '<native-priority-and-zone>', 'exec'), seam_ns)
native_loop = compile(ast.Module(body=[loop], type_ignores=[]), '<actual-native-same-area-loop>', 'exec')
for prices, expected in [([88560.1, 88539.9, 88565.5, 88571.6], 88560.1),
                         ([83755.3, 83774.3], 83774.3),
                         ([76053.9, 76200.9], 76053.9),
                         ([89262.0, 89255.1], 89262.0)]:
    ps = {p: copy.deepcopy(profiles[p]) for p in prices}
    rs = {p: copy.deepcopy(audit[p]) for p in prices}
    for r in rs.values(): r.update(decision='eligible', reasons=[])
    levels = [SimpleNamespace(price=p, bsu_index=audit[p]['bsu_index'], bsu_time=audit[p]['bsu_time']) for p in prices]
    # All these saved collisions were proved by native same_price_zone in the
    # public replay; use its unchanged default merge_atr from native dataclass.
    param_class = next(n for n in structure_tree.body if isinstance(n, ast.ClassDef) and n.name == 'StructureParams')
    merge_atr = next(ast.literal_eval(n.value) for n in param_class.body
                     if isinstance(n, ast.AnnAssign) and n.target.id == 'merge_atr')
    env = {**seam_ns, 'eligible': levels, 'representatives': [], 'profiles': ps, 'records': rs,
           'scores': {p: audit[p]['strength_score'] for p in prices}, 'bars': [None]*count,
           'params': SimpleNamespace(merge_atr=merge_atr)}
    exec(native_loop, env)
    check(f'actual_same_area_hook_keeps_{expected}', [v.price for v in env['representatives']] == [expected])
    check(f'actual_hook_does_not_change_strength_{expected}',
          all(rs[p]['strength_score'] == audit[p]['strength_score'] for p in prices))

basefiles = {str(p.relative_to(BASE / 'candidate')): sha(p) for p in (BASE/'candidate').rglob('*.py')}
newfiles = {str(p.relative_to(CANDIDATE)): sha(p) for p in CANDIDATE.rglob('*.py')}
changed = sorted(k for k in set(basefiles) | set(newfiles) if basefiles.get(k) != newfiles.get(k))
check('code_delta_only_helper_and_same_area_hook', changed == ['engine\\level_selection.py', 'engine\\own_group_representative.py'])
base_text = (BASE/'candidate/engine/level_selection.py').read_text(encoding='utf-8')
start = selector_text.index('            # A late mirror-only salience failure')
end = selector_text.index('            # A chronological mirror tie-break', start)
check('removing_only_new_hook_recovers_exact_base_selector', selector_text[:start] + selector_text[end:] == base_text)
helper_tree = ast.parse((CANDIDATE/'engine/own_group_representative.py').read_text(encoding='utf-8'))
numbers = sorted({n.value for n in ast.walk(helper_tree) if isinstance(n, ast.Constant)
                  and type(n.value) in (int, float)})
check('helper_no_price_dates_or_numeric_strength_threshold', numbers == [0, 1, 2])
check('same_priority_ATR_scores_spacing_channel_code_unchanged', all(basefiles.get(k) == newfiles.get(k)
      for k in ['engine\\level_structure.py', 'engine\\neighbor_spacing.py', 'engine\\held_boundary_priority.py',
                'engine\\origin_salience.py', 'author_scale.py']))
check('raw687_exact_unchanged', before_raw == after_raw and len(before_raw) == 687)
check('all687_native_scores_unchanged', all(a['strength_score'] == new_audit[p]['strength_score'] for p, a in audit.items()))
evidence_keys = ['origin_evidence', 'reaction_episodes', 'stopping_contacts', 'confirmed_inflection', 'interaction_chopping']
check('all687_reactions_roles_foundations_unchanged', all(all(a.get(k) == new_audit[p].get(k) for k in evidence_keys) for p, a in audit.items()))
old_selected = {p for p, a in audit.items() if a['decision'] == 'kept'}
new_selected = {p for p, a in new_audit.items() if a['decision'] == 'kept'}
check('selection_only88560_addition18_to19', len(old_selected) == 18 and len(new_selected) == 19
      and new_selected-old_selected == {88560.1} and not old_selected-new_selected)
check('negative83755_88539_63770_114710_preserved', all(new_audit[p]['decision'] == 'rejected' for p in [83755.3, 88539.9, 63770, 114710]))
check('accepted_mirror_inflection_local_PN_preserved', all(p in new_selected for p in [71805.2, 85211.1, 65770, 62216.4, 97963.2, 100688, 117896.7, 94000, 67307.3]))
public = read(STAGE/'public_report.json')
check('public_fresh_replay_all_checks_pass', public['all_regression_checks_passed'] and all(public['checks'].values()))
check('public_code_and_source_bindings_current', all(sha(REPO/p) == digest for p, digest in public['source_hashes'].items()))
check('full_v38_evaluation_pass', read(STAGE/'result/author_evaluation.json')['passes_all_author_constraints'])
role_report = read(STAGE/'role_evaluation/report.json')
check('typed_roles_evaluation_pass', role_report['all_checks_passed'] and all(role_report['checks'].values()))
root_verification = read(STAGE/'verification.json')
check('root_final_artifact_verification_pass', root_verification['all_checks_passed'] and all(root_verification['checks'].values()))
check('root_final_verification_bindings_current', all(sha(REPO/p) == digest for p, digest in root_verification['source_hashes'].items()))

source_paths = [Path(__file__).resolve(), BASE/'result/preselection.json', BASE/'result/snapshot.json',
    BASE/'candidate/engine/level_selection.py', STAGE/'result/preselection.json', STAGE/'result/snapshot.json',
    STAGE/'result/working_selection.json', STAGE/'result/author_evaluation.json', STAGE/'public_report.json',
    STAGE/'role_evaluation/report.json', STAGE/'run_public.py', STAGE/'verification.json', STAGE/'verify_result.py',
    CANDIDATE/'engine/own_group_representative.py', CANDIDATE/'engine/level_selection.py',
    CANDIDATE/'engine/level_history.py', CANDIDATE/'engine/level_structure.py', CANDIDATE/'engine/origin_salience.py',
    CANDIDATE/'engine/held_salience_clock.py', CANDIDATE/'engine/neighbor_spacing.py',
    T/'author_88560_choice_20261029/author_reply.json', T/'author_88560_choice_20261029/source_preferences_v38.json',
    T/'confirmed_limit_strength_20261019/author_reply.json', T/'eligible_representative_20261026/README.md',
    T/'separated_holding_rule_20261022/author_reply.json',
    T/'mirror_native_integration_20261023/author_independent_foundations.json']
result = dict(schema='independent_own_group_representative_bounded_review_v1',
    all_checks_passed=all(checks.values()), check_count=len(checks), checks=checks,
    source_hashes={p.relative_to(REPO).as_posix(): sha(p) for p in source_paths},
    result_as_of_ms=after['as_of_ms'], closed_global_count=count, local_offset=offset,
    tested_actual_collisions=collateral, changed_code=changed,
    source_scope=dict(latest_author_selection='Keep existing robot 88560.1; withdraw author89828; identity reused without new price verification.',
        negative_control='83755.3 Dec1 remains rejected; an isolated strong bar/LP tail is not automatically sufficient.',
        engineering_subset='Already valid original foundation plus native ordinary stopping group containing its own origin, versus an otherwise eligible representative that fails the existing mirror-only salience guard.',
        not_author_universal_requirement='No claim that all valid levels need a group, two same-kind contacts, a strong single origin, or continuous holding.'),
    implementation_findings=[
        'Actual same-area loop executed in isolation from parsed candidate source; all existing native priority criteria remain unchanged.',
        'Replacement does not directly set kept: native later spacing, channel and enclosure filters still decide working selection.',
        'Three areas change representative. 76053.9 and89262 remain rejected; only88560.1 adds to current working set.',
        'All687 raw profiles, scores, ordinary events, stopping contexts, foundations and reaction evidence remain exact.',
        'Downstream KB status is a separate layer:88560 is the closest selected upper level, so90025 loses nearest-working status under unchanged rules;90025 remains in native working selection. Root final verification binds the exact four changed classification fields.',
        'The proof keeps group_known_index separate from evaluated_at_index700. Selection is a current-as-of relation, not availability at origin/group time.',
        'No numeric market threshold, label list, price/date condition, score addition, ATR edit or new contact classification is introduced.'
    ], limitations=[
        'This is a bounded sufficient replacement rule, not a complete theory of all eligible representatives or all author levels.',
        'The helper is internal: native keyed profile/record identity, upstream foundation validation and caller-established same_price_zone are trusted. Arbitrary external forged dictionaries are outside its contract.',
        'Synthetic clock guards validate supplied clocks; no historical full-market prefix replay or earliest historical selection claim is made.',
        'Native price90025 remains an extra line without a new author approval; v38 does not authorize transferring89828 evidence to it.',
        'Only existing native sources are evaluated. No model training, live deployment or profitability inference is performed.'
    ], recommendation='No blocking implementation defect found in this bounded rule; eligible for root research checkpoint after all root artifact checks pass. No production or universal-quality approval.',
    candidate_modified=False, full_pipeline_rerun_by_reviewer=False, root_state_modified=False)
write(OUT/'report.json', result)
print(json.dumps(dict(all_checks_passed=result['all_checks_passed'], check_count=len(checks),
                     failed=[k for k,v in checks.items() if not v], source_bindings=len(source_paths)), ensure_ascii=False))
raise SystemExit(0 if result['all_checks_passed'] else 1)
