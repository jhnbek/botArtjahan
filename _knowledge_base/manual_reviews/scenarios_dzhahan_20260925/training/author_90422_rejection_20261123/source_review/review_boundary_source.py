"""Read-only dated-group comparison for the proposed upper channel witness."""
import json
from pathlib import Path
import evaluate as ev

OUT, T, ROOT = ev.OUT, ev.T, ev.ROOT
CURRENT = T / 'author_91227_rejection_20261123/public_result/snapshot.json'
OLD = T / 'native_start_priority_20261120/public_result/snapshot.json'
ANSWER = T / 'author_90597_rejection_20261120/author_answer.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def ordinary(row):
    return [e for e in row['independent_strength']['profile']['events']
            if e.get('role') in ev.g.ORDINARY_ROLES and e.get('confirms_level') is True]


def describe(row, history):
    events = ordinary(row)
    p = row['independent_strength']['profile']
    return {'price': row['price'], 'origin_index': row['bsu_index'], 'origin_time': row['bsu_time'],
        'decision': row['decision'], 'reasons': row['reasons'], 'ordinary': events,
        'mirror_pair': p.get('mirror_pair'),
        'separated_group': row['origin_evidence'].get('separated_stopping_group'),
        'native_own_reactions': row['origin_evidence']['own_reactions'],
        'native_score': row['strength_score'],
        'physical_wicks_verified': all(history['bars'][e['index']]['open_time_ms'] == ev.g.wick_identity(e)[0]
            and history['bars'][e['index']]['high' if e['kind'] == 'H' else 'low'] == e['price'] for e in events)}


def main():
    current, old, answer, history = [ev.read(p) for p in [CURRENT, OLD, ANSWER, MARKET]]
    rows = {r['price']: r for r in current['selection_audit']}
    rejected = next(r for r in old['selection_audit'] if r['price'] == answer['price'])
    upper = rows[90542.2]
    source_profile = rejected['independent_strength']['profile']
    upper_profile = upper['independent_strength']['profile']
    pair = source_profile['mirror_pair']
    core = [e for e in ordinary(rejected) if e['index'] in pair]
    mirror_comparison = ev.g.compare_reviewed_group({'structure': source_profile}, {'structure': upper_profile},
        ev.read(ev.CONTRACT)['market_identity'], required_contacts=core)
    a = {ev.g.wick_identity(e) for e in ordinary(rejected)}
    b = {ev.g.wick_identity(e) for e in ordinary(upper)}
    author_named = [e for e in ordinary(rejected) if e['index'] in [417, 426, 463]]
    native = upper['origin_evidence']['own_reactions'][0]
    native_old = rejected['origin_evidence']['own_reactions'][0]
    descriptions = {'source_rejected90597': describe(rejected, history),
                    'current_upper90542': describe(upper, history),
                    'current_rejected90597': describe(rows[90597.], history),
                    'current_lower86542': describe(rows[86542.2], history)}
    checks = {
        'direct_author_answer_bound': answer['verified_verbatim_chat'] is True and answer['working_selection'] is False,
        'all_observed_wicks_match_market': all(x['physical_wicks_verified'] for x in descriptions.values()),
        'different_explicit_mirror_pairs': source_profile['mirror_pair'] == [417, 439] and upper_profile['mirror_pair'] == [418, 439],
        '90597_rejected_group_core_not_found_in_upper': not mirror_comparison['historical_group_match'] and not mirror_comparison['all_source_core_wicks_present'],
        'all_three_author_named_H_absent_from_upper_ordinary': all(ev.g.wick_identity(e) not in b for e in author_named),
        'same_group_not_inferred_from_three_shared_contacts': len(a & b) == 3 and a != b,
        'current_upper_episode_distinct_from_rejected_origin_episode': native['best']['index'] == 456
            and native['end_index'] == 460 and native_old['best']['index'] == 463 and native_old['end_index'] == 466,
        'upper_episode_does_not_contain_subject433': not native['index'] <= 433 <= native['end_index'],
        'upper_proof_known_before_rejected90597_origin': native['best']['known_index'] == 460 < 463,
        'native_upper_evidence_not_newly_invented': upper['origin_evidence']['own_reactions'] == next(r for r in old['selection_audit'] if r['price'] == upper['price'])['origin_evidence']['own_reactions'],
        'current_upper_not_misrepresented_as_selected': upper['decision'] == 'rejected' and upper['reasons'] == ['same_area_qualified_origin'],
    }
    paths = [CURRENT, OLD, ANSWER, MARKET, ev.h.FROZEN, ev.CONTRACT, Path(__file__)]
    report = {'schema': 'boundary90542_vs_author90597_dated_source_review_v1', 'all_checks_passed': all(checks.values()),
        'checks': checks, 'author_answer': answer, 'profiles': descriptions,
        'source_mirror_comparison': mirror_comparison,
        'shared_observed_wicks': sorted(a & b), 'source_only_wicks': sorted(a - b), 'upper_only_wicks': sorted(b - a),
        'author_named_H_contacts': author_named,
        'conclusion': 'No dated-group evidence supports transferring the90597 author rejection to90542.2. '
            'The groups have different ordinary High endpoints and explicit mirrors; shared late contacts are not identity.',
        'boundary_status': 'Computed pre-channel eligible comparison witness, not an author-approved or currently selected working level.',
        'quality_scope': 'An independent native Jan21-Jan25 episode exists in both saved versions. It permits a '
            'bounded current-quality hypothesis, not a causal claim that it caused the Dec29 reversal or that '
            'the author endorsed this upper price. Full integrated selector must retain this distinction.',
        'semantic_source_risk': 'No exact source-identity contradiction found. Native eligibility alone does not establish '
            'human approval; do not describe this computed boundary as a confirmed author level.',
        'no_new_author_labels': True, 'runtime_changes': False, 'engine_runs': 0, 'PN_runs': 0,
        'source_hashes': {ev.rel(p): ev.sha(p) for p in paths}}
    checks['source_hashes_stable'] = not ev.valid_hashes(report['source_hashes'])
    report['all_checks_passed'] = all(checks.values())
    (OUT / 'boundary_source_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'checks': checks, 'same_group': mirror_comparison['historical_group_match']}))


if __name__ == '__main__':
    main()
