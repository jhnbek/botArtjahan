"""Bounded saved-evidence audit; no selector/PN replay and no candidate mutations."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
DAY = 86_400_000
BINDINGS = {}


def read(path):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text(encoding='utf-8-sig'))


def bind(path):
    path = Path(path)
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_existing_evidence(row, profile):
    """Descriptive classification only; NOT an admission/selection function."""
    origin = row['bsu_index']
    e = row['origin_evidence']
    reactions = row['reaction_episodes']
    return {
        'origin_index': origin,
        'only_scored_movement_starts_at_technical_origin': bool(reactions) and all(
            r['index'] == origin and r['best']['index'] == origin for r in reactions),
        'later_scored_reaction_starts': [r['index'] for r in reactions if r['index'] > origin],
        'confirmed_PN_route': bool(e.get('confirmed_PN_research_route')),
        'confirmed_inflection': bool(row.get('confirmed_inflection')),
        'independent_held_group': bool(row.get('independent_held_limit_basis')),
        'independent_mirror_formation': bool(row.get('independent_mirror_formation')),
        'clean_limit_group': bool(profile.get('clean_limit_group')),
        'original_foundation_valid': e['original_foundation_valid'],
        'selection_change_authorized': False,
    }


def validate_precontact_parent(cert, association, bars, contact_index):
    """Check saved native prefix certificate identity/clocks, not historical replay."""
    owner = association['owner']
    event = association['event']
    contact = association['contact']
    oi = owner['full_parent_ordinal']
    ki = owner['full_known_ordinal']
    proof = next((p for p in cert.get('individual_foundation_proofs', [])
                  if p.get('route') == 'confirmed_own_PN'), None)
    if proof is None or not 0 <= oi <= ki < contact_index < len(bars):
        return False
    native = proof['evidence']
    confirmation = native['evidence']['confirmation']
    return all((
        cert['origin_index'] == oi, cert['price'] == owner['price'],
        cert['kind'] == owner['kind'], cert['known_index'] == ki,
        cert['verification_known_index'] == contact_index - 1,
        cert['source_closed_count'] == contact_index,
        cert['causal_verification']['passed'] is True,
        cert['causal_verification']['full_historical_PN_graph_reconstructed'] is True,
        cert['causal_verification']['current_saved_PN_subset_used'] is False,
        native['PN']['confirmed'] is True,
        native['known_index'] == ki,
        native['known_at_ms'] == bars[ki]['open_time_ms'] + DAY == owner['known_at_ms'],
        bars[oi]['low' if owner['kind'] == 'L' else 'high'] == owner['price'],
        bars[oi]['open_time_ms'] == owner['open_time_ms'],
        confirmation['known_index'] <= ki,
        all(x['closed_count'] >= confirmation['known_index'] + 1 and
            x['closed_count'] <= ki + 1 and x['cutoff_ms'] <= owner['known_at_ms']
            for x in native['evidence']['prefix_checks']),
        contact['full_bar_ordinal'] == event['full_bar_ordinal'] == contact_index,
        event['full_known_ordinal'] == contact_index,
        contact['kind'] == event['kind'] == 'L',
        contact['observed_price'] == bars[contact_index]['low'],
        event['known_at_ms'] == bars[contact_index]['open_time_ms'] + DAY,
        event['role'] == 'false_breakout',
        bars[contact_index - 1]['low'] > owner['price'],
        bars[contact_index]['open'] > owner['price'],
        bars[contact_index]['low'] < owner['price'] < bars[contact_index]['close'],
    ))


def main():
    market_path = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars = read(market_path)['bars']
    base_root = T / 'held_PN_catalog_20261030'
    trial_root = T / 'late_contact_attribution_20261030'
    base = read(base_root / 'result/snapshot.json')
    bars = [b for b in bars if b['open_time_ms'] + DAY <= base['as_of_ms']]
    trial = read(trial_root / 'result/snapshot.json')
    raw = read(base_root / 'result/preselection.json')
    raw_trial = read(trial_root / 'result/preselection.json')
    evaluation = read(trial_root / 'result/author_evaluation.json')
    prefs = read(T / 'author_88560_choice_20261029/source_preferences_v38.json')
    reply = read(T / 'confirmed_limit_strength_20261019/author_reply.json')
    local_reply = read(T / 'local_level_revision_20261020/author_reply.json')
    mirror_reply = read(T / 'author_71805_mirror_20261023/author_reply.json')
    prefix_root = T / 'same_bar_recovery_20261021/prefix_boundaries/prefix_405'
    prefix_summary = read(prefix_root / 'summary.json')
    prefix_pn = read(prefix_root / 'historical_PN_context.json')
    read(prefix_root / 'snapshot.json')
    certs = read(T / 'general_recovery_20261022/prefixes/prefix_405/certificates.json')
    prefix_checks = read(T / 'general_recovery_20261022/prefixes/prefix_405/summary.json')
    read(T / 'foundation_quality_20261027/contrast_review/report.json')
    read(T / 'december_reaction_resume_20261020/geometry/review.json')
    read(T / 'author_one_ATR_spacing_20261026/author_confirmation.json')

    audit = {r['price']: r for r in base['selection_audit']}
    trial_audit = {r['price']: r for r in trial['selection_audit']}
    profiles = {r['price']: r['structure'] for r in raw}
    subject = audit[83755.3]
    current = profiles[83755.3]
    origin = subject['bsu_index']
    offset = current['historical_foreign_contact_context']['scope']['working_window_offset']
    contact = next(e for e in current['events'] if e.get('confirms_level') and e['index'] + offset == origin)
    atr = contact['atr']
    assoc = [a for a in current['historical_foreign_contact_context']['associations']
             if a['contact']['relation_to_technical_origin'] == 'technical_origin']
    parents = []
    for a in assoc:
        cert = next(c for c in certs if c['price'] == a['owner']['price'])
        parents.append({'association': a, 'precontact_certificate': cert,
                        'saved_closed_prefix_identity_verified': validate_precontact_parent(cert, a, bars, origin),
                        'origin_to_foreign_boundary_ATR': (a['owner']['price'] - subject['price']) / atr})
    ordinary = [e for e in current['events'] if e.get('confirms_level') and not e.get('entry_context_only')]
    controls = {str(p): inspect_existing_evidence(audit[p], profiles[p])
                for p in [83755.3, 100688.0, 117896.7, 71805.2, 85211.1]}
    label = next(x for x in prefs['author_scoped_origin_selection_reviews']
                 if x['id'] == 'A20261019_DEC1_LP_TAIL_NOT_WORKING')
    evaluated = next(x for x in evaluation['legacy_evaluation']['scoped_selection_reviews']
                     if x['id'] == label['id'])
    current_atr = audit[85211.1]['neighbor_ATR_postfilter']['author_ATR']
    gap = 85211.1 - 83755.3
    bad_future = copy.deepcopy(parents[0]['association'])
    bad_future['owner']['full_known_ordinal'] = origin + 1
    bad_identity = copy.deepcopy(parents[0]['association'])
    bad_identity['contact']['observed_price'] += .1
    bad_working = copy.deepcopy(parents[0]['precontact_certificate'])
    bad_working['causal_verification']['current_saved_PN_subset_used'] = True

    checks = {
        '701_closed_market_bars': len(bars) == 701,
        'raw_profiles_unchanged_in_rejected_trial': raw == raw_trial,
        'one_technical_origin_L_dec1': origin == 405 and bars[origin]['low'] == subject['price'],
        'raw_and_audit_offset_consistent': current['bsu_index'] + offset == origin,
        'base_rejected_only_by_same_area_representative': subject['reasons'] == ['same_area_qualified_origin'] and subject['representative_price'] == 83774.3,
        'trial_revives_identical_strength_and_reactions': trial_audit[83755.3]['decision'] == 'kept' and all(subject[k] == trial_audit[83755.3][k] for k in ['strength_score', 'reaction_episodes', 'origin_evidence']),
        'single_scored_own_origin_episode': len(subject['reaction_episodes']) == 1 and controls['83755.3']['only_scored_movement_starts_at_technical_origin'],
        'no_later_ordinary_contact': all(e['index'] + offset <= origin for e in ordinary),
        'no_confirmed_PN_inflection_held_or_independent_mirror': not any(controls['83755.3'][k] for k in ['confirmed_PN_route','confirmed_inflection','independent_held_group','independent_mirror_formation','clean_limit_group']),
        'observed_PN_sized_bar_not_misreported_as_nonPN': (bars[origin]['high'] - bars[origin]['low']) / atr >= 1.8 and 'paranormal_bar' in subject['type_confluence']['types'],
        'two_foreign_LP_owners_preserved': len(parents) == 2 and {p['association']['owner']['price'] for p in parents} == {85007.7,86055.5},
        'both_native_parents_preexist_dec1': all(p['saved_closed_prefix_identity_verified'] for p in parents),
        'parents_present_in_independent_precontact_PN_resolution': all(any(o['price'] == p['association']['owner']['price'] and o['known_index'] == p['association']['owner']['full_known_ordinal'] for o in prefix_pn['retained_origins']) for p in parents),
        'saved_precontact_cutoff_excludes_dec1': prefix_summary['cutoff_ms'] == bars[origin]['open_time_ms'] and prefix_checks['all_checks_passed'],
        'neither_parent_automatically_historical_working': all(p['precontact_certificate']['quality_certificate']['working_selected'] is False for p in parents),
        'long_tail_exception_cannot_be_blanket_denied': all(p['origin_to_foreign_boundary_ATR'] > .5 for p in parents),
        'future_owner_adverse_control_refused': not validate_precontact_parent(parents[0]['precontact_certificate'], bad_future, bars, origin),
        'wrong_exact_contact_adverse_control_refused': not validate_precontact_parent(parents[0]['precontact_certificate'], bad_identity, bars, origin),
        'current_subset_not_accepted_as_fresh_prefix_proof': not validate_precontact_parent(bad_working, parents[0]['association'], bars, origin),
        'author_label_working_only_not_existence': label['working_selection'] is False and label['existence'] is None and label['raw_candidate_deletion_authorized'] is False,
        'existing_evaluator_already_catches_dec1_trial': evaluated['passes'] is False and evaluated['observed']['working_file_selected'] is True,
        'accepted_local100688_has_independent_later_reaction': bool(controls['100688.0']['later_scored_reaction_starts']) and local_reply['local_level']['working_selection_permitted'],
        'sep18_contact_has_prior_confirmed_PN_origin': audit[117896.7]['origin_evidence']['PN_route_known_index'] < audit[117896.7]['reaction_episodes'][0]['index'],
        '71805_has_independent_formation_and_LP_is_not_universal_bonus': controls['71805.2']['independent_mirror_formation'] and mirror_reply['interpretation']['automatic_positive_score_for_every_LP_authorized'] is False,
        '85211_held_group_known_after_dec1': audit[85211.1]['independent_held_limit_basis']['known_index'] == 421 > origin,
        'proposed_neighbor_edge_outside_existing_oneATR': gap > current_atr,
        'proposed_neighbor_edge_outside_existing_percent_spacing': gap / subject['price'] > subject['min_distance_percent'] / 100,
    }

    engine = base_root / 'candidate/engine'
    code_refs = []
    for filename, needle in [
        ('level_evidence_strength.py', 'original_valid=bool'),
        ('origin_salience.py', 'def review_origin_salience'),
        ('held_boundary_priority.py', 'def holding_preference_edges'),
        ('neighbor_spacing.py', 'def prune_nearby_selected_levels'),
        ('level_selection.py', 'selected=prune_nearby_selected_levels'),
        ('continuation_context.py', 'def '),
    ]:
        p = engine / filename
        bind(p)
        lines = p.read_text(encoding='utf-8-sig').splitlines()
        code_refs.append({'path': p.relative_to(ROOT).as_posix(), 'line': next((i+1 for i,s in enumerate(lines) if needle in s), None), 'needle': needle})
    late = trial_root / 'candidate/engine/late_contact_attribution.py'
    bind(late)
    sources = [
        ('70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md', [559,565,585,599,607], 'Long LP tail and another confirming contact are alternative line-existence exceptions; later strong reaction is not universally mandatory.'),
        ('59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md', [275,281,287], 'Repeated clear approaches/rejections show holding; old chopping can be superseded by fresh confirmations. No scalar quality formula is given.'),
        ('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md', [337,349,381], 'Local levels and stronger balance-changing levels differ in role; local does not automatically mean nonexistent or universally untradeable.'),
    ]
    primary = []
    for rel, lines, conclusion in sources:
        p = ROOT / 'knowledge/catalog/lectures' / rel
        bind(p)
        primary.append({'path': p.relative_to(ROOT).as_posix(), 'lines': lines, 'scope': conclusion})
    bind(Path(__file__))
    report = {
        'schema': 'isolated_foreign_LP_origin_eligibility_audit_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'scope': {'read_only_candidate': True, 'full_PN_or_selector_rerun': False,
                  'saved_native_precontact_prefix_reused': True, 'prefix_engine_version': 'native_breakout_attribution_20261021',
                  'current_engine_historical_replay_equivalence_claimed': False,
                  'historical_earliest_working_availability_claimed': False,
                  'prices_and_dates_used_only_as_review_fixtures': True,
                  'new_admission_filter_implemented': False, 'promote_candidate': False},
        'subject': {'audit_base': subject, 'trial_decision': trial_audit[83755.3]['decision'],
                    'ordinary_contacts_local': ordinary,
                    'OHLC_global_404_407': [{'full_bar_ordinal': i, **bars[i]} for i in range(404,408)],
                    'author_prior_ATR': atr,
                    'range_ATR': (bars[origin]['high'] - bars[origin]['low']) / atr,
                    'same_bar_tail_ATR': (bars[origin]['close'] - bars[origin]['low']) / atr,
                    'later_net_close_growth_ATR': (bars[407]['close'] - bars[origin]['close']) / atr,
                    'signed_body_ATR': (bars[origin]['close'] - bars[origin]['open']) / atr},
        'precontact_foreign_parents': parents,
        'existing_foundation_controls': controls,
        'neighbor_hypothesis': {'preferred_group': 85211.1, 'alternative': 83755.3,
            'held_known_index': 421, 'current_ATR': current_atr,
            'gap_price': gap, 'gap_ATR': gap/current_atr, 'gap_fraction': gap/83755.3,
            'inside_existing_oneATR_conflict': False, 'inside_existing_1_5_percent_conflict': False,
            'conclusion': 'Changing priority only inside current existing proximity gates cannot resolve this case. Substituting origin ATR or widening a threshold to make the pair conflict is not justified.'},
        'author_scope': {'exact_dec1_quote': reply['exact_user_answer'].split('\n\n')[-1],
            'label': label, 'existing_trial_evaluation': evaluated,
            'no_universal_single_bar_or_LP_tail_ban': True,
            'no_new_minimum_confirmation_count': True,
            '71805_successful_LP_can_validate_an_already_formed_group': True,
            'all_credit_assigned_to_foreign_parent_not_authorized': True,
            'new_author_question_needed_for_already_answered_dec1': False},
        'primary_contexts': primary, 'code_refs': code_refs,
        'finding': 'The native original_foundation_valid combines structural proofs OR a qualified own-origin reaction. For Dec1 only that one rejection-tail movement establishes validity, reaction quality, arrival contribution and the same bar body bonus. The mirror-only salience gate exits early on original_foundation_valid. Removing 83774 attribution exposes the same eligible technical quote83755 without any new evidence. Prior Apr6 alignment supports mirror geometry but has no native stop basis.',
        'next_bounded_step': {
            'source_supported_observation': 'Keep formation existence and working-strength sufficiency separate. Record exact foreign LP ownership, independent own structural/group/stop evidence, and which movement is the sole support of original validity.',
            'possible_engineering_test_not_author_rule': 'If testing a provisional working-quality review of a technical LP-tail origin supported solely by its own same physical movement, preserve all existing independent PN/inflection/limit/mirror-group routes and later separate ordinary proofs, and evaluate the long-tail exception explicitly. This conjunction is not yet a source-established universal veto.',
            'missing_general_criterion': 'A causal witness that the credited movement is recovery/continuation of a qualified competing boundary, versus an independently meaningful rejection at the long tail. Retained PN identity alone does not prove comparative strength; neither mirror existence nor reaction amplitude alone resolves it.',
            'not_safe_to_implement_now': ['mandatory later strong reaction', 'all foreign LP contacts zero credit', 'all LP-tail origins ineligible', 'held group always wins outside existing conflict scope', 'backdated Dec17 group as Dec1 support'],
            'counterexamples_to_preserve': ['100688 accepted as local despite LP-tail origin', '117896 existing confirmed PN line with accepted Sep18 foreign-LP contact', '71805 independent mirror group with successful later own LP validation', 'long-tail primary exception without mandatory later touch'],
        },
        'limitations': ['Saved Oct21 fresh public precontact evidence is verified by its records and clocks; the Nov20 active engine was not rerun on that prefix.', 'Current full-PN contact ledger is conditional on retained sources; separate saved precontact replay establishes these two parent identities only.', 'No comparative priority or universal strength consumer is approved by this audit.'],
        'source_hashes': dict(sorted(BINDINGS.items())),
    }
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'], 'checks':len(checks),
                      'source_bindings':len(BINDINGS), 'failed':[k for k,v in checks.items() if not v]},ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
