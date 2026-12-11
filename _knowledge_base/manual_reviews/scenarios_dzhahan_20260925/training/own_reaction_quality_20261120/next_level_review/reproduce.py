"""Bounded source and saved-role inventory for the unreviewed 114061.7 line.
No engine, discovery, PN or selector execution; writes only adjacent report.json.
"""
import hashlib
import json
import math
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
bindings = {}


def load(path, json_value=True):
    raw = path.read_bytes()
    bindings[path.relative_to(ROOT).as_posix()] = hashlib.sha256(raw).hexdigest()
    content = raw.decode('utf-8-sig')
    return json.loads(content) if json_value else content


def main():
    snap = load(T / 'own_strength_selection_20261120/result/snapshot.json')
    record = next(r for r in snap['selection_audit'] if r['price'] == 114061.7)
    own = record['independent_strength']
    market = load(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    bars = [b for b in market if b['open_time_ms'] + 86400000 <= snap['as_of_ms']]
    registry = load(T / 'author_correction_kb_alignment_20261007/levels/correction_registry.json')
    journal = [json.loads(line) for line in load(ROOT / '_knowledge_base/user_level_feedback.jsonl', False).splitlines() if line.strip()]
    prefs = load(T / 'author_116123_rejection_20261120/source_preferences_v40.json')
    exact_registry = [r for r in registry if r.get('target', {}).get('price') == 114061.7]
    exact_journal = [{'line': i, 'record': r} for i, r in enumerate(journal, 1) if r.get('price') == 114061.7]
    rounded_registry = [r for r in registry if r.get('target', {}).get('price') in (114000.0, 114061.0)]
    rounded_journal = [{'line': i, 'record': r} for i, r in enumerate(journal, 1) if r.get('price') in (114000.0, 114061.0)]
    # Bounded scan of direct source containers, not generated candidate records.
    direct_files = sorted({p for name in ('author_reply.json', 'author_instruction.json', 'author_followup.json', 'local_status_reply.json')
                           for p in T.glob('*/' + name)})
    direct_hits = []
    for p in direct_files:
        d = load(p)
        for key in ('verbatim', 'exact_text', 'question', 'question_text'):
            value = d.get(key)
            if isinstance(value, str) and any(v in value.replace(' ', '') for v in ('114061', '114000', '114,061', '114,000')):
                direct_hits.append({'path': p.relative_to(ROOT).as_posix(), 'field': key, 'quote': value})
    separated_path = T / 'separated_holding_rule_20261022/author_reply.json'
    separated = load(separated_path)
    failed_path = T / 'reaction_phase_reset_20261026/README.md'
    failed_lines = load(failed_path, False).splitlines()
    selection_path = T / 'own_strength_selection_20261120/candidate/engine/level_selection.py'
    selection_lines = load(selection_path, False).splitlines()
    termination_path = T / 'own_strength_selection_20261120/candidate/engine/reaction_termination.py'
    termination_lines = load(termination_path, False).splitlines()
    primary_path = ROOT / 'knowledge/catalog/lectures/59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md'
    primary_lines = load(primary_path, False).splitlines()
    events = own['profile']['events']
    contexts = {r['index']: r for r in own['stopping_contexts']}
    episode = own['reaction_episodes'][0]
    start, end = episode['index'], episode['end_index']
    atr = next(e['atr'] for e in events if e['index'] == start and e.get('confirms_level'))
    path = sum(abs(b-a) for a, b in zip([record['price']] + [bars[i]['close'] for i in range(start, end)],
                                      [bars[i]['close'] for i in range(start, end+1)]))
    distance = (bars[end]['close'] - record['price']) / atr
    efficiency = (bars[end]['close'] - record['price']) / path
    days = sorted(set(range(284, 296)) | {364})
    trace = []
    for i in days:
        bar = bars[i]
        trace.append({'index': i, 'date': bar['open_time'][:10],
                      'closed_at_ms': bar['open_time_ms'] + 86400000,
                      **{k: bar[k] for k in ('open', 'high', 'low', 'close')},
                      'own_events': [e for e in events if e['index'] == i],
                      'stopping_context': contexts.get(i)})
    checks = {
        'registry_385_and_journal_246': len(registry) == 385 and len(journal) == 246,
        'no_exact_target_label_in_bounded_sources': not exact_registry and not exact_journal and not direct_hits and '114061' not in json.dumps(prefs, ensure_ascii=False),
        'no_rounded_114000_or_114061_target_label': not rounded_registry and not rounded_journal,
        'current_native_line_selected_as_Aug4_low': record['decision'] == 'kept' and record['bsu_index'] == 286 and bars[286]['low'] == record['price'],
        'four_real_own_ordinary_contacts': [(e['index'], e['kind']) for e in events if e.get('confirms_level')] == [(284, 'H'), (286, 'L'), (289, 'L'), (364, 'H')],
        'Aug5_and_Aug6_are_own_chop_not_foreign': all(any(e['index'] == i and e['role'] == 'chop' and not e.get('context_source') and not e.get('entry_context_only') for e in events) for i in (287, 288)),
        'Aug4_clean_hold_known_Aug7': contexts[286]['basis'] == 'clean_hold' and contexts[286]['hold_indices'] == [286, 289] and contexts[286]['known_index'] == 289,
        'Aug7_has_no_stop_basis_after_own_chop': contexts[289]['basis'] is None and contexts[289]['formation_chop'][0]['indices'] == [287, 288],
        'held_body_side_without_wick_continuity': all(bars[i]['open'] >= record['price'] and bars[i]['close'] >= record['price'] for i in range(286,290)) and all(bars[i]['low'] < record['price'] for i in (287, 288)),
        'one_episode_crosses_the_same_own_chop': len(own['reaction_episodes']) == 1 and (start, end) == (286,295),
        'distance_and_efficiency_arithmetic_exact': math.isclose(distance, episode['best']['distance_atr'], abs_tol=1e-10) and math.isclose(efficiency, episode['best']['efficiency'], abs_tol=1e-10),
        'no_foreign_strength_context_used': own['foreign_automatic_context_used'] is False and own['foreign_reaction_attribution_used'] is False,
        'continuous_holding_requirement_explicitly_revoked': separated['interpretation']['continuous_holding_requirement_revoked'] is True,
        'existing_repeated_entry_stop_is_not_all_chop_reset': 'len(seen_patterns) > 1' in '\n'.join(selection_lines) and "context.get('basis')=='clean_hold'" in '\n'.join(termination_lines),
    }
    report = {
        'schema': 'unreviewed_own_group_quality_trace_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'scope': 'Saved current-as-of own geometry and bounded preserved author sources. No generic filter, new label or claim of exhaustive absence throughout every historical blob.',
        'price': record['price'], 'origin_index': 286, 'origin_date': '2025-08-04', 'origin_kind': 'L',
        'current_selection': record['decision'], 'own_score': record['strength_score'],
        'source_coverage': {'registry_records': len(registry), 'journal_rows': len(journal),
                            'direct_source_files': len(direct_files), 'exact_registry_targets': exact_registry,
                            'exact_journal_targets': exact_journal, 'direct_source_quote_hits': direct_hits,
                            'rounded_114000_114061_registry_targets': rounded_registry,
                            'rounded_114000_114061_journal_targets': rounded_journal,
                            'nearby_but_distinct': {'registry_id': 'LEVEL-J0206', 'price': 113900.0,
                                                   'origin_date': '2025-09-24', 'decision': 'hide_robot_level',
                                                   'not_transferred': 'Different quote and September origin; no shared source-named group establishing equivalence to August 4.'},
                            'latest_preferences': 'v40', 'exact_author_working_label': None,
                            'nearby_prices_or_OHLC_occurrences_not_transferred_as_labels': True},
        'trace': trace, 'saved_episode': episode,
        'arithmetic': {'ATR_at_Aug4': atr, 'close_path_price_units': path, 'distance_ATR': distance,
                       'efficiency': efficiency, 'quality': min(distance,4)*efficiency},
        'existing_source_constraints': [
            {'path': separated_path.relative_to(ROOT).as_posix(), 'json_pointer': '/verbatim',
             'quote': separated['verbatim'],
             'scope': 'Separate days, gaps and rebounds are legitimate group evidence. No mandatory continuous whole-interval holding may be reintroduced.'},
            {'path': primary_path.relative_to(ROOT).as_posix(), 'line': 287, 'quote': primary_lines[286],
             'scope': 'Fresh subsequent holding may strengthen a level after earlier chop. This does not assert that all intervening motion is one uninterrupted reaction.'},
            {'path': failed_path.relative_to(ROOT).as_posix(), 'lines': [3,5], 'quotes': [failed_lines[2],failed_lines[4]],
             'scope': 'The earlier general own-chop reaction reset is an unpromoted engineering hypothesis with six known author regressions, not an already confirmed universal rule.'},
        ],
        'code_evidence': [
            {'path': selection_path.relative_to(ROOT).as_posix(), 'lines': [128,153],
             'meaning': 'Partners require same-kind ordinary contact, bounded existing gap and held open/close sides. The nearby-chop test is relative to each endpoint: Aug4 sees none, Aug7 sees Aug5/6; this creates asymmetric stop contexts.'},
            {'path': selection_path.relative_to(ROOT).as_posix(), 'lines': [208,260],
             'meaning': 'Only entry_context_only events enter forbidden/pattern counting. Ordinary reaction path has repeated-entry termination with a clean_hold exception; it has no universal break on every own chop.'},
            {'path': termination_path.relative_to(ROOT).as_posix(), 'lines': [13,20,46,75],
             'meaning': 'Preserves a prior closed repeated-LP stop erased by later chop reclassification, with identity/clock and current-pattern requirements. It is not generic chop termination.'},
        ],
        'conclusion': {
            'formation_invalidity_proved': False, 'reaction_quality_bug_proved': False,
            'precise_technical_question': 'Can a first contact use its later partner to authorize one qualifying reaction when that same partner has no independent stopping basis because of the intervening own chop? Existing holding formation and historical contacts must survive whatever answer is adopted for reaction attribution.',
            'current_asymmetry': 'Aug4 clean_hold [286,289] known289; Aug7 basis null with own chop [287,288]. The credited Aug4-to-Aug13 movement spans that chop. This is a reproducible quality dependency, not proof that the group cannot exist.',
            'not_an_author_rule': 'No primary or direct author source reviewed here establishes mandatory termination at every own chop. A new universal reset would repeat the rejected 20261026 experiment.',
            'next_step': 'Test a narrowly scoped endpoint-consistency/physical-movement contract separately from group existence. Preserve separated holding and explicit LP exceptions, and do not activate it from this one case.'
        },
        'possible_question': {
            'status': 'NOT_ASKED_CONDITIONAL_ON_TECHNICAL_REVIEW',
            'question': 'Is the Low of August 4, 2025 at 114061.7, together with the August 7 near contact, an independent useful level in this sequence, despite the August 5-6 penetrations, or only a local stage of the rise? The historical mirror on August 2 and later October 21 contact should remain visible in the chart.',
            'reason_not_repeat': 'No exact author decision for this line was found in the bounded sources. Do not repeat the already answered August 9 / July 10 or 116123 questions.',
            'send_now': False,
        },
    }
    bindings[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks['source_hashes_stable'] = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p,h in bindings.items())
    report['all_checks_passed'] = all(checks.values())
    report['source_hashes'] = dict(sorted(bindings.items()))
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / 'report.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'checks': len(checks),
                      'failed': [k for k,v in checks.items() if not v], 'sources': len(bindings),
                      'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
