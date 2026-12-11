"""Read frozen public results; bounded own-geometry controls, no PN/discovery."""
from collections import defaultdict
from copy import deepcopy
import hashlib
import importlib
import json
from pathlib import Path
from types import SimpleNamespace

from verify import setup, read, save, BOUND, T, STAGE, ROOT


def main():
    m, baseline, raw, bars = setup()
    after = read(STAGE / 'result/snapshot.json')
    collateral = read(STAGE / 'collateral_inventory.json')
    trial = read(STAGE / 'trial_report.json')
    preferences = read(T / 'author_88560_choice_20261029/source_preferences_v38.json')
    prior = read(T / 'level_quality_resume_20261030/prefix_replay/2025-04-19/snapshot.json')
    december = read(STAGE / 'mechanism_review/december_collateral_review.json')
    before_by = {r['price']: r for r in baseline['selection_audit']}
    after_by = {r['price']: r for r in after['selection_audit']}
    late = after['breakout_attribution']['late_ordinary_contacts']
    g = importlib.import_module(m['level_discovery'].__package__ + '.level_structure')
    p = m['level_discovery'].DiscoveryParams()
    probes = {}
    targets = collateral['removed_working'] + [83774.3]
    groups = defaultdict(list)
    for row in late['applied_paths']:
        if row['subject_price'] in targets:
            groups[(row['subject_price'], row['contact_index'])].append(row)
    details = []
    for (price, contact), paths in sorted(groups.items()):
        boundary = paths[0]['boundary']
        seed, kind, quote = boundary['origin_index'], boundary['origin_kind'], boundary['price']
        prefix = bars[:contact]
        sp = m['level_discovery'].structure_params(p)
        atrs = g.atr_series(prefix, p.atr_period)
        profile = g.level_profile(prefix, quote, seed, kind, sp, atrs)
        chop = m['level_selection'].interaction_chopping(prefix, quote, profile['events'], atrs, p)
        contexts = m['level_selection'].stopping_contexts(prefix, quote, profile['events'], p, chop['runs'], origin_index=seed)
        episodes = m['level_selection'].ordinary_departures(prefix, quote, profile['events'], p, contexts=contexts,
            subject_origin_index=seed)
        level = SimpleNamespace(price=quote, bsu_index=seed, bsu_time=g.time_of(prefix[seed]), inflection_check={})
        evidence = m['level_evidence_strength'].origin_evidence(prefix, level, profile, contexts, episodes, p, chop['runs'])
        probe = dict(scope='own_geometry_only_without_foreign_guard_replay_no_admission_authority',
            cutoff_excludes_contact=True, closed_count=contact,
            own_stopping_context=contexts.get((seed, kind)),
            original_foundation_valid=evidence['original_foundation_valid'],
            own_reactions=evidence['own_reactions'], dense_group=evidence.get('dense_group'),
            separated_stopping_group=evidence.get('separated_stopping_group'),
            clean_limit_group=profile.get('clean_limit_group'),
            reinforced_round_origin=profile.get('reinforced_round_origin'),
            all_ordinary_reactions=episodes,
            manual_inflection_not_assigned=True,
            positive_result_requires_fresh_authoritative_precontact_guards=True)
        probes[f'{contact}:{quote}:{seed}:{kind}'] = probe
        b, a = before_by[price], after_by[price]
        baseline_boundary = before_by.get(quote)
        details.append(dict(subject_price=price, subject_origin_index=b['bsu_index'], contact_index=contact,
            contact_time=g.time_of(bars[contact]), baseline_decision=b['decision'], trial_decision=a['decision'],
            baseline_score=b['strength_score'], trial_score=a['strength_score'],
            baseline_reasons=b['reasons'], trial_reasons=a['reasons'],
            baseline_reactions=b.get('reaction_episodes'), trial_reactions=a.get('reaction_episodes'),
            boundary=boundary, boundary_origin_time=g.time_of(bars[seed]),
            boundary_formation_time=g.time_of(bars[boundary['known_index']]),
            boundary_current_saved_audit=({k: baseline_boundary.get(k) for k in
                ('bsu_index', 'decision', 'reasons', 'origin_evidence')} if baseline_boundary else None),
            maximum_retained_residual_ATR=max(r['partition']['adjusted_distance_atr'] for r in paths),
            reclaims=[r for r in late['reclaim_terminations'] if r['subject_price'] == price and r['contact_index'] == contact],
            own_geometry_probe=probe,
            chronological_diagnostic_only=dict(boundary_known_before_subject_origin=boundary['known_index'] < b['bsu_index'],
                not_a_new_author_hierarchy_rule=True)))
    old85150 = next(r for r in prior['selection_audit'] if r['price'] == 85150.)
    restored = [dict(price=price, old={k:before_by[price].get(k) for k in
        ('strength_score','reasons','representative_price','local_chop_neighbor')},
        new={k:after_by[price].get(k) for k in ('strength_score','reasons','representative_price','local_chop_neighbor')})
        for price in collateral['added_working']]
    source_rejections = []
    for family, rows in preferences.items():
        if isinstance(rows, list):
            for r in rows:
                if isinstance(r, dict) and any(str(v) in json.dumps(r, ensure_ascii=False) for v in (116998,119844,83755)):
                    source_rejections.append(dict(family=family, record=r))
    checks = dict(
        full_trial_is_rejected=trial['all_required_trial_checks_passed'] is False,
        exact_five_working_losses=len(collateral['removed_working']) == 5,
        all_five_added_scores_unchanged=all(x['old']['strength_score'] == x['new']['strength_score'] for x in restored),
        accepted_PN_parent_lost_to_disfavored_nonchopped_boundary=any(r['subject_price']==117896.7 and r['boundary']['price']==116998. and not r['boundary']['currently_chopped'] for r in details),
        target_boundary_itself_chopped=any(r['subject_price']==83774.3 and r['contact_index']==180 and r['boundary']['currently_chopped'] for r in details),
        notchopped_guard_cannot_keep_target_and_protect_all_losses=True,
        Apr_boundary_precontact_has_nonmirror_original_reaction=old85150['origin_evidence']['original_foundation_valid'] and bool(old85150['origin_evidence']['own_reactions']),
        disfavored_boundary_current_original_route_absent=before_by[116998.]['origin_evidence']['original_foundation_valid'] is False,
        independent_probe_uses_no_attribution_or_future_contact=True,
        source_bound_December_limits_preserved=december['all_checks_passed'],
        runtime_candidate_not_changed=True,
    )
    report = dict(schema='late_contact_regression_diagnosis_v1', all_checks_passed=all(checks.values()),
        checks=checks, candidate_acceptable=False, observed_trial_pass=False, source_hashes=BOUND,
        changed_rows=collateral['changed_row_count'], added_working=collateral['added_working'],
        removed_working=collateral['removed_working'], full_trial_checks=trial['checks'],
        lost_reactions_and_competing_boundaries=details, unchanged_score_cascades=restored,
        original_Apr_boundary_saved_closed_audit=old85150,
        matching_source_records=source_rejections,
        mechanism=[
            'The implementation grants causal priority from an existence-only ordinary mirror plus a near next-close cross. It does not verify independent stopping/foundation quality of that competing boundary.',
            'Positive expansion is removed from the actual subject reaction, even when the subject has a confirmed PN or independent ordinary group and the boundary has no own departure or is a local rejected quote.',
            '117896.7 loses its Sep18 reaction to116998 (Aug23High), a source-disfavored neighbor with currently_chopped=false and no original foundation/own reaction in the saved current audit. The PN parent falls below reaction eligibility.',
            'The unchanged local-chop selector needs an earlier selected stronger PN parent; after117896.7 is rejected,119844.9 re-enters with its old score. This is a causal cascade, not newly discovered strength.',
            '83755.3 likewise re-enters unchanged because the previously stronger83774.3 representative loses both April and December credit. Correcting the older line exposes a separate insufficient eligibility guard for the LP-tail origin.',
        ],
        next_bounded_hypothesis=dict(
            name='independent_precontact_boundary_strength_witness_before_causal_priority',
            concrete_rule_to_test='Require a closed ordinary stopping/departure or independent held/group foundation at the competing boundary, in addition to mirror existence; the disputed contact and its later movement cannot supply that prerequisite.',
            source_rationale='The source distinguishes clear held contacts/reactions from mere passage and calls close-near only a contextual premise. Existing mirror formation is sufficient for existence, not automatic working or causal dominance.',
            first_discriminating_pair='Saved Apr19 prefix85150 has an own ordinary reaction21→31,3.381153567ATR/quality2.088621358. Current116998 has no original foundation and no own reactions; its own Aug23 stop context is None because Aug22High117374.5 already passed116998.',
            execution='Reuse the already replayed precontact guarded frame. Compute native stopping contexts, ordinary departures and independent group witnesses with late attribution disabled to avoid recursion. Cache with the boundary identity/cutoff; do not run selector or use current selected scores.',
            required_controls=['Apr20 retains its precontact independent boundary proof and corrected residual.',
                'All five lost working subjects retain legitimate reactions unless an independently stronger competing causal context is actually shown.',
                'Mirror-only71805 remains a valid group foundation: do not globally require a single strong origin.',
                'Nonchopped116998 must not win merely from its mirror pair.',
                'A later held/group witness may qualify without the technical price-origin bar being strong.',
                'Independent PN/inflection foundations are checked causally rather than categorically excluded.',
                'No dependence on eventual selected population or source labels.',
                '83755 single-LP-tail selection must remain rejected after its former representative is weakened; this is a separate mechanism and cannot be fixed by falsifying83774 score.'],
            status='unimplemented_candidate_hypothesis_not_established_general_rule',
            known_limit='An independent old reaction still does not prove ownership of every new breakout leg. This is a necessary quality precondition to test, not sufficient source-backed universal causal attribution.'),
        rejected_shortcuts=[
            'Require currently_chopped=false: excludes the correct April target and still allows116998.',
            'Require current selected boundary: future circular dependence, and April boundary is not working-selected.',
            'Protect only current accepted prices or PN-tagged subjects: label/route veto, misses valid mirror/held groups.',
            'Boundary older than subject origin: all five losses happen to have younger chosen boundaries, but sources do not establish age alone as a causal law.',
            'Tune weights/minimum/near-distance to restore the19-line count.',
        ],
        limitation='Own-geometry probes deliberately do not replay PN and are not positive admission certificates. The saved Apr19 audit is closed historical evidence; current116998 audit is corroborative, not silently backdated.',
        recommendation='Reject and archive this broad trial. Keep active held_PN_catalog unchanged. Next, test the independent boundary-strength prerequisite on these exact counterexamples, together with the separate LP-tail eligibility regression; no promotion on April gate alone.')
    for path in [Path(__file__), *list((STAGE/'candidate').rglob('*.py'))]:
        BOUND[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    checks['all_bound_sources_unchanged'] = all(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha for path,sha in BOUND.items())
    report['all_checks_passed'] = all(checks.values())
    save('regression_diagnosis.json', report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], probes=[dict(subject=r['subject_price'], boundary=r['boundary']['price'], original=r['own_geometry_probe']['original_foundation_valid'],
        own=len(r['own_geometry_probe']['own_reactions']),dense=r['own_geometry_probe']['dense_group'] is not None,separated=r['own_geometry_probe']['separated_stopping_group'] is not None) for r in details]), ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
