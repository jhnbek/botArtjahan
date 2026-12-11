"""Apply explicit review decisions to a separate review list, not model output."""
from copy import deepcopy
from common import *


def main():
    prefs=read(OUT/'source_preferences_v40.json')
    snapshot=read(PREV/'public_result/snapshot.json')
    original=read(PREV/'public_result/working_selection.json')
    current_evaluation=read(OUT/'native_author_evaluation_v40.json')
    sid=read(OUT/'author_instruction.json')['id']
    assert not current_evaluation['passes_all_author_constraints']
    assert current_evaluation['selection_overrides_evaluation']['failed_selection_override_ids']==[sid]
    assert current_evaluation['legacy_evaluation']['passes_all_author_constraints']
    retained=[deepcopy(r) for r in original['selection'] if r['price']!=116123.0]
    excluded=next(r for r in original['selection'] if r['price']==116123.0)
    local=next(r for r in snapshot['selection_audit'] if r['price']==114710.0)
    source=OUT/'local_status_reply.json'
    conditional=dict(price=114710.0,bsu_index=local['bsu_index'],bsu_time=local['bsu_time'],
        usage_role='local',status='author_permitted_conditional_local_reference',
        author_source=rel(source),author_source_sha256=sha(source),
        condition_verbatim=read(source)['entry_condition_verbatim'],
        machine_entry_quality_rule=None,entry_allowed=False,automatic_orders_allowed=False,
        native_selection_decision=local['decision'],native_selection_reasons=local['reasons'],
        native_strength_score=local['strength_score'],
        author_local_permission_does_not_claim_native_model_selected_it=True)
    payload=dict(schema='author_reviewed_level_list_v1',as_of_ms=original['as_of_ms'],
        source_native_snapshot=rel(PREV/'public_result/snapshot.json'),
        source_native_snapshot_sha256=sha(PREV/'public_result/snapshot.json'),
        source_native_working_count=original['selection_count'],
        reviewed_retained_working_count=len(retained),reviewed_retained_working=retained,
        excluded_by_author=[dict(price=116123.0,reason='weak_reaction',source_id=sid,
            source=rel(OUT/'author_instruction.json'),
            original_native_decision=excluded['decision'],original_native_score=excluded['strength_score'])],
        conditional_local_references=[conditional],
        is_recomputed_algorithm_output=False,model_accuracy_improvement_claimed=False,
        automatic_orders_allowed=False,entry_validation_performed=False,
        remaining_retained_levels_all_individually_approved=False)
    save(OUT/'reviewed_selection.json',payload)
    checks=dict(previous25_pairs_exact=prefs['preferences']==read(PREFS)['preferences'],
        only116123_removed_from_review_list=len(retained)==20 and original['selection_count']==21
            and {r['price'] for r in original['selection']}-{r['price'] for r in retained}=={116123.0},
        all_retained_native_rows_unchanged=all(r in original['selection'] for r in retained),
        local_reference_is_exact_existing_native_origin=conditional['bsu_index']==276 and conditional['bsu_time'].startswith('2025-07-25'),
        previous_blanket114710_exclusion_archived=not any(r.get('price')==114710.0
            for r in prefs['author_scoped_origin_selection_reviews']),
        local_condition_does_not_authorize_entry=conditional['entry_allowed'] is False and conditional['machine_entry_quality_rule'] is None,
        native_model_failure_is_not_hidden=not current_evaluation['passes_all_author_constraints'],
        native_preference_is_still_inverted=local['strength_score']<excluded['strength_score'],
        no_pending_level_question=not read(OUT/'questions.json')['pending'])
    assert_bindings(read(OUT/'runtime_before.json'))
    assert_bindings(read(OUT/'protected_inputs.json'))
    checks['all_runtime_and_prior_sources_preserved']=True
    paths=[Path(__file__),OUT/'source_preferences_v40.json',OUT/'author_instruction.json',source,
        OUT/'reviewed_selection.json',OUT/'native_author_evaluation_v40.json',
        PREV/'public_result/snapshot.json',PREV/'public_result/working_selection.json',PREFS]
    save(OUT/'review_verification.json',dict(schema='corrected_author_review_integrity_v1',
        all_checks_passed=all(checks.values()),checks=checks,source_hashes={rel(p):sha(p) for p in paths},
        scope='Review data integrity only; native model still fails the new negative label and comparative ordering.',
        native_model_passed=False,detector_changed=False))
    print('Review integrity',all(checks.values()),'20 retained + conditional114710; native model failure preserved.')
    assert all(checks.values()),[k for k,v in checks.items() if not v]


if __name__=='__main__':main()
