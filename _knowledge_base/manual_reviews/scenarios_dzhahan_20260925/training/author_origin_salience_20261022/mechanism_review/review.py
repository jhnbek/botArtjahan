"""Read saved 598-origin audit; enumerate salience hypotheses without replay."""
from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
T = HERE.parent.parent
BASE = T / 'native_breakout_attribution_20261021'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    paths = [BASE / 'result/snapshot.json', BASE / 'result/preselection.json',
             HERE.parent / 'source_preferences_v29.json', HERE.parent / 'author_reply.json',
             BASE / 'candidate/engine/level_selection.py',
             BASE / 'candidate/engine/level_evidence_strength.py',
             T / 'level_causal_lineage_20261014/own_mirror_foundation.py', Path(__file__)]
    snapshot, raw, prefs, reply = [read(p) for p in paths[:4]]
    market_path = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market = read(market_path)
    bars = market['bars'][:snapshot['closed_D1_count']]
    paths.append(market_path)
    rows = snapshot['selection_audit']
    raw_by_price = {r['price']: r for r in raw}
    offsets = {r['bsu_index'] - raw_by_price[r['price']]['bsu_index'] for r in rows}
    assert len(rows) == len(raw) == len(raw_by_price) == 598 and len(offsets) == 1
    offset = offsets.pop()
    source_contexts = {}
    for key in ('origin_quality', 'history'):
        context = prefs['primary_contexts'][key]
        p = ROOT / context['path']
        assert sha(p) == context['sha256']
        lines = p.read_text(encoding='utf-8').splitlines()
        source_contexts[key] = {**context, 'excerpt': '\n'.join(
            lines[context['line_start'] - 1:context['line_end']])}
        paths.append(p)
    before = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}

    def labels(row, kind):
        found = []
        for key, values in prefs.items():
            if not isinstance(values, list):
                continue
            if key.startswith('author_') or key == 'selection_overrides':
                for j, value in enumerate(values):
                    if value.get('price') != row['price']:
                        continue
                    if value.get('bsu_date') and value['bsu_date'] != row['bsu_time'][:10]:
                        continue
                    if value.get('wick') and value['wick'].upper()[0] != kind:
                        continue
                    found.append({'pointer': f'/{key}/{j}', 'record': value})
        for j, pair in enumerate(prefs['preferences']):
            for side in ('preferred', 'disfavored'):
                item = pair.get(side, {})
                if item.get('reference_price') == row['price']:
                    # Keep the source status/scope. A disfavored pair is not a unary ban.
                    found.append({'pointer': f'/preferences/{j}/{side}',
                                  'pair_id': pair['id'], 'pair_status': pair.get('status'),
                                  'pair_side': side, 'record': item})
        return found

    records = []
    for row in rows:
        evidence = row['origin_evidence']
        source = raw_by_price[row['price']]
        witness = evidence.get('own_mirror_witness') or {}
        origin_bar = bars[row['bsu_index']]
        kinds = [kind for kind, field in (('H', 'high'), ('L', 'low'))
                 if origin_bar[field] == row['price']]
        assert len(kinds) == 1
        kind = kinds[0]
        holds = []
        for context in row['stopping_contacts']:
            indices = context.get('hold_indices', [])
            known = context.get('known_index')
            if (context.get('basis') == 'clean_hold' and len(set(indices)) >= 2
                    and isinstance(known, int) and max(indices) <= known < len(bars)):
                value = {'indices': sorted(indices), 'kind': context['kind'], 'known_index': known}
                if value not in holds:
                    holds.append(value)
        mirror_only = bool(evidence.get('own_mirror_research_route')
                           and not evidence.get('original_foundation_valid')
                           and not evidence.get('confirmed_PN_research_route'))
        independent = bool(row.get('confirmed_inflection')
                           or row.get('own_current_leg_evidence')
                           or row.get('own_channel_origin_evidence')
                           or row.get('independent_held_limit_basis')
                           or evidence.get('original_foundation_valid')
                           or evidence.get('confirmed_PN_research_route'))
        candidate = mirror_only and not independent and not holds
        pre_role = row.get('origin_evidence_before_current_leg') or row.get('origin_evidence_before_channel_role')
        records.append({
            'price': row['price'], 'origin_index': row['bsu_index'], 'origin_time': row['bsu_time'],
            'kind': kind, 'baseline_decision': row['decision'], 'baseline_reasons': row['reasons'],
            'baseline_score': row['strength_score'], 'mirror_only_final': mirror_only,
            'pre_role_was_mirror_only': bool(pre_role and pre_role.get('own_mirror_research_route')),
            'protected_independent_native_basis': independent,
            'native_clean_hold_groups': holds, 'candidate_guard_matches': candidate,
            'original_foundation_valid': evidence.get('original_foundation_valid'),
            'confirmed_PN_route': evidence.get('confirmed_PN_research_route'),
            'PN_known_index': evidence.get('PN_route_known_index'),
            'confirmed_inflection': row['confirmed_inflection'],
            'raw_inflection_check': source.get('inflection_check'),
            'own_current_leg_evidence': row.get('own_current_leg_evidence'),
            'own_channel_origin_evidence': row.get('own_channel_origin_evidence'),
            'dense_group': evidence.get('dense_group'),
            'independent_held_limit_basis': row.get('independent_held_limit_basis'),
            'mirror_witness_indices': witness.get('indices'),
            'mirror_known_index': witness.get('known_index'),
            'reaction_episodes': [{'index': e['best']['index'], 'known_index': e['best']['known_index'],
                                   'basis': e['best']['stopping_context']['basis']}
                                  for e in row['reaction_episodes']],
            'registered_author_evidence': labels(row, kind),
        })

    by_price = {r['price']: r for r in records}
    matched = [r for r in records if r['candidate_guard_matches']]
    selected = [r for r in matched if r['baseline_decision'] == 'kept']
    mirror_selected = [r for r in records if r['mirror_only_final'] and r['baseline_decision'] == 'kept']
    assert all(sha(ROOT / p) == digest for p, digest in before.items())
    checks = {
        'saved_raw_and_audit_598_exact_identity_and_single_offset': len(records) == 598 and offset == 152,
        'source_files_unchanged': all(sha(ROOT / p) == digest for p, digest in before.items()),
        '88539_matches_without_editing_raw_or_score': by_price[88539.9]['candidate_guard_matches'],
        '107432_final_own_role_protected_despite_pre_role_mirror': not by_price[107432.6]['candidate_guard_matches'] and by_price[107432.6]['pre_role_was_mirror_only'],
        '97963_confirmed_inflection_and_own_origin_preserved': not by_price[97963.2]['candidate_guard_matches'] and by_price[97963.2]['confirmed_inflection'],
        '117896_PN_route_preserved': not by_price[117896.7]['candidate_guard_matches'] and by_price[117896.7]['confirmed_PN_route'],
        '90025_own_dense_group_preserved': not by_price[90025.0]['candidate_guard_matches'] and bool(by_price[90025.0]['dense_group']),
        '104203_nonPN_mirror_confirmation_with_clean_hold_preserved': not by_price[104203.9]['candidate_guard_matches'] and bool(by_price[104203.9]['native_clean_hold_groups']),
        '114710_independent_held_basis_preserved': not by_price[114710.0]['candidate_guard_matches'] and bool(by_price[114710.0]['independent_held_limit_basis']),
        'selected_matching_prices_observed_not_a_postfilter_result': sorted(r['price'] for r in selected) == [64137.1, 67307.3, 83774.3, 88539.9],
    }
    report = {
        'schema': 'saved_origin_salience_scope_review_v1', 'checks': checks,
        'all_checks_passed': all(checks.values()), 'source_hashes': before,
        'summary': {'raw_count': len(records), 'baseline_working_count': sum(r['baseline_decision'] == 'kept' for r in records),
                    'mirror_only_count': sum(r['mirror_only_final'] for r in records),
                    'mirror_only_working_count': len(mirror_selected), 'candidate_guard_count': len(matched),
                    'candidate_guard_working_prices': [r['price'] for r in selected],
                    'known_negative_matching_working_prices': [83774.3, 88539.9],
                    'unassessed_matching_working_prices': [67307.3, 64137.1]},
        'proposed_scope': {
            'predicate': 'final own-mirror-only admission AND no independently validated native own foundation/confirmed role/PN/held basis AND no existing closed ordinary clean_hold group',
            'placement': 'Resolve valid own-role evidence first. Add a working-eligibility reason before same-area and spacing selection; do not change raw discovery, contacts, mirrors, roles, or numeric scores.',
            'new_thresholds': None,
            'meaning': 'The saved native pathways do not establish a distinguishing ordinary origin or held group for this exact quoted candidate. This is a diagnostic engineering hypothesis, not a universal author definition of every mirror.',
            'clean_hold_scope': 'Use only already validated same-side ordinary native holding records with their existing proof and known clock. A later held group can establish current level quality; it is not backdated to the origin.',
            'required_next_step': 'An isolated full saved-598 selector replay must examine replacements and all author constraints before any promotion. Directly deleting the listed selected rows is not a valid replay.',
        },
        'important_distinctions': [
            'The author gave PN and a multi-day limit group as examples, not an exhaustive list and not a new count or duration threshold.',
            'A bare mirror-only veto would also affect explicitly acceptable 104203.9 and held114710/65770; the saved clean_hold/held proofs prevent that scope mistake.',
            '107432 own current-leg confirmation is known324, after its origin311. It must be resolved before a new admission veto; it cannot be backdated to historical July7 contact258.',
            '97963 current native own inflection and ordinary own reaction are distinct from the zero-strength typed historical mirror observation. Neither role is rewritten here.',
            'A same-price ordinary mirror can confirm an existing non-PN level. No PN-only admission rule, foreign-LP veto, or Low-to-long veto follows from this case.',
            'The naive original_foundation_valid flag alone misses valid independent held-limit routes; typed proofs matter.',
            '67307.3 and64137.1 have no registered explicit author decision in v29; a matching predicate does not turn them into negative labels.',
            'Pairwise disfavored evidence is not a unary rejection. Registered decisions are attached with their original scope and source pointers.',
            'The primary history passage contains older LP-strength language; it is not authorization to restore LP strength. This review uses only its mirror/ordinary-confirmation distinction.',
        ],
        'author_reply': reply, 'primary_contexts': source_contexts,
        'all_598_records': records,
        'matching_origin_prices': [r['price'] for r in matched],
        'matching_selected_records': selected,
        'mirror_only_selected_records_before_protections': mirror_selected,
        'known_control_records': [by_price[p] for p in (107432.6, 97963.2, 117896.7, 90025.0, 104203.9, 114710.0, 59081.4)],
        'runtime_or_candidate_modified': False, 'selector_replay_performed': False,
        'full_PN_or_discovery_performed': False, 'research_promotion_allowed': False,
        'production_promotion_allowed': False,
    }
    (HERE / 'review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'summary': report['summary'],
                      'report_sha256': sha(HERE / 'review.json')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
