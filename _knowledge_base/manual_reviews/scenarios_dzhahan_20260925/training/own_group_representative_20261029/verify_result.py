"""Verify saved full-run outputs and collateral audit changes without rerunning discovery."""
from common import OUT, BASE, PREVIOUS, PREFERENCES, read, save, sha, rel, assert_bindings


def main():
    public = read(OUT / 'public_report.json')
    assert_bindings(public['source_hashes'])
    before = read(BASE / 'result/snapshot.json')
    after = read(OUT / 'result/snapshot.json')
    a = {r['price']: r for r in before['selection_audit']}
    b = {r['price']: r for r in after['selection_audit']}
    old_final = {r['price']: r for r in before['levels']}
    new_final = {r['price']: r for r in after['levels']}
    intended = read(PREVIOUS / 'author_reviewed_working_targets.json')
    intended_prices = {r['price'] for r in intended['targets']}
    selected = {p for p, r in b.items() if r['decision'] == 'kept'}
    changes = read(OUT / 'audit_changes.json')
    nearest_fields = {'kb_strength', 'kb_hard_rejects', 'scope', 'kb_status'}
    downstream_changes = {p: sorted(k for k in set(row) | set(new_final[p])
        if row.get(k) != new_final[p].get(k)) for p, row in old_final.items()}
    allowed_metadata = {'decision', 'reasons', 'representative_price', 'representative_bsu_time',
        'own_group_representative_comparison', 'origin_salience_review', 'neighbor_ATR_postfilter',
        'gap_percent', 'stronger_price'}
    checks = dict(
        public_replay_passed=public['all_regression_checks_passed'],
        downstream88560_retained=88560.1 in new_final,
        downstream_only88560_added=set(new_final)-set(old_final)=={88560.1} and not set(old_final)-set(new_final),
        existing_downstream_geometry_scores_exact=all(
            {k:v for k,v in row.items() if k not in nearest_fields} ==
            {k:v for k,v in new_final[p].items() if k not in nearest_fields}
            for p, row in old_final.items()),
        nearest_boundary_change_only=downstream_changes == {90025.0: sorted(nearest_fields), 85211.1: []},
        prior_upper_line_local_under_unchanged_nearest_rule=(
            old_final[90025.0]['scope']=='main' and new_final[90025.0]['scope']=='local'
            and new_final[90025.0]['kb_hard_rejects']==['not_nearest_working_level']
            and new_final[90025.0]['kb_status']=='reject'
            and new_final[90025.0]['kb_strength']==[x for x in old_final[90025.0]['kb_strength']
                if x!='nearest_working_level']
            and new_final[88560.1]['kb_status']=='pass' and new_final[88560.1]['scope']=='main'),
        all18_author_review_context_prices_selected=intended_prices <= selected,
        decision_changed_only88560=[p for p in a if a[p]['decision'] != b[p]['decision']]==[88560.1],
        no_reactions_contacts_foundations_or_scores_changed=all(
            {k for k in set(item['before']) | set(item['after'])
                if item['before'].get(k) != item['after'].get(k)} <= allowed_metadata for item in changes),
        collateral_representatives_still_filtered=all(b[p]['decision']=='rejected'
            for p in [76053.9,76200.9,89255.1,89262.0]),
        known_time_not_backdated=all(r['own_group_representative_comparison']['group_known_index']
            <= r['own_group_representative_comparison']['evaluated_at_index']==700
            for r in b.values() if r.get('own_group_representative_comparison')),
        current_sources_not_changed=sha(PREFERENCES)==read(PREVIOUS/'manifest.json')[rel(PREFERENCES)])
    for name in ['protected_inputs.json', 'runtime_before.json']:
        assert_bindings(read(OUT / name))
        checks[name + '_unchanged'] = True
    save(OUT / 'verification.json', dict(all_checks_passed=all(checks.values()), checks=checks,
        native_count=len(selected), author_review_context_count=len(intended_prices),
        downstream_field_changes=downstream_changes,
        downstream_current_main_prices=[p for p,r in new_final.items() if r['scope']=='main' and r['kb_status']=='pass'],
        extra_native_prices_without_new_author_approval=sorted(selected-intended_prices),
        all_native_levels_author_approved=False,
        source_hashes={rel(p):sha(p) for p in [OUT/'public_report.json', OUT/'result/snapshot.json',
            BASE/'result/snapshot.json', OUT/'audit_changes.json', PREFERENCES,
            PREVIOUS/'author_reviewed_working_targets.json', OUT/'verify_result.py',
            OUT/'candidate/engine/level_discovery.py', OUT/'candidate/engine/detector_prototype.py']}))
    print({'all_checks_passed': all(checks.values()), 'failed': [k for k,v in checks.items() if not v],
        'extra_native_without_new_author_approval': sorted(selected-intended_prices)})


if __name__ == '__main__':
    main()
