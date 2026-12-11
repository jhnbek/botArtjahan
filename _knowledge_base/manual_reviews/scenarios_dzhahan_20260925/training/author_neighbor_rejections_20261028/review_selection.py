"""Expose native evaluation failure and a separate author-reviewed comparison set."""
import copy
from prepare import OUT, BASE, ROOT, read, save, sha, rel


def main():
    evaluation = read(OUT/'native_author_evaluation_v35.json')
    legacy = evaluation['legacy_evaluation']
    expected_failure = 'A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION'
    assert legacy['failed_scoped_selection_ids'] == [expected_failure]
    for key in ['failed_unary_ids', 'failed_pair_ids', 'failed_manual_target_ids']:
        assert not legacy[key], (key, legacy[key])
    assert not evaluation['selection_overrides_evaluation']['failed_selection_override_ids']
    assert not evaluation['passes_all_author_constraints']
    for source, digest in evaluation['source_hashes'].items():
        assert sha(ROOT/source) == digest, source
    native = read(BASE/'result/working_selection.json')
    author = read(OUT/'author_reply.json')
    reviews = author['decisions']
    def exact_review(row):
        return next((v for v in reviews if row['price'] == v['price']
                     and row['bsu_time'][:10] == v['bsu_date']), None)
    removed = [copy.deepcopy(r) for r in native['selection'] if exact_review(r)]
    survivors = [copy.deepcopy(r) for r in native['selection'] if exact_review(r) is None]
    assert [r['price'] for r in removed] == [114710.0]
    assert len(survivors) == 19 and len(native['selection']) == 20
    save(OUT/'author_reviewed_working_view.json', dict(
        schema='author_exclusion_review_view_not_automatic_model_output_v1',
        as_of_ms=native['as_of_ms'], selection=survivors, selection_count=len(survivors),
        native_selection_count=20, author_excluded=removed,
        already_absent_author_exclusions=[88560.1],
        derived_from_author_labels_not_model_prediction=True,
        remaining_levels_not_all_author_approved=True,
        all_period_price_blacklist=False, runtime_input=False,
        use='Reviewable expected working subset for this saved source and exact origin identity only.',
        source_hashes={rel(p):sha(p) for p in [OUT/'author_reply.json', BASE/'result/working_selection.json']}))
    save(OUT/'evaluation_summary.json', dict(
        native_working_count=20, reviewed_expected_subset_count=19,
        native_passes_all_author_constraints=False, failed_scoped_selection_ids=[expected_failure],
        other_existing_author_constraints_pass=True,
        observed=dict(price=114710.0, bsu_date='2025-07-25', native_selected=True, expected_selected=False),
        model_quality_improvement_claimed=False, candidate_changed=False,
        question='Identify the neighbouring levels before deriving a general proximity correction.',
        source_hashes={rel(p):sha(p) for p in [OUT/'native_author_evaluation_v35.json',
                                             OUT/'author_reply.json', OUT/'source_preferences_v35.json',
                                             OUT/'author_reviewed_working_view.json']}))
    print('Native:20 with one confirmed mismatch. Separate reviewed subset:19; not model output.')


if __name__ == '__main__':
    main()
