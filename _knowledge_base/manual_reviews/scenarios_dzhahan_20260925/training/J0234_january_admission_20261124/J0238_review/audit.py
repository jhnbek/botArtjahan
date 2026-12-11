"""Bounded saved-output audit of J0238; never run discovery or change labels."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE = T / 'author_90422_rejection_20261123'
SOURCES, CHECKS = {}, []
DAY = 86_400_000


def read(path):
    path = Path(path)
    b = path.read_bytes()
    SOURCES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(b).hexdigest()
    return b.decode('utf-8-sig')


def load(path):
    return json.loads(read(path))


def check(name, passed):
    CHECKS.append({'name': name, 'pass': bool(passed)})
    if not passed:
        raise AssertionError(name)


def main():
    read(Path(__file__))
    journal = [json.loads(x) for x in read(ROOT / '_knowledge_base/user_level_feedback.jsonl').splitlines()]
    author = journal[237]
    snapshot = load(BASE / 'public_result/snapshot.json')
    raw = load(BASE / 'public_result/preselection.json')
    bars = load(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    inventory = load(T / 'level_group_coverage_20261123/source_inventory.json')
    prefs = load(T / 'author_oct26_reaction_20261123/source_preferences_v45.json')
    selected = load(T / 'level_group_coverage_20261123/selected_source_review/report.json')
    no_single = load(T / 'mirror_native_integration_20261023/author_independent_foundations.json')
    engine = BASE / 'candidate/engine'
    selection_code = read(engine / 'level_selection.py')
    discovery_code = read(engine / 'level_discovery.py')
    read(engine / 'reaction_minimum_clock.py')
    read(engine / 'level_evidence_strength.py')
    klass = next(x for x in ast.parse(discovery_code).body if isinstance(x, ast.ClassDef) and x.name == 'DiscoveryParams')
    defaults = {x.target.id: ast.literal_eval(x.value) for x in klass.body if isinstance(x, ast.AnnAssign) and isinstance(x.value, ast.Constant)}
    check('saved_snapshot_bound', SOURCES[(BASE / 'public_result/snapshot.json').relative_to(ROOT).as_posix()] == '2b412509bc47c7056461babd14c6b2be2b974c3e737a3f525bead5dc5348ea1f')
    check('J0238_price_and_origin', author['price'] == 103042.2 and author['structure']['bsu_time'].startswith('2025-05-16'))
    check('J0238_three_explicit_reason_codes', author['reason_codes'] == ['запиленный', 'внутри_канала', 'нет_реакции'])
    check('no_freeform_author_explanation_invented', author['note'] == '')
    source_contacts = [e for e in author['structure']['events'] if e.get('confirms_level')]
    expected = {(206, 'L', 103042.2), (208, 'L', 103050.0), (221, 'L', 103036.8)}
    check('three_source_dated_contacts', {(e['index'] + 152, e['kind'], e['price']) for e in source_contacts} == expected)
    identities = []
    for i, kind, price in sorted(expected):
        b = bars[i]
        check('exact_market_wick_' + str(i), b['low'] == price)
        identities.append({'global_index': i, 'journal_window_index': i - 152, 'date_UTC': b['open_time'][:10],
                           'wick': kind, 'wick_price': price, 'OHLC': {k: b[k] for k in ['open', 'high', 'low', 'close']},
                           'known_after_close_UTC': datetime.fromtimestamp((b['open_time_ms'] + DAY) / 1000, timezone.utc).isoformat()})
    rows = []
    group = [r for r in snapshot['selection_audit'] if r['price'] in {103042.2, 103050.0, 103036.8}]
    check('three_current_aliases_found', len(group) == 3)
    for row in group:
        price = row['price']
        own = row['independent_strength']
        old = next(r for r in raw if r['price'] == price)
        native_contacts = [e for e in old['structure']['events'] if e.get('confirms_level')]
        own_contacts = [e for e in own['profile']['events'] if e.get('confirms_level')]
        check('native_keeps_contacts_' + str(price), {(e['index'] + 152, e['kind'], e['price']) for e in native_contacts} == expected)
        check('own_keeps_contacts_' + str(price), {(e['index'], e['kind'], e['price']) for e in own_contacts} == expected)
        check('current_working_rejection_' + str(price), row['decision'] == 'rejected' and row['reasons'] == ['no_fast_strong_reaction', 'weak_price_origin'])
        check('both_views_no_working_episodes_' + str(price), not row['reaction_episodes'] and not own['reaction_episodes'])
        check('native_own_stopping_contexts_match_' + str(price), row['stopping_contacts'] == own['stopping_contexts'])
        check('no_held_mirror_or_PN_route_' + str(price), not own['profile']['mirror_pair'] and not own['profile']['clean_limit_group'] and not own['profile']['reinforced_round_origin'] and own['independent_held_limit_basis'] is None and not row['origin_evidence']['confirmed_PN_research_route'])
        contexts = {x['index']: x for x in row['stopping_contacts']}
        check('May16_May18_context_missing_' + str(price), contexts[206]['basis'] is None and contexts[208]['basis'] is None and contexts[206]['formation_chop'] and contexts[208]['formation_chop'])
        check('May31_context_present_' + str(price), contexts[221]['basis'] == 'rejection_tail')
        check('May17_own_LP_breaks_local_clean_hold_' + str(price), any(e['index'] == 207 and e['role'] == 'false_breakout' and e['entry_context_only'] for e in own['profile']['events']))
        event = next(e for e in own_contacts if e['index'] == 221)
        forbidden = {i for e in own['profile']['events'] if e.get('entry_context_only') for i in e.get('indices', [e['index']])}
        check('June5_June6_LP2_entry_steps_' + str(price), forbidden.intersection(range(221, 232)) == {226, 227})
        previous, entry_gain = price, 0.0
        trace = []
        for i in range(221, 232):
            close = bars[i]['close']
            step = close - previous
            previous = close
            is_entry = i in forbidden
            if is_entry:
                entry_gain += max(0.0, step)
            distance = max(0.0, close - price - entry_gain) / event['atr']
            trace.append({'index': i, 'date_UTC': bars[i]['open_time'][:10], 'close': close,
                          'entry_pattern_step_excluded': is_entry, 'excluded_positive_gain': entry_gain,
                          'ordinary_displacement_ATR_upper_bound': distance,
                          'evaluation_on_this_bar_possible': not is_entry})
        peak = max(x['ordinary_displacement_ATR_upper_bound'] for x in trace if x['evaluation_on_this_bar_possible'])
        check('May31_full_path_still_below_existing_minimum_' + str(price), peak < defaults['working_min_reaction_atr'] == 2.0)
        check('June6_positive_entry_gain_' + str(price), abs(entry_gain - 2772.3) < 1e-8)
        rows.append({'price': price, 'origin_index': row['bsu_index'], 'origin_date_UTC': row['bsu_time'][:10],
                     'decision': row['decision'], 'reasons': row['reasons'], 'ordinary_contacts': own_contacts,
                     'native_contexts': row['stopping_contacts'], 'native_reaction_episodes': row['reaction_episodes'],
                     'own_reaction_episodes': own['reaction_episodes'], 'origin_evidence': row['origin_evidence'],
                     'raw_geometry_strong': own['profile']['strong'], 'raw_geometry_strength_score': own['profile']['strength_score'],
                     'working_comparative_score': own['score'], 'touch_entry_evidence': own['touch_entry_evidence'],
                     'May31_arithmetic_upper_bound': {'ATR': event['atr'], 'window': [221, 231], 'trace': trace,
                         'maximum_ordinary_displacement_ATR': peak, 'existing_minimum': defaults['working_min_reaction_atr'],
                         'full_consumer_or_prefix_replay': False,
                         'additional_termination_priority_and_efficiency_filters_ignored': True,
                         'meaning': 'An optimistic own displacement bound under the already saved entry roles. Even retaining every step cannot reach2ATR after removing the LP2 positive gain; additional filtering cannot create an own qualifying reaction.'}})
    check('consumer_requires_stopping_context', "if context is not None and not context.get('basis'):" in selection_code)
    check('consumer_excludes_positive_entry_gain', 'entry_gain += max(0.0, step)' in selection_code and 'ordinary_displacement = max(0.0, displacement-entry_gain)' in selection_code)
    check('own_foundation_route_invalid_not_missing_contact', all(not r['origin_evidence']['valid'] for r in group))
    check('not_yet_required_source_group_gate', 'LEVEL-J0238' not in inventory['summary']['known_semantic_group_gates'])
    check('no_v45_new_label_or_override', '103042.2' not in json.dumps(prefs) and 'J238' not in json.dumps(prefs))
    check('18_selected_review_does_not_claim_unselected_coverage', selected['scope']['unselected_author_groups_covered_here'] is False)
    check('author_does_not_require_single_strong_BSU', no_single['interpretation']['mandatory_single_strong_formative_bar'] is False)
    kb_path = ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md'
    kb_lines = read(kb_path).splitlines()
    kb = {'path': kb_path.relative_to(ROOT).as_posix(), 'lines': [339, 405], 'text': '\n'.join(kb_lines[338:405]),
          'scope': 'Primary distinction between weak local/channel structure and levels changing the balance. The passage also allows some local crypto trades; it is not a universal local-level ban or a new numeric threshold.'}
    next_source = journal[231]
    check('next_J0232_exact_original_source', next_source['price'] == 84288.0 and next_source['structure']['mirror_pair'] == [19, 26])
    next_rows = [r for r in snapshot['selection_audit'] if r['price'] in [84288.0, 84324.1]]
    check('next_J0232_current_pair_changed', len(next_rows) == 2 and all(r['independent_strength']['profile']['mirror_pair'] == [165, 179] for r in next_rows))
    result = {
        'schema': 'J0238_saved_group_quality_review_v1',
        'scope': {'source_bound_saved_outputs': True, 'engine_pipeline_PN_or_entry_replay_run': False,
                  'candidate_runtime_state_and_labels_modified': False, 'source_group_gate_created': False,
                  'historical_admission_trades_or_profitability_proved': False, 'new_numeric_rules': False,
                  'all_source_groups_reviewed': False},
        'sources': SOURCES,
        'author_source': {'path': '_knowledge_base/user_level_feedback.jsonl', 'line': 238, 'id': 'LEVEL-J0238',
                          'price': author['price'], 'note': author['note'], 'reason_codes': author['reason_codes'],
                          'reason_labels': author['reason_labels'], 'no_new_specific_bar_explanation_attributed_to_author': True},
        'dated_identity': {'source_window_offset': 152, 'contacts': identities, 'source_and_current_mirror_pair': None,
                           'all_three_are_ordinary_L_contacts_not_three_independent_levels': True},
        'aliases': rows,
        'diagnosis': [
            'All three ordinary contacts are retained in both views. The rejection is not caused by foreign-PN contact suppression, nearest-price blacklisting, or removal of the limit-level tag.',
            'May16 andMay18 lack an eligible stopping basis in the saved working context. Both are near the priorMay14–15 sweep run; their tail and arrival measures are below existing context thresholds. May17 is an own LP, so the pair does not satisfy that particular local clean-hold route.',
            'May31 retains a rejection_tail basis. The raw geometric reaction metric includes a later rise and is above2ATR. It is a different metric from the working ordinary reaction: after the June5–6 LP2 positive step2772.3 is excluded, the most optimistic ordinary displacement throughJune10 is only about1.58ATR.',
            'Thus both working views have no qualifying episode and no alternate valid group/origin route in the current saved output. Raw geometry strong=true and three contacts remain real observations; they are not equivalent to working admission.',
        ],
        'author_and_KB_limits': {'no_mandatory_single_strong_bar_source': 'mirror_native_integration_20261023/author_independent_foundations.json',
                                 'quote': no_single['quote'], 'primary_context': kb,
                                 'not_inferred': ['All three-touch or nonadjacent limit groups are weak', 'Continuous holding is mandatory for every level', 'NoPN or no mirror alone forbids a level', 'LP pattern count proves executed or profitable trades', 'Future independent formation at these prices is rejected forever']},
        'review_status': {'current_rejection_consistent_with_original_author_label': True,
                          'why_current_native_rejection_explained': True,
                          'original_universal_rule_learned_or_new_gate_validated': False,
                          'user_question_required_now': False,
                          'historical_complete_working_admission_review_outstanding': True},
        'next_unfinished_step': {
            'id': 'LEVEL-J0232', 'source_line': 232, 'original_price': next_source['price'], 'author_note': next_source['note'],
            'source_original_core': [{'date_UTC': '2025-04-11', 'wick': 'H', 'price': 84288.0, 'global_index': 171},
                                     {'date_UTC': '2025-04-18', 'wick': 'L', 'price': 84250.0, 'global_index': 178}],
            'current_own_core': [{'date_UTC': '2025-04-05', 'wick': 'H', 'price': 84244.0, 'global_index': 165},
                                 {'date_UTC': '2025-04-19', 'wick': 'L', 'price': 84324.1, 'global_index': 179}],
            'current_aliases': [{'price': r['price'], 'decision': r['decision'], 'reasons': r['reasons']} for r in next_rows],
            'task': 'Read the dated old/current pair and existing explicitApr5 weak-level explanation; establish whether this is the same rejected source formation under another pair or an independently formed group. Keep source identity and later confirmations distinct; do not relax the generic mirror-pair matcher or use price proximity.',
            'unknown_author_rationale_needed_before_that_audit': False,
            'that_semantic_bridge_audit_completed_here': False,
        },
        'checks': CHECKS, 'check_summary': {'passed': len(CHECKS), 'failed': 0},
    }
    (HERE / 'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'checks': len(CHECKS), 'output': str(HERE / 'report.json')}))


if __name__ == '__main__':
    main()
