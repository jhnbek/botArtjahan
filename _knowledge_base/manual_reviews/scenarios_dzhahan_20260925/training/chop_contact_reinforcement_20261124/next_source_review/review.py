"""Read saved J0242 evidence; write only this folder's report, without engine runs."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = HERE.parent.parent
ROOT = T.parents[3]
used = {}


def read(path):
    path = Path(path)
    data = path.read_bytes()
    used[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def ref(path, pointer=''):
    return {'path': Path(path).relative_to(ROOT).as_posix(), 'pointer': pointer}


def main():
    journal_path = ROOT / '_knowledge_base/user_level_feedback.jsonl'
    data = journal_path.read_bytes()
    used[journal_path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    journal = json.loads(data.decode('utf-8-sig').splitlines()[241])
    review_path = ROOT / '_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json'
    original_review = read(review_path)
    benchmark_path = T / 'level_revision_20261013/history/benchmark.json'
    benchmark = next(x for x in read(benchmark_path)['records'] if x['id'] == 'LEVEL-J0242')
    contract_path = T / 'native_start_priority_20261120/next_quality_review/new_level_source_review.json'
    contract = read(contract_path)
    reply_path = T / 'author_oct26_reaction_20261123/author_reply.json'
    local_path = T / 'author_oct26_reaction_20261123/author_local_usage.json'
    reply, local = read(reply_path), read(local_path)
    resolution_path = T / 'author_oct26_reaction_20261123/resume_followup_resolution.json'
    resolution = read(resolution_path)
    object_path = T / 'author_oct26_reaction_20261123/object_review/report.json'
    object_review = read(object_path)
    preferences_path = T / 'author_88560_group_20261124/source_preferences_v46.json'
    preferences = read(preferences_path)
    market_path = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars = read(market_path)['bars']
    gate_path = HERE / 'J0242_active_Jan14.json'
    gate = read(gate_path)
    audit_paths = {name: T / f'same_area_evidence_20261124/replays/{name}/selection_audit.json'
                   for name in ('2026-01-14', 'current')}
    audits = {name: read(path) for name, path in audit_paths.items()}
    conflicts = gate['selected_historical_group_conflicts']
    selected_conflict = next(x for x in conflicts if x['price'] == 115749)
    decisions = {}
    for name, audit in audits.items():
        decisions[name] = []
        for row in audit:
            if row['price'] not in (115738.1, 115749, 115583):
                continue
            own = row['independent_strength']
            ordinary = own['touch_entry_evidence']['ordinary_contacts']
            decisions[name].append({
                **{k: row.get(k) for k in ('price', 'bsu_index', 'bsu_time', 'decision', 'reasons',
                    'representative_price', 'representative_bsu_time', 'strength_score', 'native_admission_strength_score')},
                'own_profile_mirror_pair': own['profile'].get('mirror_pair'),
                'own_ordinary_contacts': [{**e, 'actual_wick': bars[e['index']]['high' if e['kind'] == 'H' else 'low'],
                                          'date': bars[e['index']]['open_time'][:10]} for e in ordinary],
                'own_Oct26_reaction': [e for e in own['reaction_episodes'] if e['index'] == 369],
                'native_Oct26_reaction': [e for e in row['reaction_episodes'] if e['index'] == 369],
            })
    exact_bars = []
    for i in [266, 281, 286, 324, 334, 355, *range(369, 379)]:
        b = bars[i]
        exact_bars.append({'full_index': i, 'date': b['open_time'][:10],
                           **{k: b[k] for k in ('open', 'high', 'low', 'close')},
                           'closed_at_ms': b['open_time_ms'] + 86400000})
    frozen_gates = []
    for relative in ('level_group_coverage_20261123/selected_source_review/J0242_2025-12-17.json',
                     'level_group_coverage_20261123/selected_source_review/J0242_2025-12-25.json',
                     'author_88560_group_20261124/historical_change_review/new_J0242_evaluation.json'):
        path = T / relative
        d = read(path)
        frozen_gates.append({'source': ref(path), **{k: d.get(k) for k in
            ('all_input_checks_passed', 'passes_current_review_gate', 'snapshot_candidate_count', 'selected_count')},
            'selected_conflicts': [{'price': x['price'], 'bsu_time': x['bsu_time']}
                                  for x in d['selected_historical_group_conflicts']]})
    experiment_path = T / 'channel_boundary_strength_20261123/own_comparison_probe/experiment_review.json'
    experiment = read(experiment_path)
    jan = {x['price']: x for x in decisions['2026-01-14']}
    checks = {
        'journal_exact_original_115738_1_not_115749': journal['price'] == 115738.1 and journal['bsu']['time'].startswith('2025-07-30'),
        'working_review_whole_candidate_scope': journal['review_mode'] == 'working_31_review' and benchmark['scope_reason'] == 'whole_candidate_review_mode',
        'active_unsuperseded_source_record': benchmark['status'] == 'active' and not benchmark['superseded_by'],
        'source_contract_checked': contract['all_checks_passed'],
        'source_core_exact_market_wicks': [(bars[i][k]) for i, k in ((266, 'low'), (281, 'low'), (286, 'high'))] == [115750, 115738.1, 115682.8],
        'distinct_Oct12_Oct26_highs': bars[355]['high'] == 115749 and bars[369]['high'] == 115583,
        'author_explicit_local_only_no_J0242_revocation': local['local_reference_allowed'] and local['major_working_level_selected'] is False and local['neighbor_J0242_rejection_revoked'] is False,
        'valid_active_Jan_input': gate['all_input_checks_passed'],
        'active_Jan_historical_conflict_still_present': gate['passes_current_review_gate'] is False and jan[115749]['decision'] == 'kept',
        'same_dated_source_core_and_mirror': selected_conflict['all_source_core_wicks_present'] and selected_conflict['same_explicit_mirror_pair'],
        '115583_distinct_mirror_and_no_ordinary_Aug4': jan[115583]['own_profile_mirror_pair'] == [266, 324] and 286 not in [e['index'] for e in jan[115583]['own_ordinary_contacts']],
        '115583_own_reaction_reaches_Nov4': any(e['end_index'] == 378 for e in jan[115583]['own_Oct26_reaction']),
        'saved_object_review_checks_pass': object_review['all_checks_passed'],
        'frozen_comparison_experiment_not_adopted': experiment['adoption_recommended'] is False,
    }
    report = {
        'schema': 'J0242_next_source_review_v1', 'status': 'source_explanation_recovered_implementation_unresolved',
        'scope': 'Read-only next action; accepted same_area_evidence baseline. Separate from current chop-contact reinforcement.',
        'conclusion': 'J0242 originally rejects the displayed working group at115738.1/Low30Jul2025. The selected115749/High12Oct2025 retains its exact dated ordinary core and mirror pair.115583/High26Oct2025 is separately allowed only as a local level with very good entry; its reaction to4Nov and local usage are already answered. Neither reply revokes J0242.',
        'checks': checks, 'all_source_reconstruction_checks_passed': all(checks.values()),
        'historical_J0242_fixed': False, 'all_historical_selection_approved': False,
        'new_author_question_required_now': False,
        'primary_rejection': {'source': {**ref(journal_path), 'line_1based': 242},
            'frozen_review': ref(review_path, '/changes/18'), 'reviewed_archive': original_review['source_snapshot'],
            **{k: journal[k] for k in ('recorded_at', 'price', 'side', 'bsu', 'action', 'review_mode', 'reason_codes', 'reason_labels', 'note')},
            'saved_labels_are_not_verified_verbatim_chat': True, 'registry': benchmark,
            'scope': 'Whole displayed working group/line_origin, not merely an inflection-type rejection; not an unrestricted numeric price-area ban.'},
        'source_group_contract': {'source': ref(contract_path), 'group_identity': contract['group_identity'],
            'scope_interpretation': contract['scope_interpretation'],
            'offset': 'Archived local indices114/129/134 plus152 = full266/281/286; date/wick verified. No offset is reapplied to public audit indices.'},
        'exact_market_bars': {'source': ref(market_path, '/bars'), 'bars': exact_bars,
            'close_convention': 'D1 open+86400000; legacy cached close_time_ms equals open and is not used.'},
        'author_reaction_answer': {'source': ref(reply_path), 'verbatim': reply['verbatim'],
            'author_confirmed': reply['author_confirmed'], 'identity_resolution': reply['analyst_identity_resolution'],
            'old_hypothesis': reply['old_hypothesis']},
        'author_local_usage_answer': {'source': ref(local_path), 'record': local},
        'saved_preference_links': [ref(preferences_path, '/author_directional_reaction_attribution_reviews/5'),
                                  ref(preferences_path, '/author_conditional_local_level_reviews/1')],
        'closed_pending_question_reference': ref(resolution_path),
        'active_baseline_decisions': {'sources': {k: ref(v) for k, v in audit_paths.items()}, 'contexts': decisions},
        'fresh_source_gate': {'source': ref(gate_path), 'input_PASS': gate['all_input_checks_passed'],
            'semantic_PASS': gate['passes_current_review_gate'], 'raw_count': gate['snapshot_candidate_count'],
            'selected_count': gate['selected_count'], 'conflict': selected_conflict,
            'limitation': 'Source identity gate is validation, not a runtime blacklist or proof that every changed support role is immaterial. Materiality and all other support types remain unaudited.'},
        'frozen_failure_timeline': frozen_gates,
        'saved_algorithm_explanation': {'source': ref(object_path), 'conclusions': object_review['conclusions'],
            'not_author_approval': 'Native best adjusted-quality endpoint30Oct differs from own physical reaction to4Nov because of foreign108988 attribution. It is not an author-approved chop cutoff; no reaction truncation is authorized by this review.'},
        'prior_unsuccessful_experiment': {'source': ref(experiment_path), **{k: experiment[k] for k in
            ('all_technical_checks_passed', 'known_J0242_semantic_contract_passed', 'working_count_before',
             'working_count_after', 'added_selected_identities', 'removed_selected_identities', 'adoption_recommended')}},
        'next_action': {
            'unresolved': 'General working-quality selection still admits this rejected historical group at the Jan14 cutoff. Restore a source-grounded quality explanation before choosing a bounded implementation; do not transfer the local-only answer to115749 or invent a universal rejection threshold.',
            'do_not_repeat': ['Whether Oct26 high starts the reaction toNov4.', 'Whether Oct26 high is local or a major working level.', 'Whether the unchanged Jul15/Jul30/Aug4 source group is generally acceptable.'],
            'new_question_trigger_only': contract['scope_interpretation']['when_clarification_would_be_new'],
            'existing_support_delta': 'Sep21H115779.6 changed from reviewed false_breakout to near_touch; the dated bar was already present and closed at reviewed cutoff. No new observed ordinary wick is shown by this guard. Material significance is not decided.',
            'preserve': ['115583 exact dated local permission and reaction throughNov4.', 'Own confirmations/LP roles/own scores and all clocks.', 'Distinct source-profile mirror, priority mirror, and native admission pairs.', 'Frozen artifacts and current reinforcement scope.']},
        'engine_runs': 0, 'PN_runs': 0, 'candidate_or_root_changed': False,
        'source_hashes': used,
        'reproduce': 'python -X utf8 -B ' + Path(__file__).relative_to(ROOT).as_posix(),
    }
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_source_reconstruction_checks_passed': report['all_source_reconstruction_checks_passed'],
                      'checks': len(checks), 'historical_J0242_fixed': False, 'new_author_question_required_now': False}))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
