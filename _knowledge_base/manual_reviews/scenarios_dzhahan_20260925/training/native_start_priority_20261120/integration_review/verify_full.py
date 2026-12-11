"""Review saved full pipeline and reconcile frozen reader scope; no engine run."""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import math

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'author_touch_entry_quality_20261120'
RESULT = OUT / 'public_result'
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(row):
    return row['price'], row['bsu_index']


def main():
    verification_path = RESULT / 'verification.json'
    if not verification_path.exists():
        raise SystemExit('Full pipeline is not complete; no review emitted.')
    verification = read(verification_path)
    before_path = BASE / 'confirmations_result/snapshot.json'
    before, after = read(before_path), read(RESULT / 'snapshot.json')
    old = {key(r): r for r in before['selection_audit']}
    new = {key(r): r for r in after['selection_audit']}
    old_kept = {k for k, r in old.items() if r['decision'] == 'kept'}
    new_kept = {k for k, r in new.items() if r['decision'] == 'kept'}
    native_delta = []
    changed = []
    for k in sorted(old.keys() | new.keys()):
        a, b = old.get(k, {}), new.get(k, {})
        fields = sorted(n for n in a.keys() | b.keys() if a.get(n) != b.get(n))
        if not fields:
            continue
        changed.append(dict(price=k[0], bsu_index=k[1], old_decision=a.get('decision'), new_decision=b.get('decision'),
            old_score=a.get('strength_score'), new_score=b.get('strength_score'), changed_fields=fields))
        native_delta.append(dict(price=k[0], bsu_index=k[1], bsu_time=b.get('bsu_time'),
            old_decision=a.get('decision'), new_decision=b.get('decision'), old_reasons=a.get('reasons'), new_reasons=b.get('reasons'),
            old_representative_price=a.get('representative_price'), new_stronger_price=b.get('stronger_price'),
            changed_fields=fields, before_native_score=a.get('native_admission_strength_score'), after_native_score=b.get('native_admission_strength_score'),
            before_reaction_contacts=[e['best']['index'] for e in a.get('reaction_episodes', [])],
            after_reaction_contacts=[e['best']['index'] for e in b.get('reaction_episodes', [])],
            foundation_changes={field: [a.get('origin_evidence', {}).get(field), b.get('origin_evidence', {}).get(field)]
                for field in ('valid', 'original_foundation_valid', 'confirmed_PN_research_route', 'own_mirror_research_route')
                if a.get('origin_evidence', {}).get(field) != b.get('origin_evidence', {}).get(field)}))
    raw_before = read(BASE / 'confirmations_result/preselection.json')
    raw_after = read(RESULT / 'preselection.json')
    evaluation = read(RESULT / 'author_evaluation_v41.json')
    original_evaluation = read(BASE / 'confirmations_author_evaluation_v41.json')
    causal = read(RESULT / 'causal_credit_acceptance.json')
    roles = read(RESULT / 'role_evaluation/report.json')
    working = read(RESULT / 'working_selection.json')
    saved_changes = read(RESULT / 'changes.json')
    all_bindings = verification['source_hashes']
    stale = [p for p, digest in all_bindings.items() if not (ROOT / p).is_file() or sha(ROOT / p) != digest]
    checks = dict(
        supplied701_and_local549=after['closed_D1_count'] == 701 and after['formation_catalog']['local_window_offset'] == 152,
        raw687_entirely_exact=raw_after == raw_before and len(raw_after) == 687,
        all687_audit_identities_unique_and_equal=len(old) == len(new) == len(after['selection_audit']) == 687 and old.keys() == new.keys(),
        all687_independent_strength_entirely_exact=all(old[k].get('independent_strength') == new[k].get('independent_strength') for k in old),
        all687_independent_scores_exact=all(old[k].get('strength_score') == new[k].get('strength_score') for k in old),
        full701_PN_graph_exact=read(RESULT / 'historical_PN_context.json') == read(BASE / 'confirmations_result/historical_PN_context.json'),
        catalog_proofs_and_pending_exact=all(after['formation_catalog'][k] == before['formation_catalog'][k] for k in ('proved_formation_records', 'pending_candidates')),
        working_export_asof_and_order_exact=working['as_of_ms'] == after['as_of_ms'] and working['selection'] == [r for r in after['selection_audit'] if r['decision'] == 'kept'],
        changes_rows_complete=sorted(changed, key=key) == sorted(saved_changes['rows'], key=key),
        every_retained_working_audit_entirely_exact=all(old[k] == new[k] for k in old_kept & new_kept),
        changed_counts_and_set_exact=verification['changed_rows'] == len(changed) and verification['added'] == sorted(k[0] for k in new_kept-old_kept) and verification['removed'] == sorted(k[0] for k in old_kept-new_kept),
        causal_Apr20_gate_pass=causal['all_checks_passed'] is True,
        all_legacy_author_constraints_pass=evaluation['legacy_evaluation']['passes_all_author_constraints'] is True,
        v41_current_all_constraints_pass=evaluation['passes_all_author_constraints'] is True
            and evaluation['selection_overrides_evaluation']['failed_selection_override_ids'] == [],
        baseline_two_failures_remain_documented=original_evaluation['passes_all_author_constraints'] is False
            and original_evaluation['selection_overrides_evaluation']['failed_selection_override_ids']
            == ['A20261120_REMOVE116123_WEAKER_THAN114710', 'A20261120_REMOVE114061_NEIGHBOR114710_ENTRY_QUALITY'],
        known_role_checks_pass=all(value for name,value in roles['checks'].items() if name != 'existing_author_working_constraints_pass'),
        role_wrapper_matches_actual_current_v41=roles['checks']['existing_author_working_constraints_pass'] == evaluation['passes_all_author_constraints'],
        runtime_trading_disabled=after['automatic_orders_allowed'] is False and after['active_model_connected'] is False,
        public_input_bindings_unchanged=not stale,
    )

    # Reconcile only evaluator scope. The original full verification and old
    # evaluator outputs are retained byte-for-byte.
    evaluator_path = T / 'formation_catalog_20261029/evaluate_catalog_coverage.py'
    spec = importlib.util.spec_from_file_location('_frozen_catalog_coverage', evaluator_path)
    cov = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cov)
    source, market = cov.read(cov.SOURCE), cov.read(cov.MARKET)
    contract = cov.source_contract(source, cov.read(cov.PRIMARY), cov.read(cov.FIXTURE), market)
    old_reader_baseline = cov.evaluate(source, before, market, contract)
    alias_path = T / 'own_strength_selection_20261120/same_area_review/collateral_alias_review.json'
    aliases = read(alias_path)
    alias_checks = []
    revised_source = deepcopy(source)
    for pair in aliases['pairs']:
        origin = next(o for o in pair['origins'] if o['price'] == pair['new_price'])
        match = new.get((origin['price'], origin['bsu_index']))
        actual_events = match['independent_strength']['profile']['events'] if match else []
        actual = {(e['index'], e['kind'], e['price'], e['role']) for e in actual_events if e.get('confirms_level')}
        named = {(e['index'], e['kind'], e['price'], e['role']) for e in pair['shared_own_ordinary']}
        valid = bool(match and match['decision'] == 'kept' and match['bsu_time'] == origin['bsu_time']
            and named <= actual and pair['mapping_by_price_proximity_only'] is False
            and pair['new_exact_author_price_or_BSU_assigned'] is False)
        alias_checks.append(dict(area_id=pair['source_area_id'], valid=valid,
            reviewed_source_identity=origin, shared_contact_signature_preserved=named <= actual))
        if valid:
            row = next(r for r in revised_source['historical_manual_rows'] if r['id'] == pair['source_area_id'])
            row['native_quote'], row['native_origin_time'] = origin['price'], origin['bsu_time']
    projected = deepcopy(after)
    old_schema = 'independent_ordinary_limit_group_under_delayed_foreign_chop_v1'
    pn_schema = 'independent_ordinary_held_limit_under_foreign_PN_chop_v1'
    projected['formation_catalog']['proved_formation_records'] = [r for r in after['formation_catalog']['proved_formation_records'] if r['certificate']['schema'] == old_schema]
    reconciled_coverage = cov.evaluate(revised_source, projected, market, contract)
    pn_reader_path = T / 'held_PN_catalog_20261030/evaluate_result.py'
    tree = ast.parse(pn_reader_path.read_text(encoding='utf-8'))
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'pn_integrity')
    namespace = {'DAY': DAY, 'PN_SCHEMA': pn_schema, 'datetime': datetime, 'math': math}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(pn_reader_path), 'exec'), namespace)
    closed_rows = [b for b in market['bars'] if b['open_time_ms']+DAY <= after['as_of_ms']]
    pn_reviews = [dict(price=r['price'], **namespace['pn_integrity'](r, after, closed_rows))
        for r in after['formation_catalog']['proved_formation_records'] if r['certificate']['schema'] == pn_schema]
    checks['historically_reviewed_M04_M05_alias_contact_signatures_preserved'] = len(alias_checks) == 2 and all(r['valid'] for r in alias_checks)
    checks['reconciled_source_catalog_areas_pass'] = reconciled_coverage['all_author_areas_represented_in_catalog'] is True
    checks['additional_PN_catalog_proof_integrity_pass'] = bool(pn_reviews) and all(r['all_checks_passed'] for r in pn_reviews)
    checks['no_unrecognized_catalog_proof_schema'] = all(r['certificate']['schema'] in (old_schema,pn_schema) for r in after['formation_catalog']['proved_formation_records'])
    # A disappearing historical algorithm line is not automatically an author
    # rejection. Exact legacy/v41 and source-area checks above are separate.
    removed_rows = [r for r in native_delta if (r['price'], r['bsu_index']) in old_kept-new_kept]
    added_rows = [r for r in native_delta if (r['price'], r['bsu_index']) in new_kept-old_kept]
    accepted_prices = {r['native_quote'] for r in revised_source['historical_manual_rows']
        if r['current_status'] not in cov.WITHDRAWN and r.get('native_quote') is not None}
    lost_author_area_rows = [r for r in removed_rows if r['price'] in accepted_prices]
    checks['no_new_loss_of_source_mapped_accepted_working_area'] = not lost_author_area_rows
    checks['all_public_checks_except_explicit_reconciliation_pass'] = all(v for k,v in verification['checks'].items()
        if k not in ('author_catalog_areas_pass', 'author_roles_pass'))
    late = after['breakout_attribution']['late_ordinary_contacts']
    partitions = late['applied_paths']
    arithmetic = []
    for record in partitions:
        part = record['partition']
        raw = sum(s['directional_step'] for s in part['steps'])
        path = sum(abs(s['directional_step']) for s in part['steps'])
        prior = sum(s['already_excluded_positive_gain'] for s in part['steps'])
        removed = sum(s['breakout_excluded_positive_gain'] for s in part['steps'])
        arithmetic.append(abs(part['adjusted_displacement']-max(0.,raw-prior-removed)) < 1e-8
            and abs(part['adjusted_path']-max(0.,path-prior-removed)) < 1e-8)
    checks['all_saved_fullrun_path_arithmetic_consistent'] = bool(arithmetic) and all(arithmetic)
    checks['all_allocation_clocks_before_physical_contact'] = all(
        r['boundary']['known_index']==r['contact_index']-1
        and r['boundary']['formation_known_index']<=r['boundary']['known_index']
        and r['boundary']['known_at_ms']==market['bars'][r['contact_index']-1]['open_time_ms']+DAY
        for r in partitions)
    traces = []
    for price in (116123.,90025.):
        rows = [r for r in partitions if r['subject_price']==price]
        if not rows:
            continue
        proof = rows[0]['boundary']; priority = proof['closed_start_priority']
        traces.append(dict(subject_price=price, contact_index=rows[0]['contact_index'],
            boundary={k:proof[k] for k in ('price','origin_index','origin_kind','formation_known_index','known_index','known_at_ms')},
            precontact_scores=dict(subject=priority['subject']['score'],boundary=priority['boundary']['score']),
            independent_native_proofs=[{k:r.get(k) for k in ('kind','indices','known_index','reaction_end_index')}
                for r in proof['native_boundary_qualification']['evidence']],
            closed_paths=[dict(through_index=r['evaluated_through_index'],
                **{k:r['partition'][k] for k in ('raw_displacement','already_excluded_positive_gain','breakout_excluded_positive_gain','adjusted_distance_atr','adjusted_efficiency')}) for r in rows]))
    # Independently join the historical working rejection to the new coordinate.
    # This is source coverage of one dated group, not a proximity label transfer.
    group_review_path = OUT / 'next_quality_review/new_level_source_review.json'
    group_review = read(group_review_path)
    journal_path = ROOT / '_knowledge_base/user_level_feedback.jsonl'
    registry_path = T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json'
    working_review_path = ROOT / '_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json'
    source_record = group_review['source_record']
    journal = json.loads(journal_path.read_text(encoding='utf-8-sig').splitlines()[source_record['journal_line_1based']-1])
    registry = next(r for r in read(registry_path) if r['id'] == source_record['registry_id'])
    saved_change = read(working_review_path)['changes'][18]
    old_structure = journal['structure']
    fields = ('index','time','kind','price','role','confirms_level')
    named_indices = {e['index'] for e in group_review['group_identity']['old_ordinary_contacts']}
    def signature(structure):
        return [{k:e.get(k) for k in fields} for e in structure['events'] if e.get('index') in named_indices]
    source_signature = signature(old_structure)
    counterpart_prices = [float(p) for p in group_review['group_identity']['new_ordinary_contacts']]
    counterparts = [next(r for r in raw_after if r['price'] == p) for p in counterpart_prices]
    old_price = journal['price']
    replacement = next(r for r in counterparts if r['price'] != old_price)
    replacement_identity = (replacement['price'], replacement['bsu_index'] + after['formation_catalog']['local_window_offset'])
    selected_rejected_group = replacement_identity in new_kept
    group_source_stale = [p for p,digest in group_review['source_hashes'].items()
        if not (ROOT / p).is_file() or sha(ROOT / p) != digest]
    checks['historical_group_source_bindings_current'] = not group_source_stale and group_review['all_checks_passed'] is True
    checks['historical_J0242_is_working_rejection_not_unique_origin_only'] = (
        journal['action'] == saved_change['action'] == 'hide_robot_level'
        and journal['review_mode'] == saved_change['review_mode'] == 'working_31_review'
        and journal['price'] == saved_change['price'] == old_price
        and journal['reason_codes'] == saved_change['reason_codes'] == source_record['reason_codes']
        and registry['superseded_by'] == []
        and registry['latest_resolution'] == [registry['id']])
    checks['new_coordinate_reproduces_rejected_dated_group'] = (
        len(source_signature) == 3
        and all(signature(r['structure']) == source_signature for r in counterparts)
        and all(r['structure']['mirror_pair'] == old_structure['mirror_pair'] for r in counterparts)
        and replacement['price'] in {r['price'] for r in old_structure['price_selection']['alternatives']})
    checks['historical_group_conflict_is_actually_newly_selected'] = selected_rejected_group and replacement_identity not in old_kept
    technical_checks = dict(checks)
    checks['no_selected_historical_rejected_group_conflict'] = not selected_rejected_group
    sources = [Path(__file__), verification_path, RESULT / 'snapshot.json', RESULT / 'preselection.json',
        RESULT / 'working_selection.json', RESULT / 'historical_PN_context.json', RESULT / 'changes.json',
        RESULT / 'author_evaluation_v41.json', RESULT / 'causal_credit_acceptance.json', RESULT / 'role_evaluation/report.json',
        RESULT / 'catalog_coverage.json', before_path, BASE / 'confirmations_author_evaluation_v41.json',
        BASE / 'source_preferences_v41.json', evaluator_path, pn_reader_path, alias_path,
        cov.SOURCE, cov.PRIMARY, cov.FIXTURE, cov.MARKET, HERE / 'scope_review.json', HERE / 'full_review_first_attempt.json',
        group_review_path, journal_path, registry_path, working_review_path,
        *[ROOT / p for p in group_review['source_hashes']]]
    report = dict(schema='native_start_priority_full_independent_review_v1', all_checks_passed=all(checks.values()), checks=checks,
        technical_checks_passed=all(technical_checks.values()), technical_checks=technical_checks,
        recommendation_accept_research=False, promote_candidate=False, source_priority_blocked=selected_rejected_group,
        runtime_changes_authorized=False,
        full_v41_pass=evaluation['passes_all_author_constraints'], all_author_quality_targets_satisfied=False,
        baseline_failed_override_ids=original_evaluation['selection_overrides_evaluation']['failed_selection_override_ids'],
        remaining_override_failures=evaluation['selection_overrides_evaluation']['failed_selection_override_ids'],
        original_public_all_checks_passed=verification['all_checks_passed'], original_public_checks=verification['checks'],
        old_working=len(old_kept), new_working=len(new_kept), added=added_rows, removed=removed_rows,
        retained_working_count=len(old_kept & new_kept),
        retained_working_audits_entirely_exact=checks['every_retained_working_audit_entirely_exact'],
        changed_rows=len(native_delta), all_native_admission_changes=native_delta,
        lost_source_mapped_accepted_areas=lost_author_area_rows,
        new_selected_lines_author_approved_by_this_review=False,
        semantic_blockers=[dict(registry_id=registry['id'], old_reviewed_price=old_price,
            newly_selected_price=replacement['price'], source_record=source_record,
            dated_ordinary_group=source_signature,
            mirror_local_indices=old_structure['mirror_pair'],
            mirror_global_indices=[i+after['formation_catalog']['local_window_offset'] for i in old_structure['mirror_pair']],
            source_quote_is_verified_verbatim_chat=False,
            classification='Historical working rejection of the same dated group is not covered by exact-coordinate v41 checks.',
            consequence='Do not activate candidate_scope. Stable BASE remains current. The removal of 114061.7 also depends on this conflicted new representative.',
            excluded_inferences=['No blanket price interval veto.', 'No deletion of geometric existence or own strength.',
                'No decision transferred to unrelated 90597.', 'No new author instruction is manufactured.'])],
        concrete_native_allocation_traces=traces, saved_partition_count=len(partitions),
        causal_scope_notes=[
            '116123 is removed by native allocation through 114825.7, with its own comparison score and mirror existence preserved. This is not a direct author label assigning the October movement to that boundary.',
            '114061.7 retains its own native reaction and is excluded by existing spacing against newly eligible 115750, not against the author-mentioned conditional local 114710.',
            '90597 is newly selected after 90025 loses native admission; its new author question is separate from this review.',
            '115750 is newly selected after 116123 loses native admission, but it reproduces the previously rejected J0242 dated group. It is not merely unreviewed.',
            'Passing binary v41 constraints does not prove the entire author causal interpretation or general allocation completeness.'],
        reconciled_public_checks={**verification['checks'],
            'author_catalog_areas_pass':checks['reconciled_source_catalog_areas_pass']
                and checks['additional_PN_catalog_proof_integrity_pass']},
        reconciliation=dict(original_reports_unchanged=True, legacy_reader_baseline_missing_areas=old_reader_baseline['missing_catalog_area_ids'],
            role_wrapper_includes_combined_v41_gate=True, role_wrapper_combined_v41_gate_pass=roles['checks']['existing_author_working_constraints_pass'],
            actual_role_checks={k:v for k,v in roles['checks'].items() if k != 'existing_author_working_constraints_pass'},
            original_current_missing_areas=read(RESULT / 'catalog_coverage.json')['missing_catalog_area_ids'],
            alias_checks=alias_checks, aliases_derived_from_prior_source_review_not_price_proximity=True,
            old_schema_projected_proof_count=len(projected['formation_catalog']['proved_formation_records']),
            projected_source_coverage=reconciled_coverage, PN_specific_integrity=pn_reviews,
            old_reader_does_not_validate_new_PN_schema=True),
        reviewer_engine_runs=0, public_execution_source='run_public.py with fresh701 PN and source-bound closed-prefix cache reuse',
        limitations=['The full selection is not accepted for research activation despite technically valid native causal allocation and unchanged independent comparison.',
            'v41 passes its implemented exact targets but misses the documented J0242 same-group contradiction at another representative coordinate.',
            '90597 is not approved by this review; only its question is new. No repeated question is needed for the unchanged rejected J0242 group.',
            'Full source coverage uses already reviewed technical aliases, not a new manual price or author BSU assignment.',
            'A higher prior own score is not by itself proof of exclusive causal ownership.',
            'Historical catalog representation does not authorize an entry, model activation or profitable-trade claim.'],
        stale_public_bindings=stale,
        reviewer_input_correction=dict(first_attempt_file='full_review_first_attempt.json',
            issue='The first independent reader call supplied all702 source rows instead of the701 closed rows. Only its final cutoff check failed.',
            correction='Supply rows whose open_time_ms + DAY <= snapshot.as_of_ms, as required by the frozen pn_integrity API.',
            candidate_or_public_output_changed=False, PN_or_selector_rerun=False),
        source_hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in sources})
    target = HERE / 'full_review.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'], 'checks':len(checks),
        'technical_checks_passed':report['technical_checks_passed'],
        'recommendation_accept_research':report['recommendation_accept_research'],
        'failed':[k for k,v in checks.items() if not v], 'added':[r['price'] for r in added_rows],
        'removed':[r['price'] for r in removed_rows], 'report_sha256':sha(target)}))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
