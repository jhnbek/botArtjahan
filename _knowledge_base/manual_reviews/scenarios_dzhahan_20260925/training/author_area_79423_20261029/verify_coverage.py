"""Adverse controls for the discovered missing-area evaluation regression."""
from copy import deepcopy
from common import OUT, BASE, read, save, sha, rel, assert_bindings
from evaluate_historical_coverage import evaluate


def main():
    source = read(OUT/'source_review/report.json')
    snapshot = read(BASE/'result/snapshot.json')
    report = read(OUT/'historical_coverage.json')
    assert_bindings(report['source_hashes'])
    baseline = evaluate(source, snapshot)
    removed = deepcopy(snapshot)
    chosen = next(r for r in removed['selection_audit'] if r['price'] == 58042.6)
    chosen['decision'] = 'rejected'
    remove_result = evaluate(source, removed)
    other_origin = deepcopy(snapshot)
    next(r for r in other_origin['selection_audit'] if r['price'] == 58042.6)['bsu_time'] = '2026-06-30T00:00:00+00:00'
    origin_result = evaluate(source, other_origin)
    synthetic = deepcopy(snapshot)
    synthetic['selection_audit'].append(dict(price=79423.5,
        bsu_time='2026-04-22T00:00:00+00:00', decision='kept'))
    synthetic_result = evaluate(source, synthetic)
    checks = dict(
        all19_preserved=baseline['historical_area_count']==19,
        current16_requirements_15_mapped=baseline['current_required_area_count']==16
            and baseline['represented_area_count']==15,
        missing_M08_visible=baseline['missing_area_ids']==['M08'],
        previous_v38_pass_does_not_hide_missing=read(BASE/'result/author_evaluation.json')['passes_all_author_constraints']
            and not baseline['all_author_areas_covered'],
        three_withdrawn_requirements_not_reinstated={r['id'] for r in baseline['rows'] if not r['required']}
            =={'M02','M11','M17'},
        previously_represented_removal_detected=remove_result['missing_area_ids']==['M01','M08'],
        same_quote_with_unreviewed_origin_not_substituted=origin_result['missing_area_ids']==['M01','M08'],
        new_quote_without_group_review_cannot_fake_coverage=synthetic_result['missing_area_ids']==['M08'],
        saved_results_match=all(report[k]==v for k,v in baseline.items()),
        source_data_unchanged=True)
    for filename in ['protected_inputs.json', 'runtime_before.json']:
        assert_bindings(read(OUT/filename))
    save(OUT/'coverage_verification.json', dict(all_checks_passed=all(checks.values()), checks=checks,
        expected_evaluation_failure='M08 historical requirement remains unresolved',
        source_hashes={rel(p):sha(p) for p in [OUT/'source_review/report.json',
            BASE/'result/snapshot.json', BASE/'result/author_evaluation.json',
            OUT/'historical_coverage.json', OUT/'evaluate_historical_coverage.py',
            OUT/'verify_coverage.py', OUT/'common.py']}))
    print({'checks_pass': all(checks.values()), 'failed': [k for k,v in checks.items() if not v]})


if __name__ == '__main__':
    main()
