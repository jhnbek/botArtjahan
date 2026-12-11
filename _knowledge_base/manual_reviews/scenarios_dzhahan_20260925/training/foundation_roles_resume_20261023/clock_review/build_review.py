"""Bind the independent clock review to frozen artifacts; no engine execution."""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[6]
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = T / 'foundation_roles_resume_20261023'
BASE = T / 'mirror_native_integration_20261023'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

checks = []
def check(name, passed, details=None):
    checks.append({'name': name, 'passed': bool(passed), 'details': details})

bound = set()
def bind(path):
    bound.add(path)
    return read(path)

light = bind(OUT / 'clock_review/verification.json')
experiment = bind(OUT / 'clock_experiment/report.json')
public = bind(OUT / 'public_full_clock/verification.json')
source = bind(OUT / 'limit_source_review/59081.json')
limit_source = bind(OUT / 'limit_source_review/review.json')
for label, report in [('independent_controls', light), ('native_replay', experiment),
                      ('fresh_public', public), ('59081_source', source), ('limit_source', limit_source)]:
    mismatch = []
    for name, expected in report['source_hashes'].items():
        path = ROOT / name
        bound.add(path)
        if not path.is_file() or sha(path) != expected:
            mismatch.append(name)
    check(label + '_all_source_bindings_current', not mismatch, mismatch)
    check(label + '_reported_checks_pass', report['all_checks_passed'])

before_raw = bind(BASE / 'integration/candidate/preselection.json')
after_raw = bind(OUT / 'clock_experiment/result/preselection.json')
before = bind(BASE / 'integration/candidate/snapshot.json')
after = bind(OUT / 'clock_experiment/result/snapshot.json')
public_raw = bind(OUT / 'public_full_clock/preselection.json')
public_snapshot = bind(OUT / 'public_full_clock/snapshot.json')
before_work = bind(BASE / 'integration/candidate/working_selection.json')
after_work = bind(OUT / 'clock_experiment/result/working_selection.json')
public_work = bind(OUT / 'public_full_clock/working_selection.json')
evaluation = bind(OUT / 'clock_experiment/result/author_evaluation.json')
pn_before = bind(BASE / 'integration/candidate/historical_PN_context.json')
pn_after = bind(OUT / 'clock_experiment/result/historical_PN_context.json')
raw0 = {(x['price'], x['bsu_index']): x for x in before_raw}
raw1 = {(x['price'], x['bsu_index']): x for x in after_raw}
aud0 = {(x['price'], x['bsu_index']): x for x in before['selection_audit']}
aud1 = {(x['price'], x['bsu_index']): x for x in after['selection_audit']}
changed_raw = [list(k) for k in raw0 if raw0[k] != raw1.get(k)]
changed_audit = [list(k) for k in aud0 if aud0[k] != aud1.get(k)]
check('all_687_raw_identities_preserved', raw0.keys() == raw1.keys() and len(raw1) == 687)
check('all_687_audit_identities_preserved', aud0.keys() == aud1.keys() and len(aud1) == 687)
check('686_raw_records_exact', changed_raw == [[59081.4, 439]], changed_raw)
check('686_audits_exact_including_known_negatives_and_71805_97963', changed_audit == [[59081.4, 591]], changed_audit)
check('20_working_and_rendered_levels_exact', before_work == after_work == public_work
      and before['levels'] == after['levels'] and after_work['selection_count'] == 20)
check('public_entire_snapshot_and_preselection_exact', after == public_snapshot and after_raw == public_raw)
check('full_public_recomputed_both_PN_scopes', public['top_level_PN_recomputed']
      and public['prefix_PN_recomputed'] and not public['cached_PN_context_loaded'])
check('foreign_PN_context_exact', pn_before == pn_after)
check('native_breakout_attribution_entire_export_exact', before['breakout_attribution'] == after['breakout_attribution'])
check('current_v32_all_author_constraints_pass', evaluation['passes_all_author_constraints'])

