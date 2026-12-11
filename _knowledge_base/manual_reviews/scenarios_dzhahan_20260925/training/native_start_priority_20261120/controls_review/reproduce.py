"""Source-bound acceptance controls for a native-only attribution experiment."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
HASHES = {}


def read(name):
    path = T / name
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    priority = read('author_touch_entry_quality_20261120/next_task_priority/report.json')
    plan = read('author_touch_entry_quality_20261120/next_task_priority/implementation_plan.json')
    old = read('qualified_boundary_20261120/mechanism_review/report.json')
    substitute = read('qualified_boundary_20261120/eligibility_review/substitute116288.json')
    december = read('qualified_boundary_20261120/eligibility_review/report.json')
    broad = read('late_contact_attribution_20261030/independent_review/report.json')
    same_bar = read('same_bar_recovery_20261021/source_scope/review.json')
    april = read('breakout_strength_attribution_20261020/author_reply.json')
    september = read('foreign_contact_scope_20261014/author_instruction.json')
    aug23 = read('prior_wick_stop_20261014/author_instruction.json')
    pair = read('author_74900_quality_20261120/author_instruction.json')
    independent = read('author_74900_quality_20261120/author_independent_strength.json')
    group = read('author_71805_mirror_20261023/author_reply.json')
    december_reply = read('confirmed_limit_strength_20261019/author_reply.json')
    weak_april = read('author_local_strength_20261019/author_reply.json')
    availability = read('author_touch_entry_quality_20261120/entry_availability_review/report.json')
    evaluation = read('author_touch_entry_quality_20261120/confirmations_author_evaluation_v41.json')
    prefs = read('author_touch_entry_quality_20261120/source_preferences_v41.json')
    primary = priority['primary_contexts_from_frozen_review']
    checks = {
        'closed_priority_probe_is_not_a_causal_approval': priority['all_checks_passed'] and priority['inference']['exclusive_causal_ownership_proven'] is False,
        'closed_priority_probe_does_not_establish_working_selection': priority['inference']['working_admission_proven'] is False,
        'own_comparison_source_is_explicit_and_generic': independent['independent_strength'] is True and independent['applies_to_all_compared_levels_not_only_74900'] is True,
        'own_strength_does_not_require_foreign_certificate': independent['no_required_foreign_owner_certificate_for_strength'] is True,
        'Apr20_source_present': any('20 апреля' in str(v) for v in april.values()),
        'September_direct_contact_confirmation_not_rejected': september['identity']['confirmed_level'] == 117896.7 and september['identity']['date'] == '2025-09-18',
        'Aug23_negative_is_exact_origin_not_every_mirror': aug23['rejected_identity']['price'] == 116998.0 and aug23['rejected_identity']['date'] == '2025-08-23',
        '74900_pair_question_is_already_answered': pair['preferred_price'] == 74900.0 and pair['other_good_level_price'] == 76053.9 and pair['author_existence']['76053.9'] is True,
        '74900_author_reversals_include_March16_and_April29': pair['reversal_roles'] == ['2026-03-16', '2026-04-29'],
        '71805_pair_sufficient_without_unique_strong_origin': group['interpretation']['single_formative_bar_required'] is False,
        'old_qualified_trial_was_not_accepted': old['candidate_acceptable_for_promotion'] is False and old['full701_run'] is False,
        'old_full_trial_rejected_despite_arithmetic_checks': broad['all_checks_passed'] is True and broad['promote_candidate'] is False,
        'fallback116288_has_causal_dependency_diagnostic': substitute['all_checks_passed'] is True,
        'December_scope_keeps_long_LP_tail_exception': december['all_checks_passed'] is True,
        'samebar_LP_nearclose_predicate_has_accepted_negative_control': same_bar['geometry_negative_control']['exclusion_rule_authorized'] is False,
        '85211_early_area_not_cut_by_November_coordinate': availability['subjects']['85211.1']['routes'][1]['known_index'] < availability['subjects']['85211.1']['technical_origin_index'],
        'baseline_v41_has_explicit_two_remaining_failures': set(evaluation['selection_overrides_evaluation']['failed_selection_override_ids']) == {'A20261120_REMOVE116123_WEAKER_THAN114710', 'A20261120_REMOVE114061_NEIGHBOR114710_ENTRY_QUALITY'} and evaluation['passes_all_author_constraints'] is False,
    }
    for item in primary:
        path = ROOT / item['path']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        HASHES[item['path']] = digest
        checks['primary_' + path.stem + '_hash_and_context_exact'] = digest == item['sha256'] and item['exact_context'] in path.read_text(encoding='utf-8-sig')

    controls = [
        dict(id='OWN_COMPARISON_ISOLATION', author_rule=True,
             source='author_74900_quality_20261120/author_independent_strength.json',
             assertion='Every existing own-strength profile, own role, own reaction, score, PN/inflection clock and touch/LP confirmation must be unchanged. New cross-level allocation is native-only.',
             adverse='Spy on own calculate: attribution must remain None and no selector/attribution constructor may run. Prefix comparisons must not inherit a later cross-level score or foreign mask.'),
        dict(id='APR20_KNOWN_BOUNDARY_AND_PATH', author_rule='direction and attribution explained; numeric allocation remains engineering',
             subject=dict(price=83774.3, origin_index=166, contact_index=180, contact_date='2025-04-20'),
             source='breakout_strength_attribution_20261020/author_reply.json',
             assertion='Apr21-22 growth cannot be credited as proof of a lower-wick rebound solely because Apr20 Low touched 83774.3. Audit the already-known upper boundary and crossing path; apply the same allocation to native ordinary movement and derivative body credit.',
             available_diagnostic_boundary=dict(price=85150.0, origin_index=21, mirror_known_index=129, independent_reaction_indices=[21,31]),
             adverse='85150 is a distinct historical quote, not a relabelled author 85211.1. Do not backdate the November origin or use Apr21-22 to establish priority before that same growth. Preserve pre-cross movement and negative steps; do not subtract the same LP gain twice.'),
        dict(id='PRIORITY_IS_NOT_EXCLUSIVE_CAUSALITY', author_rule=False,
             source='author_touch_entry_quality_20261120/next_task_priority/report.json',
             assertion='A stronger independently computed score in bars[:contact_index] is a bounded engineering prerequisite, not evidence that the stronger line exclusively caused the next movement.',
             adverse='Reject future or absent origins, stale/current-score reuse, mismatching price/kind/time, incomplete known timestamps, manual/orphan/extra owners and tied or unavailable comparisons as proof of strict priority. Use physical reaction start for the cutoff; later availability cannot move it forward.'),
        dict(id='SEPT18_AND_ALL_FALLBACKS', author_rule='own contact strengthening is confirmed; exact native path allocation remains subject to causality',
             subject=dict(price=117896.7, origin_index=261, contact_index=331, contact_date='2025-09-18', own_PN_known_index=291),
             source='foreign_contact_scope_20261014/author_instruction.json',
             assertion='Preserve Sep18 as a real strengthening ordinary confirmation of the established own level despite the same bar being foreign LP. Existing current source comparisons must not be broken by a replacement competitor.',
             adverse='Search the full candidate set, not only the formerly bad 116998. The old qualified trial substituted 116288.2: its held pair 291/292 and rise 292-295 include a body cross above already-known 117896.7. Do not let that future qualifying rise bootstrap the lower line priority at its own reaction start. More than a confirmed PN tag is allowed for other subjects; this is not a PN-only exemption.'),
        dict(id='74900_VS_GOOD_76053', author_rule=True,
             subjects=[74900.0,76053.9], relevant_contact_indices=[510,511,554,693,694],
             source='author_74900_quality_20261120/author_instruction.json',
             assertion='Both lines may exist. The author prefers 74900 and attributes reversals to Mar16 and Apr29 plus later Sep15-16 holding. Preserve the independent own confirmations; a qualified mirror/hold or large raw movement at 76053.9 does not by itself own Apr29.',
             adverse='The ordinary H contacts of 76053.9 may be LP/chop for 74900 without contradiction. Do not transfer roles between lines, deny 76053.9 existence, or use September confirmations to establish April priority. The pair question is already answered.'),
        dict(id='71805_GROUP_AND_TYPED_LP', author_rule=True,
             source='author_71805_mirror_20261023/author_reply.json',
             source_named_formation_indices=[470,504], ordinary_reinforcement_index=517, LP_validation_index=519,
             assertion='Retain a group without mandatory unique strong origin: Feb4+Mar10 is sufficient formation, Mar23 reinforces, Mar25 LP validates the established level. Formation, current working eligibility and entry opportunity have distinct clocks.',
             adverse='Do not restore the old broad trial that removed this accepted area via an unrelated fallback. Never promote March25 LP to ordinary/body credit or borrow its future validation for March10 formation. Recovered own evidence keeps its producer/manual/all-owner guards.'),
        dict(id='DEC1_AND_85211_CLOCKS', author_rule='source rejects isolated Dec1 working line; no universal numerical zero-credit rule',
             subject=dict(ordinary_subject_price=83774.3, separate_tail_origin_price=83755.3, contact_index=405, contact_date='2025-12-01'),
             source='confirmed_limit_strength_20261019/author_reply.json',
             assertion='Keep separate the weak April line later touched on Dec1, the distinct Dec1 LP-tail origin, and the author preferred repeated 85211 area. Nov24/Dec16-17 held proof completes at index421; it cannot establish prior allocation on Dec1.',
             adverse='Earlier Feb28/Mar8 quote-conditioned geometry at 85211.1 exists and is not erased by the technical November origin, but does not prove historical native selection. Same-bar foreign LP + close-near + clear prebar also occurs on accepted Sep18. Do not impose a blanket LP-tail ban, mandatory late confirmation, broad foreign mask, or new spacing threshold. Apr20-only success may legitimately leave the December episode unresolved.'),
        dict(id='INTEGRATION_AND_COLLATERAL', author_rule='preserved source constraints; engineering verification scope',
             source='author_touch_entry_quality_20261120/confirmations_author_evaluation_v41.json',
             assertion='After bounded consumers pass, audit all 687 native rows and 701 closed bars, source v41, typed roles and historical area coverage. Preserve raw formation, PN provenance, catalog and the entire own-strength layer; native admission differences require explicit accounting.',
             adverse='Catch cascades 83755.3 and119844.9, loss of71805/74900/117896, and all new fallback boundaries. Existing116123/114061.7 failures remain visible; success here is not full v41 or profitability completion. 90025 is no longer a mandatory author target, and an old numeric score is not immutable ground truth.')
    ]
    bindings_before = dict(HASHES)
    HASHES[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks['all_source_bindings_stable'] = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == digest for p,digest in bindings_before.items())
    report = dict(schema='native_start_priority_source_controls_v1',
        all_checks_passed=all(checks.values()), checks=checks, source_hashes=HASHES,
        purpose='Source-based acceptance matrix only. These checks verify the retained evidence and intended controls, not a new candidate implementation.',
        controls=controls,
        direct_quotes=dict(independent_strength=independent['verbatim'],
            September=september['exact_user_answer'],
            preferred_74900=pair['verbatim'], group_71805=group['quote'],
            December=december_reply['exact_user_answer'], April_weakness=weak_april['exact_user_answer']),
        primary_contexts=primary,
        previous_trial_status=dict(full_broad_trial=broad['review_decision'],
            full_broad_changed_rows=broad['public_result_review']['changed_rows'],
            qualified_trial=old['trial_outcome'], qualified_full701_run=old['full701_run'],
            qualified_trial_remaining_fallbacks=[dict(subject_price=c['subject_price'], contact_index=c['contact_index'], boundary_price=c['boundary_price']) for c in old['boundary_choices']]),
        question_status=dict(new_question_needed_now=False, previously_asked_74900_pair='answered',
            do_not_repeat=['Apr6 weakness', 'Apr20 breakout explanation', 'Dec1 LP-tail comparison', 'Sep18 accepted ordinary confirmation', 'Aug23 weak origin', '74900 versus76053.9', '71805 group existence'],
            conditional_future_question='Only if a genuinely new fallback bar survives closed-start checks and still contradicts observed ownership, show that exact unreviewed bar and ask which movement it stopped. Do not ask the author to approve a numeric score rule or repeat an already resolved pair.'),
        no_general_stronger_score_causality_rule_found=True,
        candidate_code_reviewed=False, new_algorithm_accepted=False,
        no_candidate_runtime_or_labels_changed=True, no_PN_or_selector_run=True,
        limitations=['Closed-prefix numeric ordering is a hypothesis to test, not an author rule.',
            'The earlier qualified trial did not run full701; only the older rejected broad trial did.',
            'D1 OHLC and native scores do not establish exclusive intrabar causal order or a tradable entry.',
            'This bounded source review does not claim exhaustive historical discovery or all385-case completion.'])
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(checks=len(checks), all_checks_passed=report['all_checks_passed'],
        failed=[k for k,v in checks.items() if not v], sources=len(HASHES),
        report_sha256=hashlib.sha256((HERE/'report.json').read_bytes()).hexdigest())))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
