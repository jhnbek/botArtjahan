"""Bind the author's new rejection to reviewed OHLC group, then validate coverage.

All writes stay in source_review. No selector, PN, runtime or active-state change.
"""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path

import evaluate as ev

OUT, T, ROOT = ev.OUT, ev.T, ev.ROOT
PREV = T / 'group_native_admission_20261120'
ANSWER = OUT.parent / 'author_answer.json'
SOURCE = PREV / 'public_result/snapshot.json'
VERIFY = PREV / 'public_result/verification.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
INDEPENDENT = T / 'mirror_native_integration_20261023/author_independent_foundations.json'
MIRROR = T / 'author_71805_mirror_20261023/author_reply.json'
MIRROR_GROUP = T / 'author_71805_mirror_20261023/group_supervision.json'
LATE = T / 'collateral_level_review_20261019/author_reply_104203.json'
STRONG = ROOT / '_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json'
PACKET = PREV / 'foundation_review/new91227/review.json'
LECTURE = ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md'


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    source, answer, history = ev.read(SOURCE), ev.read(ANSWER), ev.read(MARKET)
    target = next(r for r in source['selection_audit'] if r['price'] == answer['price']
                  and r['bsu_time'][:10] == answer['observed_bar_date'])
    profile = target['independent_strength']['profile']
    pair = profile['mirror_pair']
    core = [deepcopy(next(e for e in profile['events'] if e['index'] == i and e.get('confirms_level')))
            for i in pair]
    source_paths = [ANSWER, SOURCE, VERIFY, MARKET, ev.HELPER, INDEPENDENT, MIRROR, MIRROR_GROUP, LATE,
                    STRONG, PACKET, LECTURE, Path(__file__)]
    foundations = ev.read(INDEPENDENT)
    source_paths += [ROOT / row['path'] for row in foundations['primary_passages']]
    bindings = {ev.rel(p): ev.sha(p) for p in source_paths}
    contract = {
        'schema': 'source_bound_reviewed_ordinary_mirror_group_v1',
        'author_answer_id': answer['source_id'], 'author_answer_path': ev.rel(ANSWER),
        'author_verbatim': answer['verbatim'], 'reviewed_market_as_of_ms': source['as_of_ms'],
        'author_answer_recorded_utc': answer['saved_utc'], 'bar_duration_ms': 86400000,
        'source_snapshot': ev.rel(SOURCE), 'market_history_path': ev.rel(MARKET),
        'market_identity': {k: history['scope'][k] for k in ev.g.MARKET_KEYS},
        'reviewed_identity': {'bsu_time': target['bsu_time'], 'kind': profile['kind'],
                              'observed_wick_price': target['price']},
        'required_ordinary_contacts': core, 'source_profile': {'structure': deepcopy(profile)},
        'formation_known_at_ms': max(history['bars'][i]['open_time_ms'] for i in pair) + 86400000,
        'late_evidence': [deepcopy(e) for e in profile['events'] if e.get('confirms_level') and e['index'] not in pair],
        'scope': 'Working-selection review of this dated group, not denial of geometric existence.',
        'alias_policy': 'Same observed formation wicks and same explicit mirror require reconciliation with this answer '
            'even if another member supplies the representative price. No fresh binary price label is inferred.',
        'late_458_required_for_identity': False, 'numeric_reaction_threshold_created': False,
        'mandatory_single_strong_BSU_created': False, 'runtime_blacklist': False,
        'material_new_support_caveat': 'Not a lifelong exclusion: independently new formation or material later support '
            'requires a new scope assessment. Old-bar reclassification alone is not later market evidence.',
        'source_hashes': bindings,
    }
    save('group_contract.json', contract)
    current = ev.evaluate(SOURCE)
    save('public_evaluation.json', current)
    active_path = T / 'author_touch_entry_quality_20261120/confirmations_result/snapshot.json'
    active = ev.evaluate(active_path)
    save('active_evaluation.json', active)
    matches = [r for r in current['candidate_results'] if r.get('historical_group_match')]
    selected = [r['price'] for r in current['selected_historical_group_conflicts']]
    rows = {r['price']: r for r in source['selection_audit']}
    controls = []
    for price in (71805.2, 104203.9, 62216.4, 67300.1, 81787., 74900., 88560.1, 85211.1,
                  117896.7, 114710., 94000.):
        row = rows[price]
        controls.append({'price': price, 'selected': row['decision'] == 'kept',
            'confirmed_inflection': row['confirmed_inflection'],
            'PN_foundation': bool(row['origin_evidence'].get('confirmed_PN_research_route')),
            'matches_rejected_group': ev.classify(row['independent_strength']['profile'], contract)['historical_group_match'],
            'mirror_pair': row['independent_strength']['profile'].get('mirror_pair')})
    tests = {}
    classify = lambda p: ev.classify(p, contract)
    tests['same_group_matches'] = classify(profile)['historical_group_match']
    changed = deepcopy(profile); changed['price'] += 4000
    tests['representative_price_does_not_define_group'] = classify(changed)['historical_group_match']
    shifted = deepcopy(profile)
    for e in shifted['events']:
        e['index'] += 1000
    shifted['mirror_pair'] = [i + 1000 for i in shifted['mirror_pair']]
    tests['index_rebase_preserves_dated_identity'] = classify(shifted)['historical_group_match']
    changed = deepcopy(profile); changed['mirror_pair'] = None
    result = classify(changed)
    tests['missing_mirror_is_unresolved_not_passed'] = not result['historical_group_match'] and result['reviewed_core_present_with_unresolved_or_changed_mirror']
    changed = deepcopy(profile); changed['mirror_pair'] = [441, 446]
    result = classify(changed)
    tests['changed_mirror_with_old_core_requires_scope_review'] = not result['historical_group_match'] and result['reviewed_core_present_with_unresolved_or_changed_mirror']
    changed = deepcopy(profile); next(e for e in changed['events'] if e['index'] == pair[0])['kind'] = 'H'
    tests['other_wick_of_same_bar_is_not_same_group'] = not classify(changed)['historical_group_match']
    changed = deepcopy(profile); next(e for e in changed['events'] if e['index'] == pair[0])['price'] += .01
    tests['changed_observed_price_is_not_silently_rounded'] = not classify(changed)['historical_group_match']
    changed = deepcopy(profile); next(e for e in changed['events'] if e['index'] == pair[0])['confirms_level'] = False
    tests['missing_ordinary_core_not_fabricated'] = not classify(changed)['historical_group_match']
    changed = deepcopy(profile); changed['events'] = [e for e in changed['events'] if e['index'] in [441, 446]]; changed['mirror_pair'] = [441, 446]
    result = classify(changed)
    tests['different_independent_formation_does_not_inherit_rejection'] = not result['historical_group_match'] and not result['reviewed_core_present_with_unresolved_or_changed_mirror']
    changed = deepcopy(contract['market_identity']); changed['symbol'] = 'ETHUSDT'
    tests['different_instrument_not_same_group'] = not ev.classify(profile, contract, current_market=changed)['historical_group_match']
    changed = deepcopy(profile)
    later = deepcopy(core[0]); later['index'] = 9999
    later['time'] = datetime.fromtimestamp((source['as_of_ms'] + 86400000) / 1000, timezone.utc).isoformat()
    changed['events'].append(later)
    delta = ev.g.support_delta(contract['source_profile'], {'structure': changed},
        reviewed_as_of_ms=source['as_of_ms'], current_as_of_ms=source['as_of_ms'] + 3 * 86400000, bar_duration_ms=86400000)
    tests['new_support_exposed_not_erased_by_historical_match'] = classify(changed)['historical_group_match'] and len(delta['ordinary_contacts_on_bars_closed_only_after_reviewed_cutoff']) == 1 and delta['materiality_inferred'] is False
    bad = deepcopy(contract); bad['source_hashes'][ev.rel(ANSWER)] = '0' * 64
    result = ev.evaluate(SOURCE, contract_override=bad)
    tests['invalid_author_source_fails_closed'] = result['evaluation_valid'] is False and result['pass'] is False
    bad = deepcopy(contract); bad['required_ordinary_contacts'][0]['price'] += .01
    result = ev.evaluate(SOURCE, contract_override=bad)
    tests['tampered_contract_core_fails_closed'] = result['evaluation_valid'] is False and result['pass'] is False
    author_controls = {
        '71805_explicit_group_without_single_BSU': ev.read(MIRROR),
        'general_independent_foundations': foundations,
        '104203_late_confirmations_permitted_with_caveat': ev.read(LATE),
        'historical_limit_and_mirror_groups': [r for r in ev.read(STRONG)['levels'] if r['id'] in ['L03', 'L05']],
        'mapping_caveat': 'L03 and L05 are author regions about 62205 and 67293. Current 62216.4 and 67300.1 '
            'are computational representatives retained by prior catalog checks, not new exact-price endorsements.'}
    market_controls = []
    for e in core + contract['late_evidence']:
        bar = history['bars'][e['index']]
        market_controls.append({'global_index': e['index'], 'date_UTC': e['time'][:10], 'kind': e['kind'],
            'observed_wick': e['price'], 'OHLC': {k: bar[k] for k in ('open', 'high', 'low', 'close')},
            'matches_market': bar['high' if e['kind'] == 'H' else 'low'] == e['price']})
    lines = LECTURE.read_text(encoding='utf-8-sig').splitlines()
    checks = {
        'author_answer_source_is_direct_and_current': answer['verified_verbatim_chat'] is True and not answer['working_selection'],
        'contract_from_explicit_source_mirror391_403': pair == [391, 403],
        'source_core_and_late_contacts_match_real_OHLC': all(r['matches_market'] for r in market_controls),
        'all687_audit_profiles_checked': current['candidate_count'] == 687 and current['evaluation_valid'],
        'three_current_representatives_matched': sorted(r['price'] for r in matches) == [91180., 91227.7, 91254.5],
        'current_selected_group_is_semantic_FAIL': selected == [91227.7] and current['pass'] is False,
        'active_input_valid': active['evaluation_valid'],
        'accepted_and_conditional_controls_not_labeled_by_group': all(not r['matches_rejected_group'] for r in controls),
        'no_PN_inflection_requirement_justified_by_controls': all(not rows[p]['confirmed_inflection'] and not rows[p]['origin_evidence'].get('confirmed_PN_research_route') for p in [71805.2, 104203.9, 62216.4, 67300.1]),
        'all_negative_and_scope_tests_pass': all(tests.values()),
        'all_source_hashes_stable': not ev.valid_hashes(bindings),
    }
    report = {'schema': 'author91227_source_and_group_scope_review_v1', 'all_checks_passed': all(checks.values()),
        'checks': checks, 'tests': tests, 'source_hashes': {**bindings, ev.rel(ev.CONTRACT): ev.sha(ev.CONTRACT), ev.rel(Path(ev.__file__)): ev.sha(Path(ev.__file__))},
        'author_answer': answer, 'primary_OHLC': market_controls, 'accepted_controls': controls,
        'primary_author_analogues': author_controls,
        'primary_KB_passages': [{'path': ev.rel(LECTURE), 'line': i, 'text': lines[i-1]} for i in [577, 585, 593, 623, 637, 645, 651, 665]],
        'same_group_candidates': matches,
        'semantic_outcomes': {'public_pass': current['pass'], 'public_conflicts': selected,
            'active_pass': active['pass'], 'active_conflicts': [r['price'] for r in active['selected_historical_group_conflicts']]},
        'recommendation': 'Add this required coverage evaluator beside existing gates. Fix the general working-quality '
            'consumer separately; do not implement this group identity or these prices as an engine exclusion rule.',
        'not_authorized_inferences': ['Every mirror without a strong BSU is weak', 'Every group must have a PN bar',
            'New universal ATR/percent reaction threshold', 'No mathematical existence of this mirror',
            'Fresh independent formations inherit this rejection forever', 'Late January decline fully belongs to this line'],
        'scope_caveat': contract['material_new_support_caveat'],
        'runtime_changed': False, 'candidate_changed': False, 'active_promoted': False,
        'engine_runs': 0, 'PN_runs': 0, 'algorithm_quality_improved_claimed': False}
    save('report.json', report)
    print(json.dumps({'checks_pass': report['all_checks_passed'], 'checks': len(checks), 'tests': len(tests),
                      'failed': [k for k, v in {**checks, **tests}.items() if not v],
                      'public_conflicts': selected, 'active_pass': active['pass']}))


if __name__ == '__main__':
    main()
