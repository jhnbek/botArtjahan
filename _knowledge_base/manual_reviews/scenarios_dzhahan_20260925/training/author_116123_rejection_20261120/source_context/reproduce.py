"""Bounded source audit; no engine, market or selector computation.

Writes only source_context/report.json, preserving direct source quotes.
"""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
T = HERE.parent.parent
R = next(p for p in HERE.parents if (p / 'knowledge/catalog/lectures').is_dir())


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(R).as_posix()


def main():
    paths = {
        'original_journal': R / '_knowledge_base/user_level_feedback.jsonl',
        'explicit_working_exclusion': T / 'author_neighbor_rejections_20261028/author_reply.json',
        'both_neighbors': T / 'author_neighbor_rejections_20261028/author_114710_both_neighbors.json',
        'current_prior_preferences': T / 'author_74900_quality_20261120/source_preferences_v39.json',
        'independent_foundations': T / 'mirror_native_integration_20261023/author_independent_foundations.json',
        'recent_relative_quality': T / 'author_74900_quality_20261120/author_instruction.json',
        'corrected_current_answer': HERE.parent / 'author_instruction.json',
        'current_local_status': HERE.parent / 'local_status_reply.json',
        'current_preferences_v40': HERE.parent / 'source_preferences_v40.json',
        'prior_local_100688': T / 'local_level_revision_20261020/author_reply.json',
        'KB_relative_quality': R / 'knowledge/catalog/lectures/0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md',
        'KB_local_role': R / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',
        'KB_existence_vs_trade_location': R / 'knowledge/catalog/lectures/96180da1ae560589d922c160c6bd048495cbec1fd19913ec44e499d688896d90/source_unit-0004.md',
    }
    hashes = {rel(p): sha(p) for p in [Path(__file__), *paths.values()]}
    journal = json.loads(paths['original_journal'].read_text(encoding='utf-8').splitlines()[45])
    exclusion = read(paths['explicit_working_exclusion'])
    both = read(paths['both_neighbors'])
    prefs = read(paths['current_prior_preferences'])
    label = next(x for x in prefs['author_scoped_origin_selection_reviews']
                 if x['id'] == 'A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION')
    group_rule = read(paths['independent_foundations'])
    recent = read(paths['recent_relative_quality'])
    corrected = read(paths['corrected_current_answer'])
    local = read(paths['current_local_status'])
    previous_local = read(paths['prior_local_100688'])
    local_quote = local.get('verbatim', local.get('quote'))
    if not isinstance(local_quote, str) or not local_quote.strip():
        raise ValueError('Direct local-status source must contain its original quote')
    optional_100688 = next(x for x in prefs['author_optional_working_level_reviews']
                          if x['id'] == 'A20261020_MAY12_LOCAL100688_RETAINED')
    current_prefs = read(paths['current_preferences_v40'])
    optional_114710 = next(x for x in current_prefs['author_optional_working_level_reviews']
                          if x['id'] == 'A20261120_114710_LOCAL_ONLY_EXCELLENT_ENTRY')
    conditional_114710 = next(x for x in current_prefs['author_conditional_local_level_reviews']
                             if x['id'] == 'LOCAL114710_CONDITIONAL_ENTRY_ONLY')
    primary_specs = [
        ('KB_relative_quality', [473, 489, 495, 503],
         'The example distinguishes a stronger confirmed foundation from a local line, while explicitly saying the local line also exists and may be traded.',
         'This is contextual comparative quality, not a universal PN-over-group priority or approval of every stronger member of a pair.'),
        ('KB_local_role', [341, 349, 357, 363, 369],
         'The quality distinction concerns the role of a movement and its stop between substantive outer boundaries; a minor local turn may not change those boundaries.',
         'No new midpoint, ATR, movement-size or score threshold follows. This source does not identify the present BTC bars.'),
        ('KB_existence_vs_trade_location', [571, 579, 585],
         'Many contacts can establish a level without making its trading location preferable; confirmed boundaries and room for a move are separate considerations.',
         'This is not a blanket prohibition of all mirrors or all internal levels, and not a rule that every level must begin a strong move.'),
    ]
    primary = []
    for key, nums, meaning, limit in primary_specs:
        lines = paths[key].read_text(encoding='utf-8').splitlines()
        primary.append({'path': rel(paths[key]), 'quotes': [{'line': n, 'text': lines[n-1]} for n in nums],
                        'meaning': meaning, 'limit': limit})
    checks = {
        'J46_original_scope_is_inflection': journal['price'] == 114710 and journal['review_mode'] == 'inflection',
        'Oct28_direct_reply_explicitly_excludes_Jul25_working': any(x['price'] == 114710 and x['bsu_date'] == '2025-07-25' and x['working_selection'] is False for x in exclusion['decisions']),
        'Oct28_does_not_reject_geometric_existence': exclusion['geometric_existence_rejected'] is False,
        'both_neighbors_explicit_relative_answer': both['resolved_interpretation']['compare_both_neighboring_levels'] is True,
        'neighbor_prices_from_question_not_invented_verbatim': both['question_context']['proposed_lower_neighbor'] == 111968 and both['question_context']['proposed_upper_neighbor'] == 117896.7 and both['resolved_interpretation']['neighbor_prices_resolved_from_question_and_relative_answer'] is True,
        'no_new_spacing_tolerance_or_ATR_reference_in_reply': both['resolved_interpretation']['exact_symmetry_tolerance_supplied'] is False and both['resolved_interpretation']['ATR_reference_date_supplied'] is False,
        'v39_preserves_working_exclusion_separate_from_existence': label['working_selection'] is False and label['existence'] is None and label['existence_supervised'] is False,
        'v39_no_all_context_blacklist': label['universal_all_context_price_rejection'] is False and label['raw_candidate_deletion_authorized'] is False,
        'single_strong_formative_bar_not_mandatory': group_rule['interpretation']['mandatory_single_strong_formative_bar'] is False and group_rule['interpretation']['all_examples_required_together'] is False,
        'recent_relative_quality_example_preserves_both_existences': recent['author_existence']['74900'] is True and recent['author_existence']['76053.9'] is True,
        'corrected_reply_excludes116123_relative_to114710': corrected['disfavored_price'] == 116123 and corrected['working_selection_label'] == 0 and corrected['stronger_comparison_price'] == 114710,
        'withdrawn_wrong_year_answer_not_training_source': corrected['superseded_answer_used_for_training'] is False,
        'new_local_status_direct_quote_present': bool(local_quote),
        'prior100688_is_optional_local_not_required_major': optional_100688['working_selection_permitted'] is True and optional_100688['working_selection_required'] is False and optional_100688['usage_role'] == 'local' and optional_100688['major_level_required'] is False,
        'prior100688_caution_does_not_define_numeric_entry_rule': previous_local['local_level']['caution_execution_rule_defined'] is False and optional_100688['new_risk_stop_target_or_numeric_spacing_rule'] is None,
        'latest_local_reply_is_not_unrestricted_entry_or_core_restore': local['local_reference_allowed'] is True and local['unrestricted_working_restoration_authorized'] is False and local['automatic_entry_authorized'] is False,
        'v40_local_permission_not_mandatory_major_selection': optional_114710['working_selection_permitted'] is True and optional_114710['working_selection_required'] is False and optional_114710['usage_role'] == 'local' and optional_114710['major_level_required'] is False,
        'v40_previous_blanket_exclusion_archived_not_active': not any(x.get('id') == label['id'] for x in current_prefs['author_scoped_origin_selection_reviews']) and any(x.get('id') == label['id'] and x.get('superseded_by') == optional_114710['id'] for x in current_prefs['superseded_author_scoped_origin_selection_reviews']),
        'v40_verbal_entry_condition_not_numeric_or_autoentry': conditional_114710['entry_quality_requirement_verbatim'] == local['entry_condition_verbatim'] and conditional_114710['numeric_or_machine_entry_quality_rule'] is None and conditional_114710['automatic_entry_authorized'] is False,
        'primary_quotes_nonempty_and_exact': all(q['text'] and q['text'] == (R / p['path']).read_text(encoding='utf-8').splitlines()[q['line']-1] for p in primary for q in p['quotes']),
        'bound_sources_unchanged': all(sha(R / p) == h for p, h in hashes.items()),
    }
    report = {
        'schema': 'author_116123_relative_quality_source_context_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks, 'source_hashes': hashes,
        'scope': 'Bounded read-only audit of the preserved 114710 working exclusion and the semantics of a newer relative-quality comparison. No market price check, OHLC computation, engine execution, label edit or candidate change.',
        'current_corrected_answer_scope': {
            'path': rel(paths['corrected_current_answer']),
            'verbatim': corrected['verbatim'],
            'semantic_summary': '116123 is excluded for weak reaction; 114710 is the stronger comparison.',
            'withdrawn_ordinary_bar_65770_2026_reason_used': False,
            'new_answer_primary_file_bound': True,
            'limit': 'The earlier wrong-year text is preserved only in the root source as superseded history. Its ordinary-bar / 65770 explanation is not evidence for this rejection.',
        },
        'latest_local_status': {
            'path': rel(paths['current_local_status']), 'verbatim': local_quote,
            'interpretation': '114710 may be retained as a weaker local level, considered only with a very good entry setup. This is explicit conditional local permission, not a mandatory major working level or automatic entry authorization.',
            'clarification_closed': True,
            'supersession_scope': 'The latest local permission qualifies the prior blanket current-working exclusion. Preserve the older proximity comparison as historical relative-quality context; do not retain an active all-use prohibition alongside the new permission.',
            'source_order': 'The later local-status reply resolves the pending flag stored in the earlier corrected answer; do not treat that earlier pending flag as current.',
        },
        'preserved_author_timeline': [
            {'id': 'J46', 'path': rel(paths['original_journal']), 'line': 46,
             'price': journal['price'], 'review_mode': journal['review_mode'],
             'reason_code': journal['reason_code'], 'reason_label': journal['reason_label'], 'note': journal['note'],
             'scope': 'The original feedback alone was typed as inflection; it did not settle every working-level type.'},
            {'id': exclusion['id'], 'path': rel(paths['explicit_working_exclusion']), 'verbatim': exclusion['verbatim'],
             'scope': 'Direct current working exclusion of July 25 / 114710, beyond the old inflection-only ambiguity. No existence deletion.'},
            {'id': both['id'], 'path': rel(paths['both_neighbors']), 'verbatim': both['verbatim'],
             'question_context': both['question_context'],
             'scope': 'Both neighbouring levels are explicitly compared. 111968 and 117896.7 are resolved from the question and relative answer, not claimed to occur literally in the quoted answer.'},
        ],
        'prior_active_constraint': {'path': rel(paths['current_prior_preferences']),
            'json_pointer': '/author_scoped_origin_selection_reviews/A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION',
            'working_selection': label['working_selection'], 'existence': label['existence'],
            'scope': 'This is the prior v39 constraint, not a claim that the old blanket exclusion remains current after the later explicit local permission.'},
        'prior_local_handling_analogue': {
            'path': rel(paths['prior_local_100688']), 'verbatim': previous_local['verbatim'],
            'preference_path': rel(paths['current_prior_preferences']),
            'preference_id': optional_100688['id'],
            'existing_typed_fields': {k: optional_100688[k] for k in [
                'working_selection_permitted', 'working_selection_required', 'usage_role',
                'major_level_required', 'caution_execution_rule_defined',
                'new_risk_stop_target_or_numeric_spacing_rule']},
            'recommendation_for_114710': 'Use a typed optional local permission with the exact verbal entry caveat, while keeping core-required and automatic-entry claims false. No numerical definition of a very good entry is supplied. This report recommends scope only and edits no labels.',
            'not_copied_automatically': 'Do not mechanically copy every 100688 field, foundation assertion or price-specific history to 114710.',
        },
        'current_v40_representation': {
            'path': rel(paths['current_preferences_v40']),
            'optional_review_id': optional_114710['id'],
            'conditional_review_id': conditional_114710['id'],
            'working_selection_permitted': optional_114710['working_selection_permitted'],
            'working_selection_required': optional_114710['working_selection_required'],
            'usage_role': optional_114710['usage_role'],
            'major_level_required': optional_114710['major_level_required'],
            'entry_condition_verbatim': conditional_114710['entry_quality_requirement_verbatim'],
            'numeric_entry_quality_rule': conditional_114710['numeric_or_machine_entry_quality_rule'],
            'automatic_entry_authorized': conditional_114710['automatic_entry_authorized'],
            'old_binary_exclusion_archived': True,
            'scope': 'The new source is encoded as conditional local permission. It neither forces a main-set line nor authorizes an automatic order.'},
        'primary_KB': primary,
        'separate_general_rules': [
            {'path': rel(paths['independent_foundations']), 'verbatim': group_rule['quote'],
             'scope': 'A level can be distinguished by independent or combined limit, mirror and PN evidence without a single strong formative bar. This does not guarantee working selection.'},
            {'path': rel(paths['recent_relative_quality']), 'verbatim': recent['verbatim'],
             'scope': 'The recent 74900 / 76053.9 comparison evaluates actual reversals and later holding, while calling both levels good. It supplies no universal numerical reaction cutoff.'},
        ],
        'conclusion': {
            'relative_preference_automatically_restores_114710_working': False,
            'logical_boundary': '114710 can be stronger than 116123 and still be excluded relative to 111968 / 117896.7. Relative ranking and current working membership are distinct claims.',
            'explicit_later_reply_permits_conditional_local_114710': True,
            'major_core_level_required': False,
            'automatic_entry_permission_inferred': False,
            'remaining_author_question_needed_for_levels_only_scope': False,
            'no_duplicate_question_sent': True,
            'new_numeric_threshold_or_score_formula_inferred': False,
            'new_exact_price_or_universal_blacklist_inferred': False,
        },
        'limitations': [
            'No new user intent is inferred from the withdrawn 65770/date explanation.',
            'No requirement for a mandatory strong single anchor, mandatory late strong reaction or universal internal-level veto is introduced.',
            'The very-good-entry condition remains verbal. It is not replaced by a new numerical threshold or an automatic trading authorization.',
            'The report does not evaluate or alter selection code. Optional local display/use and the main working set require separate typed treatment.',
        ],
    }
    HERE.mkdir(parents=True, exist_ok=True)
    out = HERE / 'report.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'checks': len(checks), 'report_sha256': sha(out)}))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
