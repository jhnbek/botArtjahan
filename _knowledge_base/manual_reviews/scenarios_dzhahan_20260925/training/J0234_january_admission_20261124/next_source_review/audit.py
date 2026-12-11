"""Read frozen J0239 evidence; no engine execution, PN rebuild, or label changes."""
from __future__ import annotations

import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE = T / 'author_90422_rejection_20261123'
DAY = 86_400_000
SOURCES = {}
CHECKS = []


def read(path):
    path = Path(path)
    payload = path.read_bytes()
    SOURCES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(payload).hexdigest()
    return payload.decode('utf-8-sig')


def load(path):
    return json.loads(read(path))


def check(name, value):
    CHECKS.append({'name': name, 'pass': bool(value)})
    if not value:
        raise AssertionError(name)


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat().replace('+00:00', 'Z')


def main():
    read(Path(__file__))
    journal = [json.loads(line) for line in read(ROOT / '_knowledge_base/user_level_feedback.jsonl').splitlines()]
    source = journal[238]
    snapshot = load(BASE / 'public_result/snapshot.json')
    preselection = load(BASE / 'public_result/preselection.json')
    market = load(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    inventory = load(T / 'level_group_coverage_20261123/source_inventory.json')
    selected_review = load(T / 'level_group_coverage_20261123/selected_source_review/report.json')
    preferences = load(T / 'author_oct26_reaction_20261123/source_preferences_v45.json')
    reply = load(T / 'post_PN_continuation_20261020/author_reply.json')
    kb_review = load(T / 'post_PN_continuation_20261020/source_review.json')
    bars = market['bars']
    by_price = {r['price']: r for r in snapshot['selection_audit']}
    raw_by_price = {r['price']: r for r in preselection}
    engine = BASE / 'candidate/engine'
    geometry_source = read(engine / 'level_structure.py')
    selection_source = read(engine / 'level_selection.py')
    own_source = read(engine / 'independent_strength.py')
    own_params_source = read(engine / 'independent_mirror_certificate.py')
    defaults = {}
    klass = next(n for n in ast.parse(geometry_source).body if isinstance(n, ast.ClassDef) and n.name == 'StructureParams')
    for n in klass.body:
        if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            try:
                defaults[n.target.id] = ast.literal_eval(n.value)
            except (ValueError, TypeError):
                pass
    check('frozen_current_snapshot_hash', SOURCES[(BASE / 'public_result/snapshot.json').relative_to(ROOT).as_posix()] == '2b412509bc47c7056461babd14c6b2be2b974c3e737a3f525bead5dc5348ea1f')
    check('source_identity_1049367_high_May11', source['price'] == 104936.7 and source['structure']['bsu_time'].startswith('2025-05-11'))
    check('source_reason_already_explicit', source['note'] == 'уровень слабый, лабая реакция')
    check('source_core_49_77', source['structure']['mirror_pair'] == [49, 77])
    check('working_window_rebase_is_152', raw_by_price[104936.7]['bsu_index'] + 152 == by_price[104936.7]['bsu_index'] == 201)
    for old in source['structure']['events']:
        if old.get('confirms_level'):
            bar = bars[old['index'] + 152]
            check('source_ordinary_wick_' + str(old['index']), bar['open_time'][:10] == old['time'][:10] and bar['high' if old['kind'] == 'H' else 'low'] == old['price'])
    group = [r for r in snapshot['selection_audit'] if r['independent_strength']['profile'].get('mirror_pair') == [201, 229]]
    check('four_current_dated_core_aliases', {r['price'] for r in group} == {104936.7, 104949.9, 104924.7, 104921.2})
    check('all_aliases_currently_rejected', all(r['decision'] == 'rejected' and r['reasons'] == ['no_fast_strong_reaction'] for r in group))
    check('current_native_episodes_empty', all(not r['reaction_episodes'] for r in group))
    own_july = next(e for e in by_price[104936.7]['independent_strength']['profile']['events'] if e['index'] == 253)
    atr = own_july['atr']
    check('own_July2_is_ordinary_near_touch', own_july['role'] == 'near_touch' and own_july['confirms_level'])
    check('known_author_ATR_matches_saved_prior_scale', abs(atr - 1623.16) < 1e-8)
    check('own_view_clears_foreign_context', 'automatic_origin_events=(), automatic_origin_exclusions=()' in own_params_source and 'independent_confirmed_PN_origins=()' in own_params_source)
    check('own_comparator_disables_cross_attribution', 'working_breakout_attribution=False' in own_source and 'attribution=None' in own_source)
    check('native_only_ordinary_can_start_episode', "if not event.get('confirms_level') or event['index'] in forbidden:" in selection_source)
    aliases = []
    for r in group:
        price = r['price']
        own = r['independent_strength']
        ev = [e for e in own['profile']['events'] if e['index'] == 253]
        raw = raw_by_price[price]
        native = [e for e in raw['structure']['events'] if e['index'] == 101]
        gap = abs(bars[253]['low'] - price)
        geometry_accepts = gap <= defaults['touch_atr'] * atr and gap <= defaults['touch_price_fraction'] * price
        check('native_two_chop_contexts_' + str(price), len(native) == 2 and all(e['role'] == 'chop' and not e['confirms_level'] for e in native))
        check('own_contact_matches_existing_geometry_' + str(price), bool(ev) == geometry_accepts)
        check('automatic_contact_zone_matches_' + str(price), gap <= defaults['merge_atr'] * atr)
        aliases.append({
            'price': price, 'origin_global_index': r['bsu_index'], 'origin_date_UTC': r['bsu_time'][:10],
            'origin_kind': own['profile']['kind'], 'decision': r['decision'], 'reasons': r['reasons'],
            'native_reaction_episodes': r['reaction_episodes'], 'own_reaction_episodes': own['reaction_episodes'],
            'own_July2_event': ev, 'native_July2_events_local_frame': native,
            'July2_gap': gap, 'touch_ATR_limit': defaults['touch_atr'] * atr,
            'touch_price_limit': defaults['touch_price_fraction'] * price,
            'automatic_exclusion_merge_limit': defaults['merge_atr'] * atr,
        })
    guards = [e for e in raw_by_price[104936.7]['automatic_origin_exclusions'] if e['index'] == 101]
    check('exact_two_prior_PN_guards', {e['origin_price'] for e in guards} == {105252.6, 105320.4})
    guard_summary = []
    for g in guards:
        origin, known = g['origin_index'] + 152, g['origin_known_index'] + 152
        check('guard_origin_actual_wick_' + str(g['origin_price']), bars[origin]['high' if g['origin_kind'] == 'H' else 'low'] == g['origin_price'])
        check('guard_known_before_subject_' + str(g['origin_price']), known == 240 and g['origin_known_at_ms'] == bars[known]['open_time_ms'] + DAY < bars[253]['open_time_ms'])
        check('guard_event_after_subject_close_' + str(g['origin_price']), g['known_at_ms'] == bars[253]['open_time_ms'] + DAY)
        check('preceding_bar_also_crossed_guard_' + str(g['origin_price']), bars[252]['low'] < g['origin_price'] < bars[252]['close'])
        check('subject_bar_also_crossed_guard_' + str(g['origin_price']), bars[253]['low'] < g['origin_price'] < bars[253]['close'])
        check('LP1_independent_confirmation_cannot_release_chop_' + str(g['origin_price']), g['role'] != 'false_breakout' and "source.get('role') != 'false_breakout'" in geometry_source)
        guard_summary.append({
            'origin_price': g['origin_price'], 'origin_global_index': origin, 'origin_date_UTC': bars[origin]['open_time'][:10],
            'origin_kind': g['origin_kind'], 'qualification_global_index': known,
            'qualification_date_UTC': bars[known]['open_time'][:10], 'qualification_wick': 'H',
            'qualification_wick_price': bars[known]['high'], 'qualification_known_close_UTC': iso(g['origin_known_at_ms']),
            'event_global_index': 253, 'event_known_close_UTC': iso(g['known_at_ms']), 'role': g['role'],
            'July1_piercing_percent': (g['origin_price'] - bars[252]['low']) / g['origin_price'] * 100,
            'July2_piercing_percent': g['suppressed_contacts'][0]['piercing']['penetration_percent'],
            'origin_status': g['origin_status'], 'provenance': g['origin_provenance'],
            'global_level_admission_or_exclusive_price_causality_proved': False,
        })
    kb = []
    for context in kb_review['primary_contexts'][:3]:
        text = read(ROOT / context['path'])
        check('primary_KB_hash_' + context['path'].split('/')[3][:8], SOURCES[context['path']] == context['sha256'])
        excerpt = '\n'.join(text.splitlines()[context['start_line'] - 1:context['end_line']])
        kb.append({'path': context['path'], 'sha256': context['sha256'], 'lines': [context['start_line'], context['end_line']], 'text': excerpt, 'supports': context['supports'], 'does_not_establish': context['does_not_establish']})
    check('author_post_PN_accumulation_not_inside_bar', reply['interpretation']['July']['accumulation_temporal_relation'] == 'after_PN_not_inside_PN')
    check('author_rejected_July7_independent_stop_not_historical_confirmation', reply['interpretation']['July']['July7_separate_stopped_pullback_explanation_rejected'] and not reply['interpretation']['July']['July7_historical_level_confirmation_revoked'])
    check('J0239_not_current_required_group_gate', 'LEVEL-J0239' not in inventory['summary']['known_semantic_group_gates'])
    check('selected_review_does_not_cover_unselected_groups', selected_review['scope']['unselected_author_groups_covered_here'] is False)
    check('v45_no_new_J0239_price_label', '104936.7' not in json.dumps(preferences) and 'J239' not in json.dumps(preferences))
    source_core = []
    for i, kind in [(201, 'H'), (229, 'L')]:
        source_core.append({'global_index': i, 'date_UTC': bars[i]['open_time'][:10], 'kind': kind,
                            'price': bars[i]['high' if kind == 'H' else 'low'], 'bar_closed_at_UTC': iso(bars[i]['open_time_ms'] + DAY)})
    summary = {
        'schema': 'J0239_dated_group_native_own_source_audit_v1',
        'scope': {'read_saved_outputs_only': True, 'engine_or_PN_rebuilt': False, 'source_scope': 'Current retrospective v44 output, author v45 annotations, dated J0239 journal record',
                  'candidate_runtime_labels_or_state_changed': False, 'new_required_gate': False, 'historical_earliest_selection_or_trade_proved': False,
                  'all_385_source_groups_reviewed': False, 'exclusive_causal_owner_of_July_growth_proved': False},
        'source_hashes': SOURCES,
        'author_source': {'path': '_knowledge_base/user_level_feedback.jsonl', 'line': 239, 'id': 'LEVEL-J0239', 'price': source['price'], 'note': source['note'], 'reason_codes': source['reason_codes']},
        'dated_group': {'source_old_indices': [49, 77], 'global_core': source_core, 'source_to_current_offset': 152,
                        'core_geometry_known_after_UTC': '2025-06-09T00:00:00Z', 'core_geometry_clock_is_not_earliest_engine_admission': True,
                        'all_source_ordinary_contacts': [e for e in source['structure']['events'] if e.get('confirms_level')]},
        'aliases': aliases, 'native_guards': guard_summary,
        'specific_mechanism': [
            'Own comparator removes foreign automatic exclusions/events but preserves own role geometry. July2 L105058.6 is near_touch at the two H quotes, so their own episodes run July2 to July11.',
            'Native current profile carries two July2 chop events at separate prequalified PN reference prices105252.6 and105320.4; the July1 predecessor had already pierced both. The candidate contact is suppressed within the existing0.15ATR contact exclusion band.',
            'These native events have confirms_level=false. ordinary_departures rejects them before calculating a path or applying breakout attribution. No historical-transition partition or channel-strength comparison caused this particular missing episode.',
            'The independent-foreign-confirmation release is restricted to LP1. It cannot release a chop source. Both L aliases also miss the existing own touch0.08ATR bound, which independently explains their empty own episodes.',
        ],
        'author_context': {'source': 'post_PN_continuation_20261020/author_reply.json', 'verbatim': reply['verbatim'],
                           'interpretation': reply['interpretation'], 'July2_full_range_ATR': (bars[253]['high'] - bars[253]['low']) / atr,
                           'does_not_assign_growth_to_foreign_PN_edges': True, 'does_not_restore_J0239': True},
        'primary_KB': kb,
        'next_work': {
            'author_question_needed_now': False,
            'reason': 'The weak-reaction rejection and the separate post-PN continuation explanation are already saved. Current rejection agrees with J0239; the exact consumer route is now accounted for, not an engine failure proved by this audit.',
            'useful_followup': 'Source-bound grouped regression over the four same-core aliases, preserving own comparison evidence while checking native working quality. Before any guard relaxation, evaluate dated PN qualification and contact scope; do not infer global boundary priority or exclusive causal ownership from the current provisional PN ledger.',
            'do_not_infer': ['No universal ban of PN bars or lower wicks', 'No mandatory strong single BSU', 'No transfer of this rejection to a future independent formation', 'No rewrite of the own score merely to match native exclusion', 'No confirmed historical trade or profit'],
            'next_queue_only': {'id': 'LEVEL-J0238', 'source_line': 238, 'price': 103042.2,
                                'ordinary_dated_contacts': [{'date_UTC': '2025-05-16', 'kind': 'L', 'price': 103042.2}, {'date_UTC': '2025-05-18', 'kind': 'L', 'price': 103050.0}, {'date_UTC': '2025-05-31', 'kind': 'L', 'price': 103036.8}],
                                'reason_codes': journal[237]['reason_codes'], 'current_three_aliases_rejected': True,
                                'semantic_group_admission_or_historical_quality_audit_done_here': False,
                                'question_needed_before_saved_source_review': False},
        },
        'checks': CHECKS, 'check_summary': {'passed': len(CHECKS), 'failed': 0},
    }
    (HERE / 'report.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': len(CHECKS), 'status': 'PASS', 'report': str(HERE / 'report.json')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
