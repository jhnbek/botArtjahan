"""Source-bound review of the new December collateral; no engine execution."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent.parent
HASHES = {}


def read(path):
    data = path.read_bytes()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def main():
    evidence = read(OUT / 'target_evidence.json')
    controls = read(OUT / 'report.json')
    source = read(T / 'confirmed_limit_strength_20261019/author_reply.json')
    april_source = read(T / 'breakout_strength_attribution_20261020/author_reply.json')
    preferences = read(T / 'author_88560_choice_20261029/source_preferences_v38.json')
    prior = read(T / 'held_PN_catalog_20261030/causal_review/report.json')
    read(T / 'held_PN_catalog_20261030/causal_review/boundary_evidence.json')
    raw = read(T / 'held_PN_catalog_20261030/result/preselection.json')
    snapshot = read(T / 'held_PN_catalog_20261030/result/snapshot.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    profile = next(r for r in raw if r['price'] == 83774.3)['structure']
    audit = next(r for r in snapshot['selection_audit'] if r['price'] == 83774.3)
    case = next(r for r in preferences['author_contact_role_strength_reviews']
                if r['id'] == 'A20261019_DEC1_LP_TAIL_SINGLE_MOVE_INSUFFICIENT')
    observation = evidence['Dec1_collateral']['observations'][0]
    boundary = observation['boundary']
    paths = [p for p in evidence['attribution']['late_ordinary_contacts']['applied_paths'] if p['contact_index'] == 405]
    contexts = []
    for context in prior['primary_contexts']:
        path = ROOT / context['path']
        data = path.read_bytes()
        HASHES[context['path']] = hashlib.sha256(data).hexdigest()
        lines = data.decode('utf-8-sig').splitlines()
        contexts.append(dict(context, text_verified='\n'.join(lines[context['line_start'] - 1:context['line_end']]) == context['exact_context'],
                             sha_verified=HASHES[context['path']] == context['sha256']))
    event = next(e for e in profile['events'] if e['index'] == 253 and e['kind'] == 'L')
    residual = max(p['partition']['adjusted_distance_atr'] for p in paths)
    reclaims = [r for r in evidence['attribution']['late_ordinary_contacts']['reclaim_terminations'] if r['contact_index'] == 405]
    checks = dict(
        bounded_consumer_checks_passed=controls['all_checks_passed'],
        direct_reply_exact_preserved=case['exact_source_paragraph'] in source['exact_user_answer'],
        source_does_not_assert_zero_numeric_credit=case['all_numeric_strength_contributions_necessarily_zero'] is None,
        source_does_not_assign_whole_move_to_author_boundary=case['movement_wholly_assigned_to_author85211'] is False,
        native_ordinary_touch_is_still_present=event['role'] == 'touch' and event['confirms_level'] is True,
        boundary_is_actual_earlier_H=boundary['price'] == market['bars'][boundary['origin_index']]['high'],
        mirror_formed_before_disputed_contact=max(boundary['proof_indices']) <= boundary['known_index'] < 405,
        all_native_guards_replayed_only_before_contact=boundary['source_closed_count'] == 405 and boundary['verification_known_index'] == 404,
        native_next_close_cross_is_observed=observation['contact_close'] <= boundary['price'] < observation['next_close'] and observation['breakout_known_index'] == 406,
        positive_own_residual_is_retained=0 < residual < 2,
        residual_below_unchanged_native_minimum=abs(residual - 1.1553698104674264) < 1e-12,
        removal_is_episode_threshold_result_not_zeroing_all_geometry=evidence['Dec1_collateral']['trial'] == [] and residual > 0,
        prior_chopped_boundary_not_promoted_to_working=boundary['currently_chopped'] is True and boundary['working_selection_proved'] is False,
        primary_contexts_exact=all(c['text_verified'] and c['sha_verified'] for c in contexts),
        no_new_December_author_label=evidence['Dec1_collateral']['author_zero_credit_label'] is False,
    )
    report = dict(schema='late_December_contact_collateral_source_review_v1', all_checks_passed=all(checks.values()),
        checks=checks, source_hashes=HASHES, author_reply=source['exact_user_answer'],
        April_author_reply_separate=april_source['verbatim'], source_scope=case, primary_contexts=contexts,
        native_subject=dict(price=83774.3, origin_index=166, origin_date='2025-04-06', contact=event,
                            local_to_global_offset=152, historical_foreign_roles_unchanged=True),
        boundary=boundary, observed_cross=observation,
        relevant_OHLC=[dict(index=i, **market['bars'][i]) for i in [23, 128, 130, 404, 405, 406, 407]],
        before_episode=evidence['Dec1_collateral']['baseline'], after_episode=evidence['Dec1_collateral']['trial'],
        baseline_body_credit=[r for r in audit['origin_evidence']['body_strength_evidence'] if r['index'] == 405],
        after_body_credit=[r for r in evidence['body_evidence'] if r['index'] == 405],
        preserved_residual_ATR=residual, applied_endpoints=[p['evaluated_through_index'] for p in paths],
        observed_reclaim_terminations=reclaims,
        findings=[
            'The Dec1 native ordinary contact at the older83774.3 quote survives. Its author-described LP-tail role relative to another line is not erased or replaced.',
            'The new generic route selects86533.3, an actual Mar1High with an ordinary mirror contact Nov14,2024. It is known by Mar1close, independently before Dec1. The choice is algorithmic, not an author-assigned alternate level.',
            'Dec1 closes86244.1 and Dec2 closes91241.7. The existing close-near and next-cross observer selects the nearest proved crossing boundary. This is an engineering attribution hypothesis.',
            'The unchanged partition retains1.1553698104674264ATR of the local path. It is below the unchanged2ATR reaction minimum, so the old quality4 episode and its derived body weight1.3288811700039376 disappear. No zero numerical source label is inferred.',
            'No strict reclaim was reached within this contact scan. Generic H/L synthetic controls cover the reclaim stop and preservation of the earlier best; this real record does not claim a December reset.',
        ],
        limitations=[
            'The author explicitly rejected a single LP tail as sufficient working strength, but did not direct removal of every December numeric contribution or assign the whole expansion to86533.3.',
            'A currently chopped boundary can still exist. Its existence alone does not prove ownership of all later growth. Nearest qualifying mirror selection remains the trial hypothesis that requires collateral review.',
            'The primary KB treats close-near as one contextual premise and says subsequent continuation is unknown. It gives no new threshold or unconditional ownership rule.',
            'The preserved ordinary contact, native foreign roles, and separate foundation eligibility are not author approval of the reviewed working level.',
        ],
        recommendation='Keep this result as explicitly unlabelled collateral. Do not change the frozen causal gate or promote the trial solely because April is corrected. Assess all native changes in the full replay; retain the positive local residual in the explanation.')
    HASHES[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks['all_bound_sources_unchanged'] = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in HASHES.items())
    report['all_checks_passed'] = all(checks.values())
    (OUT / 'december_collateral_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], checks=len(checks), bindings=len(HASHES))))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
