"""Bounded salience fixtures and native closed-prefix geometry; no full selector/PN."""
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from copy import deepcopy
import hashlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
REPO = T.parents[3]
BASE = T / 'foundation_quality_20261027'
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(T / 'level_chop_context_20261014'))

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def bind(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def package(name, path):
    spec = importlib.util.spec_from_file_location(name, path / '__init__.py', submodule_search_locations=[str(path)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)

package('held_trial', STAGE / 'candidate')
package('held_control', BASE / 'candidate')
from held_trial.engine.origin_salience import review_origin_salience as trial
from held_control.engine.origin_salience import review_origin_salience as control
from held_trial.engine.held_salience_clock import latest_closed_own_chop, held_proof_is_current
from held_trial.engine.level_structure import level_profile, StructureParams
from held_trial.engine.level_selection import unresolved_chopping

def rebase(value, offset, key=''):
    if isinstance(value, dict):
        return {k: rebase(v, offset, k) for k, v in value.items()}
    if isinstance(value, list):
        return [rebase(v, offset, key) for v in value]
    if type(value) is int and (key.endswith('_index') or key in ('index', 'indices', 'hold_indices')):
        return value + offset
    return value

raw = load(BASE / 'result/preselection.json')
working = load(BASE / 'result/working_selection.json')['selection']
audit = load(BASE / 'result/snapshot.json')['selection_audit']
full = load(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
checks = {}
def check(name, result):
    checks[name] = bool(result)

def call(record, profile, count=701, fn=trial):
    contexts = {(c['index'], c['kind']): c for c in record.get('stopping_contacts', [])}
    kwargs = dict(mirror_salience=record.get('confirmed_own_mirror_salience'))
    if fn is trial:
        kwargs['profile'] = profile
    return fn(record.get('origin_evidence', {}), record.get('confirmed_inflection'),
              record.get('independent_held_limit_basis'), contexts,
              profile.get('events', []), count, **kwargs)

fixtures = []
for record in working:
    item = next(r for r in raw if r['price'] == record['price'])
    profile = rebase(item['structure'], 152)
    saved = deepcopy((record, profile))
    before, after = call(record, profile, fn=control), call(record, profile)
    fixtures.append(dict(price=record['price'], origin=record['bsu_time'],
                         original_foundation_valid=record.get('origin_evidence', {}).get('original_foundation_valid'),
                         own_mirror_route=record.get('origin_evidence', {}).get('own_mirror_research_route'),
                         before=before, after=after, strength_score=record['strength_score']))
    check(f'fixture_{record["price"]}_read_only', (record, profile) == saved)
check('all20_control_salience_pass', all(f['before'] is None for f in fixtures))
check('only63770_changes_across20_current_working_fixtures', [f['price'] for f in fixtures if f['after']] == [63770.0])
check('known_accepted_six_preserved', all(next(f for f in fixtures if f['price'] == price)['after'] is None
      for price in [71805.2, 85211.1, 65770.0, 62216.4, 97963.2, 94000.0]))

# Actual prefix role production; same fixed native geometry params/ATR series.
# This recomputes level_profile, not the selector, PN discovery or historical admission.
inputs_path = T / 'author_71805_mirror_20261023/mirror_experiment/inputs.json'
inputs = load(inputs_path)
bars = [SimpleNamespace(**b) for b in inputs['bars']]
params = StructureParams(**inputs['structure_params'])
target = next(r for r in working if r['price'] == 63770)
prefixes = []
for count in [498, 507, 508, 509, 548, 549]:
    profile = level_profile(bars[:count], 63770, 497, 'H', params, inputs['atrs'][:count])
    global_profile = rebase(profile, 152)
    barrier = latest_closed_own_chop(global_profile, global_profile['events'], count + 152, expected_price=63770)
    decision = call(target, global_profile, count + 152)
    prefixes.append(dict(local_closed_count=count, full_closed_count=count+152,
        last_closed_bar=full[count+151]['open_time'], evidence_available_after_close_ms=bars[count-1].open_time+86400000,
        currently_chopped=profile['currently_chopped'],
        native_unresolved_chopping=unresolved_chopping(profile, count-params.chop_window),
        own_barrier=barrier, salience_decision=decision,
        ordinary_indices=[e['index']+152 for e in profile['events'] if e.get('confirms_level')],
        scope='fresh_native_role_prefix_plus_previously_available_target_mirror_and_held_proof; not_full_historical_selection'))
check('future_second_chop_bar_cannot_create_barrier', prefixes[2]['own_barrier'] is None)
check('first_closed_chop_pair_known_on_Aug13_close', prefixes[3]['own_barrier']['indices'] == [659, 660]
      and prefixes[3]['own_barrier']['known_index'] == 660)
check('native40_window_expiration_reproduced', prefixes[-2]['native_unresolved_chopping'] and not prefixes[-1]['native_unresolved_chopping'])
check('expiration_without_new_contact_never_restores_exemption', prefixes[-2]['ordinary_indices'] == prefixes[-1]['ordinary_indices']
      and prefixes[-2]['own_barrier'] == prefixes[-1]['own_barrier'] and all(x['salience_decision'] for x in prefixes[-2:]))
check('prefix_inputs_are_cut_before_native_classification', all(p['own_barrier'] is None or p['own_barrier']['known_index'] < p['full_closed_count'] for p in prefixes))

# The positive held proof remains the existing native producer's contract.
# These controls test only its temporal applicability, never forge admission.
profile = dict(price=100.0, chopping_runs=[dict(indices=[5, 6])])
events = [dict(index=i, known_index=i, role='chop') for i in [5, 6]]
barrier = latest_closed_own_chop(profile, events, 12, expected_price=100)
check('own_run_yields_barrier', barrier and barrier['physical_end_index'] == 6)
check('old_contacts_retimed_after_chop_not_fresh_support', not held_proof_is_current([1, 3], 10, barrier, 12))
check('new_actual_contact_after_chop_reopens', held_proof_is_current([1, 9], 10, barrier, 12))
check('future_support_clock_cannot_reopen', not held_proof_is_current([1, 9], 12, barrier, 12))
check('future_support_contact_cannot_reopen', not held_proof_is_current([1, 12], 10, barrier, 12))
check('equal_contact_at_chop_end_not_recovery', not held_proof_is_current([1, 6], 10, barrier, 12))
check('barrier_has_no_age_expiry', latest_closed_own_chop(profile, events, 12) == latest_closed_own_chop(profile, events, 1000))
for name, replacement in [('foreign_owner', dict(origin_price=101.0, context_source='foreign')),
                          ('orphan_context', dict(context_source='foreign')),
                          ('entry_only', dict(entry_context_only=True)),
                          ('isolated_LP2', dict(role='false_breakout_two_bar')),
                          ('future_known', dict(known_index=12))]:
    other = [dict(e, **replacement) for e in events]
    check(name+'_cannot_be_own_chop_barrier', latest_closed_own_chop(profile, other, 12) is None)
check('foreign_profile_price_cannot_be_barrier', latest_closed_own_chop(profile, events, 12, expected_price=101) is None)
for kind in ['H', 'L']:
    check(f'{kind}_same_temporal_contract', latest_closed_own_chop(dict(profile, kind=kind), [dict(e, kind=kind) for e in events], 12) == barrier)

# Existing independent foundation routes remain exemptions; old clean-hold
# fallback must not accidentally bypass the new temporal restriction.
target_profile = rebase(next(r['structure'] for r in raw if r['price'] == 63770), 152)
without_held = deepcopy(target); without_held['independent_held_limit_basis'] = None
check('old_clean_hold_context_also_stale', call(without_held, target_profile)['reason'] == 'historical_held_exemption_precedes_own_chop')
for flag in ['original_foundation_valid', 'confirmed_PN_research_route']:
    record = deepcopy(target); record['origin_evidence'][flag] = True
    check(flag+'_preserved', call(record, target_profile) is None)
record = deepcopy(target); record['confirmed_inflection'] = True
check('confirmed_inflection_preserved', call(record, target_profile) is None)
record = deepcopy(target); record['confirmed_own_mirror_salience'] = dict(known_index=680)
check('native_validated_later_mirror_salience_preserved', call(record, target_profile) is None)
record = deepcopy(target); record['origin_evidence']['own_mirror_witness']['known_index'] = 680
decision = call(record, target_profile)
check('decision_clock_cannot_precede_later_foundation', decision['known_index'] == 680 and decision['own_chop_barrier']['known_index'] == 660)

comparisons = []
for price in [63770, 71805.2, 85211.1, 65770, 62216.4, 97963.2]:
    rec = next(r for r in audit if r['price'] == price)
    pro = rebase(next(r['structure'] for r in raw if r['price'] == price), 152)
    own_chop = [e for e in pro.get('events', []) if e.get('role') == 'chop' and not e.get('context_source')]
    comparisons.append(dict(price=price, score=rec['strength_score'], origin_evidence=rec['origin_evidence'],
        interaction_chopping=rec.get('interaction_chopping'), own_contextless_chop_event_count=len(own_chop),
        all_role_counts=dict(Counter(e['role'] for e in pro.get('events', []))),
        own_chop_indices=[e['index'] for e in own_chop], native_runs=pro.get('chopping_runs', []),
        currently_chopped=pro.get('currently_chopped'), reaction_episodes=rec['reaction_episodes'],
        held_limit=rec.get('independent_held_limit_basis'), stopping_contacts=rec.get('stopping_contacts'),
        new_barrier=latest_closed_own_chop(pro, pro.get('events', []), 701),
        salience_after=call(rec, pro)))

changed = []
for p in (STAGE / 'candidate').rglob('*'):
    if p.is_file() and '__pycache__' not in p.parts:
        old = BASE / 'candidate' / p.relative_to(STAGE / 'candidate')
        if not old.exists() or old.read_bytes() != p.read_bytes():
            changed.append(p.relative_to(STAGE / 'candidate').as_posix())
check('only_three_authorized_candidate_files_changed', sorted(changed) == ['engine/held_salience_clock.py', 'engine/level_selection.py', 'engine/origin_salience.py'])
public = load(STAGE / 'public_report.json')
check('fresh_public_bound_code_hashes_match', all(bind(REPO / name) == digest for name, digest in public['source_hashes'].items()))
check('fresh_public_all_scoped_regressions_pass', public['all_regression_checks_passed'] and all(public['checks'].values()))
check('fresh_public_only_target_removed_no_addition', public['removed'] == [63770.0] and public['added'] == []
      and public['audit_changed'] == [63770.0] and public['after_working_count'] == 19)
check('remaining114710_author_failure_not_hidden', public['all_author_constraints_pass'] is False and
      public['remaining_author_failures'] == ['A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION'])
src = load(STAGE / 'source_review/report.json')
source_paths = [BASE/'result'/n for n in ['snapshot.json','preselection.json','working_selection.json']]
source_paths += [STAGE/n for n in ['author_reply.json','period_confirmation.json','source_preferences_v36.json','source_review/report.json']]
source_paths += [T/'mirror_native_integration_20261023/author_independent_foundations.json', T/'separated_holding_rule_20261022/author_reply.json', inputs_path]
source_paths += [T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json', T/'level_chop_context_20261014/chop_context.py']
source_paths += [STAGE/'public_report.json'] + list((STAGE/'result').glob('*.json')) + list((STAGE/'role_evaluation').glob('*.json'))
source_paths += [REPO/p['path'] for p in src['primary_contexts']]
source_paths += [STAGE/'candidate'/n for n in changed]
source_paths += [BASE/'candidate/engine'/n for n in ['origin_salience.py','level_selection.py','level_structure.py']]
source_paths += [Path(__file__)]
source_hashes = {p.relative_to(REPO).as_posix():bind(p) for p in source_paths}
report = dict(schema='historical_held_salience_temporal_applicability_review_v1',
    all_checks_passed=all(checks.values()), checks=checks,
    source_hashes=source_hashes, candidate_code_frozen=True, activation_authorized_by_this_report=False,
    mechanism=dict(target_price_diagnostic_only=63770,
        old_credited_contact='2026-02-23 Low63833', old_credited_reaction_end='2026-02-25',
        target_technical_origin='2026-08-02 High63770', target_has_own_origin_reaction=False,
        stale_exemptions=['independent held group February23/25', 'same February25 ordinary clean_hold fallback'],
        age_expiration='latest native own chop August12/13 leaves 40-bar window on September22 close without a new contact',
        fix='Only fragile own-mirror salience: old held exemption requires a real native-proved support contact after latest known own chop run; delayed known timestamps alone do not renew it.',
        scope='working admission only; historical geometry, role events, reactions, scores, ATR and existing40-window remain unchanged'),
    source_interpretation=dict(exact_author_reply=load(STAGE/'author_reply.json')['verbatim'],
        year_confirmation=load(STAGE/'period_confirmation.json')['verbatim'],
        primary_passages=src['primary_contexts'],
        engineering_not_author_formula='The conjunction of existing native own chop runs with temporal applicability of held exemptions is an engineering interpretation; no new numeric threshold was supplied.',
        no_universal_chop_veto=True, no_mandatory_continuous_holding=True,
        no_mandatory_single_strong_origin=True, no_new_ordinary_or_PN_requirement=True,
        existence_not_erased=True, later_native_independent_evidence_can_restore_applicability=True),
    all20_working_fixtures=fixtures, native_closed_prefixes=prefixes, focused_comparisons=comparisons,
    fresh_public_summary={k: public[k] for k in ['all_regression_checks_passed', 'checks', 'before_working_count', 'after_working_count',
        'removed', 'added', 'audit_changed', 'remaining_author_failures', 'all_author_constraints_pass', 'role_evaluation_false_checks']},
    recommendation='Bounded temporal fix is supported for partial research adoption after independent review. General author compliance remains false only for114710; do not claim task completion.',
    candidate_changed_files=changed,
    limitations=['This bounded script does not repeat fullPN or the selector; fresh parent public outputs/code bindings are independently checked and bound here.',
        'The new helper validates temporal applicability of already native-proved held support, not arbitrary caller-provided positive certificates.',
        'Native lifetime runs have only existing detector coverage; mixed foreign or LP runs are not expanded into own chop by this patch.',
        '114710 neighboring-line rejection remains outside this fix; fixture preservation is not an author approval.',
        'Frozen historical formation proofs are used only once available in prefix diagnostics; full early-working availability is not claimed.'])
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],source_bindings=len(source_hashes),changed=changed),ensure_ascii=False))
if not report['all_checks_passed']:
    raise SystemExit(1)
