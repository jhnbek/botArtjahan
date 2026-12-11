"""Preserve the author's two proximity exclusions and extend evaluation only."""
from datetime import datetime, timezone
from pathlib import Path
import copy
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'foundation_quality_20261027'
PREVIOUS = T/'bar_quality_review_20261027'
PREFS = T/'author_62810_accumulation_20261026/source_preferences_v34.json'
MARKET = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rel = lambda p: p.relative_to(ROOT).as_posix()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    assert not (OUT/'author_reply.json').exists(), 'Do not overwrite an existing author source.'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md', 'TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        source = ROOT/name if name.endswith('.md') else T/name
        target = OUT/'source_checkpoint'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    guards = read(PREVIOUS/'protected_inputs.json')
    guards.update(read(PREVIOUS/'manifest.json'))
    runtime = read(PREVIOUS/'runtime_before.json')
    for paths in [guards, runtime]:
        assert all(sha(ROOT/p) == h for p, h in paths.items())
    save(OUT/'protected_inputs.json', guards)
    save(OUT/'runtime_before.json', runtime)
    source_id = 'A20261028_J46_J53_EXCLUDE_CLOSE_TO_OTHER_LEVEL'
    answer = dict(
        id=source_id, date='2026-10-28', recorded_utc=datetime.now(timezone.utc).isoformat(),
        source='direct_user_message_in_current_conversation', verified_verbatim_chat=True,
        verbatim='25 июля 2025 исключаем т.к. уровень находится близко к другому уровню, '
                 '2 апреля 2025 - исключаем по той же причине',
        question_source=rel(PREVIOUS/'questions.json'), question_source_sha256=sha(PREVIOUS/'questions.json'),
        resolved_question_ids=[q['id'] for q in read(PREVIOUS/'questions.json')['pending']],
        decisions=[dict(price=114710.0, bsu_date='2025-07-25', wick='L', working_selection=False,
                        prior_typed_scope_resolved_for_current_working_group=True),
                   dict(price=88560.1, bsu_date='2025-04-02', wick='H', working_selection=False,
                        prior_rejection_reason_clarified=True)],
        reason='close_to_another_level', stronger_neighbor_named=False,
        numeric_threshold_changed=False, ATR_reference_date_specified=False,
        geometric_existence_rejected=False, contact_roles_relabelled=False,
        universal_all_context_price_blacklist_authorized=False,
        canceled_3_5_percent_rule_revived=False)
    save(OUT/'author_reply.json', answer)
    prefs = read(PREFS)
    prefs['parent_binding'] = dict(path=rel(PREFS), sha256=sha(PREFS))
    prefs['version_note'] = ('v35: direct working exclusions for July25/114710 and April2/88560.1 '
                             'because of a nearby level; no unnamed rival, new threshold or ATR clock inferred.')
    prefs['sources'][source_id] = dict(path=rel(OUT/'author_reply.json'), sha256=sha(OUT/'author_reply.json'),
                                      json_pointer='/verbatim', quote=answer['verbatim'],
                                      verified_verbatim_chat=True, source_kind='direct_user_reply')
    prior_j53 = next(x for x in prefs['author_scoped_origin_selection_reviews']
                     if x['id'] == 'J0053_APR02_88560_WORKING_REJECTION_RESTORED')
    template = copy.deepcopy(prior_j53)
    prior_j53.update(status='direct_author_working_exclusion_proximity_confirmed',
                     latest_author_reason='close_to_another_level',
                     latest_author_source_id=source_id, exact_rival_price=None,
                     prior_typed_scope_resolved_by_direct_reply=True)
    prior_j53['author_source_ids'].append(source_id)
    prior_j53['reason_codes'] = list(dict.fromkeys(prior_j53['reason_codes']+['close_to_another_level']))
    prior_j53['label_scope'] += ' Direct reply28Oct confirms the current working exclusion due to proximity.'
    rows = read(MARKET)['bars']
    index = next(i for i, b in enumerate(rows)
                 if datetime.fromtimestamp(b['open_time_ms']/1000, timezone.utc).date().isoformat() == '2025-07-25')
    bar = rows[index]
    assert bar['low'] == 114710.0
    template.update(
        id='A20261028_J46_JUL25_114710_WORKING_PROXIMITY_REJECTION',
        status='direct_author_working_exclusion_proximity_confirmed', price=114710.0,
        bsu_date='2025-07-25', wick='L', author_source_ids=[source_id],
        observed_origin_identity=dict(
            source_path=rel(MARKET), source_sha256=sha(MARKET), json_pointer=f'/bars/{index}',
            open_time_ms=bar['open_time_ms'], bar_open_UTC='2025-07-25T00:00:00Z',
            actual_close_time_ms=bar['open_time_ms']+86400000,
            OHLC={k:bar[k] for k in ['open', 'high', 'low', 'close']},
            wick='low', observed_wick_price=114710.0, price_identity_exact=True),
        reason_codes=['close_to_another_level'],
        label_scope='Direct reply28Oct excludes current July25/114710 working group, not only inflection type. '
                    'No geometric-existence rejection, unnamed rival or universal numeric proximity rule inferred.',
        historical_requirement_restored=False, new_author_label=True, source_record_id='LEVEL-J0046',
        original_feedback_recorded_at='2026-09-21T10:09:52.539355+00:00',
        original_review_mode='inflection', prior_typed_scope_resolved_by_direct_reply=True,
        latest_author_source_id=source_id, exact_rival_price=None)
    prefs['author_scoped_origin_selection_reviews'].append(template)
    prefs['v35_extension'] = dict(
        direct_source_id=source_id, added_working_exclusion=template['id'],
        clarified_previous_working_exclusion=prior_j53['id'],
        previous_constraints_preserved=True, existence_and_contact_labels_unchanged=True,
        exact_rivals_not_inferred=True, numeric_threshold_or_ATR_clock_not_changed=True,
        source_prices_are_evaluation_only=True, runtime_unchanged=True)
    save(OUT/'source_preferences_v35.json', prefs)
    questions = read(PREVIOUS/'questions.json')
    resolved = questions.pop('pending')
    for question in resolved:
        question.update(status='answered_working_exclusion_due_to_proximity',
                        answer=answer['verbatim'], answer_source='author_reply.json')
    questions.update(resolved=resolved, pending=[], resolution_date='2026-10-28')
    save(OUT/'questions.json', questions)
    print('Both author exclusions saved; v35 adds one current working negative, resolves old typed ambiguity.')


if __name__ == '__main__':
    main()
