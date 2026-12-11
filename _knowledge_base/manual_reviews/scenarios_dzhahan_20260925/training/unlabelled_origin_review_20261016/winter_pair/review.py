"""Read-only, bounded review of the Dec13/Jan4 competing BTC origins.

Run with Python from any cwd. Writes only review.json next to this script.
Replays channel attachment for four/five saved profiles, never the PN graph.
Prices below identify reviewed records and controls; no detector is modified.
"""
from copy import deepcopy
from datetime import datetime, timezone
import ast
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
CUR = T / 'mirror_availability_20261016'
OLD = T / 'author_97963_roles_20261015'
V13 = T / 'author_reaction_priority_20261016'
ALIGN = T / 'author_correction_kb_alignment_20261007/levels'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86400000
PAIR = (90589.8, 90599.9)
BOUNDARIES = (86148.4, 86252.6, 91254.5, *PAIR)
bindings = {}
checks = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    bindings[path.relative_to(ROOT).as_posix()] = sha(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def check(name, condition):
    checks.append({'name': name, 'passed': bool(condition)})
    if not condition:
        raise AssertionError(name)


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def source_lines(path, start, end):
    lines = bind(path).read_text(encoding='utf-8').splitlines()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path),
            'start_line': start, 'end_line': end,
            'text': '\n'.join(lines[start - 1:end])}


def function_source(path, name):
    text = bind(path).read_text(encoding='utf-8')
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(text, node)


