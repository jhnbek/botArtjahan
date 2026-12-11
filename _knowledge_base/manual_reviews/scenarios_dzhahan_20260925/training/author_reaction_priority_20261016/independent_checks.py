"""Independent bounded review of the completed replay; never rerun discovery."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREV = T/'PN_history_resume_20261016'
BASE = T/'author_97963_roles_20261015'


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    checks = {}
    def check(name, result):
        checks[name] = bool(result)
        assert result, name
    old_files = {p.relative_to(PREV/'mirror_candidate').as_posix(): sha(p)
                 for p in (PREV/'mirror_candidate').rglob('*.py')}
    new_files = {p.relative_to(OUT/'candidate').as_posix(): sha(p)
                 for p in (OUT/'candidate').rglob('*.py')}
    check('candidate_file_names_identical', old_files.keys() == new_files.keys())
    code_changes = [p for p in old_files if old_files[p] != new_files[p]]
    check('only_selector_changed', code_changes == ['engine/level_selection.py'])
    old = read(PREV/'mirror_result/snapshot.json')
    new = read(OUT/'result/snapshot.json')
    old_rows = {x['price']: x for x in old['selection_audit']}
    new_rows = {x['price']: x for x in new['selection_audit']}
    check('all597_candidate_identities_preserved', len(old_rows) == len(new_rows) == 597
          and old_rows.keys() == new_rows.keys()
          and all((r['bsu_index'],r['bsu_time']) ==
                  (old_rows[p]['bsu_index'],old_rows[p]['bsu_time']) for p,r in new_rows.items()))
    check('all_preselection_geometry_byte_identical',
          sha(PREV/'mirror_result/preselection.json') == sha(OUT/'result/preselection.json'))
    check('historical_PN_context_byte_identical',
          sha(PREV/'mirror_result/historical_PN_context.json') ==
          sha(OUT/'result/historical_PN_context.json') ==
          '1f0cc4ec33950ba41dd0f0ba3d423c584ed79d7bed50e184b0775c8f854a10fa')
    correction = read(OUT/'result/context_comparison_correction.json')
    check('tuple_list_correction_recorded_without_engine_change',
          correction['unchanged_context_sha256'] == sha(OUT/'result/historical_PN_context.json')
          and not correction['candidate_or_full_result_changed'])
    old_keep = {p for p,r in old_rows.items() if r['decision']=='kept'}
    new_keep = {p for p,r in new_rows.items() if r['decision']=='kept'}
    check('selection26_to25_expected_changes', len(old_keep)==26 and len(new_keep)==25
          and new_keep-old_keep=={107432.6} and old_keep-new_keep=={105952.9,108955.5})
    score_changes = [p for p,r in new_rows.items() if r['strength_score'] != old_rows[p]['strength_score']]
    check('only_Aug29_score_changed', score_changes == [107432.6])
    all_changes = []
    for p,r in new_rows.items():
        before = old_rows[p]
        keys = sorted(k for k in set(r)|set(before) if r.get(k) != before.get(k))
        if keys:
            all_changes.append(dict(price=p, fields_changed=keys,
                before_score=before['strength_score'],after_score=r['strength_score'],
                before_decision=before['decision'],after_decision=r['decision'],
                before_reasons=before['reasons'],after_reasons=r['reasons']))
    check('six_audit_rows_changed_only', {r['price'] for r in all_changes} ==
          {108955.5,105952.9,108279.2,107724.9,111950.,107432.6})
    check('all597_reaction_episodes_unchanged',
          all(r.get('reaction_episodes') == old_rows[p].get('reaction_episodes') for p,r in new_rows.items()))
    check('all597_admission_strength_unchanged',
          all(r.get('ordinary_strength_before_current_leg') ==
              old_rows[p].get('ordinary_strength_before_current_leg') for p,r in new_rows.items()))
    check('all597_confirmed_roles_unchanged',
          all(r.get('confirmed_inflection') == old_rows[p].get('confirmed_inflection')
              and r.get('own_current_leg_evidence') == old_rows[p].get('own_current_leg_evidence')
              for p,r in new_rows.items()))
    evidence_changes = [p for p,r in new_rows.items() if r.get('origin_evidence') != old_rows[p].get('origin_evidence')]
    check('two_own_role_evidence_paths_changed', set(evidence_changes) == {111950.,107432.6})
    check('pre_role_admission_evidence_preserved_exactly',
          all(new_rows[p]['origin_evidence_before_current_leg'] == old_rows[p]['origin_evidence']
              for p in evidence_changes))
    check('all597_origin_validity_unchanged_for_admission',
          all(r.get('origin_evidence_before_current_leg',r['origin_evidence'])['valid'] ==
              old_rows[p]['origin_evidence']['valid'] for p,r in new_rows.items()))
    protected = [107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6]
    check('seven_protected_origins_retained', all(p in new_keep for p in protected))
    check('six_rejected_neighbors_remain_excluded',
          not new_keep.intersection([119844.9,120321.,117374.5,116998.,76200.9,108955.5]))
    pre = {r['price']:r for r in read(OUT/'result/preselection.json')}
    body_checks = []
    for p,r in new_rows.items():
        offset = r['bsu_index'] - pre[p]['bsu_index']
        profile_available = 'events' in pre[p]['structure']
        forbidden = {i+offset for e in pre[p]['structure'].get('events',[]) if e.get('entry_context_only')
                     for i in e.get('indices',[e['index']])}
        for e in r['origin_evidence']['body_strength_evidence']:
            body_checks.append(dict(price=p,index=e['index'],known_index=e['known_index'],
                LP_excluded=(e['index'] not in forbidden) if profile_available else None,
                known_after_bar=(e['known_index']>=e['index']),
                known_within_closed_history=e['known_index']<new['closed_D1_count']))
    check('all_body_credits_use_closed_known_indices',
          bool(body_checks) and all(x['known_after_bar'] and
                                  x['known_within_closed_history'] for x in body_checks))
    check('LP_body_excluded_where_preselection_profile_is_saved',
          all(x['LP_excluded'] is not False for x in body_checks))
    aug = new_rows[107432.6]
    aug_body = next(e for e in aug['origin_evidence']['body_strength_evidence'] if e['index']==311)
    check('Aug29_increment_known_at_confirmed_role_not_origin',
          aug_body['known_index']==aug['own_current_leg_evidence']['confirmation_index']==324
          and aug_body['sources']==['price_origin']
          and abs(aug_body['weight']-aug['own_role_origin_strength_delta'])<1e-12)
    check('Aug29_ordinary_departure_keeps_LP_gain_excluded',
          aug['own_current_leg_evidence']['current_leg_reaction']['LP_positive_gain_excluded']>0
          and aug['own_current_leg_evidence']==old_rows[107432.6]['own_current_leg_evidence'])
    check('no_second_credit_on_existing_own_foundation',
          new_rows[111950.]['strength_score']==old_rows[111950.]['strength_score']
          and new_rows[111950.]['own_role_origin_strength_delta']==0)
    v12 = read(BASE/'source_preferences_v12.json')
    v13 = read(OUT/'source_preferences_v13.json')
    check('old23_preferences_unchanged',v13['preferences'][:-1]==v12['preferences'] and len(v12['preferences'])==23)
    pair = v13['preferences'][-1]
    instruction = read(OUT/'author_instruction.json')
    review = read(OUT/'source_review/source_review.json')
    source_id = 'A20261016_JUNE16_WEAK_AUG29_STRONG_REACTION'
    check('new_preference_exact_author_quote',v13['sources'][source_id]['quote']==instruction['quote']==
          review['current_author_message']['exact_text'])
    check('new_pair_direction_identity_scope',pair['id']=='P107_JUN16'
          and pair['preferred']['observed_OHLC_identity']['json_pointer']=='/bars/311'
          and pair['disfavored']['observed_OHLC_identity']['json_pointer']=='/bars/237'
          and pair['pairwise_label']==1 and pair['status']=='explicit'
          and pair['author_source_ids']==[source_id,'J50'])
    check('all52_preference_sources_have_matching_hashes',len(v13['sources'])==52
          and all(sha(ROOT/r['path'])==r['sha256'] for r in v13['sources'].values()))
    saved_pairs = read(OUT/'result/author_pairs.json')
    p = subprocess.run([sys.executable,'-X','utf8','-B',str(OUT/'evaluate_preferences.py'),
                        '--snapshot',str(OUT/'result/snapshot.json')],cwd=ROOT,capture_output=True,
                        text=True,encoding='utf-8',check=True)
    rerun_pairs = json.loads(p.stdout)
    check('independently_recomputed_pair_assessment_identical',rerun_pairs==saved_pairs)
    counts = Counter(r['status'] for r in saved_pairs['comparisons'])
    check('pair_coverage6represented4missing_endpoints',
          counts=={'represented_pair_matches_selection':6,
                   'preferred_selected_other_origin_absent_not_a_complete_pair_test':4})
    check('no_violation_or_unresolved_preferred',
          not saved_pairs['selection_violations'] and not saved_pairs['unresolved_preferred'])
    test_path = OUT/'score_analysis/test_own_origin_strength.py'
    test_before = sha(OUT/'score_analysis/test_result.json')
    spec=importlib.util.spec_from_file_location('_independent_own_origin_test',test_path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(module.OwnOriginStrengthTests))
    check('six_independent_tests_pass',result.testsRun==6 and result.wasSuccessful())
    check('original_test_result_not_overwritten',test_before==sha(OUT/'score_analysis/test_result.json'))
    runtime = read(OUT/'runtime_before.json')
    check('191_runtime_bindings_unchanged',len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items()))
    check('source_bindings_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items()))
    check('production_disconnected',not new['active_model_connected'] and not new['automatic_orders_allowed'])
    checked = [OUT/'candidate/engine/level_selection.py',OUT/'candidate/engine/level_evidence_strength.py',
               OUT/'result/snapshot.json',OUT/'result/preselection.json',OUT/'result/historical_PN_context.json',
               OUT/'result/summary.json',OUT/'result/author_pairs.json',OUT/'result/author_roles.json',
               OUT/'result/context_comparison_correction.json',OUT/'author_instruction.json',
               OUT/'source_preferences_v13.json',OUT/'source_review/source_review.json',test_path,
               PREV/'mirror_result/snapshot.json',PREV/'mirror_result/preselection.json',
               PREV/'mirror_result/historical_PN_context.json',BASE/'source_preferences_v12.json']
    report=dict(schema='independent_bounded_own_origin_consistency_review_v1',
        reviewer='reaction_primary_sources',recorded_UTC=datetime.now(timezone.utc).isoformat(),
        all_checks_passed=all(checks.values()),checks=checks,
        research_selection_promotion_allowed=True,production_promotion_allowed=False,
        scope='Completed BTC research replay and consistency delta; full discovery not repeated.',
        source_code_files_compared=len(old_files),source_code_changes=code_changes,
        all597_audit_differences=all_changes,body_records_checked=len(body_checks),
        LP_body_profile_coverage=dict(verified=sum(x['LP_excluded'] is True for x in body_checks),
            unavailable=sum(x['LP_excluded'] is None for x in body_checks),
            reason='14 raw candidates have empty preselection structure; the selector constructs fallback profiles. No absence of an LP is inferred for those serialized rows.'),
        pair_coverage=dict(counts),fully_represented_pairs=6,incomplete_pairs_with_preferred_selected=4,
        absent_endpoint_is_not_negative_label=True,
        independent_tests=dict(tests_run=result.testsRun,successful=result.wasSuccessful(),
                               stdout=stream.getvalue(),source_result_untouched=True),
        chronological_observations=dict(new_Aug29_body=aug_body,
            known_at_UTC='2025-09-12T00:00:00Z',
            existing_foundation111950_body_timing='Known index advances294 to292 because own role is confirmed at292; no new weight or double credit.'),
        acceptance=dict(scoped_research_selection_promotion_permissible=True,
                        active_production_promotion_permissible=False,
                        reason='Consistent ordinary-origin evidence restores the explicit neighboring choice and all protected origins without a manual price override or altered admission.',
                        model_retraining_claimed=False,profitability_claimed=False),
        bounded_risks=[
            'The existing progressive body-size weight is an engineering heuristic; this correction is consistency, not a newly validated universal strong-movement recognizer.',
            'June16 retains its local and later reaction geometry/score; it is rejected relative to the stronger neighbor, not globally blacklisted.',
            'Research includes the prior historical PN and mirror-context changes. Their replay context is byte-identical here; the PN graph was not independently recomputed in this review.',
            'Compared with accepted BASE, three other selected lines change to nearby alternatives. They are not newly author-approved solely because protected checks pass.',
            'Only six of ten exact comparisons have both endpoints represented; the other four are preservation checks.',
            'Jan14 still lacks automatic Nov13 confirmation, March16 own-inflection classification remains unresolved, and59081.4 remains absent.',
            'Tests use historical fixtures and altered missing/future/rejected/LP controls; no out-of-sample profitability result follows.'
        ],checked_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in checked},
        files_created_by_reviewer=['independent_checks.py','independent_review.json'])
    (OUT/'independent_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(checks),passed=all(checks.values()),tests=result.testsRun,
                         bodies=len(body_checks),pair_coverage=dict(counts),
                         review_sha256=sha(OUT/'independent_review.json')),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
