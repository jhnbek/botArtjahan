"""Check the exact correction and honest failure of the unchanged native result."""
from common import OUT,BASE,OLD_PREFS,read,save,sha,rel,assert_bindings
from prepare import SOURCE_ID,PRICE_ID,EXACT_ID


def main():
    prefs=read(OUT/'source_preferences_v37.json')
    old=read(OLD_PREFS)
    evaluation=read(OUT/'native_author_evaluation_v37.json')
    legacy=evaluation['legacy_evaluation']
    roles=read(OUT/'role_evaluation/report.json')
    assert_bindings(evaluation['source_hashes'])
    old_manual=old['author_manual_working_level_reviews'][0]
    revised=prefs['author_manual_working_level_reviews'][0]
    exact=next(r for r in prefs['author_scoped_origin_selection_reviews'] if r['id']==EXACT_ID)
    checks=dict(
        exact_new_price_required=revised['author_price']==89828.0,
        old_manual_archived_verbatim=prefs['superseded_author_manual_working_level_reviews'][-1]['record']==old_manual,
        journal_records_unchanged=revised['source_records']==old_manual['source_records'],
        old_channel_records_unchanged=revised['inherited_channel_context']==old_manual['inherited_channel_context'],
        older_preference_rows_unchanged=prefs['preferences']==old['preferences'],
        explicit_anchor_not_nearby_wick=exact['price']==89828 and exact['bsu_date']=='2024-11-11' and exact['wick']=='H',
        manual_price_component_not_whole_contract=revised['exact_origin_review_id']==EXACT_ID,
        only_new_price_failure=legacy['failed_manual_target_ids']==[PRICE_ID],
        only_new_origin_failure=legacy['failed_scoped_selection_ids']==[EXACT_ID],
        old_unary_and_pairs_pass=not legacy['failed_unary_ids'] and not legacy['failed_pair_ids'],
        overrides_unchanged_pass=not evaluation['selection_overrides_evaluation']['failed_selection_override_ids'],
        bindings_and_working_integrity=all(legacy['integrity'].values()),
        no_false_overall_pass=evaluation['passes_all_author_constraints'] is False,
        prior_role_groups_preserved=[k for k,v in roles['checks'].items() if not v]==['existing_author_working_constraints_pass'],
        question_resolved=read(OUT/'questions.json')['pending']==[],
        no_ordinary_touch_fabrication=all(r['exact_touch_to_new_price_asserted'] is False for r in revised['confirmations']),
        new_source_is_direct=prefs['sources'][SOURCE_ID]['verified_verbatim_chat'] is True)
    reports=[OUT/'source_review/report.json',OUT/'mechanism_review/report.json']
    for path in reports:
        report=read(path)
        assert report['all_checks_passed'],path
        assert_bindings(report['source_hashes'])
    save(OUT/'verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        known_native_case_unresolved=89828.0,native_candidate_activated=False,
        source_hashes={rel(p):sha(p) for p in [OLD_PREFS,OUT/'source_preferences_v37.json',
            OUT/'native_author_evaluation_v37.json',OUT/'role_evaluation/report.json',
            BASE/'result/working_selection.json',OUT/'questions.json',*reports]}))
    print('Revision checks:',all(checks.values()),'Native missing target: 89828')
    assert all(checks.values())


if __name__=='__main__':
    main()