old_profile = raw0[(59081.4, 439)]['structure']
profile = raw1[(59081.4, 439)]['structure']
target = aud1[(59081.4, 591)]
old_target = aud0[(59081.4, 591)]
stronger = aud1[(58042.6, 611)]
check('independent_formation_proof_and_all_foreign_roles_exact',
      profile['independent_limit_foundation'] == old_profile['independent_limit_foundation'])
def protected_events(p):
    return [e for e in p['events'] if e.get('entry_context_only') or e.get('role') == 'chop']
check('own_LP_and_chop_events_exact', protected_events(profile) == protected_events(old_profile))
check('only_existing_independent_limit_route_has_clock',
      [x['price'] for x in after_raw if x['structure'].get('independent_limit_clock_audit', {}).get('permitted')] == [59081.4])
episode = target['reaction_episodes'][0]
best = episode['best']
check('global_market_end_601_and_proof_available_610',
      episode['index'] == 591 and episode['end_index'] == best['reaction_end_index'] == 601
      and best['known_index'] == 610 and best['known_at_ms'] == 1782345600000
      and best['entry_gain_excluded_atr'] == 0)
check('ordinary_episode_native_origin_evidence_same',
      target['origin_evidence']['own_reactions'] == target['reaction_episodes'])
check('stopped_movement_credit_not_backdated', all(x['known_index'] >= 610
      for x in target['origin_evidence']['stopped_movements']))
check('target_remains_rejected_by_channel_only', target['decision'] == 'rejected'
      and target['reasons'] == ['weak_channel_interior'])
check('source_relative_strength_preserved', stronger['decision'] == 'kept'
      and stronger['strength_score'] > target['strength_score'])
check('no_source_override_or_forced_keep', source['conclusion']['later_explicit_exact_removal_found'] is False
      and limit_source['conclusion']['automatic_working_selection_authorized'] is False)

old_code = {p.relative_to(BASE / 'candidate').as_posix(): p for p in (BASE / 'candidate').rglob('*.py')}
new_code = {p.relative_to(OUT / 'candidate_clock').as_posix(): p for p in (OUT / 'candidate_clock').rglob('*.py')}
changed_code = [k for k in sorted(old_code.keys() | new_code.keys())
                if k not in old_code or k not in new_code or sha(old_code[k]) != sha(new_code[k])]
check('only_three_reviewed_engine_files_changed', changed_code == [
    'engine/independent_limit_clock.py', 'engine/independent_limit_foundation.py', 'engine/level_selection.py'], changed_code)
bound.update(new_code.values())
bound.update(old_code[k] for k in changed_code if k in old_code)
bound.update([Path(__file__), OUT / 'clock_review/verify.py', OUT / 'clock_experiment/all_changes.json',
              OUT / 'clock_experiment/recovered_reaction_audit.json'])

