"""Reproduce the bounded J0232 source/identity audit from frozen saved outputs.

No detector, PN solver, selector, training, or network call is executed.
The only output is report.json beside this file. Run with python -B audit.py.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge/catalog').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE = T / 'author_90422_rejection_20261123'
STAGE = T / 'author_88560_group_20261124'
DAY = 86_400_000
SOURCES, CHECKS = {}, []


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    path = Path(path)
    data = path.read_bytes()
    SOURCES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return data.decode('utf-8-sig')


def load(path):
    return json.loads(read(path))


def check(name, passed):
    CHECKS.append({'name': name, 'passed': bool(passed)})
    if not passed:
        raise AssertionError(name)


def excerpt(path, start, end, relevance):
    text = read(path)
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': SOURCES[path.relative_to(ROOT).as_posix()],
            'start_line': start, 'end_line': end,
            'text': '\n'.join(text.splitlines()[start - 1:end]), 'relevance': relevance}


def compact_event(event, offset=0):
    out = {k: event.get(k) for k in ['index', 'indices', 'kind', 'price', 'role', 'known_index',
            'confirms_level', 'entry_context_only', 'reaction_atr', 'reaction_confirmed_index']}
    for key in ['index', 'known_index', 'reaction_confirmed_index']:
        if out[key] is not None:
            out[key] += offset
    out['indices'] = [i + offset for i in (out['indices'] or [event['index']])]
    return out


def main():
    check('output_directory_is_only_authorized_J0232_review', HERE == STAGE / 'J0232_review')
    read(Path(__file__))
    # Frozen parent manifests bind candidate/results and the preceding completed stage.
    baseline = load(STAGE / 'frozen_baseline.json')
    previous = load(STAGE / 'frozen_previous_stage.json')
    protected = {**baseline, **previous}
    frozen_failures = [p for p, digest in protected.items() if not (ROOT / p).is_file() or sha(ROOT / p) != digest]
    check('frozen_baseline_and_preceding_stage_match', not frozen_failures)

    journal_text = read(ROOT / '_knowledge_base/user_level_feedback.jsonl')
    lines = journal_text.splitlines()
    source = json.loads(lines[231])
    snapshot = load(BASE / 'public_result/snapshot.json')
    raw = load(BASE / 'public_result/preselection.json')
    market = load(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars = [b for b in market['bars'] if b['open_time_ms'] + DAY <= snapshot['as_of_ms']]
    audit = {a['price']: a for a in snapshot['selection_audit']}
    raw_by_price = {r['price']: r for r in raw}
    dates = {b['open_time'][:10]: i for i, b in enumerate(bars)}
    inventory = load(T / 'level_group_coverage_20261123/source_inventory.json')
    preceding = load(T / 'J0234_january_admission_20261124/J0238_review/report.json')
    next_actions = load(T / 'J0234_january_admission_20261124/next_actions.json')
    apr5_answer = load(T / 'confirmed_limit_strength_20261019/author_reply.json')
    apr5_question = load(T / 'weak_local_selection_20261019/pending_Apr5_question.json')
    prefs = load(T / 'author_oct26_reaction_20261123/source_preferences_v45.json')
    no_single = load(T / 'mirror_native_integration_20261023/author_independent_foundations.json')

    check('frozen_public_snapshot_bound', SOURCES[(BASE / 'public_result/snapshot.json').relative_to(ROOT).as_posix()] == baseline[(BASE / 'public_result/snapshot.json').relative_to(ROOT).as_posix()])
    check('closed_bar_count_701', len(bars) == snapshot['closed_D1_count'] == 701)
    check('raw_and_audit_count_687', len(raw) == len(audit) == 687)
    check('current_working_count_18', sum(a['decision'] == 'kept' for a in audit.values()) == 18)
    check('J0232_source_exact_identity', source['price'] == 84288.0 and source['bsu']['time'].startswith('2025-04-11'))
    check('J0232_source_rejects_working_reaction', source['reason_codes'] == ['нет_реакции'] and source['action'] == 'hide_robot_level')
    check('source_inventory_points_to_exact_line', next(x for x in inventory['records'] if x['id'] == 'LEVEL-J0232')['author_source']['line'] == 232)
    check('preceding_stage_left_this_audit_open', preceding['next_unfinished_step']['id'] == 'LEVEL-J0232' and not preceding['next_unfinished_step']['that_semantic_bridge_audit_completed_here'])
    check('preceding_queue_contains_changed_pair_task', any(x['id'] == 'J0232_changed_dated_mirror_pair' for x in next_actions))

    offset = dates[source['structure']['bsu_time'][:10]] - source['structure']['bsu_index']
    check('source_window_offset_resolved_by_date', offset == 152)
    source_pair = [i + offset for i in source['structure']['mirror_pair']]
    check('original_pair_171H_178L', source_pair == [171, 178])
    source_events = [compact_event(e, offset) for e in source['structure']['events']]
    source_ordinary = [e for e in source_events if e['confirms_level']]
    check('Apr19_already_in_original_review', any(e['index'] == 179 and e['kind'] == 'L' and e['price'] == 84324.1 for e in source_ordinary))

    def identity(i, kind):
        bar = bars[i]
        return {'global_index': i, 'journal_window_index': i - offset,
                'date_UTC': bar['open_time'][:10], 'wick': kind,
                'price': bar['high' if kind == 'H' else 'low'],
                'OHLC': {k: bar[k] for k in ['open', 'high', 'low', 'close']},
                'known_after_close_ms': bar['open_time_ms'] + DAY,
                'known_after_close_UTC': datetime.fromtimestamp((bar['open_time_ms'] + DAY) / 1000, timezone.utc).isoformat()}

    identities = [identity(i, k) for i, k in [(164, 'H'), (165, 'H'), (171, 'H'), (178, 'L'), (179, 'L'), (180, 'L')]]
    for i, k, price in [(165, 'H', 84244.0), (171, 'H', 84288.0), (178, 'L', 84250.0), (179, 'L', 84324.1)]:
        check('dated_market_wick_' + str(i), identity(i, k)['price'] == price)
    exact_apr5 = next(x for x in prefs['author_working_selection_reviews'] if x['id'] == 'A20261019_APR5_EXISTS_WEAK_CHOP')
    check('Apr5_question_binds_precise_wick', apr5_question['price'] == 84244.0 and apr5_question['origin_date_UTC'] == '2025-04-05')
    check('Apr5_exact_reply_not_new_assistant_label', apr5_answer['exact_user_answer'].startswith(exact_apr5['exact_source_paragraph']))
    check('Apr5_exists_but_not_working', exact_apr5['existence'] is True and exact_apr5['working_selection'] is False)
    check('Apr5_author_window_Feb26_Apr21', exact_apr5['historical_evidence_window']['start'] == '2025-02-26' and exact_apr5['historical_evidence_window']['end'] == '2025-04-21')
    check('Apr5_no_runtime_blacklist', not exact_apr5['runtime_price_blacklist_authorized'] and not exact_apr5['universal_all_context_price_rejection'])
    check('no_mandatory_single_strong_BSU', no_single['interpretation']['mandatory_single_strong_formative_bar'] is False)

    rows = []
    for price in [84288.0, 84324.1, 84244.0, 84250.0, 84254.3]:
        a, r = audit[price], raw_by_price[price]
        own = a['independent_strength']
        p, native = own['profile'], r['structure']
        own_events = [compact_event(e) for e in p['events']]
        native_events = [compact_event(e, offset) for e in native['events']]
        ordinary_keys = {(e['index'], e['kind']) for e in own_events if e['confirms_level']}
        source_keys = {(171, 'H'), (178, 'L')}
        quality = a.get('channel_standalone_stop_quality', {})
        check('current_rejected_' + str(price), a['decision'] == 'rejected')
        check('exact_origin_wick_' + str(price), own['exact_origin_wick'])
        check('own_view_does_not_authorize_admission_' + str(price), own['working_admission_authorized'] is False and own['entry_permission'] is False)
        rows.append({'price': price, 'origin': identity(a['bsu_index'], p['kind']),
            'current_decision': a['decision'], 'current_reasons': a['reasons'],
            'representative_price': a.get('representative_price'), 'stronger_price': a.get('stronger_price'),
            'score_own': own['score'], 'score_native': a['native_admission_strength_score'],
            'own_mirror_pair': p['mirror_pair'], 'own_precise_mirror': p['precise_mirror'],
            'native_mirror_pair_global': [i + offset for i in (native['mirror_pair'] or [])],
            'native_precise_mirror': native['precise_mirror'],
            'source_pair_same_as_current_own_pair': source_pair == p['mirror_pair'],
            'both_original_core_wicks_current_ordinary': source_keys <= ordinary_keys,
            'source_label_automatically_transferred': False,
            'own_events_Apr4_Apr21': [e for e in own_events if 164 <= e['index'] <= 181],
            'native_events_Apr4_Apr21': [e for e in native_events if 164 <= e['index'] <= 181],
            'all_own_ordinary_contacts': [e for e in own_events if e['confirms_level']],
            'own_stopping_contexts': own['stopping_contexts'],
            'native_stopping_contexts': a['stopping_contacts'],
            'own_working_reaction_episodes': own['reaction_episodes'],
            'native_working_reaction_episodes': a['reaction_episodes'],
            'own_origin_strength_evidence': own['origin_strength_evidence'],
            'native_original_foundation_valid': a['origin_evidence'].get('original_foundation_valid'),
            'independent_mirror_formation': a.get('independent_mirror_formation'),
            'channel_context': a.get('channel_context'),
            'channel_standalone_stop_quality': {k: quality.get(k) for k in ['reaction_episodes', 'native_admission_score', 'original_native_admission_score', 'excluded_stop_contacts', 'removed_channel_comparison_score', 'evaluation_known_index', 'earliest_historical_policy_availability_claimed']}})

    by_price = {r['price']: r for r in rows}
    for price in [84288.0, 84324.1]:
        r = by_price[price]
        check('changed_current_core_' + str(price), r['own_mirror_pair'] == [165, 179])
        check('strict_original_pair_identity_does_not_match_' + str(price), not r['source_pair_same_as_current_own_pair'] and not r['both_original_core_wicks_current_ordinary'])
        check('Apr18_current_role_chop_' + str(price), any(e['index'] == 178 and e['role'] == 'chop' and not e['confirms_level'] for e in r['own_events_Apr4_Apr21']))
        check('Apr19_own_stopping_basis_missing_' + str(price), next(c for c in r['own_stopping_contexts'] if c['index'] == 179)['basis'] is None)
        check('own_positive_episode_from_Apr5_not_Apr11_or_Apr19_' + str(price), [e['best']['index'] for e in r['own_working_reaction_episodes']] == [165])
        check('channel_quality_removes_nonindependent_Apr5_stop_' + str(price), any(x['index'] == 165 and x['prior_index'] == 164 for x in r['channel_standalone_stop_quality']['excluded_stop_contacts']))
    check('84288_current_reason', audit[84288.0]['reasons'] == ['no_fast_strong_reaction'] and not audit[84288.0]['reaction_episodes'])
    check('84324_current_reason', audit[84324.1]['reasons'] == ['weak_channel_interior'])
    check('84288_native_formation_uses_Apr11_Apr19', [c['index'] for c in audit[84288.0]['origin_evidence']['independent_mirror_group_admission']['formation_group']['contacts']] == [171, 179])
    check('Apr5_prior_high_prevents_new_incoming_stop', bars[164]['high'] > bars[165]['high'])
    check('adjacent_distinct_held_group_preserved', by_price[84244.0]['own_mirror_pair'] == by_price[84250.0]['own_mirror_pair'] == [165, 178])
    check('held_group_has_its_own_saved_episode', any(e['best']['stopping_context']['basis'] == 'clean_hold' for e in by_price[84250.0]['own_working_reaction_episodes']))
    check('held_group_not_erased_by_J0232_label', audit[84244.0]['reasons'] == audit[84250.0]['reasons'] == ['same_area_qualified_origin'])

    line_geometry = [{'line_price': p, 'Apr18_Low': bars[178]['low'],
        'downward_penetration_percent': max(0, p - bars[178]['low']) / p * 100,
        'at_or_beyond_existing_003_percent': max(0, p - bars[178]['low']) / p >= 0.0003,
        'interpretation': 'Arithmetic explains non-luft geometry only; complete chop/LP role comes from the saved profile.'}
        for p in [84244.0, 84250.0, 84288.0, 84324.1]]
    check('Apr18_is_beyond_luft_at_84288_and_84324', all(x['at_or_beyond_existing_003_percent'] for x in line_geometry if x['line_price'] in [84288.0, 84324.1]))
    historical_window = [dict(global_index=i, **{k: b[k] for k in ['open_time', 'open_time_ms', 'open', 'high', 'low', 'close']},
        price_84244_within_HighLow=b['low'] <= 84244.0 <= b['high'],
        open_and_close_straddle_84244=(b['open'] - 84244.0) * (b['close'] - 84244.0) < 0)
        for i, b in enumerate(bars) if '2025-02-26' <= b['open_time'][:10] <= '2025-04-21']
    check('complete_author_named_window_includes_prewindow_history', len(historical_window) == 55 and historical_window[0]['global_index'] == 127 and historical_window[-1]['global_index'] == 181)

    lectures = ROOT / 'knowledge/catalog/lectures'
    primary = [
        excerpt(lectures / '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md', 455, 491,
            'Historical foundation and later confirmations are separate roles. Later explicit group-foundation instruction prevents reading this as a mandatory single strong BSU.'),
        excerpt(lectures / '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md', 35, 59,
            'Close opposing contacts support mirror structure; matching prices alone do not identify two dated formations or grant a reviewed working line.'),
        excerpt(lectures / '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md', 439, 499,
            'Later touches can coexist with weak local quality inside a clear channel; the continuation example explicitly prevents a blanket ban on all local levels.'),
    ]
    selection_path = BASE / 'candidate/engine/level_selection.py'
    selection_text = read(selection_path)
    check('native_no_fast_reaction_gate_still_present', "if not episodes and held_limit is None:reasons.append('no_fast_strong_reaction')" in selection_text)
    code_evidence = [{'path': selection_path.relative_to(ROOT).as_posix(), 'sha256': SOURCES[selection_path.relative_to(ROOT).as_posix()],
        'lines': [{'line': i, 'text': line} for i, line in enumerate(selection_text.splitlines(), 1)
                  if 'no_fast_strong_reaction' in line or 'weak_channel_interior' in line]}]
    check('protected_files_unchanged_after_read_only_audit', all((ROOT / p).is_file() and sha(ROOT / p) == digest for p, digest in protected.items()))

    report = {
        'schema': 'J0232_dated_source_and_current_core_review_v1',
        'reproduce': 'python -B ' + Path(__file__).relative_to(ROOT).as_posix(),
        'scope': {'saved_output_review_only': True, 'source_group': 'LEVEL-J0232', 'candidate': (BASE / 'candidate').relative_to(ROOT).as_posix(),
                  'as_of_ms': snapshot['as_of_ms'], 'last_closed_cutoff_ms': bars[-1]['open_time_ms'] + DAY,
                  'native_full_pipeline_or_PN_rerun': False, 'fresh_prefix_replay': False,
                  'candidate_or_runtime_or_root_files_edited': False, 'earliest_full_engine_admission_proved': False},
        'author_source': {'path': '_knowledge_base/user_level_feedback.jsonl', 'line': 232,
            'line_sha256': hashlib.sha256(lines[231].encode('utf-8')).hexdigest(),
            'recorded_at': source['recorded_at'], 'action': source['action'], 'review_mode': source['review_mode'],
            'price': source['price'], 'bsu': source['bsu'], 'reason_codes': source['reason_codes'], 'exact_note': source['note'],
            'source_original_mirror_pair_global': source_pair, 'original_events_April': [e for e in source_events if e['index'] <= 181],
            'old_profile_uses_its_historical_ATR_values_not_current_author_scale': True},
        'dated_OHLC_identities': identities,
        'April5_separate_direct_author_correction': {'exact_reply': apr5_answer['exact_user_answer'],
            'preceding_question': apr5_question, 'current_exact_supervision': exact_apr5,
            'note': 'The old pending question file is historical; the later exact reply and v45 resolve Apr5. Dec1 paragraph is retained as source context, not transferred as a J0232 price label.'},
        'current_rows': rows, 'Apr18_line_relative_geometry': line_geometry,
        'author_named_history': {'window': ['2025-02-26', '2025-04-21'], 'bars': historical_window,
            'observations_only': 'Spanning/body-straddle fields are descriptive OHLC geometry, not a new chop classifier, reaction rule, or author count.'},
        'semantic_bridge': {
            'original_pair': [identity(171, 'H'), identity(178, 'L')],
            'current_own_pair_84288_and_84324': [identity(165, 'H'), identity(179, 'L')],
            'current_precise_or_native_formation_pair_84288': [identity(171, 'H'), identity(179, 'L')],
            'exact_dated_pair_identity_preserved': False,
            'Apr19_was_already_reviewed_as_source_confirmation': True,
            'Apr5_has_separate_direct_weak_level_supervision': True,
            'historical_continuity_supported': 'The current pair reuses Apr19 already visible in J0232 and Apr5 separately reviewed as weak over Feb26-Apr21. Rechoosing these dates is not evidence of a newly approved working foundation.',
            'strict_group_matcher_should_be_relaxed': False,
            'price_blacklist_authorized': False,
            'all_neighboring_aliases_author_equivalent': False,
            'neighboring_84244_84250_84254_group': 'Distinct dated pair Apr5/Apr18 and saved clean-hold Apr18/19. It remains in raw; its present representatives lose same-area/spacing. This is not silently relabelled as the exact J0232 pair.'},
        'current_quality_explanation': [
            '84288 exists via a native Apr11/Apr19 mirror certificate but has no native working reaction; no_fast_strong_reaction preserves the working refusal.',
            '84324.1 retains physical/own Apr5-to-Apr8 decline, but the channel comparison removes a nonindependent incoming-stop claim because Apr4 High84736 already exceeded Apr5 High84244. Its current refusal is weak_channel_interior, not nonexistence.',
            'The raw Apr19 long-horizon departure is not a saved own stopping reaction at 84288/84324.1. Apr18 is chop at these quoted lines, so the distinct Apr18/19 clean hold at lower lines cannot be copied across.',
            'Current channel context and current exclusions are retrospective saved decisions. Their current availability is not proof of historical rejection or historical native admission.'
        ],
        'primary_KB': primary, 'no_single_strong_origin_instruction': no_single,
        'code_evidence': code_evidence,
        'review_status': {'bounded_source_and_role_mapping_complete': True, 'new_author_question_required_now': False,
            'reason_not_to_reask': 'Both J0232 no-reaction rationale and Apr5 weak/chopped explanation are already explicit; current relevant rows are excluded. Neither old approval nor refusal is invented for another exact pair.',
            'new_author_question': None, 'still_unproved': ['earliest historical native admission/selection for each changed pair',
                'behavior of every historical prefix or every later independently formed group',
                'universal semantic equivalence of nearby dated pairs'],
            'next_technical_work_if_needed': 'Use dated source roles to review any actually selected later independent formation; retain current exclusions and exact-pair identity. No additional full pipeline is needed for this saved current-source audit.',
            'label_changes_allowed': False, 'candidate_behavior_changes_allowed': False, 'production_promotion_allowed': False,
            'all_385_sources_semantically_completed_claimed': False},
        'protected_file_count': len(protected), 'source_hashes': SOURCES,
        'checks': CHECKS, 'check_summary': {'passed': sum(x['passed'] for x in CHECKS), 'total': len(CHECKS), 'all_passed': all(x['passed'] for x in CHECKS)}
    }
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'output': (HERE / 'report.json').relative_to(ROOT).as_posix(), 'checks': report['check_summary'], 'source_hashes': len(SOURCES), 'protected_files': len(protected)}))


if __name__ == '__main__':
    main()