def main():
    protected = [*sorted((CUR / 'candidate').rglob('*.py')),
                 V13 / 'source_preferences_v13.json', ROOT / '_knowledge_base/user_level_feedback.jsonl',
                 T / 'ACTIVE_SCENARIO_MODEL.json']
    before = {str(p): sha(p) for p in protected}
    for p in protected:
        bind(p)
    bind(Path(__file__))
    read(CUR / 'next_level_review_queue.json')
    prefs = read(V13 / 'source_preferences_v13.json')
    market = read(RAW)['bars']
    rows = {
        'old24': read(OLD / 'candidate_checks/baseline_preselection.json'),
        'v13': read(V13 / 'result/preselection.json'),
        'current': read(CUR / 'result/preselection.json'),
    }
    snapshots = {
        'old24': read(OLD / 'candidate_checks/baseline_snapshot.json'),
        'v13': read(V13 / 'result/snapshot.json'),
        'current': read(CUR / 'result/snapshot.json'),
    }
    by_price = {stage: {x['price']: x for x in xs} for stage, xs in rows.items()}
    audits = {stage: {x['price']: x for x in snap['selection_audit']} for stage, snap in snapshots.items()}
    offset = audits['current'][PAIR[0]]['bsu_index'] - by_price['current'][PAIR[0]]['bsu_index']
    check('saved_window_offset_152', offset == 152)
    check('current_raw598_working25', len(rows['current']) == 598 and
          sum(x['decision'] == 'kept' for x in snapshots['current']['selection_audit']) == 25)
    check('no_changes_to_pair_since_v13', all(by_price['v13'][p] == by_price['current'][p]
          and audits['v13'][p] == audits['current'][p] for p in PAIR))

    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014')]
    candidate = CUR / 'candidate'
    package_name = '_bounded_winter_pair_review'
    spec = importlib.util.spec_from_file_location(package_name, candidate / '__init__.py',
                                                submodule_search_locations=[str(candidate)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[package_name] = package
    spec.loader.exec_module(package)
    geometry = importlib.import_module(package_name + '.engine.level_structure')
    discovery = importlib.import_module(package_name + '.engine.level_discovery')
    bars = [discovery.Bar(x['open_time_ms'], x['open'], x['high'], x['low'], x['close'], 0.)
            for x in market if x['open_time_ms'] + DAY <= snapshots['current']['as_of_ms']][offset:]
    atrs = geometry.atr_series(bars, 14)
    params = geometry.StructureParams()
    bind(T / 'level_chop_context_20261014/chop_context.py')
    for name in ('profile_priority', 'same_price_zone', 'attach_channels'):
        check('old_and_current_' + name + '_identical',
              function_source(candidate / 'engine/level_structure.py', name) ==
              function_source(OLD / 'candidate/engine/level_structure.py', name))

    def profile(stage, price):
        return by_price[stage][price]['structure']

    def priority(p):
        return [x if x != float('inf') else 'positive_infinity' for x in geometry.profile_priority(p)]

    def winner(profiles):
        return sorted(profiles, key=geometry.profile_priority)[0]['price']

    old_pair = [profile('old24', p) for p in PAIR]
    current_pair = [profile('current', p) for p in PAIR]
    check('same_zone_geometry', geometry.same_price_zone(*current_pair, params))
    check('old_pair_priority_selects_Dec13', winner(old_pair) == 90589.8)
    check('current_pair_priority_selects_Jan4', winner(current_pair) == 90599.9)
    check('unchanged_working_scores', all(audits['old24'][p]['strength_score'] ==
          audits['current'][p]['strength_score'] for p in PAIR))
    check('loser_Dec13_has_higher_working_score', audits['current'][90589.8]['strength_score'] >
          audits['current'][90599.9]['strength_score'])
    check('Dec13_actual_same_area_reason', audits['current'][90589.8]['reasons'] == ['same_area_qualified_origin']
          and audits['current'][90589.8]['representative_price'] == 90599.9)
    check('Jan4_actual_kept', audits['current'][90599.9]['decision'] == 'kept')
    check('neither_origin_has_current_leg_displacement', all(not audits['current'][p].get('own_current_leg_evidence') for p in PAIR))

    replay = {}
    for name, stage, included in (
        ('old_four_profiles', 'old24', BOUNDARIES[1:]),
        ('current_five_profiles', 'current', BOUNDARIES),
        ('current_without_86148_4_control', 'current', BOUNDARIES[1:]),
    ):
        profiles = [deepcopy(profile(stage, p)) for p in included]
        for p in profiles:
            p['strength_score'] -= min(2, len(p['channels']))
            p['channels'] = []
        geometry.attach_channels(bars, profiles, params, atrs)
        replay[name] = {str(p['price']): {'channels': p['channels'], 'strength_score': p['strength_score'],
                                       'priority': priority(p)} for p in profiles}
        if name != 'current_without_86148_4_control':
            check(name + '_exact_saved_channels', all(p['channels'] == profile(stage, p['price'])['channels'] for p in profiles))
        else:
            check('removing_new_boundary_restores_old_pair_priority_in_control',
                  winner([p for p in profiles if p['price'] in PAIR]) == 90589.8)
    old_channel = profile('old24', 86252.6)['channels'][0]
    new_channel = profile('current', 90599.9)['channels'][0]
    new_partner_channel = profile('current', 86148.4)['channels'][0]
    start, end = new_channel['start_index'], new_channel['end_index']
    inside = {str(p): sum(86252.6 <= b.close <= p for b in bars[start:end + 1]) for p in PAIR}
    marginal = [{'global_index': i + offset, 'date_UTC': utc(b.open_time), 'close': b.close}
                for i, b in enumerate(bars) if start <= i <= end and PAIR[0] < b.close <= PAIR[1]]
    check('channel_60_percent_boundary_exactly_one_close', inside == {'90589.8': 17, '90599.9': 18}
          and len(marginal) == 1 and marginal[0]['global_index'] == 412 and marginal[0]['close'] == 90598.)
    check('old_channel_overlap_blocks_new_lower_partner', geometry.channel_overlap(old_channel, new_channel) >= .5)
    check('new_higher_channel_score_takes_old_upper', new_partner_channel['score'] > old_channel['score']
          and new_partner_channel['upper'] == old_channel['upper'])
    check('channel_is_prior_price_context_not_Jan4_own_movement', end < profile('current', 90599.9)['bsu_index'])

    old_params = read(OLD / 'candidate_checks/baseline546_params.json')
    old_veto = [e for e in old_params['automatic_origin_events'] if e['origin_price'] == 88560.1
                and 254 in e.get('indices', [])]
    graph = read(CUR / 'result/historical_PN_context.json')
    old_parent = next(x for x in graph['full_history_resolution']['nodes'] if x['origin']['price'] == 88560.1)
    check('old_86148_4_excluded_by_foreign_LP2', 86148.4 not in by_price['old24'] and len(old_veto) == 1
          and old_veto[0]['role'] == 'false_breakout_two_bar'
          and any(x['price'] == 86148.4 for x in old_veto[0]['suppressed_contacts']))
    check('current_86148_4_present', 86148.4 in by_price['current'])
    check('old_parent_suppressed_in_current_saved_full_PN_graph', old_parent['status'] == 'suppressed'
          and old_parent['active_parent'] is False and old_parent['attempts'][0]['relations'][0]['parent_price'] == 85007.7)
    check('old_parent_no_current_constraint_authority', not any(x.get('origin_price') == 88560.1 for x in graph['events'])
          and not any(x.get('price') == 88560.1 for x in graph['full_history_resolution']['retained_origins']))

    pair_records = []
    event_keys = ('index', 'time', 'kind', 'price', 'role', 'known_index', 'confirms_level', 'entry_context_only',
                  'reaction_atr', 'reaction_confirmed_index', 'atr', 'gap_atr', 'contact_rule')
    for price in PAIR:
        row, s, a = by_price['current'][price], profile('current', price), audits['current'][price]
        index = a['bsu_index']
        o = a['origin_evidence']
        check(str(price) + '_ordinary_mirror_admission_no_own_reaction', o['own_mirror_research_route']
              and not o['original_foundation_valid'] and o['own_reactions'] == []
              and not a['confirmed_inflection'] and not row['inflection_check'])
        check(str(price) + '_independent_of_new_typed_mirror_observer', o['own_mirror_witness']['schema'] ==
              'research_own_ordinary_mirror_witness_v1')
        check(str(price) + '_same_four_ordinary_contacts',
              [e['index'] for e in s['events'] if e['confirms_level']] == [265, 274, 287, 304])
        check(str(price) + '_only_later_fast_reaction', [e['index'] for e in a['reaction_episodes']] == [456])
        check(str(price) + '_ordinary_witness_prefix_is_closed', o['own_mirror_witness']['known_at_ms'] == market[439]['open_time_ms'] + DAY
              and o['own_mirror_witness']['fresh_prefix_validated'])
        pair_records.append({'price': price, 'origin': {'global_index': index, 'local_index': row['bsu_index'],
            'date_UTC': a['bsu_time'], 'kind': s['kind'], 'OHLC': {k: market[index][k] for k in ('open', 'high', 'low', 'close')},
            'author_prior_closed_ATR5': atrs[row['bsu_index']], 'body_ATR': o['bsu_body_atr'],
            'bar_closed_at_UTC': utc(market[index]['open_time_ms'] + DAY)},
            'old_selection': audits['old24'][price], 'current_selection': a,
            'old_structural_score': profile('old24', price)['strength_score'],
            'current_structural_score': s['strength_score'], 'profile_priority_old': priority(profile('old24', price)),
            'profile_priority_current': priority(s), 'channels': s['channels'], 'precise_mirror': s['precise_mirror'],
            'profile_qualification': {'local_index': s['qualified_index'], 'global_index': s['qualified_index'] + offset,
                                     'closed_at_UTC': utc(bars[s['qualified_index']].open_time + DAY)},
            'ordinary_events_local_indices': [{k: e.get(k) for k in event_keys} for e in s['events'] if e['confirms_level']],
            'later_fast_reaction_closed_at_UTC': utc(market[a['reaction_episodes'][0]['best']['known_index']]['open_time_ms'] + DAY)})

    registry = read(ALIGN / 'correction_registry.json')
    coverage = read(ALIGN / 'historical_author_journal_coverage.json')
    prior_audit = read(V13 / 'changed_origins_review.json')
    manual = read(ROOT / '_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json')
    archives = sorted({s['path'] for x in registry for s in x.get('author_sources', []) if s.get('path', '').endswith('.jsonl')})
    journal_results = []
    excluded_nearby = []
    for path in archives:
        records = [json.loads(line) for line in bind(ROOT / path).read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        matches = [{'line': i + 1, 'record': x} for i, x in enumerate(records) if x.get('price') in PAIR
                   and x.get('symbol') == 'BTCUSDT' and x.get('interval') == '1d']
        journal_results.append({'path': path, 'row_count': len(records), 'exact_price_author_event_matches': matches})
        check(path + '_no_exact_pair_label', not matches)
        if path == '_knowledge_base/user_level_feedback.jsonl':
            excluded_nearby = [{'line': i + 1, 'record': x} for i, x in enumerate(records) if x.get('price') == 90513.6]
    historical_versions = []
    for entry in coverage['commits']:
        if not entry['journal_present']:
            continue
        proc = subprocess.run(['git', 'show', entry['commit'] + ':_knowledge_base/user_level_feedback.jsonl'],
                              cwd=ROOT, capture_output=True, check=True)
        digest = hashlib.sha256(proc.stdout).hexdigest()
        records = [json.loads(line) for line in proc.stdout.decode('utf-8-sig').splitlines() if line.strip()]
        matches = [x for x in records if x.get('price') in PAIR and x.get('symbol') == 'BTCUSDT' and x.get('interval') == '1d']
        check('historical_journal_' + entry['commit'][:8], digest == entry['sha256'] and not matches)
        historical_versions.append({'commit': entry['commit'], 'path': '_knowledge_base/user_level_feedback.jsonl',
                                    'sha256': digest, 'record_count': len(records), 'exact_pair_event_matches': matches})
    check('90513_6_is_distinct_2024_inflection_refusal', len(excluded_nearby) == 1
          and excluded_nearby[0]['record']['bsu']['time'].startswith('2024-12-05')
          and excluded_nearby[0]['record']['review_mode'] == 'inflection')
    check('registry_no_exact_pair_author_target', not any(x.get('target', {}).get('price') in PAIR for x in registry))
    check('prior_bounded_audit_marks_both_unknown', all(next(x for x in prior_audit['records'] if x['price'] == p)['direct_author_status'] == 'unknown' for p in PAIR))
    check('structured_manual_review_no_pair_origin', not any(x.get('bsu_date') in ('2025-12-13', '2026-01-04') or x.get('price_approx') in PAIR for x in manual['levels']))

    primary = [source_lines(ROOT / 'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md', 455, 527),
               source_lines(ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md', 35, 95)]
    code = [source_lines(candidate / 'engine/level_structure.py', 18, 44),
            source_lines(candidate / 'engine/level_structure.py', 709, 810),
            source_lines(candidate / 'engine/level_selection.py', 499, 541)]
    for source in primary:
        check('v13_primary_binding_' + source['path'].split('/')[-2][:8], source['sha256'] in json.dumps(prefs))
    check('protected_candidate_preferences_journal_model_unchanged', before == {str(p): sha(p) for p in protected})

    report = {'schema': 'bounded_unlabelled_winter_origin_pair_review_v1',
        'reproduce': 'python ' + Path(__file__).relative_to(ROOT).as_posix(),
        'scope': 'Saved old24/current/v13 native profiles and audits; four/five-profile channel replay; no full PN graph recomputation, no candidate/state/label edits.',
        'all_checks_passed': all(x['passed'] for x in checks), 'checks': checks,
        'author_status': {'90589.8': 'unknown', '90599.9': 'unknown'},
        'new_author_question_required': False, 'author_label_change_allowed': False,
        'candidate_change_proposed': False, 'production_promotion_allowed': False,
        'finding': 'The working representative switches solely at the observed structural priority: Jan4 receives one historical channel bonus, while both working reaction scores remain unchanged. The saved change is mechanically reproduced, but an incorrect author preference has not been demonstrated.',
        'same_area_explanation': {
            'meaning': 'Both origins passed independent eligibility. The first eligible profile in profile_priority order represents the same price zone; the other receives same_area_qualified_origin. This is neither a claim that the losing raw level does not exist nor an author rejection.',
            'profile_priority_fields': ['descending exact count', 'reinforced round origin', 'clean limit group', 'descending group size', 'group first index', 'precise mirror present', 'mirror known index', 'descending STRUCTURAL strength', 'origin index', 'price'],
            'both_tie_until_structural_score': True,
            'zone_price_gap': abs(PAIR[1] - PAIR[0]), 'zone_width': params.merge_atr * current_pair[0]['precise_mirror']['formation_atr'],
            'engineering_merge_ATR': params.merge_atr, 'working_score_is_not_primary_same_area_sort_key': True,
            'current_leg_exception_applied': False, 'minimum_spacing_and_neighbor_filter_not_cause_of_Dec13_rejection': True},
        'records': pair_records,
        'channel_causal_chain': {'old_four_profile_channel': old_channel, 'new_partner_channel': new_partner_channel,
            'new_Jan4_price_channel': new_channel, 'inside_counts_out_of_30': inside, 'marginal_close': marginal,
            'replay': replay,
            'old_foreign_veto': old_veto,
            'current_saved_graph_old_parent': old_parent,
            'interpretation': 'Restored Dec2 Low 86148.4 wins the shared Jan11 High 91254.5 channel partner by 10.1667 versus 10.1333. The freed Low 86252.6 pairs with the Jan4 quoted price. Dec8 Close 90598 is inside 90599.9 but outside 90589.8, taking the 30-bar ratio from 17/30 to 18/30 and crossing existing 0.60. attach_channels adds 1, causing the same-area representative change.',
            'control_limit': 'Removing 86148.4 is a read-only four-profile diagnostic. It is not a proposal to drop a valid foundation or a full-corpus counterfactual replay.'},
        'foundation_and_strength_interpretation': {
            'own_participating_mirror': 'Both quote candidates use the same ordinary HighDec13/LowJan4 mirror and have no independent own stopped-movement reaction. Each own wick is a participant; they are alternatives around one mirror, not evidence for two independent main-turn foundations.',
            'later_strength': 'The only fast working reaction used for both prices is Jan21 High, available after Jan25 close (Jan26 00UTC). It is later ordinary reinforcement, not an own reaction at Dec13 or Jan4. The Jan4 raw profile has a later-confirmed departure, but stopping_contacts gives its own wick basis=null and the selector own_reactions remains empty.',
            'channel_context': 'The Jan4 quote receives an upper channel boundary from Nov25-Dec24 history; its own Low Jan4 lies after that episode. This is a historical price-context bonus, not proof that Jan4 stopped that channel or had a stronger own beginning.',
            'ordinary_not_typed_association': 'The pair passes the older own ordinary mirror admission route. The newly added score-zero historical_mirror_relations observer supplies neither admission nor strength for this pair.',
            'LP_strength': 'False-breakout/chop events are not ordinary confirming votes or positive reaction sources in this review.'},
        'time_scope': {'window_offset': offset, 'closed_bars': len(bars), 'snapshot_as_of_UTC': utc(snapshots['current']['as_of_ms']),
            'last_closed_cutoff_UTC': utc(bars[-1].open_time + DAY),
            'ordinary_mirror_constituent_validated_cutoff_UTC': utc(market[439]['open_time_ms'] + DAY),
            'channel_available_after_named_Jan13_bar_close_UTC': utc(bars[296].open_time + DAY),
            'earliest_actual_full_engine_selection_proved': False,
            'limit': 'Saved local prefix witness validates ordinary mirror contacts after Jan4 close; it does not prove actual whole-engine availability at that earliest date. Full selection and channel comparison here use the accepted current closed history.'},
        'author_evidence': {'journal_archives_reread': journal_results, 'historical_git_journals_reread': historical_versions,
            'historical_absent_versions_not_reread': [x['commit'] for x in coverage['commits'] if not x['journal_present']],
            'nearby_90513_6_explicitly_not_transferred': excluded_nearby,
            'primary_contexts': primary,
            'interpretation': 'Primary origin-quality context asks for the point of historical stopping/departure and separates it from later confirmation; mirror context supports close opposing contacts and later recurrence. Neither passage chooses Dec13 versus Jan4, prescribes 0.60 channel occupancy, adds 1 to a ranking score, or authorizes automatic replacement by a later origin.',
            'supersession': 'Older lecture statements that LP adds strength are not reactivated; current explicit exclusion of LP strength remains authoritative.'},
        'demonstrated_vs_unassessed': {
            'demonstrated': ['Channel-assignment change and exact same-area ranking mechanism', 'Dependence of that channel on one Close at the existing 0.60 threshold', 'No change in pair working scores or own-origin reactions', 'Old current-window PN parent loses authority in saved full-history graph'],
            'confirmed_bug': None,
            'engineering_concern': 'Origin choice can flip via historical channel context and a small inside-close boundary difference without stronger own beginning. This is reproducible model sensitivity; changing weights or reassigning the origin would require a justified general rule and wider validation.',
            'unassessed_author_choice': 'Which of the two exact wick origins the author would prefer remains unknown. Unknown is neither approval nor rejection; historical 90513.6 refusal concerns another price, date and inflection role.'},
        'follow_up': {'task': 'Assess whether historical channel context should determine the exact competing origin when neither origin has a stronger own beginning. First inventory equivalent cases and distinguish origin evidence from later reinforcement using primary contexts and existing exact author labels.',
            'status': 'diagnostic_next_task_only', 'new_formula_tested': False, 'new_numeric_threshold_proposed': False,
            'pair_specific_override_allowed': False, 'whole_corpus_formula_experiment_performed': False},
        'code_evidence': code,
        'checked_hashes': bindings}
    (OUT / 'review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'check_count': len(checks),
                      'bindings': len(bindings), 'report': str(OUT / 'review.json')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