report = {
    'schema': 'independent_existing_limit_reaction_clock_final_review_v1',
    'recorded_UTC': datetime.now(timezone.utc).isoformat(),
    'scope': 'Independent code/source/artifact review and bounded executable controls. No engine edits, no heavy replay by reviewer, no labels or active-state edits. Root fresh public replay independently bound below.',
    'recommendation': {
        'research_clock_correction_approved': True,
        'fresh_public_requirement_satisfied': True,
        'automatic_current_59081_working_keep_approved': False,
        'all_limit_foundation_coverage_established': False,
        'runtime_or_trade_model_promotion_reviewed': False,
        'reason': 'A proved existing ordinary contact may retain its actual earlier movement while usable evidence waits for complete closed proof. Current-owner/own-role guards survive; existing strength formulas and working filters consume the recovered evidence.'
    },
    'implementation_findings': [
        'Preparation independently reproduces exact proof identity, closed clocks, recorded and all current owners, current native ordinary endpoints, original closed departure and retest. Manual constraints, orphan/missing owners, additional owners and own LP/chop refuse the new permission.',
        'Failure is transactional: refusal returns the unmarked copy; missing proof removes stale permission. Earlier partial-marker and stale-marker concerns were fixed and covered by executable negative controls.',
        'Original reaction_confirmed_index is preserved as own_geometry_reaction_confirmed_index; legacy reaction-confirmation fields are delayed to max(original, event-known, complete-proof). Event admission is never backdated.',
        'ordinary_departures retains existing minimum distance/efficiency, LP-gain exclusion and reaction-credit rules. New typed clock separates market_ready from available; only single-bar rejection/incoming contexts can use their contact geometry clock. Later clean-hold context retains its later clock.',
        'Episodes cluster by actual movement end, preventing common delayed proof time from merging separate physical movements. Synthetic common-proof and duplicate-movement controls pass.',
        'Generic recursive rebase applies offset152 to new scalar *_index fields and indices lists, including nested marker and own-geometry clocks; millisecond timestamps remain unchanged. Native global episode equals local indices439/449/458 rebased to591/601/610.',
        'BreakoutAttribution.adjust remains unchanged, including its same-bar event/context eligibility. Entire native attribution export is exactly preserved. This equality establishes only the current population, not general delayed-attribution safety. Independent actual-native-adjust controls reproduce a matched delayed chain that would otherwise gain unpartitioned displacement; the final clock consumer must refuse that new clock permission for an exact global contact/price/kind lookup match. Wrong price, kind and index matches do not transfer; the unmarked legacy path remains unchanged.',
        'Only three engine files differ. No price/date branch, numeric bonus, author-label lookup, broad foreign unmasking or channel/spacing bypass was introduced.'
    ],
    'target': {
        'price': 59081.4,
        'original_contact_global_index': 591,
        'original_geometry_reaction_global_index': 593,
        'ordinary_episode_market_end_global_index': 601,
        'ordinary_episode_market_end_bar_open_UTC': '2026-06-15T00:00:00+00:00',
        'complete_proof_global_index': 610,
        'proof_bar_open_UTC': '2026-06-24T00:00:00+00:00',
        'evidence_available_after_close_UTC': '2026-06-25T00:00:00+00:00',
        'ordinary_episode': episode,
        'score_before': old_target['strength_score'],
        'score_after': target['strength_score'],
        'decision': target['decision'],
        'reason_before': old_target['reasons'],
        'reason_after': target['reasons'],
        'stronger_58042_score': stronger['strength_score'],
        'source_quality_issue_remaining': 'Exact source S0003 keeps59081 as useful weaker limit; S0024 confirms Jun5 stop and Jun24 limit touch. No later exact removal was found. J117 rejects Jun6 underreach bar, not Jun5 level. P580_59081 is relative strength/final-inflection ranking, not a binary invalidity label. Current weak_channel_interior refusal therefore remains a separate unresolved group-quality question; this clock correction neither resolves that source-versus-selection issue nor justifies forced keep. The observed refusal is not spacing or removal by58042.',
        'historical_working_availability_claimed': False
    },
    'limits': [
        'The existing independent-limit discovery route still requires PN, strong arrival and held side. These are a narrow existing engineering subset, not universal author requirements. The revoked mandatory continuous-holding rule is not reinstated for all limit groups.',
        'No new same-kind inventory group was integrated;94722.9/94749.9 and other diagnostic prices remain outside this change. Nearby author labels do not transfer.',
        'No earliest historical working-selection claim or quantified trade/PnL result is established. Current snapshot is701 closed D1,549 local D1,687 raw and20 working.',
        'Lightweight controls test typed clock, proof guards and native matched-chain conservative fallback. Native selector/discovery/full PN conclusions additionally rely on bound frozen control/trial and fresh public outputs, which were inspected rather than rerun here.'
    ],
    'lightweight_controls': {'count': len(light['checks']), 'all_checks_passed': light['all_checks_passed'],
                             'path': str((OUT / 'clock_review/verification.json').relative_to(ROOT)).replace('\\', '/')},
    'checks': checks,
    'all_checks_passed': all(x['passed'] for x in checks),
    'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(bound)},
    'root_mutable_state_bound': False,
}
assert report['all_checks_passed'], [x for x in checks if not x['passed']]
dest = OUT / 'clock_review/review.json'
dest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'all_checks_passed': True, 'checks': len(checks), 'bindings': len(bound),
                  'sha256': sha(dest)}, ensure_ascii=False))
