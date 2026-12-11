"""Bind the new answer, check all audit identities and bounded negative controls.

Writes only this source_review directory. No engine or PN recalculation.
"""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import json
import evaluate as ev

OUT, T, ROOT = ev.OUT, ev.T, ev.ROOT
PREV = T / 'author_91227_rejection_20261123'
ANSWER = OUT.parent / 'author_answer.json'
PREFERENCES = OUT.parent / 'source_preferences_v44.json'
SOURCE = PREV / 'public_result/snapshot.json'
VERIFY = PREV / 'public_result/verification.json'
PACKET = PREV / 'new90422_source_review.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
INDEPENDENT = T / 'mirror_native_integration_20261023/author_independent_foundations.json'
SALIENCE = T / 'author_origin_salience_20261022/author_reply.json'
SEPARATED = T / 'separated_holding_rule_20261022/author_reply.json'
MIRROR = T / 'author_71805_mirror_20261023/author_reply.json'
MIRROR_GROUP = T / 'author_71805_mirror_20261023/group_supervision.json'
LATE = T / 'collateral_level_review_20261019/author_reply_104203.json'
STRONG = ROOT / '_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json'
LECTURE = ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md'


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    source, answer, history = ev.read(SOURCE), ev.read(ANSWER), ev.read(MARKET)
    target = next(r for r in source['selection_audit'] if r['price'] == answer['price']
                  and r['bsu_time'][:10] == answer['observed_bar_date'])
    profile = target['independent_strength']['profile']
    witness = target['origin_evidence']['separated_stopping_group']
    ordinary = [deepcopy(e) for e in profile['events'] if e.get('role') in ev.g.ORDINARY_ROLES and e.get('confirms_level') is True]
    core = [deepcopy(next(e for e in ordinary if e['index'] == i)) for i in witness['indices']]
    source_paths = [ANSWER, PREFERENCES, SOURCE, VERIFY, PACKET, MARKET, ev.HELPER, ev.h.FROZEN,
                    INDEPENDENT, SALIENCE, SEPARATED, MIRROR, MIRROR_GROUP, LATE, STRONG, LECTURE, Path(__file__)]
    foundations = ev.read(INDEPENDENT)
    source_paths += [ROOT / row['path'] for row in foundations['primary_passages']]
    bindings = {ev.rel(p): ev.sha(p) for p in source_paths}
    contract = {
        'schema': 'source_bound_reviewed_separated_limit_group_v1',
        'author_answer_id': answer['source_id'], 'author_answer_path': ev.rel(ANSWER),
        'author_verbatim': answer['verbatim'], 'author_answer_recorded_utc': answer['saved_utc'],
        'reviewed_market_as_of_ms': source['as_of_ms'], 'bar_duration_ms': 86400000,
        'source_snapshot': ev.rel(SOURCE), 'market_history_path': ev.rel(MARKET),
        'market_identity': {k: history['scope'][k] for k in ev.g.MARKET_KEYS},
        'reviewed_identity': {'bsu_time': target['bsu_time'], 'kind': profile['kind'], 'observed_wick_price': target['price']},
        'source_profile': {'structure': deepcopy(profile)}, 'source_group_witness': deepcopy(witness),
        'required_ordinary_contacts': core, 'reviewed_ordinary_contacts': ordinary,
        'formation_known_at_ms': max(ev.g.wick_identity(e)[0] for e in core) + 86400000,
        'scope': 'Working-selection disposition of the exact reviewed dated group, not denial of geometric existence.',
        'alias_policy': 'A representative price change is irrelevant when the same dated ordinary wicks '
            'and same explicit separated relation survive. Different genuine groups, including different '
            'mirrors sharing a contact, do not inherit a binary rejection. Missing former group evidence '
            'with the same core requires coverage reconciliation.',
        'all_five_contacts_are_required_for_identity': False,
        'five_contacts_role': 'Reviewed support inventory, retained for temporal/role deltas. The explicit '
            'formation pair identifies the group; dropping a later optional contact does not rename it.',
        'numeric_reaction_threshold_created': False, 'mandatory_single_strong_BSU_created': False,
        'runtime_blacklist': False,
        'material_new_support_caveat': 'Historical core identity is not lifelong exclusion. New independent '
            'formations or materially new later closed-bar support require separate scope reconciliation. '
            'Changed classification of bars already available at the reviewed market cutoff is not '
            'chronologically new evidence. This coverage gate does not decide support materiality.',
        'source_hashes': bindings,
    }
    save('group_contract.json', contract)
    current = ev.evaluate(SOURCE)
    save('public_evaluation.json', current)
    active_path = T / 'author_touch_entry_quality_20261120/confirmations_result/snapshot.json'
    active = ev.evaluate(active_path)
    save('active_evaluation.json', active)
    rows = {r['price']: r for r in source['selection_audit']}
    matches = [r for r in current['candidate_results'] if r['historical_group_match']]
    selected = [r['price'] for r in current['selected_historical_group_conflicts']]
    controls = []
    for price in [71805.2, 104203.9, 62216.4, 67300.1, 81787., 74900., 88560.1, 85211.1,
                  117896.7, 114710., 100688., 94000., 90597., 91227.7, 90374.4, 90341., 90337.9, 90542.2, 90589.8]:
        row = rows[price]
        result = ev.classify(row, contract)
        controls.append({'price': price, 'bsu_time': row['bsu_time'], 'kind': row['independent_strength']['profile']['kind'],
            'selected': row['decision'] == 'kept', 'confirmed_inflection': row['confirmed_inflection'],
            'PN_foundation': bool(row['origin_evidence'].get('confirmed_PN_research_route')),
            'mirror_pair': row['independent_strength']['profile'].get('mirror_pair'), 'coverage_result': result})
    tests = {}
    classify = lambda r: ev.classify(r, contract)
    def copy_target():
        return deepcopy(target)
    def p(r):
        return r['independent_strength']['profile']
    def w(r):
        return r['origin_evidence']['separated_stopping_group']
    tests['same_group_matches'] = classify(target)['historical_group_match']
    changed = copy_target(); changed['price'] = 90341.; p(changed)['price'] = 90341.
    tests['903xx_representative_cannot_rename_unchanged_group'] = classify(changed)['historical_group_match']
    tests['actual_90440_sibling_matches'] = classify(rows[90440.7])['historical_group_match']
    changed = copy_target(); changed['price'] += 5000; p(changed)['price'] += 5000
    tests['no_price_radius_identity'] = classify(changed)['historical_group_match']
    changed = copy_target()
    for e in p(changed)['events']:
        e['index'] += 1000
    w(changed)['indices'] = [i + 1000 for i in w(changed)['indices']]
    w(changed)['known_index'] += 1000
    tests['index_rebase_preserves_UTC_wick_identity'] = classify(changed)['historical_group_match']
    changed = copy_target(); changed['origin_evidence']['separated_stopping_group'] = None
    result = classify(changed)
    tests['missing_group_witness_requires_review'] = not result['historical_group_match'] and result['reviewed_group_evidence_unresolved']
    changed = copy_target(); w(changed)['independent_stopping_contexts_verified'] = False
    result = classify(changed)
    tests['unverified_group_witness_requires_review'] = not result['historical_group_match'] and result['reviewed_group_evidence_unresolved']
    changed = copy_target(); w(changed)['known_index'] = min(w(changed)['indices']) - 1
    result = classify(changed)
    tests['group_cannot_be_known_before_endpoints'] = not result['historical_group_match'] and result['reviewed_group_evidence_unresolved']
    changed = copy_target(); w(changed)['indices'] = [418, 99999]
    result = classify(changed)
    tests['changed_unproved_relation_fails_closed'] = not result['historical_group_match'] and result['reviewed_group_evidence_unresolved']
    changed = copy_target(); next(e for e in p(changed)['events'] if e['index'] == 433)['kind'] = 'L'
    tests['same_bar_other_wick_not_same_group'] = not classify(changed)['historical_group_match']
    changed = copy_target(); next(e for e in p(changed)['events'] if e['index'] == 418)['price'] += .01
    tests['observed_wick_not_rounded_for_identity'] = not classify(changed)['historical_group_match']
    changed = copy_target(); next(e for e in p(changed)['events'] if e['index'] == 418)['confirms_level'] = False
    tests['missing_ordinary_contact_not_fabricated'] = not classify(changed)['historical_group_match']
    changed = copy_target(); p(changed)['events'] = [e for e in p(changed)['events'] if e['index'] != 457]
    tests['optional_late_support_removal_does_not_rename_group'] = classify(changed)['historical_group_match']
    changed = copy_target(); w(changed)['indices'].append(457); w(changed)['known_index'] = 457
    tests['expanded_same_core_requires_material_support_review'] = classify(changed)['historical_group_match']
    changed = deepcopy(contract['market_identity']); changed['symbol'] = 'ETHUSDT'
    result = ev.classify(target, contract, current_market=changed)
    tests['different_instrument_does_not_inherit_label'] = not result['historical_group_match'] and not result['reviewed_group_evidence_unresolved']
    changed = deepcopy(rows[90542.2]); result = classify(changed)
    tests['real_overlapping_mirror_is_distinct_not_renamed_rejection'] = result['different_explicit_foundation'] and not result['historical_group_match'] and not result['reviewed_group_evidence_unresolved']
    tests['actual_903xx_independent_groups_not_price_blacklisted'] = all(not classify(rows[x])['historical_group_match'] and not classify(rows[x])['reviewed_group_evidence_unresolved'] for x in [90374.4, 90341., 90337.9])
    changed = copy_target()
    shifted_events = [deepcopy(e) for e in core]
    for n, e in enumerate(shifted_events):
        e['index'] = 10000 + n
        e['time'] = datetime.fromtimestamp((source['as_of_ms'] + (n + 1) * 86400000) / 1000, timezone.utc).isoformat()
    p(changed)['events'] = shifted_events
    w(changed)['indices'] = [e['index'] for e in shifted_events]
    w(changed)['known_index'] = shifted_events[-1]['index']
    result = classify(changed)
    tests['new_independent_dated_group_does_not_inherit_forever_rejection'] = not result['historical_group_match'] and not result['reviewed_group_evidence_unresolved']
    p(changed)['events'].extend(deepcopy(ordinary))
    result = classify(changed)
    tests['independent_new_witness_not_conflated_with_old_observations'] = result['different_explicit_foundation'] and not result['historical_group_match'] and not result['reviewed_group_evidence_unresolved']
    changed = copy_target(); p(changed)['events'].extend(shifted_events)
    delta = ev.g.support_delta(contract['source_profile'], {'structure': p(changed)}, reviewed_as_of_ms=source['as_of_ms'],
        current_as_of_ms=source['as_of_ms'] + 4 * 86400000, bar_duration_ms=86400000)
    tests['material_new_support_exposed_separately'] = classify(changed)['historical_group_match'] and len(delta['ordinary_contacts_on_bars_closed_only_after_reviewed_cutoff']) == 2 and not delta['materiality_inferred']
    changed = copy_target(); next(e for e in p(changed)['events'] if e['index'] == 418)['role'] = 'near_touch'
    delta = ev.g.support_delta(contract['source_profile'], {'structure': p(changed)}, reviewed_as_of_ms=source['as_of_ms'], current_as_of_ms=source['as_of_ms'], bar_duration_ms=86400000)
    tests['old_bar_role_change_is_not_new_chronological_support'] = len(delta['ordinary_wicks_with_changed_roles']) == 1 and not delta['ordinary_contacts_on_bars_closed_only_after_reviewed_cutoff']
    bad = deepcopy(contract); bad['source_hashes'][ev.rel(ANSWER)] = '0' * 64
    result = ev.evaluate(SOURCE, contract_override=bad)
    tests['invalid_author_source_fails_closed'] = result['evaluation_valid'] is False and result['pass'] is False
    bad = deepcopy(contract); bad['required_ordinary_contacts'][0]['price'] += .01
    result = ev.evaluate(SOURCE, contract_override=bad)
    tests['tampered_contract_core_fails_closed'] = result['evaluation_valid'] is False and result['pass'] is False
    bad = deepcopy(contract); bad['source_group_witness']['indices'] = [405, 433]
    result = ev.evaluate(SOURCE, contract_override=bad)
    tests['tampered_source_relation_fails_closed'] = result['evaluation_valid'] is False and result['pass'] is False
    market_controls = []
    for event in ordinary:
        bar = history['bars'][event['index']]
        market_controls.append({'global_index': event['index'], 'date_UTC': event['time'][:10], 'kind': event['kind'],
            'observed_wick': event['price'], 'OHLC': {k: bar[k] for k in ['open', 'high', 'low', 'close']},
            'matches_market': bar['high' if event['kind'] == 'H' else 'low'] == event['price']})
    checks = {
        'answer_is_direct_current_rejection': answer['verified_verbatim_chat'] is True and answer['working_selection'] is False,
        'source_relation_is_actual_418H_433H': witness['indices'] == [418, 433] and witness['kind'] == 'H',
        'all_five_reviewed_contacts_match_real_OHLC': len(market_controls) == 5 and all(r['matches_market'] for r in market_controls),
        'all687_current_profiles_evaluated': current['candidate_count'] == 687 and current['evaluation_valid'],
        'exact_two_representatives_match': sorted(r['price'] for r in matches) == [90422., 90440.7],
        'selected90422_is_semantic_FAIL': selected == [90422.] and current['pass'] is False,
        'active687_input_valid': active['candidate_count'] == 687 and active['evaluation_valid'],
        'accepted_conditional_and_distinct_controls_not_labeled': all(not r['coverage_result']['historical_group_match'] and not r['coverage_result']['reviewed_group_evidence_unresolved'] for r in controls),
        'no_mandatory_PN_or_inflection_supported_by_controls': all(not rows[p]['confirmed_inflection'] and not rows[p]['origin_evidence'].get('confirmed_PN_research_route') for p in [71805.2, 104203.9, 62216.4, 67300.1]),
        'all_negative_scope_tests_pass': all(tests.values()),
        'all_source_hashes_stable': not ev.valid_hashes(bindings),
    }
    lecture = LECTURE.read_text(encoding='utf-8-sig').splitlines()
    report = {'schema': 'author90422_source_and_group_scope_review_v1', 'all_checks_passed': all(checks.values()),
        'checks': checks, 'tests': tests, 'author_answer': answer, 'primary_OHLC': market_controls,
        'source_hashes': {**bindings, ev.rel(ev.CONTRACT): ev.sha(ev.CONTRACT), ev.rel(Path(ev.__file__)): ev.sha(Path(ev.__file__))},
        'accepted_and_distinct_controls': controls, 'same_group_candidates': matches,
        'overlapping_distinct_foundations': current['overlapping_distinct_foundations'],
        'primary_author_analogues': {'independent_foundations': foundations, 'salient_bar_or_group': ev.read(SALIENCE),
            'separated_confirmations_not_continuous': ev.read(SEPARATED), 'accepted71805_group': ev.read(MIRROR),
            'accepted104203_with_neighbor_caveat': ev.read(LATE),
            'limit_mirror_regions': [r for r in ev.read(STRONG)['levels'] if r['id'] in ['L03', 'L05']],
            'price_scope_caveat': 'L03/L05 author regions about62205/67293 are not new verbatim endorsements of computed62216.4/67300.1.'},
        'primary_KB_passages': [{'path': ev.rel(LECTURE), 'line': i, 'text': lecture[i-1]} for i in [577, 585, 593, 623, 637, 645, 651, 665]],
        'previous_source_scope': {'packet': ev.rel(PACKET),
            'Dec29_LOW86753_is_different': True, '90422_foreign_LP_on89243_is_not_own_level_disposition': True,
            '90597_and91227_rejections_not_transferred_by_distance': True},
        'semantic_outcomes': {'public_pass': current['pass'], 'public_conflicts': selected, 'active_pass': active['pass'],
            'active_conflicts': [r['price'] for r in active['selected_historical_group_conflicts']]},
        'recommendation': 'Require this source-bound coverage evaluator alongside previous gates. Fix the general '
            'quality consumer separately. No group IDs or exact prices should become production exclusion rules.',
        'scope_caveat': contract['material_new_support_caveat'],
        'not_authorized_inferences': ['Universal minimum ATR reaction', 'Mandatory single strong BSU or PN',
            'All ordinary groups are weak', 'All903xx or905xx share the label', 'Every future group is rejected forever'],
        'runtime_changed': False, 'candidate_changed': False, 'active_promoted': False,
        'engine_runs': 0, 'PN_runs': 0, 'algorithm_quality_improved_claimed': False}
    save('report.json', report)
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'checks': len(checks), 'tests': len(tests),
        'failed': [k for k, v in {**checks, **tests}.items() if not v], 'matched_prices': current['matched_prices'],
        'public_conflicts': selected, 'active_pass': active['pass']}))


if __name__ == '__main__':
    main()
