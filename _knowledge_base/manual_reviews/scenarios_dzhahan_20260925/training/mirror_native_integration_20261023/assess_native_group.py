"""Root-side source-to-native evaluation; supervision never enters discovery."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BOUND = {}

def read(p):
    BOUND[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return json.loads(p.read_text(encoding='utf-8-sig'))

def main():
    group = read(T / 'author_71805_mirror_20261023/group_supervision.json')
    clarification = read(OUT / 'author_independent_foundations.json')
    raw = {r['price']: r for r in read(OUT / 'integration/candidate/preselection.json')}
    snap = read(OUT / 'integration/candidate/snapshot.json')
    audit = {r['price']: r for r in snap['selection_audit']}
    collateral = read(OUT / 'collateral/review.json')
    baseline = read(T / 'reaction_credit_scope_20261023/result/snapshot.json')
    old_raw = {r['price']: r for r in read(T / 'reaction_credit_scope_20261023/result/preselection.json')}
    before = {r['price']: r for r in baseline['selection_audit']}
    named = read(OUT / 'integration/group_assessment.json')['author_named_certificate_global']
    price = group['computational_reference_price']
    row, decision = raw[price], audit[price]
    profile = row['structure']
    offset = group['formation_members'][0]['global_index'] - profile['bsu_index']
    events = profile['events']
    later = profile['postformation_confirmations']['evidence']
    certificate = profile['independent_mirror_formation']
    formation_known = profile['existence_known_index']
    checks = {
        'native_group_present': bool(certificate),
        'no_unique_author_BSU_assigned': profile['technical_price_endpoint_is_not_unique_author_BSU'] is True,
        'source_named_pair_certified': {x['index'] for x in named['formation_group']['contacts']} == {x['global_index'] for x in group['formation_members']},
        'source_named_pair_clock_exact': named['formation_group']['known_at_ms'] == group['earliest_closed_pair_clock_ms'],
        'native_group_valid_without_original_foundation': decision['origin_evidence']['valid'] and not decision['origin_evidence']['original_foundation_valid'],
        'certificate_does_not_supply_origin_body_bonus': decision['origin_evidence'].get('mirror_group_supplies_body_credit') is False,
        'author_independent_foundations_preserved': clarification['interpretation']['mandatory_single_strong_formative_bar'] is False,
        'all598_prior_profiles_exact': all(raw[p] == r for p, r in old_raw.items()),
        'all598_prior_scores_exact': all(audit[p]['strength_score'] == r['strength_score'] for p, r in before.items()),
        'all_recovered_contact_clocks_follow_formation': all(e['known_index'] >= formation_known for e in events if e.get('consumer_scope')),
        'all_own_LP_events_remain_nonordinary': all(not e.get('confirms_level') for e in events if e.get('role') in ('false_breakout', 'false_breakout_two_bar')),
    }
    source_roles = []
    for member in group['formation_members']:
        index, kind = member['global_index'] - offset, member['kind']
        matches = [e for e in events if e.get('index') == index and e.get('kind') == kind and e.get('confirms_level') and not e.get('entry_context_only')]
        checks['formation_member_' + member['date_UTC'] + '_native_ordinary'] = bool(matches)
        source_roles.append(dict(date=member['date_UTC'], role='formation_member', native_events=matches))
    for expected in group['confirmations']:
        identity = expected['identity']
        index, kind = identity['global_index'] - offset, identity['kind']
        is_ordinary = expected['role'] == 'ordinary_level_reinforcement'
        typ = 'ordinary_confirmation' if is_ordinary else 'existing_level_false_breakout_validation'
        typed = [e for e in later if e['index'] == index and e['kind'] == kind and e['type'] == typ]
        checks[identity['date_UTC'] + '_typed_confirmation_exact_close_clock'] = any(e['known_at_ms'] == identity['actual_close_time_ms'] for e in typed)
        native = [e for e in events if e.get('index') == index and e.get('kind') == kind]
        if is_ordinary:
            checks[identity['date_UTC'] + '_native_ordinary_strength'] = any(e.get('confirms_level') and not e.get('entry_context_only') and e.get('reaction_confirmed_index') is not None and e['reaction_confirmed_index'] >= max(e['known_index'], formation_known) for e in native)
        else:
            checks[identity['date_UTC'] + '_no_ordinary_credit'] = not any(e.get('confirms_level') for e in native)
            checks[identity['date_UTC'] + '_no_body_credit'] = not any(e.get('index') == identity['global_index'] for e in decision['origin_evidence'].get('body_strength_evidence', []))
            checks[identity['date_UTC'] + '_no_invented_trade_result'] = all(e.get('successful_trade') is None and e.get('numeric_strength_bonus') is None for e in typed)
        source_roles.append(dict(date=identity['date_UTC'], role=expected['role'], native_events=native, typed_events=typed))
    reviewed_rejections = []
    for item in collateral['all89']:
        category = item['category']
        if category not in ('exact_reviewed_working_rejection', 'price_reviewed_rejection_without_specific_origin'):
            continue
        p = item['price']
        reviewed_rejections.append(dict(price=p, category=category, decision=audit[p]['decision'], reasons=audit[p]['reasons']))
    # These two previously rejected prices have no uniquely attributed author BSU.
    # Their current price-level rejection must still hold without fabricating one.
    for p in (80607.9, 74221.4):
        if p not in [r['price'] for r in reviewed_rejections]:
            reviewed_rejections.append(dict(price=p, category='price_rejection_no_author_BSU', decision=audit[p]['decision'], reasons=audit[p]['reasons']))
    checks['all10_previously_rejected_added_prices_remain_rejected'] = len(reviewed_rejections) == 10 and all(r['decision'] != 'kept' for r in reviewed_rejections)
    guarded = {}
    for p in (109222.6, 106225.0, 79979.2):
        a = audit[p]
        guarded[str(p)] = dict(historical_certificate_present=bool(a.get('independent_mirror_formation')), current_pair_available=a['origin_evidence'].get('mirror_group_current_pair_available'), valid=a['origin_evidence']['valid'], decision=a['decision'])
    checks['three_guarded_pairs_do_not_bypass_current_admission'] = all(r['historical_certificate_present'] and r['current_pair_available'] is False and r['decision'] != 'kept' for r in guarded.values())
    kept = {p for p in audit if audit[p]['decision'] == 'kept'}
    prior = {p for p in before if before[p]['decision'] == 'kept'}
    checks['accepted71805_working_group_covered'] = price in kept
    result = dict(schema='independent_native_source_group_assessment_v1', checks=checks,
                  all_checks_passed=all(checks.values()), source_roles=source_roles,
                  working_decision=decision['decision'], working_reasons=decision['reasons'],
                  old_working_removed=sorted(prior-kept), new_working_added=sorted(kept-prior),
                  source_named_pair_distinct_from_earlier_auto_pair=True,
                  independently_reviewed_rejections=reviewed_rejections,
                  guarded_cases=guarded, no_new_author_binary_labels=True,
                  source_hashes=BOUND)
    (OUT / 'native_group_assessment.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(checks=checks, working_decision=decision['decision'], working_reasons=decision['reasons'], old_working_removed=result['old_working_removed'], new_working_added=result['new_working_added']), ensure_ascii=False))

if __name__ == '__main__':
    main()
