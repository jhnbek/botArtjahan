"""Check the previously missed manual region without inventing an exact label."""
from prepare import *

def main():
    old=read(BASE/'result/snapshot.json');new=read(OUT/'result/snapshot.json')
    before={r['price']:r for r in old['selection_audit']}
    after={r['price']:r for r in new['selection_audit']}
    native=read(OUT/'result/verification.json')
    source=read(OUT/'source_review/review.json')
    marker=after[67307.3]['confirmed_own_mirror_salience']
    unchanged=[p for p in before if before[p]==after[p]]
    modified=[p for p in before if before[p]!=after[p]]
    # This price is a regression-observation coordinate, NOT an input to the
    # detector or a replacement for the author's approximate manual region.
    normalised=dict(after[67307.3]);normalised.pop('confirmed_own_mirror_salience')
    controls=[58042.6,62216.4,65770.,71393.8,74900.,81787.,85211.1,90025.,94000.,97963.2,
              100688.,104203.9,107432.6,111968.,114710.,117896.7,123742.2,125849.7]
    # The snapshot contains only returned levels, so raw comparison uses the
    # independently replayed preselection, never a zip over selected levels.
    oldraw=read(BASE/'result/preselection.json');newraw=read(OUT/'result/preselection.json')
    checks=dict(all598_replayed=len(before)==len(after)==598 and set(before)==set(after),
        previously_present_manual_region_representative_preserved=after[67307.3]['decision']=='kept',
        representative_not_relabelled_or_rescored=normalised==before[67307.3],
        own_and_mirror_and_later_reaction_distinguished=(marker['origin_index']==473
            and marker['mirror_indices']==[473,485] and marker['confirmation_index']==601
            and marker['known_index']==611),
        not_backdated_to_origin=marker['known_index']>marker['origin_index'],
        continuous_side_not_required=marker['continuous_same_side_holding_required'] is False,
        no_distributed_limit_fabricated=marker['distributed_limit_type_claimed'] is False,
        other_known_selected_controls_entirely_preserved=all(before[p]==after[p] for p in controls),
        raw_profiles_unchanged=oldraw==newraw,
        all598_scores_unchanged=all(before[p]['strength_score']==after[p]['strength_score'] for p in before),
        exactly594_audits_unchanged=len(unchanged)==594,
        exactly_two_confirmed_errors_removed=all(before[p]['decision']=='kept' and after[p]['decision']=='rejected'
                                               for p in [83774.3,88539.9]),
        one_unlabelled_change_identified=native['removed']==[64137.1,83774.3,88539.9] and not native['added'],
        original_source_constraints_verified=source['all_checks_passed'],
        native_and_public_calculation_agree=native['full_public_pipeline_verified'],
        all_known_exact_author_constraints_pass=native['passes_all_author_constraints'])
    paths=[Path(__file__),PREFS,BASE/'result/snapshot.json',OUT/'result/snapshot.json',
           BASE/'result/preselection.json',OUT/'result/preselection.json',OUT/'source_review/review.json',
           OUT/'result/verification.json',OUT/'author_clarification.json']
    report=dict(checks=checks,all_checks_passed=all(checks.values()),source_hashes={rel(p):sha(p) for p in paths},
        modified_prices=modified,unchanged_audit_count=len(unchanged),working_count=19,
        coverage_scope='Regression of the previously present representative only; exact author BSU remains unassigned.',
        restored_manual_region_regression=dict(author_region_approx=[67276,67293],
            existing_robot_representative=67307.3,author_exact_positive_label_created=False,
            witness=marker,all_original_author_contacts_restored=False),
        all_author_areas_complete=False,unknown_label_is_not_negative=True,
        unreviewed_removed_origin=64137.1,new_price_or_date_detector_filter=False,
        foreign_LP_CHOP_scope_changed=False,production_promoted=False)
    write(OUT/'coverage_review.json',report)
    print(dict(checks=len(checks),all_pass=all(checks.values()),modified=modified,working_count=19))
    assert all(checks.values())

if __name__=='__main__':main()
